"""`xi mesh import`: the textures a mesh uses are written before it.

The client looks them up by name as it loads the mesh; one that comes later isn't found
and the model draws plain white."""
import struct

from xi.common.xi_section import encode_section_meta
from xi.entity.anim.xi_export import parse_sections
from xi.entity.mesh.xi_import import encode_texture_name, rebuild_dat

DIRECTORY, TEXTURE, MESH, END = 0x01, 0x20, 0x2A, 0x00


def section(name: str, kind: int, payload: bytes = b"") -> bytes:
    payload += b"\0" * (-len(payload) % 16)
    size = 16 + len(payload)
    return name.encode().ljust(4, b"\0") + struct.pack("<I", encode_section_meta(size, kind)) + b"\0" * 8 + payload


def texture(name: str, fill: bytes = b"\x11") -> bytes:
    return section(name[:4], TEXTURE, b"\xa1" + encode_texture_name(name) + fill * 31)


def mesh(name: str, *textures: str) -> bytes:
    return section(name, MESH, b"".join(struct.pack("<H", 0x8000) + encode_texture_name(t) for t in textures))


def host() -> bytes:
    """A body in two parts, each a folder with its texture and then its mesh, as the Bishop's (ROM/3/104) are."""
    return b"".join((section("hed3", DIRECTORY), texture("head"), mesh("hh_h", "head"), section("end", END),
                     section("e_yn", DIRECTORY), texture("body"), mesh("hh_b", "body"), section("end", END),
                     texture("glow")))


def rebuild(meshes, textures=(), replace=None):
    data = host()
    out = rebuild_dat(data, parse_sections(data), meshes, textures, replace)
    return out, [s.name.strip("\0") for s in parse_sections(out)]


def test_new_textures_come_before_the_mesh():
    _, names = rebuild([mesh("m000", "robe"), mesh("m001", "face")], [texture("robe"), texture("face")])
    assert names == ["hed3", "head", "robe", "face", "m000", "m001", "end", "e_yn", "body", "end", "glow"]


def test_a_later_texture_the_mesh_uses_moves_up_and_the_rest_stay():
    _, names = rebuild([mesh("hh_h", "head", "body")])
    assert names == ["hed3", "head", "body", "hh_h", "end", "e_yn", "end", "glow"]


def test_a_replaced_texture_that_moves_keeps_its_new_bytes():
    edited = texture("body", b"\x77")
    data = host()
    index = next(i for i, s in enumerate(parse_sections(data)) if s.name == "body")
    out, names = rebuild([mesh("hh_h", "body")], replace={index: edited})
    assert names.index("body") < names.index("hh_h") and out.count(edited) == 1 and texture("body") not in out
