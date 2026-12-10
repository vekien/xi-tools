"""``xi zone lines`` and the ``zone_lines`` action of ``xi dats`` (schema/zone_lines.json): a
zone's zone lines, listed, moved or added.

Where a zone line takes the player is the server's business, not the DAT's. The zone DAT
only holds the trigger box: an entry of its plaintext ``0x36`` ZoneInteraction section
(magic ``RID``, docs/zone/subareas.md), whose 4-byte id starts with ``'z'``. Walking into it
sends packet 0x05E with that id read as a little-endian u32 (``z6k0`` = 0x306B367A); the
server looks it up in its ``zonelines`` table (zoneline, fromzone, tozone, tox, toy, toz,
rotation) and zones the player there, or turns them back with "could not enter" when there
is no row. Measured on the retail DATs against CatsEyeXI's (LandSandBoat's) zonelines.sql:

* Each exit is a pair. The trigger (``z6k0`` in Port Bastok, 24x6x8 yalms) has the id of an
  arrival marker in the destination zone at ``0x28`` (``z2y1`` in North Gustaberg), its own
  zone at ``0x2C`` and ``0`` at ``0x30``. The marker is a thin box (1 yalm wide) with no
  destination, its zone at ``0x2C`` and ``1`` at ``0x30`` (the PS2 symbols' ``arrow_flag``);
  it sits exactly at the server row's arrival point (Port Bastok's ``z6k1`` at 142.00, 4.97,
  -2.01; North Gustaberg's row for ``z2y0`` arrives at 142.002, 4.969, -2.008), turned
  ``ry`` = rotation * 2pi / 256 (3pi/4 against rotation 97, 3pi/2 against 190).
* Retail ids are ``'z'`` + the zone in two base-36 digits + one more character: 236 is
  ``6k``, 106 ``2y``, 235 ``6j``. The Mog House doors are ``zmr?`` with 254 at ``0x2C``; the
  server sends ``tozone 0`` rows into the player's Mog House in that zone.
* The trigger needs a destination id: an entry without one is an arrival marker, which the
  client never reports (the player stands in one after every zone-in and no server logs an
  unknown line). That is inferred from the pairs, not traced in the client.

A build applies the action's exits to the zone DAT as it is (in place, ``.base`` kept), records
each entry's bytes before and after, which ``xi dats undo`` puts back, and writes each exit's
``zonelines`` row as proposed SQL beside the project (never run). ``xi dats build --reset``
leaves zone DATs alone: they hold the zone editor's work too.
"""
from __future__ import annotations

import json
import math
import re
import struct
from pathlib import Path

import click

ENTRY = 0x40
SECTION_TYPE = 0x36
MOG_HOUSE_ZONE_NO = 254            # 0x2C of the retail Mog House door pairs
DEFAULT_SIZE = [10.0, 10.0, 2.0]   # the common retail trigger (Gustaberg's exits)
MARKER_SIZE = [1.0, 4.0, 5.0]      # the common retail arrival marker
_B36 = "0123456789abcdefghijklmnopqrstuvwxyz"
_ID_RE = re.compile(r"^z[\x21-\x7e]{3}$")
_ACTION_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")
_ACTION_KEYS = {"id", "type", "enabled", "description", "depends_on", "zone", "exits", "server", "result",
                "outputs"}
_EXIT_KEYS = {"id", "name", "pos", "size", "rot", "to", "marker", "note"}
_TO_KEYS = {"zone", "pos", "rot"}
_SERVER_ACTION_KEYS = {"emit", "sql"}
LIST_SCHEMA = "xi.zone-lines.v1"


class ZoneLinesError(ValueError):
    pass


# ── ids ──────────────────────────────────────────────────────────────────────

def rect_key(rid: str) -> int:
    """The u32 the client sends in 0x05E for a 4-character id: the server's zonelines key."""
    return struct.unpack("<I", rid.encode("latin1"))[0]


def key_name(key: int) -> str:
    return struct.pack("<I", key).decode("latin1")


