#!/usr/bin/env python3
"""Export an FFXI zone's static mesh + textures to a self-contained .glb and a
texture-embedded .fbx (Blender), mirroring `entity mesh export`.

Zones store geometry as many encrypted ``0x2E`` ZoneMesh chunks (no skeleton).
Each chunk is decrypted (see _decrypt.py), parsed into static world-space
triangles with UVs and a texture name, then all chunks are combined into one
glTF mesh with the zone's ``0x20`` textures embedded.
"""

import argparse
import math
import re
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from xi.xi_config import XI_TOOLS_DIR, FFXI_DIR, ensure_base, output_path_for, read_path_for
from xi.entity.mesh.xi_export import (
    ROOT_CORRECTION_ROTATION,
    SECTION_TYPE_TEXTURE,
    BufferBuilder,
    TextureImage,
    compute_min_max_vec3,
    convert_glb_to_fbx,
    convert_glb_to_fbx_alpha_split,
    convert_glb_to_fbx_zeroed,
    pack_indices,
    pack_vec2,
    pack_vec3,
    pack_vec4,
    parse_sections,
    parse_texture,
    resolve_dat_path,
    sanitize_filename,
    write_glb,
)
from xi.utils.xi_core import DEFAULT_ALPHA_SCALE, encode_png_rgb, encode_png_rgba, scale_alpha
from xi.zone.xi_decrypt import decrypt_zone_mesh, decrypt_zone_objects, load_key_tables

SECTION_TYPE_ZONE_MESH = 0x2E
SECTION_TYPE_ZONE_DEF = 0x1C

# Placement record fields we read here. Same layout as xi.zone.xi_objects
# (OFF_LOD_LOW / OFF_FILE / REC_SIZE); duplicated rather than imported because
# xi_objects imports from this module.
OBJ_RECORD_SIZE = 0x64          # retail record (0x54 proto has none of these)
OFF_LOD_LOW = 0x40              # float draw distance — engine stops drawing past this
OFF_FILE = 0x50                 # u32 sub-area id (0 = none)

# FFXI is left-handed; glTF is right-handed. We correct with a 180deg-X rotation
# (ROOT_CORRECTION_ROTATION) composed with a [-1, 1, -1] scale. Net effect:
# (x, y, z) -> (-x, -y, z) -- determinant +1 (a pure rotation, no winding flip).
# This is the SAME orientation the web level editor renders with (zoneRoot:
# quaternion(1,0,0,0), scale(-1,1,-1)) and the same as --right-handed's Rz180, so a
# DCC export, the editor, and a game engine all agree with the in-game layout.
# Negating Y gives Y-up; negating X corrects the east/west (left/right) mirror.
# (Earlier this was [1,1,-1] -> net (x,-y,z), a det -1 REFLECTION that came out
# mirrored east/west vs the editor and the game.) Import is correction-agnostic --
# it inverts the actual node transform -- so the round-trip is unaffected. All zone
# materials are doubleSided, so the det/winding change is not visible.
ZONE_CORRECTION_SCALE = [-1.0, 1.0, -1.0]

# Game-engine orientation (--right-handed). Empirically (verified live in Godot on Lower
# Jeuno) the correct FFXI->Godot zone correction is a PURE 180deg rotation about Z
# (quaternion x,y,z,w), determinant +1. This is the same net orientation as the default
# correction above ((x,y,z) -> (-x,-y,z)); the difference is purely the representation:
# this path emits a single rotation node with NO negative scale, so game engines that
# drop non-uniform/negative node-scale (Godot/Unreal) still get the right layout and
# hittable trimesh collision. A pure rotation keeps lighting normals correct with no
# geometry bake, and round-trips cleanly (Rz180 is its own inverse).
ROT_Z_180 = [0.0, 0.0, 1.0, 0.0]

# Texture alpha scaling (DEFAULT_ALPHA_SCALE / scale_alpha) lives in
# xi.utils.xi_core, shared with the entity-mesh exporter.


@dataclass
class Placement:
    mesh_id: str
    position: Tuple[float, float, float]
    rotation: Tuple[float, float, float]
    scale: Tuple[float, float, float]
    index: int = -1
    # +0x40 draw distance (xi_objects.OFF_LOD_LOW). Exactly 1.0 is the authoring
    # sentinel for collision-only geometry the client never renders; 0.0 = no
    # limit; anything else is a real range. Proto (0x54) records have no such
    # field and come through as 0.0.
    draw_dist: float = 0.0
    # +0x50, the sub-area this placement stands in for: the client draws it until
    # the camera enters that sub-area, then skips it and draws the sub-area's own
    # DAT instead (the closed shop room in the towns; Ru'Aun Gardens' low-detail
    # island platforms). Same id space as the 0x36 'm' trigger volumes.
    sub_area_id: Optional[int] = None


def trs_matrix(pos, rot, scale) -> List[float]:
    """Column-major 4x4 = translate(pos) · rotateZYX(rot) · scale(scale),
    matching xim's Matrix4f.rotateZYXInPlace."""
    px, py, pz = pos
    rx, ry, rz = rot
    sx, sy, sz = scale
    sinx, siny, sinz = math.sin(rx), math.sin(ry), math.sin(rz)
    cosx, cosy, cosz = math.cos(rx), math.cos(ry), math.cos(rz)
    # rotation columns (column-major)
    c0 = (cosy * cosz, cosy * sinz, -siny)
    c1 = (sinx * siny * cosz - cosx * sinz, sinx * siny * sinz + cosx * cosz, sinx * cosy)
    c2 = (cosx * siny * cosz + sinx * sinz, cosx * siny * sinz - sinx * cosz, cosx * cosy)
    return [
        c0[0] * sx, c0[1] * sx, c0[2] * sx, 0.0,
        c1[0] * sy, c1[1] * sy, c1[2] * sy, 0.0,
        c2[0] * sz, c2[1] * sz, c2[2] * sz, 0.0,
        px, py, pz, 1.0,
    ]


@dataclass
class ZonePrimitive:
    texture_name: Optional[str]
    # parallel per-corner arrays (triangulated, non-indexed)
    positions: List[Tuple[float, float, float]] = field(default_factory=list)
    normals: List[Tuple[float, float, float]] = field(default_factory=list)
    uvs: List[Tuple[float, float]] = field(default_factory=list)
    colors: List[Tuple[float, float, float, float]] = field(default_factory=list)  # per-corner baked-lighting RGBA 0..1 (GLB COLOR_0, modulate2x baked in); empty = none
    alpha_blend: bool = False  # 0x2E submesh flag 0x8000 — additive/translucent BLEND (water/fog/fire)
    alpha_test: bool = False   # 0x2E submesh flag 0x2000 (see double_sided — this is the SAME bit)
    double_sided: bool = False # 0x2E submesh flag 0x2000 — backface-cull-disable (two-sided: leaves, sprites)


# Skybox / celestial chunk name prefixes — stored at the origin (engine wraps
# them around the camera), so they stack on top of the world geometry.
_SKY_PREFIXES = ("sun", "moon", "star", "clod", "cld", "cloud", "kamo", "suny", "sora", "dust", "fogd", "fog", "haze", "mist")


def is_sky_name(name: str) -> bool:
    n = name.lower()
    return any(n.startswith(p) for p in _SKY_PREFIXES)


def unplaced_vfx_meshes(meshes_by_name, placements) -> set:
    """Names of every 0x2E mesh that has **no 0x1C placement** and is **not sky**.

    Only placed (0x1C) meshes are positioned world geometry. Everything else in the
    DAT is one of: sky (engine wraps it around the camera — handled by ``--no-sky``),
    an effect-placed VFX mesh (water jets, light glows, ``lcut``/``lightstp``,
    positioned only by a 0x05 generator), or dead/unreferenced geometry the client
    never renders (e.g. ``cyst``, ``sh-u``). ``--no-vfx`` drops all of those — they
    otherwise pile up at the origin under the ``unplaced_skybox`` node."""
    placed = set()
    for plc in placements:
        resolved = resolve_mesh_name(plc.mesh_id, meshes_by_name)
        if resolved is not None:
            placed.add(resolved)
    return {n for n in meshes_by_name if n not in placed and not is_sky_name(n)}


@dataclass
class ZoneObject:
    name: str
    prims: List[ZonePrimitive]
    is_sky: bool = False


def _norm(name: str) -> str:
    return name.replace(" ", "").replace("_", "").lower()


def _looks_like_submesh(data, p: int, section_end: int, stride: int) -> bool:
    """True if `p` looks like a submesh header (texture name + sane counts).

    Pre-production zones often leave the 16-byte texture name blank (all NUL/space),
    so the name alone cannot gate it — the vertex and index counts have to check out.
    See docs/zone/prototype-zones.md.
    """
    if p + 20 > section_end:
        return False
    printable = 0
    blank = True
    for i in range(16):
        c = data[p + i]
        if c in (0, 0x20):
            continue
        blank = False
        if c < 0x20 or c > 0x7E:
            return False
        printable += 1
    if not blank and printable < 2:
        return False
    num_verts = struct.unpack_from("<H", data, p + 16)[0]
    if num_verts == 0 or num_verts > 20000:
        return False
    ni_at = p + 20 + num_verts * stride
    if ni_at + 4 > section_end:
        return False
    num_idx = struct.unpack_from("<H", data, ni_at)[0]
    if num_idx == 0 or num_idx > 60000:
        return False
    return ni_at + 4 + num_idx * 2 <= section_end


def parse_zone_mesh_section(data: bytes, section,
                            color_offsets: Optional[List[int]] = None) -> Tuple[str, List[ZonePrimitive]]:
    """Parse one decrypted 0x2E section into (mesh name, textured triangle prims).

    ``color_offsets``, when given, collects the byte offset of every vertex's BGRA colour
    (once per stored vertex, not per triangle corner) so callers can patch colours in place."""
    ds = section.data_start
    config = struct.unpack_from("<I", data, ds + 4)[0] & 0xFF
    is_strip = (config & 0x1) != 0
    vertex_blend = (config & 0x2) != 0
    mesh_name = data[ds + 0x10 : ds + 0x20].split(b"\x00", 1)[0].decode("ascii", "replace").strip()

    def_start = ds + 0x20
    mesh_count0 = struct.unpack_from("<I", data, def_start)[0]
    if mesh_count0 == 0:
        return mesh_name, []  # collision / "hit" model: bounding box only, no geometry

    # Modern layout: submesh stream offset at +0x3C, count at +0x40. Pre-production
    # sections leave both zero and park the offset at +0x4C / +0x5C instead, and can
    # chain SEVERAL groups (count + bbox + pad = 0x20, then more submeshes).
    def _off_ok(v: int) -> bool:
        return 0 < v < section.size - 0x20

    section1_off = struct.unpack_from("<I", data, ds + 0x3C)[0]
    mesh_count1 = struct.unpack_from("<I", data, ds + 0x40)[0]
    if not _off_ok(section1_off) or section1_off > 0x200:
        for at in (0x4C, 0x5C, 0x50, 0x58):
            alt = struct.unpack_from("<I", data, ds + at)[0]
            if _off_ok(alt) and alt <= 0x200:
                section1_off = alt
                break
    if not _off_ok(section1_off):
        for at in (0x4C, 0x5C, 0x50, 0x58):
            alt = struct.unpack_from("<I", data, ds + at)[0]
            if _off_ok(alt):
                section1_off = alt
                break
    if mesh_count1 == 0 or mesh_count1 > 256:
        mesh_count1 = mesh_count0
    if not _off_ok(section1_off):
        return mesh_name, []

    stride = 48 if vertex_blend else 36
    prims: List[ZonePrimitive] = []
    section_end = section.start + section.size

    def _parse_one(cursor: List[int]) -> bool:
        """Read one submesh at cursor[0], advancing it. False if not a submesh header."""
        p = cursor[0]
        if not _looks_like_submesh(data, p, section_end, stride):
            return False
        texture_name = data[p : p + 0x10].split(b"\x00", 1)[0].decode("ascii", "replace").strip()
        p += 0x10
        num_verts, _flags = struct.unpack_from("<HH", data, p)
        p += 4

        verts = []
        for _v in range(num_verts):
            pos = struct.unpack_from("<3f", data, p)
            if vertex_blend:
                normal = struct.unpack_from("<3f", data, p + 24)  # p0,p1,n0
                c_off = p + 36
            else:
                normal = struct.unpack_from("<3f", data, p + 12)  # p0,n0
                c_off = p + 24
            # per-vertex colour (baked lighting) sits right after the normal, BGRA bytes
            if color_offsets is not None:
                color_offsets.append(c_off)
            cb, cg, cr, ca = data[c_off], data[c_off + 1], data[c_off + 2], data[c_off + 3]
            color = (cr / 255.0, cg / 255.0, cb / 255.0, ca / 255.0)
            u, v = struct.unpack_from("<2f", data, p + stride - 8)
            verts.append((pos, normal, (u, v), color))
            p += stride

        num_indices, _unk = struct.unpack_from("<HH", data, p)
        p += 4
        indices = list(struct.unpack_from("<%dH" % num_indices, data, p))
        p += num_indices * 2
        p = (p + 3) & ~3  # align0x04 after each mesh
        # Some pre-production meshes leave the strip bit clear on data that is
        # plainly a strip; an index count not divisible by 3 gives it away.
        use_strip = is_strip or (num_indices > 3 and num_indices % 3 != 0)

        prim = ZonePrimitive(texture_name=texture_name or None,
                             alpha_blend=bool(_flags & 0x8000),
                             alpha_test=bool(_flags & 0x2000))
        if use_strip:
            # Degenerate triangles (two identical indices) are restart markers in
            # FFXI strips. Using t%2 for parity would count them and flip the
            # winding of every triangle after the restart. Track parity separately
            # and reset it on each degenerate so winding stays consistent.
            parity = 0
            for t in range(len(indices) - 2):
                i0, i1, i2 = indices[t], indices[t + 1], indices[t + 2]
                if i0 == i1 or i1 == i2 or i0 == i2:
                    parity = 0
                    continue
                a, b, c = verts[i0], verts[i1], verts[i2]
                tri = (a, b, c) if parity % 2 == 0 else (b, a, c)
                parity += 1
                for pos, normal, uv, color in tri:
                    prim.positions.append(pos)
                    prim.normals.append(normal)
                    prim.uvs.append(uv)
                    prim.colors.append(color)
        else:
            for t in range(0, len(indices) - 2, 3):
                for i in (indices[t], indices[t + 1], indices[t + 2]):
                    pos, normal, uv, color = verts[i]
                    prim.positions.append(pos)
                    prim.normals.append(normal)
                    prim.uvs.append(uv)
                    prim.colors.append(color)
        if prim.positions:
            prims.append(prim)
        cursor[0] = p
        return True

    # Primary stream. Read while the headers keep looking like submeshes — a high
    # mesh_count0 often means "N groups" with headers between the streams.
    cursor = [def_start + section1_off]
    for _ in range(64):
        if not _parse_one(cursor):
            break
    high_water = cursor[0]

    def _try_group_at(at: int) -> bool:
        """A chained group: count(u32) + bbox(6xf32) + pad(u32) = 0x20, then submeshes."""
        nonlocal high_water
        if at + 0x30 > section_end or at + 0x20 < high_water:
            return False
        count2 = struct.unpack_from("<I", data, at)[0]
        if count2 < 1 or count2 > 64:
            return False
        name_at = at + 0x20
        if not _looks_like_submesh(data, name_at, section_end, stride):
            return False
        sub = [name_at]
        n = 0
        for _ in range(count2):
            if not _parse_one(sub):
                break
            n += 1
        if n:
            cursor[0] = sub[0]
            high_water = max(high_water, sub[0])
        return n > 0

    for _ in range(8):
        if not _try_group_at(cursor[0]):
            break
    for at in (0x4C, 0x5C):                      # groups the cursor did not reach
        off = struct.unpack_from("<I", data, ds + at)[0]
        if not _off_ok(off) or off <= section1_off:
            continue
        if not _try_group_at(ds + off):
            _try_group_at(def_start + off)
        for _ in range(8):
            if not _try_group_at(cursor[0]):
                break

    return mesh_name, prims