def zone_code(zone: int) -> str:
    """The two base-36 digits retail ids carry for a zone (236 -> ``6k``)."""
    if not 0 <= zone < 36 * 36:
        raise ZoneLinesError(f"zone {zone} has no two-digit id code (0-1295); give the exit an id")
    return _B36[zone // 36] + _B36[zone % 36]


def free_id(zone: int, taken: set[str]) -> str:
    for c in _B36:
        rid = "z" + zone_code(zone) + c
        if rid not in taken:
            return rid
    raise ZoneLinesError(f"every z{zone_code(zone)}? id is taken in zone {zone}; give the exit an id")


def rot_to_ry(rot: int) -> float:
    return rot * 2 * math.pi / 256


def ry_to_rot(ry: float) -> int:
    return round(ry * 256 / (2 * math.pi)) % 256


# ── the 0x36 section ─────────────────────────────────────────────────────────

def _sections(data: bytes) -> list:
    """The RID sections: ``[(section, first entry offset, count)]``."""
    from xi.entity.anim.xi_export import parse_sections
    out = []
    for s in parse_sections(data):
        if s.type_code != SECTION_TYPE or data[s.data_start:s.data_start + 3] != b"RID":
            continue
        off = struct.unpack_from("<I", data, s.data_start + 0x10)[0]
        q = s.data_start + off
        if not off or q + 0x10 > s.start + s.size:
            continue
        out.append((s, q + 0x10, struct.unpack_from("<I", data, q)[0]))
    return out


def _decode(data: bytes, b: int) -> dict:
    x, y, z, _tex, ry, _pad, w, h, d = struct.unpack_from("<9f", data, b)
    src = data[b + 0x24:b + 0x28]
    dst = data[b + 0x28:b + 0x2C]
    return {
        "id": src.decode("latin1"),
        "kind": src[:1].decode("latin1") if src[:1] != b"\0" else "",
        "dest": dst.decode("latin1") if dst != b"\0\0\0\0" else None,
        "pos": [round(x, 3), round(y, 3), round(z, 3)],
        "ry": round(ry, 4),
        "rot": ry_to_rot(ry),
        "size": [round(w, 3), round(h, 3), round(d, 3)],
        "zone_no": struct.unpack_from("<I", data, b + 0x2C)[0],
        "arrow": struct.unpack_from("<I", data, b + 0x30)[0],
    }


def read_rects(data: bytes) -> list[dict]:
    """Every RID entry of a DAT, in order, each with its ``section`` name."""
    out = []
    for s, base, n in _sections(data):
        for i in range(n):
            b = base + i * ENTRY
            if b + ENTRY > s.start + s.size:
                break
            out.append({"section": s.name.rstrip("\0"), **_decode(data, b)})
    return out


def _find(data: bytes, rid: str) -> tuple | None:
    """``(section, entry offset, slot)`` of the entry ``rid``."""
    want = rid.encode("latin1")
    for s, base, n in _sections(data):
        for i in range(n):
            b = base + i * ENTRY
            if b + ENTRY > s.start + s.size:
                break
            if data[b + 0x24:b + 0x28] == want:
                return s, b, i
    return None


def _home(data: bytes):
    """The section new zone lines go in: the one holding the zone's zone lines and sub-areas
    (retail keeps doors and fishing spots in small sections of their own), else the largest."""
    secs = _sections(data)
    if not secs:
        raise ZoneLinesError("the zone DAT has no 0x36 ZoneInteraction section to put a zone line in")

    def score(item):
        s, base, n = item
        kinds = sum(1 for i in range(n) if base + (i + 1) * ENTRY <= s.start + s.size
                    and data[base + i * ENTRY + 0x24:base + i * ENTRY + 0x25] in (b"z", b"m"))
        return kinds, n
    return max(secs, key=score)


def encode_rect(rid: str, dest: str | None, pos, rot: int, size, zone_no: int, arrow: int) -> bytes:
    e = bytearray(ENTRY)
    struct.pack_into("<3f", e, 0x00, *map(float, pos))
    struct.pack_into("<f", e, 0x10, rot_to_ry(rot))
    struct.pack_into("<3f", e, 0x18, *map(float, size))
    e[0x24:0x28] = rid.encode("latin1")
    if dest:
        e[0x28:0x2C] = dest.encode("latin1")
    struct.pack_into("<II", e, 0x2C, zone_no, arrow)
    return bytes(e)


def _resize(buf: bytearray, s, delta: int) -> None:
    from xi.common.xi_section import set_section_size
    meta = struct.unpack_from("<I", buf, s.start + 4)[0]
    struct.pack_into("<I", buf, s.start + 4, set_section_size(meta, s.size + delta, what=f"section {s.name!r}"))


def put_rect(data: bytes, entry: bytes) -> bytes:
    """``entry`` written over the entry with its id, else added to the zone's home section:
    into a free slot the section already has, or the section grown by one entry."""
    return put_rect_grew(data, entry)[0]


def put_rect_grew(data: bytes, entry: bytes) -> tuple[bytes, bool]:
    """``put_rect``, and whether it grew the section (what undo shrinks back)."""
    rid = entry[0x24:0x28].decode("latin1")
    buf = bytearray(data)
    hit = _find(data, rid)
    if hit:
        _s, b, _i = hit
        buf[b:b + ENTRY] = entry
        return bytes(buf), False
    s, base, n = _home(data)
    offs = struct.unpack_from("<8I", data, s.data_start + 0x10)
    if any(offs[1:]):
        raise ZoneLinesError(f"section {s.name!r} has more than one RID table; xi-tools can't add to it")
    end = s.start + s.size
    slot = base + n * ENTRY
    grew = False
    if slot + ENTRY <= end:
        if any(buf[slot:slot + ENTRY]):
            raise ZoneLinesError(f"section {s.name!r} has unknown bytes after its entries; nothing added")
        buf[slot:slot + ENTRY] = entry
    elif slot == end:
        buf[end:end] = entry
        _resize(buf, s, ENTRY)
        grew = True
    else:
        raise ZoneLinesError(f"section {s.name!r}'s entries run past its end; nothing added")
    struct.pack_into("<I", buf, base - 0x10, n + 1)
    return bytes(buf), grew


def remove_rect(data: bytes, rid: str, shrink: bool = False) -> bytes:
    """``rid`` taken out of its section: the later entries move up, the count drops and the
    freed slot is zeroed; the client reads ``count`` entries, so the section can keep its
    size. ``shrink``: the slot was the one an add grew the section by, so it goes too."""
    hit = _find(data, rid)
    if not hit:
        return data
    s, _b, i = hit
    base, n = next((bb, nn) for ss, bb, nn in _sections(data) if ss.start == s.start)
    buf = bytearray(data)
    tail = buf[base + (i + 1) * ENTRY:base + n * ENTRY]
    buf[base + i * ENTRY:base + (n - 1) * ENTRY] = tail
    last = base + (n - 1) * ENTRY
    buf[last:last + ENTRY] = bytes(ENTRY)
    struct.pack_into("<I", buf, base - 0x10, n - 1)
    if shrink and last + ENTRY == s.start + s.size:
        del buf[last:last + ENTRY]
        _resize(buf, s, -ENTRY)
    return bytes(buf)


def entry_bytes(data: bytes, rid: str) -> bytes | None:
    hit = _find(data, rid)
    return bytes(data[hit[1]:hit[1] + ENTRY]) if hit else None


# ── the server's table ───────────────────────────────────────────────────────

_ROW_RE = re.compile(r"\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*(\d+)\s*\)")


def server_rows() -> dict[int, dict]:
    """The dev server's ``sql/zonelines.sql`` (XI_SERVER_DIR) by key; ``{}`` without one."""
    import xi.xi_config as cfg
    if not cfg.XI_SERVER_DIR:
        return {}
    p = Path(cfg.XI_SERVER_DIR) / "sql" / "zonelines.sql"
    if not p.is_file():
        return {}
    rows = {}
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if "zonelines" not in line or not line.lstrip().upper().startswith("INSERT"):
            continue
        for m in _ROW_RE.finditer(line):
            k, fz, tz, x, y, z, r = m.groups()
            rows[int(k)] = {"from": int(fz), "zone": int(tz), "pos": [float(x), float(y), float(z)], "rot": int(r)}
    return rows


# ── validation ───────────────────────────────────────────────────────────────

def _is_int(v, lo: int = 0, hi: int | None = None) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= lo and (hi is None or v <= hi)


def _is_vec(v, positive: bool = False) -> bool:
    return (isinstance(v, list) and len(v) == 3
            and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
                    and (x > 0 if positive else True) for x in v))


def validate_action(action) -> list[str]:
    """Problems with a ``zone_lines`` action, each naming the field; ``[]`` when valid."""
    if not isinstance(action, dict):
        return ["the action must be an object"]
    errs: list[str] = []
    for k in action:
        if k not in _ACTION_KEYS:
            errs.append(f"action: unknown key {k!r}")
    if action.get("type") != "zone_lines":
        errs.append("type must be 'zone_lines'")
    if not (isinstance(action.get("id"), str) and _ACTION_ID_RE.match(action["id"])):
        errs.append("id must be an action id (^[a-z0-9][a-z0-9_.-]*$)")
    if not _is_int(action.get("zone"), 1, 0xFFF):
        errs.append("zone must be a zone id")
    server = action.get("server", {})
    if not isinstance(server, dict):
        errs.append("server must be an object")
    else:
        for k in server:
            if k not in _SERVER_ACTION_KEYS:
                errs.append(f"server: unknown key {k!r}")
        if "emit" in server and not isinstance(server["emit"], bool):
            errs.append("server.emit must be true or false")
        if "sql" in server and not (isinstance(server["sql"], str) and server["sql"].lower().endswith(".sql")):
            errs.append("server.sql must be a path ending in .sql")
    exits = action.get("exits")
    if not isinstance(exits, list) or not exits:
        errs.append("exits must be a non-empty list")
        return errs
    ids, names = {}, {}
    for i, ex in enumerate(exits):
        at = f"exits[{i}]"
        if not isinstance(ex, dict):
            errs.append(f"{at} must be an object")
            continue
        for k in ex:
            if k not in _EXIT_KEYS:
                errs.append(f"{at}: unknown key {k!r}")
        rid = ex.get("id")
        auto = rid == "auto"
        if auto:
            name = ex.get("name")
            if not (isinstance(name, str) and name):
                errs.append(f"{at}: an auto exit needs a name (its id is kept under it)")
            elif name in names:
                errs.append(f"{at}: exits[{names[name]}] is named {name!r} too")
            else:
                names[name] = i
            for need in ("pos", "to"):
                if need not in ex:
                    errs.append(f"{at}: a new exit needs {need}")
        elif not (isinstance(rid, str) and _ID_RE.match(rid)):
            errs.append(f"{at}.id must be \"auto\" or a zone line id: 'z' and three more characters (z6k0)")
        elif rid in ids:
            errs.append(f"{at}: zone line {rid} is already in exits[{ids[rid]}]")
        else:
            ids[rid] = i
        if "name" in ex and not isinstance(ex["name"], str):
            errs.append(f"{at}.name must be a string")
        if "pos" in ex and not _is_vec(ex["pos"]):
            errs.append(f"{at}.pos must be [x, y, z]")
        if "size" in ex and not _is_vec(ex["size"], positive=True):
            errs.append(f"{at}.size must be [width, height, depth], each above 0")
        if "rot" in ex and not _is_int(ex["rot"], 0, 255):
            errs.append(f"{at}.rot must be 0-255")
        if "marker" in ex and not isinstance(ex["marker"], bool):
            errs.append(f"{at}.marker must be true or false")
        if "note" in ex and not isinstance(ex["note"], str):
            errs.append(f"{at}.note must be a string")
        to = ex.get("to")
        if to is not None:
            if not isinstance(to, dict):
                errs.append(f"{at}.to must be an object: zone, pos, rot")
            else:
                for k in to:
                    if k not in _TO_KEYS:
                        errs.append(f"{at}.to: unknown key {k!r}")
                if not _is_int(to.get("zone"), 0, 0xFFF):
                    errs.append(f"{at}.to.zone must be a zone id (0: the Mog House in this zone)")
                if "pos" in to and not _is_vec(to["pos"]):
                    errs.append(f"{at}.to.pos must be [x, y, z]")
                elif "pos" not in to and to.get("zone") != 0:
                    errs.append(f"{at}.to.pos is where the player arrives: [x, y, z]")
                if "rot" in to and not _is_int(to["rot"], 0, 255):
                    errs.append(f"{at}.to.rot must be 0-255")
        if not auto and not any(k in ex for k in ("pos", "size", "rot", "to")):
            errs.append(f"{at}: the entry changes nothing (give pos, size, rot or to)")
    return errs