def parse_zone_def(data: bytearray, section, table1: bytes) -> List[Placement]:
    """Decrypt + parse the 0x1C ZoneDef into object placements (id + TRS)."""
    node_count = decrypt_zone_objects(data, section.data_start, section.start, section.size, table1)
    ds = section.data_start
    from xi.zone.xi_zonedef import zonedef_record_size
    record_size = zonedef_record_size(data, ds, node_count)   # 0x64 retail / 0x54 proto
    placements: List[Placement] = []
    for i in range(node_count):
        b = ds + 0x20 + i * record_size
        mesh_id = data[b : b + 0x10].split(b"\x00", 1)[0].decode("ascii", "replace").strip()
        pos = struct.unpack_from("<3f", data, b + 0x10)
        rot = struct.unpack_from("<3f", data, b + 0x1C)
        scale = struct.unpack_from("<3f", data, b + 0x28)
        if record_size >= OBJ_RECORD_SIZE:
            draw_dist = struct.unpack_from("<f", data, b + OFF_LOD_LOW)[0]
            sub_area = struct.unpack_from("<I", data, b + OFF_FILE)[0] or None
        else:
            draw_dist, sub_area = 0.0, None
        placements.append(Placement(mesh_id, pos, rot, scale, index=i,
                                    draw_dist=draw_dist, sub_area_id=sub_area))
    return placements


def parse_zone(dat_path: Path) -> Tuple[Dict[str, List[ZonePrimitive]], List[Placement], Dict[str, TextureImage]]:
    data = bytearray(dat_path.read_bytes())
    sections = parse_sections(data)

    dll_path = Path(FFXI_DIR) / "FFXiMain.dll"
    if not dll_path.is_file():
        raise ValueError(f"FFXiMain.dll not found at {dll_path} (needed for zone decryption)")
    table1, table2 = load_key_tables(dll_path)

    meshes_by_name: Dict[str, List[ZonePrimitive]] = {}
    for section in sections:
        if section.type_code != SECTION_TYPE_ZONE_MESH:
            continue
        decrypt_zone_mesh(data, section.data_start, table1, table2)
        mesh_name, prims = parse_zone_mesh_section(data, section)
        if prims and mesh_name and mesh_name not in meshes_by_name:
            meshes_by_name[mesh_name] = prims

    placements: List[Placement] = []
    for section in sections:
        if section.type_code == SECTION_TYPE_ZONE_DEF:
            placements = parse_zone_def(data, section, table1)
            break

    textures: Dict[str, TextureImage] = {}
    for section in sections:
        if section.type_code == SECTION_TYPE_TEXTURE:
            image = parse_texture(data, section)
            if image is not None and image.name not in textures:
                textures[image.name] = image
    return meshes_by_name, placements, textures


def resolve_mesh_name(mesh_id: str, meshes: Dict[str, List[ZonePrimitive]]) -> Optional[str]:
    """Resolve a placement's mesh id to a parsed mesh, honoring LOD suffixes."""
    if mesh_id in meshes:
        return mesh_id
    base = mesh_id[:-2] if mesh_id[-2:] in ("_l", "_m", "_h") else mesh_id
    for suffix in ("_h", "_m", "_l"):
        if base + suffix in meshes:
            return base + suffix
    return None


# --- placement classes the client does not draw in the base zone view -------
# The 0x1C record carries enough to tell three kinds of placement apart, and a
# straight "draw everything" export stacks all three on top of the real zone.
# Ru'Aun Gardens is the worst case in retail: 45% of its 3283 placements are
# collision proxies, another 592 stand in for sub-areas, and 139 are far copies.

COLLISION_DRAW_DISTANCE = 1.0   # +0x40 sentinel: collision only, never rendered

# `m_`/`lnd_` name a cheap stand-in for geometry the zone also places at full
# detail. The prefix alone is not evidence — `m_` equally names ordinary props
# (Mog House furniture `m_bed_02`/`m_dsk_06`, Bastok's `m_pot`, Ro'Maeve's
# `m_pol01_h` pillars) — so a placement only counts as a far copy when the zone
# actually places a richer non-prefixed mesh under the same stem.
_FAR_PREFIX = re.compile(r"^(m_|lnd_)")
_DETAIL_SUFFIX = re.compile(r"_(h|m|n|l)$")


def is_collision_proxy(plc: Placement) -> bool:
    """True when a placement is collision-only geometry the client never draws.

    Retail carries 15,835 of these. Their names say what they are: `hitwall_*`,
    `kabe-atariyou` (wall-collision-use), `hit_*`, `id_board*` / `id_box*`.
    """
    return plc.draw_dist == COLLISION_DRAW_DISTANCE


def far_copy_meshes(meshes_by_name: Dict[str, List[ZonePrimitive]],
                    placements: List[Placement]) -> set:
    """Mesh names that are a cheaper stand-in for richer geometry in this zone.

    In retail this finds Ru'Aun Gardens and its Escha copy (25 meshes, 139
    placements each: `m_osid_*` islands, the `m_bri_*` bridge) plus a single
    `m_wall01` in an unlisted DAT, and nothing else.
    """
    vert_cache: Dict[str, int] = {}

    def nverts(name: str) -> int:
        if name not in vert_cache:
            vert_cache[name] = sum(len(p.positions) for p in meshes_by_name.get(name) or [])
        return vert_cache[name]

    plain: Dict[str, set] = {}
    for plc in placements:
        if is_collision_proxy(plc):
            continue
        name = resolve_mesh_name(plc.mesh_id, meshes_by_name)
        if not name or _FAR_PREFIX.match(name):
            continue
        plain.setdefault(_DETAIL_SUFFIX.sub("", name), set()).add(name)

    far: set = set()
    checked: set = set()
    for plc in placements:
        name = resolve_mesh_name(plc.mesh_id, meshes_by_name)
        if not name or name in checked or not _FAR_PREFIX.match(name):
            continue
        checked.add(name)
        stem = _DETAIL_SUFFIX.sub("", _FAR_PREFIX.sub("", name))
        own = nverts(name)
        for plain_stem, names in plain.items():
            # Exact stem, or the full-detail version split into parts beneath it:
            # `m_osid_cen_a` stands in for `osid_cen_a_lf_h` + `osid_cen_a_rt_h`.
            # The `_` boundary keeps `m_pot` off anything starting with `pot`.
            if plain_stem != stem and not plain_stem.startswith(stem + "_"):
                continue
            if any(nverts(t) > own for t in names):
                far.add(name)
                break
    return far


def filter_placements(meshes_by_name: Dict[str, List[ZonePrimitive]],
                      placements: List[Placement],
                      collision_proxies: bool = False,
                      far_lod: bool = False,
                      sub_areas: bool = True) -> List[Placement]:
    """Drop the placement classes the client does not draw in the base zone."""
    far = set() if far_lod else far_copy_meshes(meshes_by_name, placements)
    out: List[Placement] = []
    for plc in placements:
        if not collision_proxies and is_collision_proxy(plc):
            continue
        if not sub_areas and plc.sub_area_id is not None:
            continue
        if far:
            name = resolve_mesh_name(plc.mesh_id, meshes_by_name)
            if name in far:
                continue
        out.append(plc)
    return out


def drop_hidden_duplicates(prims: List[ZonePrimitive], is_opaque) -> List[ZonePrimitive]:
    """Drop opaque triangles that exactly repeat an earlier opaque triangle of the same mesh.

    A few tiles carry two opaque triangles at identical positions with different textures
    (South Gustaberg's `mitid00_m`: triangle 138 of the gus_02 submesh and 44 of gus_07).
    FFXI and the XI viewer always resolve the tie the same way, first-drawn wins (the
    viewer depth-tests with WebGL's default LESS), but a game engine has no rule for two
    surfaces at one depth and shows either, so one wrong-textured triangle appears. Keep
    the first, in submesh order. Only prims `is_opaque` accepts take part: blend overlays
    are meant to be coplanar, and cutouts can show what is behind their holes."""
    seen: set = set()
    out: List[ZonePrimitive] = []
    for prim in prims:
        if not is_opaque(prim):
            out.append(prim)
            continue
        keep = []
        for t in range(0, len(prim.positions) - 2, 3):
            key = frozenset(tuple(round(c, 4) for c in p) for p in prim.positions[t:t + 3])
            if key in seen:
                continue
            seen.add(key)
            keep.append(t)
        if len(keep) * 3 == len(prim.positions):
            out.append(prim)
            continue
        if not keep:
            continue
        sel = [t + i for t in keep for i in range(3)]
        out.append(ZonePrimitive(
            texture_name=prim.texture_name,
            positions=[prim.positions[i] for i in sel],
            normals=[prim.normals[i] for i in sel],
            uvs=[prim.uvs[i] for i in sel],
            colors=[prim.colors[i] for i in sel] if prim.colors else [],
            alpha_blend=prim.alpha_blend, alpha_test=prim.alpha_test,
            double_sided=prim.double_sided))
    return out


# --- foliage: cutout vs solid triangles, and wind weights (--unreal) ---------------------------
#
# A '_' mesh is alpha-tested as a whole in the client, but only some of its triangles
# ever show a see-through texel: a tree's leaf cards and grass blades do, its trunk and
# bark-textured branch cards don't (measured on West Ronfaure: every one-sided trunk
# part 0%, every big tree's leaf part 100%). The texture alone tells them apart, so
# --unreal splits each '_' mesh by triangle: cutout triangles keep the MASK material,
# solid ones move to the plain OPAQUE one (cheaper, and what the client shows anyway,
# since the alpha test discards nothing there). The same test drives the wind weights.

CUTOUT_ALPHA = 0.5   # glTF's MASK cutoff, above the client's (xim port) 0.375. FFXI's solid
                     # texels are raw 0x60-0x88 (0.75-1.0 scaled), well clear of either


def cutout_texels(image: TextureImage, alpha_scale: float = DEFAULT_ALPHA_SCALE):
    """``bool[height, width]``: texels an alpha-tested material discards — scaled alpha
    (as exported, see DEFAULT_ALPHA_SCALE) below CUTOUT_ALPHA.

    Not grown by a texel for bilinear bleed: FFXI's atlas blocks meet on exact texel
    boundaries and trunk UVs sit right on them (u = 128.00 beside a leaf block), so a
    one-texel margin put 250 of `_ron_w01_m`'s 315 trunk triangles in with the leaves.
    What bleeds across such an edge is a sub-texel sliver along it, not a cutout."""
    import numpy as np
    alpha = np.frombuffer(image.rgba, dtype=np.uint8)[3::4].reshape(image.height, image.width)
    return np.minimum(255.0, alpha * alpha_scale) < CUTOUT_ALPHA * 255.0


def triangle_cuts_out(texels, uv3) -> bool:
    """True if the triangle samples a texel of ``texels`` (cutout_texels): any texel whose
    centre lies inside it, or under one of its corners (nudged a hair toward the middle,
    so a corner on a texel boundary reads the texel inside the triangle, and a triangle
    smaller than a texel still samples something). UVs wrap (REPEAT sampler); row 0 is
    v = 0, as the exported PNG stores it."""
    import numpy as np
    h, w = texels.shape
    us = [uv[0] * w for uv in uv3]
    vs = [uv[1] * h for uv in uv3]
    if max(us) - min(us) >= w and max(vs) - min(vs) >= h:
        return bool(texels.any())   # covers a whole period of the texture
    gu, gv = sum(us) / 3.0, sum(vs) / 3.0
    for u, v in zip(us, vs):
        u, v = u + (gu - u) * 1e-3, v + (gv - v) * 1e-3
        if texels[int(math.floor(v)) % h, int(math.floor(u)) % w]:
            return True
    xs = np.arange(math.floor(min(us)), math.ceil(max(us))) + 0.5
    ys = np.arange(math.floor(min(vs)), math.ceil(max(vs))) + 0.5
    if not len(xs) or not len(ys):
        return False
    px, py = np.meshgrid(xs, ys)
    (x0, y0), (x1, y1), (x2, y2) = zip(us, vs)
    d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if d == 0:
        return False
    a = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / d
    b = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / d
    inside = (a >= -1e-9) & (b >= -1e-9) & (a + b <= 1 + 1e-9)
    if not inside.any():
        return False
    iy = np.floor(py[inside]).astype(int) % h
    ix = np.floor(px[inside]).astype(int) % w
    return bool(texels[iy, ix].any())


def split_cutout(prim: ZonePrimitive, texels) -> Tuple[Optional[ZonePrimitive], Optional[ZonePrimitive]]:
    """Split ``prim`` into (cutout triangles, solid triangles) by triangle_cuts_out;
    either side is None when empty, and an unsplit side is ``prim`` itself."""
    cut = [triangle_cuts_out(texels, prim.uvs[t:t + 3]) for t in range(0, len(prim.positions) - 2, 3)]
    if all(cut):
        return prim, None
    if not any(cut):
        return None, prim

    def pick(want: bool) -> ZonePrimitive:
        sel = [3 * t + i for t, c in enumerate(cut) if c == want for i in range(3)]
        return ZonePrimitive(
            texture_name=prim.texture_name,
            positions=[prim.positions[i] for i in sel],
            normals=[prim.normals[i] for i in sel],
            uvs=[prim.uvs[i] for i in sel],
            colors=[prim.colors[i] for i in sel] if prim.colors else [],
            alpha_blend=prim.alpha_blend, alpha_test=prim.alpha_test,
            double_sided=prim.double_sided)
    return pick(True), pick(False)