# ── the zone's DATs ──────────────────────────────────────────────────────────

def zone_rel(root, zone: int) -> str | None:
    from xi.entity.xi_zone_npcs import _resolve
    from xi.zone.xi_inject import zone_model_file_id
    return _resolve(root, zone_model_file_id(zone))


# ── build / undo ─────────────────────────────────────────────────────────────

def _sql_row(rid: str, zone: int, to: dict, note: str | None) -> list[str]:
    pos = to.get("pos") or [0, 0, 0]
    where = "the Mog House" if to["zone"] == 0 else f"zone {to['zone']}"
    head = f"-- {rid} (zone {zone} -> {where})" + (f": {note}" if note else "")
    return [head, "REPLACE INTO `zonelines` (`zoneline`, `fromzone`, `tozone`, `tox`, `toy`, `toz`, `rotation`) "
                  f"VALUES ({rect_key(rid)}, {zone}, {to['zone']}, {float(pos[0]):.3f}, {float(pos[1]):.3f}, "
                  f"{float(pos[2]):.3f}, {int(to.get('rot', 0))});", ""]


class _Dats:
    """The DATs a build touches, read once, written at the end."""

    def __init__(self, root):
        self.root, self.orig, self.data, self.rels = root, {}, {}, {}

    def get(self, zone: int) -> tuple[str, bytes] | None:
        from xi.dats import xi_stage
        if zone not in self.rels:
            rel = zone_rel(self.root, zone)
            got = xi_stage.read(self.root, rel) if rel else None
            self.rels[zone] = rel if got is not None else None
            if got is not None:
                self.orig[rel] = self.data[rel] = got
        rel = self.rels[zone]
        return (rel, self.data[rel]) if rel else None

    def changed(self) -> list[str]:
        return [r for r in self.data if self.data[r] != self.orig[r]]


def _apply(dats: _Dats, zone: int, rel: str, entry: bytes, records: list, **rec) -> None:
    data = dats.data[rel]
    rid = entry[0x24:0x28].decode("latin1")
    before = entry_bytes(data, rid)
    if before == entry:
        return
    dats.data[rel], grew = put_rect_grew(data, entry)
    records.append({"zone": zone, "dat": rel, "id": rid, "from": before.hex() if before else None,
                    "to": entry.hex(), "created": before is None, **({"grew": True} if grew else {}), **rec})


def build(action: dict, *, root: Path, target: str | None, manifest: dict | None = None,
          sql_path: Path | None = None, project: str = "", dry_run: bool = False) -> dict:
    """Apply ``action``'s exits to the zone DATs in ``root`` as they are and write the proposed
    SQL. An exit whose id the zone has is moved (its box only: the server row too with ``to``);
    a new one goes in with its arrival marker in the destination zone. The build result's
    ``records`` is what gets recorded for this root."""
    from xi.database import xi_build as DB
    from xi.dats import xi_stage
    errs = validate_action(action)
    if errs:
        raise ZoneLinesError("; ".join(errs))
    zone = action["zone"]
    dats = _Dats(root)
    if dats.get(zone) is None:
        raise ZoneLinesError(f"zone {zone} has no zone DAT in this install")
    prev = (((action.get("result") or {}).get("roots") or {}).get(target)) or []
    kept = {e["name_key"]: e["id"] for e in prev if e.get("name_key")}
    rows = server_rows()
    warnings: list[str] = []
    records: list[dict] = []
    sql_lines: list[str] = []
    claimed: set[str] = {key_name(k) for k in rows}

    def taken_in(z: int) -> set[str]:
        got = dats.get(z)
        return claimed | ({r["id"] for r in read_rects(got[1])} if got else set())

    def keep(key: str, z: int) -> str | None:
        """The id an earlier build took under ``key`` in zone ``z``, while it is still that
        build's: its entry as the build left it, or gone with only this zone's server row left."""
        rid = kept.get(key)
        if rid is None:
            return None
        got = dats.get(z)
        cur = entry_bytes(got[1], rid) if got else None
        if cur is not None:
            return rid if any(e.get("name_key") == key and e["id"] == rid and e["to"] == cur.hex()
                              for e in prev) else None
        row = rows.get(rect_key(rid))
        return rid if rid not in claimed or (row and row["from"] == zone) else None

    def move_marker(old_dest: str | None, to: dict) -> None:
        """A moved exit's ``to``: its arrival marker in the destination zone goes there too."""
        got = dats.get(to["zone"]) if to["zone"] else None
        cur = entry_bytes(got[1], old_dest) if got and old_dest else None
        if cur is None or _decode(cur, 0)["arrow"] != 1:
            return
        e = bytearray(cur)
        struct.pack_into("<3f", e, 0x00, *map(float, to["pos"]))
        struct.pack_into("<f", e, 0x10, rot_to_ry(to.get("rot", 0)))
        _apply(dats, to["zone"], got[0], bytes(e), records, role="marker")

    for i, ex in enumerate(action["exits"]):
        try:
            rel, data = dats.get(zone)
            auto = ex["id"] == "auto"
            rid = ex["id"]
            if auto:
                rid = keep(ex["name"], zone) or free_id(zone, taken_in(zone))
            claimed.add(rid)
            cur = entry_bytes(data, rid)
            to = ex.get("to")
            note = ex.get("note")
            if cur is not None:
                old = _decode(cur, 0)
                if old["kind"] != "z" or not old["dest"]:
                    raise ZoneLinesError(f"{rid} in zone {zone} is not a zone line's trigger")
                e = bytearray(cur)
                struct.pack_into("<3f", e, 0x00, *map(float, ex.get("pos", old["pos"])))
                struct.pack_into("<f", e, 0x10, rot_to_ry(ex["rot"]) if "rot" in ex else old["ry"])
                struct.pack_into("<3f", e, 0x18, *map(float, ex.get("size", old["size"])))
                _apply(dats, zone, rel, bytes(e), records, role="exit",
                       **({"name_key": ex["name"]} if auto else {}))
                if to and ex.get("marker", True):
                    move_marker(old["dest"], to)
            else:
                if "pos" not in ex or not to:
                    raise ZoneLinesError(f"zone {zone} has no zone line {rid}; a new one needs pos and to")
                mh = to["zone"] == 0
                mzone = zone if mh else to["zone"]
                mkey = f"{ex.get('name') or rid}>marker"
                mid = keep(mkey, mzone) or free_id(mzone, taken_in(mzone) | {rid})
                claimed.add(mid)
                zone_no = MOG_HOUSE_ZONE_NO if mh else zone
                trigger = encode_rect(rid, mid, ex["pos"], ex.get("rot", 0), ex.get("size", DEFAULT_SIZE), zone_no, 0)
                _apply(dats, zone, rel, trigger, records, role="exit",
                       **({"name_key": ex["name"]} if auto else {}))
                if ex.get("marker", True) and not mh:
                    dest = dats.get(mzone)
                    if dest is None:
                        warnings.append(f"{rid}: zone {mzone} has no zone DAT in this install, so its arrival "
                                        f"marker {mid} is left out (the server places the player either way)")
                    else:
                        marker = encode_rect(mid, None, to["pos"], to.get("rot", 0), MARKER_SIZE, mzone, 1)
                        _apply(dats, mzone, dest[0], marker, records, role="marker", name_key=mkey)
                if rid[1:3] != zone_code(zone) and not auto:
                    warnings.append(f"{rid}: retail ids in zone {zone} start z{zone_code(zone)}")
            if to:
                sql_lines += _sql_row(rid, zone, to, note)
                known = rows.get(rect_key(rid))
                if known and known["from"] != zone:
                    warnings.append(f"{rid}: the server's zonelines has it from zone {known['from']}; "
                                    "the proposed row moves it here")
        except ZoneLinesError as e:
            raise ZoneLinesError(f"exits[{i}]: {e}") from None
    sql = ""
    if sql_lines and (action.get("server") or {}).get("emit", True):
        sql = ("-- The map server reads zonelines when it starts: restart it after running this.\n"
               + "\n".join(sql_lines).rstrip() + "\n")
    written = []
    changed = dats.changed()
    for rel in changed:
        out = xi_stage.write(root, rel, dats.data[rel], dry_run)
        if out is not None:
            written.append(str(out))
    warnings += [f"the pivot folder has its own {r}, which the client loads instead of this one — "
                 "build with --pivot to change what players see"
                 for r in DB._pivot_shadow(Path(root), target, changed)]
    if sql and sql_path is not None and not dry_run:
        DB.write_sql_section(sql_path, action["id"], sql, project)
    return {"id": action["id"], "type": "zone_lines", "zone": zone, "target": target, "records": records,
            "files": changed, "written": written, "warnings": warnings,
            "sql": sql or None, "server": str(sql_path) if sql and sql_path is not None else None}