def wind_frame(prims: List[ZonePrimitive]) -> Tuple[float, float, float, float, float]:
    """(base_y, height, centre_x, centre_z, radius) of a mesh in its own FFXI space, for
    wind_weights: the base is its lowest point (largest Y, as Y points down), the
    centre the middle of its X/Z bounds, the radius the furthest vertex from the
    vertical line through that centre."""
    pts = [p for prim in prims for p in prim.positions]
    if not pts:
        return 0.0, 0.0, 0.0, 0.0, 0.0
    ys = [p[1] for p in pts]
    cx = (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2.0
    cz = (min(p[2] for p in pts) + max(p[2] for p in pts)) / 2.0
    radius = max(math.hypot(p[0] - cx, p[2] - cz) for p in pts)
    return max(ys), max(ys) - min(ys), cx, cz, radius


def wind_weights(positions, frame) -> List[Tuple[float, float]]:
    """Per vertex: (height, reach), both 0..1 within the mesh (see wind_frame). Height is
    0 at the mesh's base and 1 at its top: grass roots stay put and the top of a tree
    moves most. Reach is 0 on the vertical line through the mesh's centre and 1 at its
    widest point: leaves at the end of a branch move more than those by the trunk. A
    mesh with no height (or width) gets 0 there, so a flat cutout doesn't sway."""
    base, height, cx, cz, radius = frame
    out = []
    for x, y, z in positions:
        h = min(1.0, max(0.0, (base - y) / height)) if height > 1e-6 else 0.0
        r = min(1.0, math.hypot(x - cx, z - cz) / radius) if radius > 1e-6 else 0.0
        out.append((h, r))
    return out


def resolve_texture(name: Optional[str], textures: Dict[str, TextureImage]) -> Optional[str]:
    if not name:
        return None
    # Prefer exact (then normalized-exact) before the loose substring fallback:
    # zones with sibling names like "stone"/"stone1"/"stone2" or "jimen_00/01/02"
    # would otherwise let "stone" bind to whichever of stone1/stone2 iterates first.
    if name in textures:
        return name
    n = _norm(name)
    for tex_name in textures:
        if _norm(tex_name) == n:
            return tex_name
    for tex_name in textures:
        if n in _norm(tex_name) or _norm(tex_name) in n:
            return tex_name
    return None


def build_glb(dat_path: Path, output_dir: Path, meshes_by_name: Dict[str, List[ZonePrimitive]],
              placements: List[Placement], textures: Dict[str, TextureImage], skip_sky: bool = False,
              raw: bool = False, right_handed: bool = False,
              alpha_scale: float = DEFAULT_ALPHA_SCALE,
              write_loose_textures: bool = True,
              opaque_nonblend: bool = False,
              drop_names: Optional[set] = None,
              weld: bool = True,
              mesh_merge_dp: int = 4,
              vertex_color: str = "baked",
              dedupe_opaque: bool = False,
              foliage: bool = False,
              opaque_twins: bool = True,
              out_stem: Optional[str] = None) -> List[Path]:
    # out_stem overrides the .glb filename stem (default: dat_path.stem) — used by
    # --objects to write one <meshname>.glb per object instead of one zone file.
    # drop_names: orphan (unplaced) mesh names to omit entirely — used by --no-vfx
    # to strip effect-placed meshes (see effect_referenced_meshes).
    # write_loose_textures=False keeps textures embedded in the .glb but skips the
    # sidecar .png dump — used by the icon batch, which builds thousands of throwaway
    # single-mesh GLBs and doesn't want a loose PNG per texture per mesh.
    #
    # opaque_nonblend=True renders non-alpha-blend materials as alphaMode OPAQUE instead
    # of MASK. FFXI ignores texture alpha on non-blend submeshes (they're solid), but
    # some opaque textures store alpha ~0 (e.g. "box"); under MASK that clips the whole
    # prop to invisible. Icons use this so every object actually shows up.
    #
    # foliage=True (--unreal, needs opaque_nonblend) splits every '_' mesh by triangle
    # into cutout (MASK, "<tex>_cutout") and solid (OPAQUE, "<tex>") by the texture's
    # alpha (split_cutout), and writes TEXCOORD_1 on every primitive: wind weights
    # (height, reach) on cutout triangles, (0, 0) everywhere else (wind_weights).
    #
    # opaque_twins=False points OPAQUE materials at the same PNG as everything else
    # instead of writing a 24-bit <tex>_opaque.png twin (--unreal: the Unreal kit's
    # MasterMaterial ignores texture alpha unless "Enable - Alpha" is set, so the twin
    # only doubled the textures). The FBX step must be told the same (convert_glb_to_fbx).
    builder = BufferBuilder()
    output_dir.mkdir(parents=True, exist_ok=True)

    images: List[dict] = []
    gltf_textures: List[dict] = []
    materials: List[dict] = []
    material_index: Dict[Optional[str], int] = {}
    texture_paths: List[Path] = []

    # One GLB image entry per tex_key, shared by both the opaque and alpha variants
    # of the same texture (avoids duplicating the PNG data in the buffer).
    tex_image_index: Dict[str, int] = {}  # tex_key → gltf_textures index

    def _ensure_texture(tex_key: str) -> int:
        if tex_key in tex_image_index:
            return tex_image_index[tex_key]
        image = textures[tex_key]
        png_bytes = encode_png_rgba(image.width, image.height, scale_alpha(image.rgba, alpha_scale))
        bv = builder.add_bytes(png_bytes)
        if write_loose_textures:
            png_path = output_dir / f"{sanitize_filename(tex_key)}.png"
            png_path.write_bytes(png_bytes)
            texture_paths.append(png_path)
            if opaque_nonblend and opaque_twins:
                # The FBX step points OPAQUE materials at a 24-bit <tex>_opaque.png so
                # Blender's importer doesn't wire the (junk) alpha back in. Write it here,
                # byte for byte: when Blender made it with save_render, the scene's view
                # transform tone-mapped every texel (base ground came out up to 42/255
                # darker). The Blender script reuses a twin that already exists.
                opaque_path = output_dir / f"{sanitize_filename(tex_key)}_opaque.png"
                opaque_path.write_bytes(encode_png_rgb(image.width, image.height, image.rgba))
                texture_paths.append(opaque_path)
        images.append({"bufferView": bv, "mimeType": "image/png", "name": tex_key})
        gltf_textures.append({"source": len(images) - 1, "sampler": 0})
        tex_image_index[tex_key] = len(gltf_textures) - 1
        return tex_image_index[tex_key]

    def material_for(tex_key: Optional[str], mode: str) -> int:
        # Keyed by (tex_key, mode) so the same texture can have separate opaque
        # and alpha variants (e.g. tree bark vs leaves sharing the same texture).
        cache_key = (tex_key, mode)
        if cache_key in material_index:
            return material_index[cache_key]
        pbr = {"baseColorFactor": [1, 1, 1, 1], "metallicFactor": 0.0, "roughnessFactor": 1.0}
        if tex_key is not None and tex_key in textures:
            pbr["baseColorTexture"] = {"index": _ensure_texture(tex_key)}
        name = (tex_key or "untextured").strip() or "untextured"
        if mode == "BLEND":
            name += "_alpha"     # xi_glb_to_fbx keys its Blender BLEND wiring on this suffix
        elif mode == "MASK" and opaque_nonblend:
            name += "_cutout"    # only foliage gets here under --opaque; keep it distinct
        material_index[cache_key] = len(materials)
        materials.append({"name": name, "doubleSided": True,
                          "alphaMode": mode, "pbrMetallicRoughness": pbr})
        return material_index[cache_key]

    def mode_for(mesh_name: str, prim: ZonePrimitive) -> str:
        if not opaque_nonblend:
            # Legacy mapping: 0x8000 and 0x2000 both BLEND, everything else MASK.
            # `xi object import` reads these modes back into the flags word, so
            # the default stays as it was.
            return "BLEND" if (prim.alpha_blend or prim.alpha_test) else "MASK"
        # What the client draws: 0x8000 is the only blend bit; 0x2000 is merely
        # back-face-cull-disable (docs/zone/format.md) and says nothing about alpha;
        # cutout is keyed on a leading '_' in the mesh name. Everything else is solid
        # whatever the texture's alpha channel holds.
        if prim.alpha_blend:
            return "BLEND"
        if mesh_name.startswith("_"):
            return "MASK"
        return "OPAQUE"

    # foliage only means something under the --opaque mapping, where MASK is exactly
    # the '_' (alpha-tested) meshes; the legacy mapping makes every surface MASK.
    foliage = foliage and opaque_nonblend
    texel_masks: Dict[str, object] = {}
    foliage_parts_by_name: Dict[str, List[Tuple[ZonePrimitive, str]]] = {}

    def foliage_parts(name: str, prims: List[ZonePrimitive]) -> List[Tuple[ZonePrimitive, str]]:
        # (prim, mode) pairs with each MASK prim split into its cutout (MASK) and solid
        # (OPAQUE) triangles. Cached per mesh: the ~mir variant reuses the split.
        if name in foliage_parts_by_name:
            return foliage_parts_by_name[name]
        parts: List[Tuple[ZonePrimitive, str]] = []
        for prim in prims:
            mode = mode_for(name, prim)
            tex_key = resolve_texture(prim.texture_name, textures)
            if mode != "MASK" or tex_key is None:
                parts.append((prim, mode))
                continue
            if tex_key not in texel_masks:
                texel_masks[tex_key] = cutout_texels(textures[tex_key], alpha_scale)
            cut, solid = split_cutout(prim, texel_masks[tex_key])
            if cut is not None:
                parts.append((cut, "MASK"))
            if solid is not None:
                parts.append((solid, "OPAQUE"))
        foliage_parts_by_name[name] = parts
        return parts

    # --- one glTF mesh per unique zone mesh (local geometry), built on demand ---
    meshes: List[dict] = []
    mesh_index_by_name: Dict[Tuple[str, bool], int] = {}

    def mesh_for(name: str, mirrored: bool = False) -> int:
        # mirrored=True builds a variant with the reflection baked in (x -> -x on
        # positions and normals) for --right-handed; see the placement loop.
        cache_key = (name, mirrored)
        if cache_key in mesh_index_by_name:
            return mesh_index_by_name[cache_key]
        # Group by (tex_key, mode) so bark and leaves sharing the same texture
        # each get their own material slot (opaque vs alpha variant).
        by_tex: Dict[Tuple[Optional[str], str], List[ZonePrimitive]] = {}
        prims_in = meshes_by_name[name]
        if dedupe_opaque:
            # --unreal: an engine can't break a depth tie the way the client does.
            prims_in = drop_hidden_duplicates(prims_in, lambda p: mode_for(name, p) == "OPAQUE")
        parts = (foliage_parts(name, prims_in) if foliage
                 else [(prim, mode_for(name, prim)) for prim in prims_in])
        for prim, mode in parts:
            key = (resolve_texture(prim.texture_name, textures), mode)
            by_tex.setdefault(key, []).append(prim)
        frame = wind_frame(prims_in) if foliage else None
        mesh_prims: List[dict] = []
        for (tex_key, mode), group in by_tex.items():
            positions: List[Tuple[float, float, float]] = []
            normals: List[Tuple[float, float, float]] = []
            uvs: List[Tuple[float, float]] = []
            colors: List[Tuple[float, float, float, float]] = []
            # TEXCOORD_1 (foliage only): wind weights on cutout triangles, 0 elsewhere. A
            # weight is a function of position within the mesh, so vertices the weld
            # below merges (same position) always agree on it.
            winds: List[Tuple[float, float]] = []
            group_winds = ([wind_weights(prim.positions, frame) if mode == "MASK"
                            else [(0.0, 0.0)] * len(prim.positions) for prim in group]
                           if foliage else None)
            tri_indices: Optional[List[int]] = None
            if weld:
                # Weld coincident triangle corners into a shared, indexed vertex
                # buffer — a joined, editable mesh like Noesis (and like
                # `gear export --weld`), instead of the loose triangle soup a
                # non-indexed export produces. Dedup by rounded (position, UV);
                # first occurrence wins the normal, so a shared edge welds even
                # where the two faces stored different normals. Baked vertex
                # colour is part of the key: zones carry meaningful per-vertex
                # lighting, and merging across a colour discontinuity would alter
                # the bake, so verts that differ only in colour stay split.
                #
                # A UV seam still splits the vertex here — glTF stores one UV per
                # vertex, so tiled terrain (one spot reused with many UVs) stays
                # split. `--weld-seams` fuses those seams too, but does it in
                # Blender during FBX conversion (mesh merge-by-distance keeps the
                # per-corner UVs), not here — a GLB can't hold merged points with
                # split UVs. See export_zone / xi_glb_to_fbx.
                tri_indices = []
                key_to_idx: Dict[tuple, int] = {}
                for pi, prim in enumerate(group):
                    pcolors = prim.colors or None
                    for i in range(len(prim.positions)):
                        pos = prim.positions[i]
                        color = pcolors[i] if pcolors else None
                        key = (tuple(round(c, mesh_merge_dp) for c in pos),
                               (round(prim.uvs[i][0], 4), round(prim.uvs[i][1], 4)),
                               color)
                        idx = key_to_idx.get(key)
                        if idx is None:
                            idx = len(positions)
                            key_to_idx[key] = idx
                            positions.append(pos)
                            normals.append(prim.normals[i])
                            uvs.append(prim.uvs[i])
                            if color is not None:
                                colors.append(color)
                            if group_winds is not None:
                                winds.append(group_winds[pi][i])
                        tri_indices.append(idx)
            else:
                for pi, prim in enumerate(group):
                    positions.extend(prim.positions)
                    normals.extend(prim.normals)
                    uvs.extend(prim.uvs)
                    colors.extend(prim.colors)
                    if group_winds is not None:
                        winds.extend(group_winds[pi])
            if mirrored:
                positions = [(-x, y, z) for (x, y, z) in positions]
                normals = [(-x, y, z) for (x, y, z) in normals]
            pmin, pmax = compute_min_max_vec3(positions)
            attrs = {
                "POSITION": builder.add_accessor(pack_vec3(positions), 5126, "VEC3", len(positions), target=34962, min_value=pmin, max_value=pmax),
                "NORMAL": builder.add_accessor(pack_vec3(normals), 5126, "VEC3", len(normals), target=34962),
                "TEXCOORD_0": builder.add_accessor(pack_vec2(uvs), 5126, "VEC2", len(uvs), target=34962),
            }
            if foliage:
                # Every primitive gets it, so UE's Combine Meshes sees one UV layout.
                attrs["TEXCOORD_1"] = builder.add_accessor(pack_vec2(winds), 5126, "VEC2", len(winds), target=34962)
            # COLOR_0 carries the baked vertex lighting. The engine draws
            # final = texture * vertexColour * 2, so where that modulate2x lives
            # depends on who shades the mesh:
            #   vertex_color="baked" (default, DCC-facing) — fold the *2 in here
            #     (clamped), so a shaderless glTF viewer's baseColorTexture * COLOR_0
            #     reproduces the in-game brightness (same as the editor old-view bake
            #     in web/leveleditor/main.js, min(1, c*2)). Alpha is pinned to 1.0: the
            #     texture already carries the (scale_alpha'd) cutout, and folding doubled
            #     vertex-alpha in would punch holes where a vert's alpha is low (0x00).
            #   vertex_color="raw" (--unreal) — emit the untouched DAT RGBA and let the
            #     UE zone material do BaseColor = Tex * VertexColor * 2 itself. The baked
            #     path's *2 clamp crushes every above-neutral tile to flat white in a
            #     shaded engine (the washed-out patches), and doubles up against the
            #     engine's own lighting; raw defers the modulate to the material, matching
            #     what `entity mesh export` writes. NOTE: a raw export looks half-bright
            #     under a stock material — the material MUST apply the *2 (see docs).
            if colors:
                if vertex_color == "raw":
                    out_colors = list(colors)
                else:
                    out_colors = [(min(1.0, r * 2.0), min(1.0, g * 2.0), min(1.0, b * 2.0), 1.0)
                                  for (r, g, b, _a) in colors]
                attrs["COLOR_0"] = builder.add_accessor(pack_vec4(out_colors), 5126, "VEC4", len(out_colors), target=34962)
            # FFXI DAT triangles are clockwise-front (Direct3D); glTF and game
            # engines treat counter-clockwise as the front face. The exporter
            # normally leaves the winding as-is because every zone material is
            # doubleSided, so two-sided viewers never notice. A single-sided
            # engine does: Unreal/Unity/Godot make imported materials one-sided
            # and cull the back face, so the CW-front terrain reads as black /
            # see-through from above and only lights from below. --right-handed
            # targets those engines, so flip to CCW-front there — the stored
            # up-normals already agree with that winding (verified: winding vs
            # normal disagrees 100% before the flip). A baked-mirror variant has
            # its winding reversed by the reflection already, hence the XOR.
            if right_handed != mirrored:
                if tri_indices is None:
                    tri_indices = [j for t in range(0, len(positions) - 2, 3)
                                   for j in (t, t + 2, t + 1)]
                else:
                    for t in range(0, len(tri_indices) - 2, 3):
                        tri_indices[t + 1], tri_indices[t + 2] = tri_indices[t + 2], tri_indices[t + 1]
            prim_dict = {"attributes": attrs, "mode": 4, "material": material_for(tex_key, mode)}
            if tri_indices is not None:
                index_component = 5123 if max(tri_indices, default=0) <= 0xFFFF else 5125
                prim_dict["indices"] = builder.add_accessor(
                    pack_indices(tri_indices), index_component, "SCALAR", len(tri_indices), target=34963)
            mesh_prims.append(prim_dict)
        mesh_index_by_name[cache_key] = len(meshes)
        # The variant gets its own name so `zone import` (which keys meshes by
        # exact DAT name) ignores it instead of mistaking it for the base mesh.
        meshes.append({"name": f"{name}~mir" if mirrored else name, "primitives": mesh_prims})
        return mesh_index_by_name[cache_key]

    # --- one node per placement (instanced), positioned by its TRS matrix ---
    nodes: List[dict] = []
    placed_nodes: List[int] = []
    placed_mesh_names: set = set()
    name_counts: Dict[str, int] = {}
    for plc in placements:
        resolved = resolve_mesh_name(plc.mesh_id, meshes_by_name)
        if resolved is None:
            continue
        placed_mesh_names.add(resolved)
        name_counts[plc.mesh_id] = name_counts.get(plc.mesh_id, 0) + 1
        node_name = plc.mesh_id if name_counts[plc.mesh_id] == 1 else f"{plc.mesh_id}.{name_counts[plc.mesh_id]:03d}"
        # FFXI reuses terrain tiles mirrored: a placement with an odd number of
        # negative scale components (West Sarutabaruta: 246 of 4153, ~40% of the
        # ground tiles). A reflection reverses the triangle winding for that one
        # instance, so no winding in the shared mesh suits both, and the
        # Blender -> FBX -> Unreal/Unity path does not compensate: the mirrored
        # tiles come out black in a checkerboard. For game engines, bake the
        # reflection into a mirrored mesh variant and hand the node the matching
        # un-mirrored scale (T·R·S·X with geometry X·v is the same surface), so
        # no negative-determinant transform ever reaches the engine.
        scale = plc.scale
        mirrored = right_handed and sum(1 for s in scale if s < 0) % 2 == 1
        if mirrored:
            scale = (-scale[0], scale[1], scale[2])
        mat = trs_matrix(plc.position, plc.rotation, scale)
        nodes.append({"name": node_name, "mesh": mesh_for(resolved, mirrored), "matrix": mat})
        placed_nodes.append(len(nodes) - 1)

    # --- meshes never placed (skybox / environment) -> at origin, grouped ---
    extra_nodes: List[int] = []
    for name in meshes_by_name:
        if name in placed_mesh_names:
            continue
        if skip_sky and is_sky_name(name):
            continue
        if drop_names and name in drop_names:
            continue
        nodes.append({"name": name, "mesh": mesh_for(name)})
        extra_nodes.append(len(nodes) - 1)

    children = list(placed_nodes)
    if extra_nodes:
        group = len(nodes)
        nodes.append({"name": "unplaced_skybox", "children": extra_nodes})
        children.append(group)

    if raw:
        # No orientation correction — emit raw FFXI coords directly (view-only;
        # will look rotated/handed differently in a Y-up glTF viewer).
        scene_nodes = children
    else:
        root_idx = len(nodes)
        if right_handed:
            # Pure 180deg-Z rotation: correct orientation for game engines, det +1
            # (collision + lighting intact), no geometry bake, no negative scale.
            root_node = {"name": "ffxi_root_correction", "rotation": ROT_Z_180, "children": children}
        else:
            # Legacy DCC path: 180deg-X rotation + a negative-Z scale to display un-mirrored
            # in glTF viewers. Game engines drop the negative scale -> use --right-handed.
            root_node = {"name": "ffxi_root_correction", "rotation": ROOT_CORRECTION_ROTATION,
                         "scale": ZONE_CORRECTION_SCALE, "children": children}
        nodes.append(root_node)
        scene_nodes = [root_idx]

    gltf = {
        "asset": {"version": "2.0", "generator": "xi zone export"},
        "scene": 0,
        "scenes": [{"nodes": scene_nodes}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "buffers": [{"byteLength": len(builder.data)}],
        "bufferViews": builder.buffer_views,
        "accessors": builder.accessors,
    }
    if images:
        gltf["images"] = images
        gltf["textures"] = gltf_textures
        gltf["samplers"] = [{"wrapS": 10497, "wrapT": 10497, "magFilter": 9729, "minFilter": 9729}]

    glb_path = output_dir / f"{out_stem or dat_path.stem}.glb"
    write_glb(gltf, builder.data, glb_path)
    return [glb_path, *texture_paths]


def _write_ue5_mat_script(fbx_path: Path, vertex_color: str = "baked") -> Path:
    """Write a UE5 Python helper alongside the FBX: enable alpha on '_alpha'
    (blend-overlay) material instances and force every base-colour texture to
    sRGB. Paste into UE5 Output Log > Python console (or Tools > Execute Python
    Script) after importing the FBX. Change IMPORT_PATH to your content folder.

    ``vertex_color`` records how the mesh was exported so the header states the
    correct material contract: a ``raw`` export leaves FFXI's modulate2x to the
    material (BaseColor = Tex * VertexColor * 2), a ``baked`` export folds it into
    COLOR_0 already, so a material that also multiplies vertex colour would double it.
    """
    if vertex_color == "raw":
        vc_note = (
            "# Vertex colour: RAW (this export). Your zone material MUST apply FFXI's\n"
            "#   modulate2x itself:  BaseColor = TextureColor * VertexColor * 2\n"
            "#   (VertexColor from a VertexColor node). Without the *2 the zone reads\n"
            "#   half-bright; the raw data is what stops above-neutral tiles clamping to\n"
            "#   flat white and stops double-lighting against UE's own sun.")
    else:
        vc_note = (
            "# Vertex colour: BAKED (this export). COLOR_0 already has modulate2x folded\n"
            "#   in and clamped, so DO NOT multiply vertex colour again in the material —\n"
            "#   use the texture as-is, or re-export with --vertex-color raw (or --unreal)\n"
            "#   to move the *2 into a material and recover blown-out tile detail.")
    script = '''\
# Generated by xi zone export
# Run in UE5: Output Log > Python console, or Tools > Execute Python Script
# Change IMPORT_PATH to the Content Browser folder where you imported the FBX.
#
{vc_note}
#
# Also worth setting once on the master material (not scriptable per-instance here):
#   - Masked materials: Opacity Mask Clip Value 0.333 (glTF/FBX MASK cutoff is 0.5).
#   - Two Sided off is fine — a --right-handed/--unreal export already winds CCW-front.
import unreal

IMPORT_PATH = '/Game/ZONES/test'  # <-- CHANGE THIS
PARAM_NAME  = 'Enable - Alpha'

mat_lib  = unreal.EditorAssetLibrary
mat_edit = unreal.MaterialEditingLibrary

changed = 0
srgb_fixed = 0
for path in mat_lib.list_assets(IMPORT_PATH, recursive=True, include_folder=False):
    asset = mat_lib.load_asset(path)
    if isinstance(asset, unreal.Texture2D):
        # FFXI zone textures are colour (base colour), so they belong in sRGB.
        if not asset.get_editor_property('srgb'):
            asset.set_editor_property('srgb', True)
            mat_lib.save_asset(path, only_if_is_dirty=False)
            srgb_fixed += 1
        continue
    if not isinstance(asset, unreal.MaterialInstanceConstant):
        continue
    if '_alpha' not in asset.get_name().lower():
        continue
    mat_edit.set_material_instance_scalar_parameter_value(asset, PARAM_NAME, 1.0)
    mat_lib.save_asset(path, only_if_is_dirty=False)
    changed += 1

print(f'Set {{PARAM_NAME}}=1 on {{changed}} material instances; sRGB on {{srgb_fixed}} textures')
'''.format(vc_note=vc_note)
    out = fbx_path.with_suffix(".ue5_mat.py")
    out.write_text(script)
    return out


def default_output_dir(dat_path: Path) -> Path:
    base = Path(XI_TOOLS_DIR) / "exports" / "zone"
    try:
        rel = dat_path.resolve().relative_to(Path(FFXI_DIR).resolve())
    except ValueError:
        return base / dat_path.stem
    parts = [rel.parts[0].lower(), *rel.parts[1:-1], rel.stem]
    return base.joinpath(*parts)


# ---------------------------------------------------------------------------
# JSON export helpers
# ---------------------------------------------------------------------------

def _parse_weather_tree(data: bytes) -> dict:
    """Walk the weat/ directory tree and extract weather types + ambient sound refs.

    DAT structure (zone root wraps everything):
      <zone_tag>/weat/<weather>/ → 0x3D SeSep sections, one per time slot
        section name = time-of-day in hhmm (e.g. '0000', '0600', '1800')
        section payload @ +8 = u32 sound_id
      <zone_tag>/weat/<weather>/indo/ → same pattern for indoor ambient variant
    """
    from xi.audio import xi_names as _names

    sections = parse_sections(data)
    dir_stack: List[str] = []
    weather_types: List[str] = []
    seen_weather: set = set()
    ambient_sounds = []

    for s in sections:
        name = s.name.rstrip('\x00 ')
        if s.type_code == 0x01:
            dir_stack.append(name)
            # weat/<weather> is at whichever depth 'weat' sits + 1
            if dir_stack and dir_stack[-2] == 'weat' if len(dir_stack) >= 2 else False:
                if name not in seen_weather:
                    weather_types.append(name)
                    seen_weather.add(name)
        elif s.type_code == 0x00:
            if dir_stack:
                dir_stack.pop()
        elif s.type_code == 0x3D and 'weat' in dir_stack:
            if data[s.data_start:s.data_start + 5] != b'SeSep':
                continue
            sound_id = struct.unpack_from('<I', data, s.data_start + 8)[0]
            wi = dir_stack.index('weat')
            weather = dir_stack[wi + 1] if wi + 1 < len(dir_stack) else None
            # indoor if there's any subdir after the weather dir (e.g. 'indo')
            indoors = len(dir_stack) > wi + 2
            # time slot is the 0x3D section's own name (e.g. '0000', '0600')
            time_slot = name if name.isdigit() else None
            _, file_num = _names.sound_id_to_folder_file(sound_id)
            ambient_sounds.append({
                'weather': weather,
                'indoors': indoors,
                'time': time_slot,
                'sound_id': sound_id,
                'file': f'se{file_num}.spw',
                'spw_path': _names.sound_id_to_relpath(sound_id),
                'title': _names.sfx_name(sound_id),
                'category': _names.sfx_category(sound_id),
            })

    return {'types': weather_types, 'ambient_sounds': ambient_sounds}


def _list_dat_directories(data: bytes) -> List[str]:
    """Walk all 0x01/0x00 dir-open/close sections and return every directory path
    as a slash-joined string (e.g. 'weat/fine', 'weat/fine/indr')."""
    sections = parse_sections(data)
    dir_stack: List[str] = []
    paths: List[str] = []
    seen: set = set()
    for s in sections:
        name = s.name.rstrip('\x00 ')
        if s.type_code == 0x01:
            dir_stack.append(name)
            path = '/'.join(dir_stack)
            if path not in seen:
                seen.add(path)
                paths.append(path)
        elif s.type_code == 0x00 and dir_stack:
            dir_stack.pop()
    return paths


def _zone_info(dat_path: Path) -> tuple:
    """Return (zone_id, zone_name) by matching dat_path against the zone list, or (None, None)."""
    try:
        from xi.zone.xi_list import get_zone_entries
        ffxi = Path(FFXI_DIR)
        target = dat_path.resolve()
        for e in get_zone_entries(path_prefix=''):
            if (ffxi / e['path']).resolve() == target:
                return e['id'], e['name']
    except Exception:
        pass
    return None, None


# DB weather ID → (human name, 4-char DAT tag). Index = weather ID (0-19).
_WEATHER_ID_TABLE = [
    (0,  'None',            None),
    (1,  'Sunshine',        'suny'),
    (2,  'Clouds',          'clod'),
    (3,  'Fog',             'mist'),
    (4,  'Hot Spell',       'dryw'),
    (5,  'Heat Wave',       'heat'),
    (6,  'Rain',            'rain'),
    (7,  'Squall',          'squl'),
    (8,  'Dust Storm',      'dust'),
    (9,  'Sand Storm',      'sand'),
    (10, 'Wind',            'wind'),
    (11, 'Gales',           'stom'),
    (12, 'Snow',            'snow'),
    (13, 'Blizzard',        'bliz'),
    (14, 'Thunder',         'thdr'),
    (15, 'Thunderstorms',   'bolt'),
    (16, 'Auroras',         'aura'),
    (17, 'Stellar Glare',   'ligt'),
    (18, 'Gloom',           'fogd'),
    (19, 'Darkness',        'dark'),
]


def _zone_weather_weights(zone_id: int, dat_weather_types: list) -> dict:
    """Decode the zone_weather blob from DB and return per-weather-type weights.

    Each of the 2160 uint16 Vanadiel-day entries packs three 5-bit IDs:
      bits 14-10 = normal  (server rolls this 50% of the time)
      bits  9-5  = common  (35%)
      bits  4-0  = rare    (15%)

    Returns a dict mapping DAT weather tag → {name, id, normal_days, common_days,
    rare_days, in_dat} so the JSON links server weights directly to DAT audio dirs.
    Returns {} if DB unavailable.
    """
    try:
        import struct as _s
        from xi.zone.xi_bridge import _db_connect
        conn = _db_connect({})
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT weather FROM zone_weather WHERE zone = %s", (zone_id,))
                row = cur.fetchone()
        finally:
            conn.close()
        if not row or not row[0]:
            return {}
        blob = bytes(row[0])
        n_entries = len(blob) // 2
        counts = {}  # (normal_id, common_id, rare_id) frequencies not needed; track per-slot per-id
        normal_counts: dict = {}
        common_counts: dict = {}
        rare_counts:   dict = {}
        for i in range(n_entries):
            val = _s.unpack_from('<H', blob, i * 2)[0]
            normal_id = (val >> 10) & 0x1F
            common_id = (val >>  5) & 0x1F
            rare_id   =  val        & 0x1F
            normal_counts[normal_id] = normal_counts.get(normal_id, 0) + 1
            common_counts[common_id] = common_counts.get(common_id, 0) + 1
            rare_counts[rare_id]     = rare_counts.get(rare_id, 0)     + 1

        # Build output keyed by DAT tag (or id-str for unknowns), merged across all IDs seen
        all_ids = set(normal_counts) | set(common_counts) | set(rare_counts)
        result = []
        dat_tags = set(dat_weather_types)
        for wid in sorted(all_ids):
            if wid < len(_WEATHER_ID_TABLE):
                _, wname, wtag = _WEATHER_ID_TABLE[wid]
            else:
                wname, wtag = f'Unknown({wid})', None
            result.append({
                'id':          wid,
                'name':        wname,
                'tag':         wtag,
                'in_dat':      wtag in dat_tags if wtag else False,
                'normal_days': normal_counts.get(wid, 0),
                'common_days': common_counts.get(wid, 0),
                'rare_days':   rare_counts.get(wid, 0),
            })
        return {'total_days': n_entries, 'weights': result}
    except Exception:
        return {}


def _zone_music(zone_id: int) -> dict:
    """Query zone_settings for BGM ids and resolve to titles. Returns {} if DB unavailable."""
    try:
        from xi.zone.xi_bridge import _db_connect
        from xi.audio.xi_names import music_name
        conn = _db_connect({})
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT music_day, music_night, battlesolo, battlemulti"
                    " FROM zone_settings WHERE zoneid = %s", (zone_id,))
                row = cur.fetchone()
        finally:
            conn.close()
        if not row:
            return {}
        day, night, bsolo, bmulti = row
        result = {}
        for key, raw in (('day', day), ('night', night), ('battle_solo', bsolo), ('battle_party', bmulti)):
            mid = int(raw or 0)
            result[key] = {'id': mid, 'title': music_name(mid) or None} if mid else None
        return result
    except Exception:
        return {}


def _zone_sound_fx(data: bytes) -> list:
    """All 0x3D SeSep sound refs outside weat/, grouped by their DAT directory path."""
    from xi.audio import xi_names as _names

    sections = parse_sections(data)
    dir_stack: List[str] = []
    results = []

    for s in sections:
        name = s.name.rstrip('\x00 ')
        if s.type_code == 0x01:
            dir_stack.append(name)
        elif s.type_code == 0x00 and dir_stack:
            dir_stack.pop()
        elif s.type_code == 0x3D and 'weat' not in dir_stack:
            if data[s.data_start:s.data_start + 5] != b'SeSep':
                continue
            sound_id = struct.unpack_from('<I', data, s.data_start + 8)[0]
            _, file_num = _names.sound_id_to_folder_file(sound_id)
            results.append({
                'dir': '/'.join(dir_stack) if dir_stack else '',
                'section': name,
                'sound_id': sound_id,
                'file': f'se{file_num}.spw',
                'spw_path': _names.sound_id_to_relpath(sound_id),
                'title': _names.sfx_name(sound_id),
                'category': _names.sfx_category(sound_id),
            })

    return results


def _companion_dats(zone_id: int) -> dict:
    """Return {event, dialog, npc} ROM-relative DAT paths for a zone_id."""
    try:
        from xi.ftable.xi_core import load_all_tables, scan_file_ids
        from xi.zone.xi_inject import zone_event_file_id, zone_dialog_file_id, zone_npc_file_id
        tables = load_all_tables()
        result = {}
        for key, fn in (('event', zone_event_file_id), ('dialog', zone_dialog_file_id), ('npc', zone_npc_file_id)):
            hits = scan_file_ids([fn(zone_id)], tables)
            result[key] = hits[0]['dat'] if hits else None
        return result
    except Exception:
        return {}


def _subarea_list(data: bytes) -> list:
    """Extract sub-area interior DAT refs from a zone DAT's 0x36 section."""
    try:
        from xi.zone.xi_bridge import _scan_zone_subarea_params, _subarea_file_id
        from xi.ftable.xi_core import load_all_tables, scan_file_ids
        ids = _scan_zone_subarea_params(data)
        if not ids:
            return []
        tables = load_all_tables()
        out = []
        for sid in sorted(set(ids)):
            fid = _subarea_file_id(sid)
            hits = scan_file_ids([fid], tables)
            out.append({'id': sid, 'file_id': fid, 'dat': hits[0]['dat'] if hits else None})
        return out
    except Exception:
        return []


def sub_area_dats(source: Path, use_base: bool = False) -> List[Tuple[int, Path]]:
    """Every sub-area of the zone read from ``source`` as ``(id, DAT to read)``, in id
    order: the live DAT, or the pristine original with ``use_base``. Ids the file
    tables don't register are left out."""
    out = []
    for s in _subarea_list(Path(source).read_bytes()):
        if not s["dat"]:
            continue
        resolved = resolve_dat_path(s["dat"])
        pristine = _pristine_source(resolved) if use_base else None
        out.append((s["id"], pristine if pristine and pristine.is_file() else read_path_for(resolved)))
    return out


def _exact_texture(name: str, textures: Dict[str, TextureImage]) -> Optional[str]:
    if name in textures:
        return name
    n = _norm(name)
    return next((t for t in textures if _norm(t) == n), None)


def _sub_area_textures(meshes: Dict[str, List[ZonePrimitive]], own: Dict[str, TextureImage],
                       parent: Dict[str, TextureImage], sub_id: int,
                       taken: Dict[str, TextureImage]) -> Dict[str, TextureImage]:
    """Textures for a sub-area's meshes: its own DAT's first, then the parent zone's.
    A sub-area DAT ships a few and borrows the rest (Ru'Aun's islands use the zone's
    `tu_*` atlases), the way xim resolves each area in its own directory first.

    Each primitive is pointed at the exact key it resolved to. ``taken`` holds every
    key already written by this export (the parent's, then earlier sub-areas'), since
    they all share one folder of loose PNGs: an own texture reuses a key holding the
    same pixels and otherwise gets `<name>@<id>`. Lower Jeuno's interiors ship 24
    such clashes (`model   r_2ju02k` in three versions), every Ru'Aun sub-area its own
    `model   tu_w04c`."""
    merged = dict(parent)

    def adopt(name: str) -> str:
        img = own[name]
        sig = (img.width, img.height, img.rgba)
        key = next((k for k in (name, *(k for k in taken if k.startswith(f"{name}@")))
                    if k in taken and (taken[k].width, taken[k].height, taken[k].rgba) == sig), None)
        if key is None:
            key = f"{name}@{sub_id}" if name in taken else name
            taken[key] = img
        merged[key] = taken[key]
        return key

    keys: Dict[str, Optional[str]] = {}
    for prims in meshes.values():
        for prim in prims:
            name = prim.texture_name
            if not name:
                continue
            if name not in keys:
                hit = _exact_texture(name, own)
                if hit:
                    keys[name] = adopt(hit)
                else:
                    loose = None if _exact_texture(name, parent) else resolve_texture(name, own)
                    keys[name] = adopt(loose) if loose else resolve_texture(name, parent)
            if keys[name]:
                prim.texture_name = keys[name]
    return merged


# --zero-coords records where each FBX goes back in the frame the FBX imports in
# (Blender: Z-up, right-handed, 1 unit = 1 FFXI unit). Both zone root corrections
# come to (x, y, z) -> (-x, -y, z) in glTF, and the glTF importer turns glTF
# (x, y, z) into Blender (x, -z, y), so FFXI (x, y, z) lands at (-x, -z, -y); a
# --raw export has no correction, only the importer's axis swap.
_FFXI_TO_FBX = ((-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, -1.0, 0.0))
_FFXI_TO_FBX_RAW = ((1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))


def _mat3_mul(a, b):
    return tuple(tuple(sum(a[r][k] * b[k][c] for k in range(3)) for c in range(3)) for r in range(3))


def _placement_to_fbx(plc: Optional[Placement], offset, raw: bool) -> dict:
    """The transform that puts a --zero-coords object FBX (moved by -offset) at one
    placement, in the FBX's frame: C·M·Cᵀ·translate(offset), C being FFXI -> FBX.
    Given as a row-major 4x4 plus location / XYZ Euler rotation (degrees, Blender's
    order) / scale. A mirrored placement (negative determinant) puts the sign on X.
    ``plc`` None is a mesh the zone never places, drawn at the origin."""
    c = _FFXI_TO_FBX_RAW if raw else _FFXI_TO_FBX
    ct = tuple(zip(*c))
    if plc is None:
        m3, t = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), (0.0, 0.0, 0.0)
    else:
        cm = trs_matrix(plc.position, plc.rotation, plc.scale)   # column-major
        m3 = tuple(tuple(cm[col * 4 + row] for col in range(3)) for row in range(3))
        t = tuple(cm[12:15])
    lin = _mat3_mul(_mat3_mul(c, m3), ct)
    ct_t = tuple(sum(c[r][k] * t[k] for k in range(3)) for r in range(3))
    loc = tuple(ct_t[r] + sum(lin[r][k] * offset[k] for k in range(3)) for r in range(3))
    cols = [tuple(lin[r][i] for r in range(3)) for i in range(3)]
    scale = [math.sqrt(sum(v * v for v in col)) for col in cols]
    det = (lin[0][0] * (lin[1][1] * lin[2][2] - lin[1][2] * lin[2][1])
           - lin[0][1] * (lin[1][0] * lin[2][2] - lin[1][2] * lin[2][0])
           + lin[0][2] * (lin[1][0] * lin[2][1] - lin[1][1] * lin[2][0]))
    if det < 0:
        scale[0] = -scale[0]
    rm = [[lin[r][i] / scale[i] if scale[i] else 0.0 for i in range(3)] for r in range(3)]
    # Blender's XYZ Euler: R = Rz(z) · Ry(y) · Rx(x).
    sy = max(-1.0, min(1.0, -rm[2][0]))
    ry = math.asin(sy)
    if abs(math.cos(ry)) > 1e-6:
        rx, rz = math.atan2(rm[2][1], rm[2][2]), math.atan2(rm[1][0], rm[0][0])
    else:   # gimbal lock: fold Z into X
        s = 1.0 if sy > 0 else -1.0
        rx, rz = math.atan2(s * rm[0][1], s * rm[0][2]), 0.0
    matrix = [[*lin[r], loc[r]] for r in range(3)] + [[0.0, 0.0, 0.0, 1.0]]
    out = {"matrix": [[round(v, 6) for v in row] for row in matrix],
           "location": [round(v, 6) for v in loc],
           "rotation": [round(math.degrees(a), 4) for a in (rx, ry, rz)],
           "scale": [round(v, 6) for v in scale]}
    if plc is not None:
        out = {"placement": plc.index, **out}
    if det < 0:
        out["mirrored"] = True
    return out