def _restore(data: bytes, entry: dict, warnings: list) -> bytes:
    cur = entry_bytes(data, entry["id"])
    if cur is None or cur.hex() != entry["to"]:
        warnings.append(f"zone line {entry['id']} ({entry['dat']}) changed since the last build; left as it is")
        return data
    if entry.get("created"):
        return remove_rect(data, entry["id"], shrink=bool(entry.get("grew")))
    return put_rect(data, bytes.fromhex(entry["from"]))


def undo(action: dict, root: Path, target: str, dry_run: bool = False) -> tuple[int, list[str]]:
    """Put the zone DATs back as they were before ``action``; ``(records, warnings)``."""
    from xi.dats import xi_stage
    entries = (((action.get("result") or {}).get("roots") or {}).get(target)) or []
    warnings: list[str] = []
    datas: dict[str, bytes] = {}
    for entry in reversed(entries):
        rel = entry["dat"]
        if rel not in datas:
            got = xi_stage.read(root, rel)
            if got is None:
                warnings.append(f"{rel} is gone; nothing to put back")
                continue
            datas[rel] = got
        datas[rel] = _restore(datas[rel], entry, warnings)
    for rel, data in datas.items():
        if data != xi_stage.read(root, rel):
            xi_stage.write(root, rel, data, dry_run)
    return len(entries), warnings


# ── xi zone lines ────────────────────────────────────────────────────────────

def describe(data: bytes, zone: int | None = None, everything: bool = False) -> list[dict]:
    """The DAT's zone lines (``everything``: every RID entry), each with the server row its id
    has in XI_SERVER_DIR's zonelines.sql (``server``: null without one)."""
    rows = server_rows()
    out = []
    for r in read_rects(data):
        if not everything and r["kind"] != "z":
            continue
        row = rows.get(rect_key(r["id"])) if len(r["id"]) == 4 else None
        role = r["kind"] if r["kind"] != "z" else ("exit" if r["dest"] else "marker")
        out.append({**r, "role": role, "key": rect_key(r["id"]) if len(r["id"]) == 4 else None,
                    "server": ({"zone": row["zone"], "pos": row["pos"], "rot": row["rot"]}
                               if row and (zone is None or row["from"] == zone) else None)})
    return out


def _zone_dat(arg: str) -> tuple[Path, int | None]:
    """A zone id (``236``) or a zone DAT (``ROM/1/36``) -> its path and zone id when known."""
    import xi.xi_config as cfg
    from xi.entity.mesh.xi_export import resolve_dat_path
    if arg.isdigit():
        zone = int(arg)
        rel = zone_rel(Path(cfg.require_ffxi_dir()), zone)
        if not rel:
            raise click.ClickException(f"zone {zone} has no zone DAT in this install")
        return Path(cfg.FFXI_DIR) / Path(*rel.split("/")), zone
    try:
        dat = Path(resolve_dat_path(arg))
    except (FileNotFoundError, ValueError) as exc:
        raise click.ClickException(str(exc)) from None
    from xi.zone.xi_list import get_zone_entries
    norm = dat.as_posix().lower()
    zone = next((e["id"] for e in get_zone_entries(path_prefix="")
                 if norm.endswith("/" + e["path"].lower())), None)
    return dat, zone