def _placement_records(data: bytearray, sections, table1: bytes) -> list:
    """Every named 0x1C placement of a zone DAT (decrypted in place), as JSON records."""
    from xi.zone.xi_objects import _read_record
    out = []
    for s in sections:
        if s.type_code != SECTION_TYPE_ZONE_DEF:
            continue
        node_count = decrypt_zone_objects(data, s.data_start, s.start, s.size, table1)
        for i in range(node_count):
            rec = _read_record(data, s.data_start, i)
            if rec['name']:
                out.append(rec)
        break
    return out


def export_zone_json(dat_path: Path, output_dir: Path,
                     source: Optional[Path] = None,
                     sub_area_sources: Optional[List[Tuple[int, Path]]] = None,
                     zero_files: Optional[List[dict]] = None) -> Path:
    """Export zone metadata (placements, weather audio, companions, sub-areas) to JSON.

    Each sub-area carries its own DAT's placements, in the zone's world space like the
    zone's (its stand-ins are the zone placements whose ``file_id_link`` is its id),
    read from ``sub_area_sources`` when the export has them (--sub-areas), else from
    the live sub-area DATs. ``zero_files`` (--zero-coords) is written as
    ``fbx_zero_coords``: where each FBX goes back. The format is schema/zone_export.json
    (xi.zone.xi_zone_json.validate_zone_json)."""
    import json as _json
    from xi.zone.xi_zone_json import ZONE_JSON_SCHEMA

    src = source or dat_path
    data = bytearray(src.read_bytes())
    sections = parse_sections(data)

    dll_path = Path(FFXI_DIR) / "FFXiMain.dll"
    if not dll_path.is_file():
        raise ValueError(f"FFXiMain.dll not found at {dll_path}")
    table1, table2 = load_key_tables(dll_path)

    # --- meshes ---
    mesh_info = []
    sky_meshes = []
    for s in sections:
        if s.type_code != SECTION_TYPE_ZONE_MESH:
            continue
        decrypt_zone_mesh(data, s.data_start, table1, table2)
        mesh_name, prims = parse_zone_mesh_section(data, s)
        if not mesh_name or not prims:
            continue
        textures_used = sorted({p.texture_name for p in prims if p.texture_name})
        flags = {
            'alpha_blend': any(p.alpha_blend for p in prims),
            'alpha_test': any(p.alpha_test for p in prims),
            'double_sided': any(p.double_sided for p in prims),
        }
        entry = {'name': mesh_name, 'textures': textures_used, **flags}
        if is_sky_name(mesh_name):
            sky_meshes.append(entry)
        else:
            mesh_info.append(entry)

    # --- placements ---
    placements = _placement_records(data, sections, table1)

    # --- textures ---
    texture_names = []
    for s in sections:
        if s.type_code == SECTION_TYPE_TEXTURE:
            img = parse_texture(data, s)
            if img and img.name not in texture_names:
                texture_names.append(img.name)

    # --- directory tree ---
    dat_directories = _list_dat_directories(bytes(data))

    # --- weather + sky ---
    weather = _parse_weather_tree(bytes(data))

    # --- zone identity + companions ---
    zone_id, zone_name = _zone_info(dat_path)
    companions = _companion_dats(zone_id) if zone_id is not None else {}
    music = _zone_music(zone_id) if zone_id is not None else {}
    sound_fx = _zone_sound_fx(bytes(data))
    weather_weights = _zone_weather_weights(zone_id, weather['types']) if zone_id is not None else {}

    # --- sub-areas ---
    sub_areas = _subarea_list(bytes(data))
    sub_paths = dict(sub_area_sources if sub_area_sources is not None else sub_area_dats(src))
    for sa in sub_areas:
        path = sub_paths.get(sa['id'])
        if path is None:
            continue
        try:
            sub_data = bytearray(Path(path).read_bytes())
            sa['placements'] = _placement_records(sub_data, parse_sections(sub_data), table1)
        except Exception as e:   # a bad sub-area DAT costs its placements, not the JSON
            print(f"Note: sub-area {sa['id']} ({path}): placements not read ({e})")

    # --- collision presence ---
    has_collision = any(s.type_code == SECTION_TYPE_ZONE_DEF for s in sections)

    payload = {
        'schema': ZONE_JSON_SCHEMA,
        'dat': str(dat_path),
        'zone_id': zone_id,
        'zone_name': zone_name,
        'mesh_count': len(mesh_info),
        'placement_count': len(placements),
        'directories': dat_directories,
        'meshes': mesh_info,
        'sky_meshes': sky_meshes,
        'textures': texture_names,
        'placements': placements,
        'music': music,
        'weather': {**weather, 'weights': weather_weights},
        'sound_fx': sound_fx,
        'companion_dats': companions,
        'sub_areas': sub_areas,
        'collision': {'present': has_collision},
    }
    if zero_files is not None:
        payload['fbx_zero_coords'] = {
            'frame': 'The FBX as Blender imports it: Z-up, right-handed, 1 unit = 1 FFXI unit. '
                     'FFXI (x, y, z) is (-x, -z, -y) here ((x, -z, y) with --raw).',
            'files': zero_files,
        }

    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / (dat_path.stem + '.zone.json')
    out_path.write_text(_json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    return out_path


def _pristine_source(dat_path: Path) -> Path:
    """The pristine, unedited copy of a DAT: the FFXI_DIR original when an output
    dir is configured, else the legacy ``<dat>.base`` backup (in-place mode)."""
    if output_path_for(dat_path) != Path(dat_path).resolve():
        return Path(dat_path)  # output-dir mode: FFXI_DIR original is untouched
    return dat_path.with_name(dat_path.name + ".base")


def export_objects(dat_path: Path, output_dir: Path,
                   meshes_by_name: Dict[str, List[ZonePrimitive]],
                   textures: Dict[str, TextureImage], fbx: bool = True,
                   raw: bool = False, right_handed: bool = False,
                   alpha_scale: float = DEFAULT_ALPHA_SCALE,
                   skip_sky: bool = False, drop_names: Optional[set] = None,
                   opaque_nonblend: bool = False, weld: bool = True,
                   mesh_merge_dp: int = 4, merge_distance: float = 0.0,
                   vertex_color: str = "baked", dedupe_opaque: bool = False,
                   zero_offsets: Optional[Dict[str, Tuple[Path, Tuple[float, float, float]]]] = None,
                   foliage: bool = False, opaque_twins: bool = True,
                   ) -> List[Path]:
    """Export each unique zone mesh as its own ``<meshname>.glb`` (+ ``.fbx`` if
    ``fbx``) into ``output_dir``. Each object is emitted in local space at the
    origin (its raw geometry), oriented by the same ``ffxi_root_correction`` node
    as a full zone export. ``skip_sky`` / ``drop_names`` (from --no-sky / --no-vfx)
    prune which meshes are written. Given ``zero_offsets`` (--zero-coords), each FBX
    is zeroed (see convert_glb_to_fbx_zeroed) and ``name -> (fbx, offset)`` recorded.

    When ``fbx`` is set we MUST write the loose .png textures into ``output_dir``:
    convert_glb_to_fbx rewires the FBX's materials to PNG files sitting next to the
    .fbx (Blender drops packed-GLB image paths), so without them every material
    loses its texture. The shared PNGs dedupe by filename across objects. GLB-only
    exports keep textures embedded and skip the loose PNGs (self-contained)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    names = [n for n in meshes_by_name
             if not (skip_sky and is_sky_name(n)) and not (drop_names and n in drop_names)]
    paths: List[Path] = []
    for i, name in enumerate(names, 1):
        # A single identity-placement so the object is one clean node named after the
        # mesh (a direct child of ffxi_root_correction), not in the orphan group.
        ident = [Placement(mesh_id=name, position=(0.0, 0.0, 0.0),
                           rotation=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0))]
        out = build_glb(dat_path, output_dir, {name: meshes_by_name[name]}, ident, textures,
                        raw=raw, right_handed=right_handed, alpha_scale=alpha_scale,
                        write_loose_textures=fbx, out_stem=sanitize_filename(name),
                        opaque_nonblend=opaque_nonblend, weld=weld,
                        mesh_merge_dp=mesh_merge_dp, vertex_color=vertex_color,
                        dedupe_opaque=dedupe_opaque, foliage=foliage, opaque_twins=opaque_twins)
        paths.append(out[0])
        if fbx:
            print(f"  [{i}/{len(names)}] {name} -> fbx")
            if zero_offsets is not None:
                fbx_path, offset = convert_glb_to_fbx_zeroed(
                    out[0], merge_distance=merge_distance, linear_colors=(vertex_color == "raw"),
                    opaque_twins=opaque_twins)
                zero_offsets[name] = (fbx_path, offset)
                paths.append(fbx_path)
            else:
                paths.append(convert_glb_to_fbx(out[0], merge_distance=merge_distance,
                                                linear_colors=(vertex_color == "raw"),
                                                opaque_twins=opaque_twins))
    return paths


def export_zone(dat_path: Path, output_dir: Path, fbx: bool = True, skip_sky: bool = False,
                raw: bool = False, right_handed: bool = False, source: Optional[Path] = None,
                collision: bool = False, alpha_scale: float = DEFAULT_ALPHA_SCALE,
                as_json: bool = False, no_vfx: bool = False, objects: bool = False,
                collision_proxies: bool = False, far_lod: bool = False,
                sub_areas: bool = True, opaque_nonblend: bool = False,
                weld: bool = True, weld_seams: bool = False,
                mesh_merge_dp: int = 4, vertex_color: str = "baked",
                alpha_split_mesh: bool = False, decal_offset: float = 0.00001,
                decal_smooth_angle: float = 45.0, dedupe_opaque: bool = False,
                sub_area_sources: Optional[List[Tuple[int, Path]]] = None,
                zero_coords: bool = False, foliage: bool = False,
                opaque_twins: bool = True) -> List[Path]:
    # `source` lets us read the geometry from a different file (e.g. the pristine
    # original) while still naming the output after the original DAT.
    # `sub_area_sources` (--sub-areas, see sub_area_dats): each sub-area DAT is also
    # written as <stem>_<id> (with --objects, a <stem>_<id>/ folder of its objects),
    # and its stand-ins leave the main file.
    # `zero_coords` (--zero-coords): every FBX imports at 0,0,0 with no rotation, and
    # the JSON (implied) records where each goes back — see convert_glb_to_fbx_zeroed.
    # `foliage` / `opaque_twins` (--unreal): see build_glb.
    src = source or dat_path
    meshes_by_name, placements, textures = parse_zone(src)
    if not meshes_by_name:
        raise ValueError("No zone mesh (0x2E) geometry found in this DAT")
    if alpha_split_mesh and objects:
        raise ValueError("--alpha-split-mesh builds one combined base/decal pair and "
                         "can't be combined with --objects (per-mesh export).")
    if alpha_split_mesh and zero_coords:
        raise ValueError("--zero-coords can't be combined with --alpha-split-mesh, whose "
                         "base/decal pair is written by its own Blender pass.")
    if zero_coords and not fbx:
        print("Note: --zero-coords zeroes the FBX and needs --fbx; the .glb is unchanged.")
        zero_coords = False
    as_json = as_json or zero_coords
    zero_files: List[dict] = []   # the JSON's fbx_zero_coords: where each FBX goes back
    subs = []
    taken = dict(textures)   # every texture key this export writes (see _sub_area_textures)
    for sub_id, sub_src in sub_area_sources or []:
        sub_meshes, sub_placements, sub_textures = parse_zone(sub_src)
        if not sub_meshes:
            print(f"Note: sub-area {sub_id} ({sub_src}) has no mesh geometry; skipped")
            continue
        subs.append((sub_id, sub_meshes, sub_placements,
                     _sub_area_textures(sub_meshes, sub_textures, textures, sub_id, taken)))
    exported = {s[0] for s in subs}
    # --weld-seams fuses the UV-seam vertex splits a glTF forces, but keeps the
    # per-corner UVs — only possible in the FBX (Blender merge-by-distance), since
    # a GLB stores one UV per vertex. So it is a merge distance handed to the FBX
    # step, not a GLB change; without --fbx there is nothing to apply it to.
    merge_distance = 10.0 ** (-mesh_merge_dp) if weld_seams else 0.0
    if weld_seams and not fbx:
        print("Note: --weld-seams merges points in Blender (keeps UVs) and needs --fbx; "
              "a GLB can't hold merged points with split UVs, so the .glb is unchanged.")
    def _placed(meshes, plcs, stand_ins_for=frozenset()):
        # Default to what the client actually draws — see filter_placements. The
        # stand-ins for a sub-area exported on its own go too.
        kept = [p for p in filter_placements(meshes, plcs, collision_proxies=collision_proxies,
                                             far_lod=far_lod, sub_areas=sub_areas)
                if p.sub_area_id not in stand_ins_for]
        def _names(ps):
            return {n for n in (resolve_mesh_name(p.mesh_id, meshes) for p in ps) if n}
        dropped_meshes = _names(plcs) - _names(kept)
        drop = unplaced_vfx_meshes(meshes, kept) if no_vfx else None
        if dropped_meshes:
            # build_glb emits every mesh with no surviving placement at the origin as
            # an "unplaced" node. Without this, filtering a mesh's last placement
            # resurrects it at 0,0,0 instead of removing it.
            drop = (drop or set()) | dropped_meshes
        return kept, drop

    placements, drop_names = _placed(meshes_by_name, placements, exported)

    def _objects(meshes, plcs, texs, drop, out_dir, sub_id=None):
        # Per-object mode: one <meshname>.glb/.fbx per mesh, no combined zone glb. The
        # objects in a folder share one set of loose .png textures so the per-object
        # FBX materials resolve.
        offsets = {} if zero_coords else None
        out = export_objects(dat_path, out_dir, meshes, texs, fbx=fbx,
                             raw=raw, right_handed=right_handed, alpha_scale=alpha_scale,
                             skip_sky=skip_sky, drop_names=drop,
                             opaque_nonblend=opaque_nonblend, weld=weld,
                             mesh_merge_dp=mesh_merge_dp, merge_distance=merge_distance,
                             vertex_color=vertex_color, dedupe_opaque=dedupe_opaque,
                             zero_offsets=offsets, foliage=foliage, opaque_twins=opaque_twins)
        for name, (fbx_path, offset) in (offsets or {}).items():
            # build_glb draws a mesh the zone never places at the origin, once.
            at = [p for p in plcs if resolve_mesh_name(p.mesh_id, meshes) == name] or [None]
            zero_files.append({"file": fbx_path.relative_to(output_dir).as_posix(),
                               "kind": "object", "mesh": name,
                               **({"sub_area": sub_id} if sub_id is not None else {}),
                               "offset": list(offset),
                               "instances": [_placement_to_fbx(p, offset, raw) for p in at]})
        return out

    def _model(meshes, plcs, texs, drop, stem=None, sub_id=None):
        out = build_glb(dat_path, output_dir, meshes, plcs, texs,
                        skip_sky=skip_sky, raw=raw, right_handed=right_handed, alpha_scale=alpha_scale,
                        drop_names=drop, opaque_nonblend=opaque_nonblend,
                        weld=weld, mesh_merge_dp=mesh_merge_dp, vertex_color=vertex_color,
                        dedupe_opaque=dedupe_opaque, foliage=foliage, opaque_twins=opaque_twins,
                        out_stem=stem)
        if alpha_split_mesh:
            # "(Test) Alpha Split Mesh": two FBX files (opaque base + separated decals)
            # for a clean Unreal import — solves the coplanar decal z-fighting.
            fbx_paths = convert_glb_to_fbx_alpha_split(
                out[0], decal_offset=decal_offset, smooth_angle=decal_smooth_angle,
                weld_dp=mesh_merge_dp, linear_colors=(vertex_color == "raw"),
                opaque_twins=opaque_twins)
            out.extend(fbx_paths)
            out.append(_write_ue5_mat_script(fbx_paths[0], vertex_color=vertex_color))
        elif fbx:
            if zero_coords:
                fbx_path, offset = convert_glb_to_fbx_zeroed(
                    out[0], merge_distance=merge_distance, linear_colors=(vertex_color == "raw"),
                    opaque_twins=opaque_twins)
                zero_files.append({"file": fbx_path.name,
                                   **({"kind": "sub_area", "sub_area": sub_id} if sub_id is not None
                                      else {"kind": "zone"}),
                                   "offset": list(offset)})
            else:
                fbx_path = convert_glb_to_fbx(out[0], merge_distance=merge_distance,
                                              linear_colors=(vertex_color == "raw"),
                                              opaque_twins=opaque_twins)
            out.append(fbx_path)
            out.append(_write_ue5_mat_script(fbx_path, vertex_color=vertex_color))
        return out

    # With --objects the zone's objects go straight into output_dir and each sub-area's
    # into a <stem>_<id>/ folder of its own, so a mesh name a sub-area shares with the
    # zone can't overwrite the zone's object.
    if objects:
        paths = _objects(meshes_by_name, placements, textures, drop_names, output_dir)
    else:
        paths = _model(meshes_by_name, placements, textures, drop_names)
    for i, (sub_id, sub_meshes, sub_placements, sub_textures) in enumerate(subs, 1):
        stem = f"{dat_path.stem}_{sub_id}"
        sub_kept, sub_drop = _placed(sub_meshes, sub_placements)
        if objects:
            print(f"  [{i}/{len(subs)}] sub-area {sub_id} -> {stem}/ (per object)")
            paths.extend(_objects(sub_meshes, sub_kept, sub_textures, sub_drop,
                                  output_dir / stem, sub_id))
        else:
            print(f"  [{i}/{len(subs)}] sub-area {sub_id} -> {stem}")
            paths.extend(_model(sub_meshes, sub_kept, sub_textures, sub_drop, stem, sub_id))
    if collision:
        # The player-collision mesh lives in the 0x1C ZoneDef section, separate
        # from the visible 0x2E geometry. Emit it as <stem>.collision.obj in the
        # zone glb's frame so it overlays the model in a DCC tool.
        from xi.zone.xi_collision import export_collision_obj
        result = export_collision_obj(dat_path, output_dir, source=source or dat_path)
        if result is not None:
            obj_path, json_path, data = result
            paths.append(obj_path)
            paths.append(obj_path.with_suffix(".mtl"))
            paths.append(json_path)
    if as_json:
        paths.append(export_zone_json(dat_path, output_dir, source=source,
                                      sub_area_sources=sub_area_sources,
                                      zero_files=zero_files if zero_coords else None))
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description="Export an FFXI zone's mesh + textures to .glb / .fbx.")
    parser.add_argument("dat_path", help="Zone DAT path or ROM-relative spec like ROM/1/41")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--fbx", action="store_true", help="Also export a texture-embedded .fbx (for editors that can't open .glb, e.g. C4D)")
    parser.add_argument("--no-sky", dest="skip_sky", action="store_true", help="Omit the skybox/celestial chunks (sun, moon, stars, clouds)")
    parser.add_argument("--no-vfx", dest="no_vfx", action="store_true", help="Omit unplaced (non-world) meshes: effect-placed VFX (water jets, light glows, lcut/lightstp) + dead/unreferenced geometry (cyst, sh-u)")
    parser.add_argument("--objects", dest="objects", action="store_true", help="Export each mesh as its own <meshname>.glb/.fbx into the output folder (local space, at origin) instead of one combined zone file; with --sub-areas, each sub-area's into <stem>_<id>/")
    parser.add_argument("--raw", action="store_true", help="Omit the orientation-correction node (raw FFXI coords; view-only, do not re-import)")
    parser.add_argument("--right-handed", action="store_true", help="Export for a game engine (Godot/Unreal/Unity): bake the handedness flip into geometry (engines drop negative node-scale -> un-mirrored, collidable) and flip winding to CCW-front so single-sided engines light the terrain top instead of culling it black")
    parser.add_argument("--unreal", action="store_true", help="Unreal preset: --right-handed + --opaque + --fbx + raw vertex colours (do the *2 in the UE material), foliage split into cutout/solid materials with wind weights in UV channel 1, one PNG per texture. An explicit --vertex-color still wins.")
    parser.add_argument("--opaque", dest="opaque_nonblend", action="store_true", help="Write non-blend materials as OPAQUE instead of MASK (fixes junk-alpha floors/walls clipping to holes)")
    parser.add_argument("--vertex-color", dest="vertex_color", choices=["raw", "baked"], default=None,
                        help="COLOR_0 baked lighting: 'baked' (default) folds FFXI's modulate2x in and clamps it for shaderless DCC viewers; 'raw' leaves the *2 to the engine material (--unreal implies it)")
    parser.add_argument("--base", action="store_true", help="Export from the pristine original instead of your edited DAT")
    parser.add_argument("--collision", action="store_true", help="Also dump the player-collision mesh (0x1C MZB) to <stem>.collision.obj")
    parser.add_argument("--json", action="store_true", dest="as_json",
                        help="Also export a <stem>.zone.json with zone metadata (placements, weather audio, companion DATs, sub-areas)")
    parser.add_argument("--with-collision-proxies", dest="collision_proxies", action="store_true",
                        help="Include collision-only placements (draw distance 1.0) the client never renders — hitwall_*, kabe-atariyou, id_board*")
    parser.add_argument("--with-far-lod", dest="far_lod", action="store_true",
                        help="Include far-copy placements (m_/lnd_ stand-ins for richer geometry the zone also places, e.g. Ru'Aun's m_osid_*/m_bri_*)")
    parser.add_argument("--no-subareas", dest="sub_areas", action="store_false", default=True,
                        help="Omit the sub-area stand-ins (+0x50 link): the low-detail placeholder drawn for each sub-area until you enter it (closed shop rooms; Ru'Aun's island platforms)")
    parser.add_argument("--sub-areas", dest="split_sub_areas", action="store_true",
                        help="Also export each sub-area from its own DAT as <stem>_<id> beside the zone (Lower Jeuno ROM/1/41 -> 41_454 ... 41_466), leaving its stand-ins out of the main file; with --objects, a <stem>_<id>/ folder of its objects")
    parser.add_argument("--zero-coords", "--zero-cords", dest="zero_coords", action="store_true",
                        help="Every FBX imports at location 0,0,0 with no rotation: transforms baked into the "
                             "geometry, each file moved so its base centre is on the origin. Implies --json, "
                             "which records where each file goes back. Needs --fbx")
    parser.add_argument("--alpha-scale", type=float, default=DEFAULT_ALPHA_SCALE,
                        help="Multiply texture alpha by this factor before export, clamped to 255 "
                             "(default 2.0 = opaque texels become fully opaque, matching the game; "
                             "pass 1.0 for the raw, faint FFXI alpha)")
    parser.add_argument("--no-weld", dest="weld", action="store_false", default=True,
                        help="Keep the original per-triangle vertices instead of welding coincident "
                             "corners into a shared, indexed mesh (welding is on by default)")
    parser.add_argument("--weld-seams", dest="weld_seams", action="store_true", default=False,
                        help="Also fuse the UV-seam vertex splits the default weld leaves (tiled "
                             "terrain). Needs --fbx: the merge runs in Blender and keeps per-corner "
                             "UVs, so geometry connects with the texture intact. Radius = "
                             "--mesh-merge-dp")
    parser.add_argument("--mesh-merge-dp", dest="mesh_merge_dp", type=int, default=4,
                        help="Decimal places for the weld position threshold (default 4 = 0.0001 units)")
    parser.add_argument("--alpha-split-mesh", dest="alpha_split_mesh", action="store_true", default=False,
                        help="(Test) Alpha Split Mesh — two FBX files (opaque base + separated decals) "
                             "for Unreal, solving coplanar decal z-fighting. Implies --fbx; pair with "
                             "--right-handed")
    parser.add_argument("--decal-offset", dest="decal_offset", type=float, default=0.00001,
                        help="How far --alpha-split-mesh lifts each decal off the surface, in mesh/FFXI "
                             "units (~0.001 cm in Unreal after the usual 100x FBX import)")
    parser.add_argument("--decal-smooth-angle", dest="decal_smooth_angle", type=float, default=45.0,
                        help="Auto-smooth angle in degrees for --alpha-split-mesh (default 45)")
    args = parser.parse_args()
    dat_path = resolve_dat_path(args.dat_path)
    right_handed = args.right_handed or args.unreal
    opaque_nonblend = args.opaque_nonblend or args.unreal
    fbx = args.fbx or args.unreal or args.alpha_split_mesh
    vertex_color = args.vertex_color or ("raw" if args.unreal else "baked")
    if args.base:
        source = _pristine_source(dat_path)
        if not source.is_file():
            print(f"No pristine source found at {source}")
            return 1
    else:
        source = read_path_for(dat_path)  # the live DAT (edits are in place)
    output_dir = args.output or default_output_dir(dat_path)
    subs = sub_area_dats(source, use_base=args.base) if args.split_sub_areas else None
    if args.split_sub_areas and not subs:
        print("Note: --sub-areas: this zone has no sub-areas")
    for path in export_zone(dat_path, output_dir, fbx=fbx, skip_sky=args.skip_sky, raw=args.raw,
                            right_handed=right_handed, source=source,
                            collision=args.collision, alpha_scale=args.alpha_scale,
                            as_json=args.as_json, no_vfx=args.no_vfx, objects=args.objects,
                            collision_proxies=args.collision_proxies, far_lod=args.far_lod,
                            sub_areas=args.sub_areas, opaque_nonblend=opaque_nonblend, weld=args.weld,
                            weld_seams=args.weld_seams, mesh_merge_dp=args.mesh_merge_dp,
                            vertex_color=vertex_color,
                            alpha_split_mesh=args.alpha_split_mesh, decal_offset=args.decal_offset,
                            decal_smooth_angle=args.decal_smooth_angle, dedupe_opaque=args.unreal,
                            sub_area_sources=subs, zero_coords=args.zero_coords,
                            foliage=args.unreal, opaque_twins=not args.unreal):
        print(f"Exported: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


# ---------------------------------------------------------------------------
# Click command
# ---------------------------------------------------------------------------

import click as _click  # noqa: E402


@_click.command("export")
@_click.argument("dat_path")
@_click.option("--output", type=_click.Path(path_type=Path), default=None,
               help="Output directory (default: exports/zone/<rom path>)")
@_click.option("--fbx", is_flag=True, default=False,
               help="Also export a texture-embedded .fbx via Blender (for editors that can't open .glb, e.g. C4D). Import expects .glb.")
@_click.option("--no-sky", "skip_sky", is_flag=True,
               help="Omit the skybox/celestial chunks (sun, moon, stars, clouds) that sit at the origin")
@_click.option("--no-vfx", "no_vfx", is_flag=True,
               help="Omit every unplaced (non-world) mesh — any 0x2E mesh with no 0x1C placement that "
                    "isn't sky: effect-placed VFX (water jets, light glows, lcut/lightstp) and "
                    "dead/unreferenced geometry (cyst, sh-u). Only placed world geometry remains.")
@_click.option("--objects", "objects", is_flag=True,
               help="Export each mesh as its own <meshname>.glb (+ .fbx with --fbx) straight into "
                    "the output folder, each in local space at the origin — instead of one "
                    "combined zone file. Honors --no-sky/--no-vfx for which meshes are written. "
                    "With --sub-areas, each sub-area's objects go in a <stem>_<id>/ folder.")
@_click.option("--raw", is_flag=True,
               help="Omit the orientation-correction node — raw FFXI coords (view-only; a raw export is not meant to be re-imported)")
@_click.option("--right-handed", "right_handed", is_flag=True,
               help="Export for a game engine (Godot/Unreal/Unity): bake the handedness flip into "
                    "geometry instead of a negative node-scale those engines drop (which mirrors the "
                    "zone and breaks collision), AND flip triangle winding to CCW-front. FFXI terrain "
                    "is clockwise-front and relies on two-sided rendering; a single-sided engine culls "
                    "it, so the ground reads as black / see-through from above and only lights from "
                    "below. This makes it render right-side-up and lit. Un-mirrored, correctly lit, collidable.")
@_click.option("--unreal", "unreal", is_flag=True, default=False,
               help="Unreal preset: --right-handed + --opaque + --fbx, and raw vertex colours "
                    "(--vertex-color raw). Gives a UE-facing FBX with correct winding/orientation, no "
                    "clipped floors, and FFXI's modulate2x left to the zone material (do "
                    "BaseColor = Tex * VertexColor * 2 there) so above-neutral tiles don't clamp to "
                    "flat white. It also splits '_' meshes into cutout and solid materials by texture "
                    "alpha (a tree's trunk off its leaves), writes wind weights (height, reach) to UV "
                    "channel 1, and shares one PNG per texture (no _opaque twins). The generated "
                    "*.ue5_mat.py notes the material contract. An explicit --vertex-color still wins.")
@_click.option("--vertex-color", "vertex_color", type=_click.Choice(["raw", "baked"]), default=None,
               help="How COLOR_0 carries FFXI's baked vertex lighting. 'baked' (default) folds the "
                    "modulate2x in and clamps it, so a shaderless glTF/DCC viewer shows in-game "
                    "brightness. 'raw' emits the untouched DAT colour and leaves the *2 to the "
                    "engine material (matches `entity mesh export`); use it for game engines — "
                    "--unreal implies it.")
@_click.option("--base", "use_base", is_flag=True,
               help="Export from the pristine original instead of your edited DAT — handy to regenerate a clean model after editing")
@_click.option("--collision", is_flag=True,
               help="Also dump the player-collision mesh (the 0x1C MZB triangle soup) to <stem>.collision.obj, "
                    "in the same frame as the glb so it overlays the model. Walls/floors are colour-coded by material.")
@_click.option("--json", "as_json", is_flag=True, default=False,
               help="Also export a <stem>.zone.json with zone metadata: all placements (full TRS + LOD + links), "
                    "mesh list, textures, weather ambient sounds (per-weather per-time-of-day SPW refs), "
                    "companion DAT paths (event/dialog/npc), and sub-area interior DATs.")
@_click.option("--with-collision-proxies", "collision_proxies", is_flag=True,
               help="Include collision-only placements — those with a draw distance of exactly 1.0, "
                    "the sentinel the client treats as never-render. Retail has 15,835 of them "
                    "(hitwall_*, kabe-atariyou, hit_*, id_board*/id_box*); Ru'Aun Gardens is 45% "
                    "collision proxies. Off by default: they stack invisible geometry on the zone.")
@_click.option("--with-far-lod", "far_lod", is_flag=True,
               help="Include far copies — m_/lnd_ meshes that stand in for richer geometry the zone "
                    "also places (Ru'Aun's m_osid_* islands and m_bri_* bridge). The client shows one "
                    "or the other by region, so exporting both puts the cheap copy inside the "
                    "detailed one. Only fires where a richer same-stem twin is actually placed, so "
                    "ordinary m_ props (m_bed_02, m_pot, m_pol01_h) are never affected.")
@_click.option("--no-subareas", "sub_areas", is_flag=True, flag_value=False, default=True,
               help="Omit the sub-area stand-ins (+0x50 link): the low-detail placeholder the client "
                    "draws for each sub-area until the camera enters it, then swaps for the sub-area's "
                    "own DAT — the closed shop room in the towns, Ru'Aun Gardens' island platforms. "
                    "Included by default. --sub-areas already leaves out the ones it exports.")
@_click.option("--sub-areas", "split_sub_areas", is_flag=True, default=False,
               help="Also export each sub-area (shop and inn interiors; Ru'Aun Gardens' island "
                    "platforms at full detail) from its own DAT as <stem>_<id>.glb (+ .fbx) beside the "
                    "zone, <id> being the sub-area id: Lower Jeuno ROM/1/41 gives 41.glb plus 41_454 "
                    "... 41_466. The main file leaves out the stand-ins those sub-areas replace, so the "
                    "zone and its sub-area files line up as the game shows them from inside each one. "
                    "Geometry only (--collision/--json stay on the main zone). With --objects, each "
                    "sub-area is a <stem>_<id>/ folder of its objects instead of one file.")
@_click.option("--zero-coords", "--zero-cords", "zero_coords", is_flag=True, default=False,
               help="Every FBX imports at location 0,0,0 with no rotation, for placing by hand or from "
                    "the JSON: each object's transform (the orientation fix, every placement) is baked "
                    "into its geometry, then the file is moved so the centre of its base is on the "
                    "origin — the zone, each --sub-areas file and each --objects file on its own. "
                    "Implies --json, whose fbx_zero_coords records where every file goes back (and, "
                    "per object, each placement's transform). Needs --fbx; the .glb is unchanged.")
@_click.option("--alpha-scale", type=float, default=DEFAULT_ALPHA_SCALE, show_default=True,
               help="Multiply texture alpha by this factor before export, clamped to 255. FFXI stores "
                    "alpha at half scale (0x80 = opaque), so the default 2.0 makes opaque texels fully "
                    "opaque (matching the game) while preserving real cutouts/gradients. Pass 1.0 for "
                    "the raw, faint FFXI alpha, or a higher value to force more opacity.")
@_click.option("--opaque", "opaque_nonblend", is_flag=True, default=False,
               help="Write non-blend materials as alphaMode OPAQUE instead of MASK. The client "
                    "ignores texture alpha on non-blend submeshes, but many zone textures store "
                    "junk alpha (doors2, sidestep, f2yuka, yuka_h...), so under MASK Blender clips "
                    "whole floors and walls into a checkerboard. Only real alpha-blend "
                    "submeshes (flag 0x8000) stay BLEND and '_'-named foliage stays MASK; "
                    "the 0x2000 double-sided bit no longer implies transparency.")
@_click.option("--weld/--no-weld", default=True, show_default=True,
               help="Weld coincident triangle corners into a shared, indexed vertex buffer per "
                    "mesh — a joined, editable mesh (like Noesis / `gear export --weld`) instead of "
                    "loose triangle soup. Dedup is by position + UV + baked colour (first corner wins "
                    "the normal). Use --no-weld to keep the original per-triangle vertices.")
@_click.option("--weld-seams", "weld_seams", is_flag=True, default=False,
               help="Also fuse the UV-seam vertex splits the default weld leaves (tiled terrain "
                    "reuses one spot with many UVs, so it stays split). Needs --fbx: the merge "
                    "runs in Blender (merge-by-distance), which keeps the per-corner UVs — so you "
                    "get connected geometry AND the texture intact, unlike collapsing UVs in the "
                    "GLB. The merge radius follows --mesh-merge-dp.")
@_click.option("--mesh-merge-dp", "mesh_merge_dp", type=int, default=4, show_default=True,
               help="Decimal places for the weld position threshold (4 = 0.0001 unit tolerance). "
                    "Lower it if adjacent polys stay unjoined; raise it to weld only exact matches.")
@_click.option("--alpha-split-mesh", "alpha_split_mesh", is_flag=True, default=False,
               help="(Test) Alpha Split Mesh — export TWO FBX files for Unreal: <stem>.fbx (opaque "
                    "base) and <stem>_A.fbx (the alpha-blend decals, separated out). Welds opaque and "
                    "alpha polys apart, auto-smooths both by angle, lifts the decals a hair off the "
                    "surface along its normal and transfers the base normals onto them — so FFXI's "
                    "coplanar ground overlays stop z-fighting in Unreal. Implies --fbx (needs Blender); "
                    "pair with --right-handed for a fully engine-ready export.")
@_click.option("--decal-offset", "decal_offset", type=float, default=0.00001, show_default=True,
               help="How far --alpha-split-mesh pushes each decal off the surface, in mesh/FFXI units "
                    "(~0.001 cm in Unreal after the usual 100x FBX import). Raise it if decals still "
                    "z-fight, especially far from the origin where FBX float precision is coarser.")
@_click.option("--decal-smooth-angle", "decal_smooth_angle", type=float, default=45.0, show_default=True,
               help="Auto-smooth angle in degrees for --alpha-split-mesh (45-60 is typical). Edges "
                    "sharper than this stay hard.")
def cmd(dat_path: str, output, fbx: bool, skip_sky: bool, no_vfx: bool, objects: bool, raw: bool, right_handed: bool,
        unreal: bool, vertex_color, use_base: bool,
        collision: bool, as_json: bool, collision_proxies: bool, far_lod: bool, sub_areas: bool,
        split_sub_areas: bool, zero_coords: bool, alpha_scale: float,
        opaque_nonblend: bool, weld: bool, weld_seams: bool, mesh_merge_dp: int,
        alpha_split_mesh: bool, decal_offset: float, decal_smooth_angle: float):
    """Export a zone's static mesh + textures to a self-contained .glb.

    DAT_PATH may be a ROM-relative spec like ROM/1/41. Zone meshes are decrypted
    automatically using key tables read from FFXiMain.dll. Each mesh chunk becomes
    its own named object; skybox chunks are grouped under a "skybox" node.

    .glb is the canonical round-trip format (preserves mesh names -> enables
    `zone import --rebuild`, and avoids the Blender FBX name mangling). Pass
    --fbx to also emit an .fbx for editors like Cinema 4D that can't open .glb;
    save your edits back out as .glb for import. By default this exports your
    edited DAT (edits live in place); pass --base to export from
    the pristine original instead.
    """
    try:
        resolved = resolve_dat_path(dat_path)
    except FileNotFoundError as e:
        raise _click.ClickException(str(e))
    ensure_base(resolved)
    # --unreal is a preset: game-engine orientation/winding, no clipped floors, an
    # .fbx, and raw vertex colours (the material applies FFXI's *2). An explicit
    # --vertex-color still wins; without one, --unreal picks raw and DCC picks baked.
    if unreal:
        right_handed = True
        opaque_nonblend = True
        fbx = True
    vertex_color = vertex_color or ("raw" if unreal else "baked")
    if use_base:
        source = _pristine_source(resolved)
        if not source.is_file():
            raise _click.ClickException(f"No pristine source found at {source}")
    else:
        source = read_path_for(resolved)  # the live DAT (edits are in place)
    output_dir = output or default_output_dir(resolved)
    subs = sub_area_dats(source, use_base=use_base) if split_sub_areas else None
    if split_sub_areas and not subs:
        _click.echo("Note: --sub-areas: this zone has no sub-areas")
    if alpha_split_mesh:
        fbx = True  # the split runs in Blender and emits FBX, so --fbx is implied
        if not right_handed:
            _click.echo("Note: --alpha-split-mesh targets Unreal — add --right-handed too so the "
                        "terrain isn't mirrored/black-from-above in-engine.")
    try:
        paths = export_zone(resolved, output_dir, fbx=fbx, skip_sky=skip_sky, raw=raw,
                            right_handed=right_handed, source=source,
                            collision=collision, alpha_scale=alpha_scale, as_json=as_json,
                            no_vfx=no_vfx, objects=objects,
                            collision_proxies=collision_proxies, far_lod=far_lod,
                            sub_areas=sub_areas, opaque_nonblend=opaque_nonblend,
                            weld=weld, weld_seams=weld_seams, mesh_merge_dp=mesh_merge_dp,
                            vertex_color=vertex_color,
                            alpha_split_mesh=alpha_split_mesh, decal_offset=decal_offset,
                            decal_smooth_angle=decal_smooth_angle, dedupe_opaque=unreal,
                            sub_area_sources=subs, zero_coords=zero_coords,
                            foliage=unreal, opaque_twins=not unreal)
    except ValueError as e:
        raise _click.ClickException(str(e))
    if objects:
        where = f"{output_dir} (sub-areas in <stem>_<id> folders)" if subs else output_dir
        _click.echo(f"Exported {len([p for p in paths if p.suffix == '.glb'])} objects to {where}")
    for path in paths:
        _click.echo(f"Exported: {path}")
    if unreal:
        _click.echo("(unreal preset: --right-handed --opaque --fbx, vertex colours raw — "
                    "the zone material must apply FFXI's *2; see the .ue5_mat.py header)")
    if use_base:
        _click.echo("(exported from the pristine original)")
    if raw:
        _click.echo("(raw: no orientation correction — view-only, do not re-import this model)")
    if zero_coords and fbx:
        _click.echo("(zero-coords: every FBX sits at 0,0,0 with no rotation; the .zone.json's "
                    "fbx_zero_coords says where each goes back)")


# ---------------------------------------------------------------------------
# Section type table for --tree display
# ---------------------------------------------------------------------------

_SECTION_NAMES = {
    0x00: 'dir-close',
    0x01: 'dir-open',
    0x05: 'particle',
    0x07: 'schedule',
    0x19: 'keyframe',
    0x1C: 'zone-def',
    0x20: 'texture',
    0x21: 'texture-alt',
    0x25: 'water',
    0x2E: 'mesh',
    0x2F: 'environment',
    0x36: 'zone-interactions',
    0x3D: 'sound-pointer',
    0x3E: 'anim-ref',
}

_WEATHER_TAG_TO_NAME = {tag: name for _, name, tag in _WEATHER_ID_TABLE if tag}


def _render_dat_tree(data: bytes, weat_only: bool = False) -> str:
    """Render a human-readable indented section tree of a zone DAT as a string."""
    from xi.audio import xi_names as _names
    from io import StringIO

    out = StringIO()

    def emit(line: str) -> None:
        out.write(line + '\n')

    sections = parse_sections(data)
    dir_stack: List[str] = []

    for s in sections:
        sec_name = s.name.rstrip('\x00 ')
        indent = '  ' * len(dir_stack)
        type_label = _SECTION_NAMES.get(s.type_code, f'0x{s.type_code:02X}')

        if s.type_code == 0x01:
            next_is_weather = dir_stack and dir_stack[-1] == 'weat'
            annotation = ''
            if next_is_weather and sec_name in _WEATHER_TAG_TO_NAME:
                annotation = f'  [{_WEATHER_TAG_TO_NAME[sec_name]}]'
            if not weat_only or 'weat' in dir_stack or sec_name == 'weat':
                emit(f"{indent}[0x01 dir-open]  {sec_name}/{annotation}")
            dir_stack.append(sec_name)

        elif s.type_code == 0x00:
            if dir_stack:
                closing = dir_stack[-1]
                if not weat_only or 'weat' in dir_stack:
                    emit(f"{indent}[0x00 dir-close] /{closing}")
                dir_stack.pop()

        elif s.type_code == 0x3D:
            if weat_only and 'weat' not in dir_stack:
                continue
            if data[s.data_start:s.data_start + 5] != b'SeSep':
                emit(f"{indent}[0x3D sound-pointer]  {sec_name}  (bad magic)")
                continue
            sound_id = struct.unpack_from('<I', data, s.data_start + 8)[0]
            spw = _names.sound_id_to_relpath(sound_id)
            title = _names.sfx_name(sound_id)
            cat = _names.sfx_category(sound_id)
            detail = f'  "{title}"' if title else (f'  ({cat})' if cat else '')
            emit(f"{indent}[0x3D sound-pointer]  {sec_name}  -> id={sound_id}  {spw}{detail}")

        else:
            if weat_only and 'weat' not in dir_stack:
                continue
            payload_size = s.size - 0x10
            emit(f"{indent}[0x{s.type_code:02X} {type_label}]  {sec_name}  ({payload_size} bytes)")

    return out.getvalue()


def _print_dat_tree(data: bytes, weat_only: bool = False) -> None:
    """Print a human-readable indented section tree of a zone DAT."""
    _click.echo(_render_dat_tree(data, weat_only=weat_only), nl=False)


@_click.command("tree")
@_click.argument("dat_path")
@_click.option("--weat", "weat_only", is_flag=True, default=False,
               help="Show only the weat/ subtree (weather audio + sky sections)")
def tree_cmd(dat_path: str, weat_only: bool):
    """Dump the section tree of a zone DAT to a .txt file.

    Output is written to exports/zone/<rom path>/tree.txt (or tree-weat.txt
    with --weat). Directory open/close sections (0x01/0x00) are indented to
    show the folder hierarchy; sound pointers (0x3D) include the resolved SPW path.

    \b
      xi zone tree ROM/0/99           -> exports/zone/rom/0/99/tree.txt
      xi zone tree ROM/0/99 --weat    -> exports/zone/rom/0/99/tree-weat.txt
    """
    try:
        resolved = resolve_dat_path(dat_path)
    except FileNotFoundError as e:
        raise _click.ClickException(str(e))
    data = read_path_for(resolved).read_bytes()
    text = _render_dat_tree(data, weat_only=weat_only)
    stem = 'tree-weat' if weat_only else 'tree'
    out_path = default_output_dir(resolved) / f'{stem}.txt'
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding='utf-8')
    _click.echo(f"Written: {out_path}")