@click.command("lines")
@click.argument("zone_arg", metavar="ZONE")
@click.option("--all", "everything", is_flag=True,
              help="Every entry of the zone's 0x36 section: sub-areas, doors, lifts, fishing spots too.")
@click.option("--json", "as_json", is_flag=True, help="Print them as JSON (schema/zone_lines_list.json).")
def cmd(zone_arg, everything, as_json):
    """List a zone's zone lines: each trigger box, its arrival markers, and where the server
    sends each one (XI_SERVER_DIR's sql/zonelines.sql).

    ZONE is a zone id or its DAT. To move one or add one, use a zone_lines action of
    `xi dats` (docs/zone/lines.md).

    \b
    Examples:
      xi zone lines 236
      xi zone lines ROM/1/36 --json
      xi zone lines 245 --all
    """
    import xi.xi_config as cfg
    dat, zone = _zone_dat(zone_arg)
    data = Path(cfg.read_path_for(dat)).read_bytes()
    rects = describe(data, zone, everything)
    if as_json:
        click.echo(json.dumps({"schema": LIST_SCHEMA, "zone": zone, "dat": dat.as_posix(), "lines": rects},
                              indent=2))
        return
    if not rects:
        click.echo("no zone lines in this DAT" if not everything else "no 0x36 entries in this DAT")
        return
    head = f"zone {zone}: " if zone is not None else ""
    click.echo(f"{head}{dat.as_posix()}")
    for r in rects:
        box = (f"at {r['pos'][0]:.2f} {r['pos'][1]:.2f} {r['pos'][2]:.2f}  size {r['size'][0]:g}x{r['size'][1]:g}"
               f"x{r['size'][2]:g}  rot {r['rot']}")
        if r["role"] == "exit":
            srv = r["server"]
            if srv:
                where = "the Mog House" if srv["zone"] == 0 else f"zone {srv['zone']}"
                goes = (f"-> {where} at {srv['pos'][0]:.2f} {srv['pos'][1]:.2f} {srv['pos'][2]:.2f} "
                        f"rot {srv['rot']}")
            else:
                goes = click.style("-> no server row" + ("" if cfg.XI_SERVER_DIR else " (XI_SERVER_DIR unset)"),
                                   fg="yellow")
            click.echo(f"  {r['id']}  exit    {box}  arrives at {r['dest']}  {goes}")
        else:
            click.echo(f"  {r['id']}  {r['role']:<6}  {box}  [{r['section']}]")
