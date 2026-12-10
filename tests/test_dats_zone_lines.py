"""The ``zone_lines`` action of ``xi dats`` and ``xi zone lines`` (xi.zone.xi_lines): a zone's
exits moved and added in its 0x36 ZoneInteraction section, with their arrival markers in the
zones they lead to and the zonelines rows as proposed SQL — on a synthetic game folder whose
FTABLE registers Port Bastok's and North Gustaberg's zone DATs."""
import json
import math
import struct
from pathlib import Path

import pytest
from click.testing import CliRunner

from _minischema import errors, load
from xi.zone import xi_lines as ZL

BASTOK, GUSTA = 236, 106
BASTOK_DAT, GUSTA_DAT = "ROM/1/36.DAT", "ROM/0/123.DAT"        # file ids 336 / 206


def section(name: bytes, type_code: int, payload: bytes) -> bytes:
    payload += bytes(-len(payload) % 16)
    meta = (((16 + len(payload)) // 16) << 7) | type_code
    return name + struct.pack("<I", meta) + bytes(8) + payload


def rid_section(name: bytes, entries: list[bytes]) -> bytes:
    head = b"RID\0" + struct.pack("<I", 6) + bytes(8) + struct.pack("<8I", 0x30, 0, 0, 0, 0, 0, 0, 0)
    return section(name, 0x36, head + struct.pack("<4I", len(entries), 0, 0, 0) + b"".join(entries))


def zone_dat(root_name: bytes, entries: list[bytes]) -> bytes:
    door = ZL.encode_rect("_6k0", None, [1, 2, 3], 0, [1, 1, 1], 0, 0)
    return (rid_section(b"edoo", [door])                     # a door's own small section, as retail has
            + rid_section(root_name, entries)
            + section(b"next", 0x20, b"after the zone lines"))


def bastok() -> bytes:
    return zone_dat(b"t_ba", [
        ZL.encode_rect("z6k1", None, [142.0, 4.97, -2.01], 96, [1, 5, 5], BASTOK, 1),
        ZL.encode_rect("z6k0", "z2y1", [150.3, 5.93, 6.33], 32, [24, 6, 8], BASTOK, 0),
    ])


def gusta() -> bytes:
    return zone_dat(b"f_gu", [
        ZL.encode_rect("z2y0", "z6k1", [660.05, -3.09, 302.73], 0, [10, 10, 2], GUSTA, 0),
        ZL.encode_rect("z2y1", None, [660.0, -2.48, 306.24], 192, [1, 6, 5], GUSTA, 1),
    ])


def write(root: Path, rel: str, data: bytes) -> None:
    p = root / Path(*rel.split("/"))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


@pytest.fixture
def game(tmp_path: Path, monkeypatch):
    import xi.ftable.xi_core as fc
    import xi.ftable.xi_expand as xe
    import xi.xi_config as cfg
    root = tmp_path / "game"
    ft, vt = bytearray(2 * 7000), bytearray(7000)
    for fid, (sub, idx) in {336: (1, 36), 206: (0, 123)}.items():
        struct.pack_into("<H", ft, fid * 2, (sub << 7) | idx)
        vt[fid] = 1
    write(root, "FTABLE.DAT", bytes(ft))
    write(root, "VTABLE.DAT", bytes(vt))
    write(root, BASTOK_DAT, bastok())
    write(root, GUSTA_DAT, gusta())
    server = tmp_path / "server"
    (server / "sql").mkdir(parents=True)
    (server / "sql" / "zonelines.sql").write_text(
        "INSERT INTO `zonelines` VALUES (812332666,236,106,660.000,-2.478,306.236,190);\n"
        "INSERT INTO `zonelines` VALUES (845887098,999,1,0.000,0.000,0.000,0);\n",      # z6k2: taken elsewhere
        encoding="utf-8")
    for mod in (cfg, fc, xe):
        monkeypatch.setattr(mod, "FFXI_DIR", str(root), raising=False)
    monkeypatch.setattr(cfg, "FFXI_PIVOT_DIR", None, raising=False)
    monkeypatch.setattr(cfg, "XI_SERVER_DIR", str(server))
    monkeypatch.setattr(xe, "FFXI_PIVOT_DIR", "")
    fc.forget_tables()
    monkeypatch.chdir(tmp_path)
    return root


def dat(root: Path, rel: str) -> bytes:
    return (root / Path(*rel.split("/"))).read_bytes()


def rects(root: Path, rel: str) -> dict:
    return {r["id"]: r for r in ZL.read_rects(dat(root, rel))}


def prepare(data, project="bastok", *extra):
    from xi.dats.xi_dats import group
    src = Path("lines.json")
    src.write_text(json.dumps(data), encoding="utf-8")
    r = CliRunner().invoke(group, ["prepare", str(src), "--project", project, *extra], catch_exceptions=False)
    assert r.exit_code == 0, r.output


def build(project="bastok", *extra):
    from xi.dats.xi_dats import group
    return CliRunner().invoke(group, ["build", project, *extra], catch_exceptions=False)


def undo(project="bastok"):
    from xi.dats.xi_dats import group
    r = CliRunner().invoke(group, ["undo", project, "--yes"], catch_exceptions=False)
    assert r.exit_code == 0, r.output


def action(project="bastok") -> dict:
    from xi.dats.xi_dats import _read_manifest
    return _read_manifest(Path(f"projects/{project}.json"))["actions"][0]


AIRSHIP = {"id": "auto", "name": "to_gusta", "pos": [20.0, 7.5, -40.0], "size": [6, 6, 2], "rot": 64,
           "to": {"zone": GUSTA, "pos": [100.0, -1.0, 50.0], "rot": 128}, "note": "a second way out"}


def test_schema_examples_and_package_entry():
    schema = load("zone_lines.json")
    for example in schema["examples"]:
        assert ZL.validate_action(example) == [] and errors(schema, example) == []
    assert "zone_lines.json" in [e.get("$ref") for e in load("package.json")["$defs"]["entry"]["oneOf"]]
    listing = load("zone_lines_list.json")
    for example in listing["examples"]:
        assert errors(listing, example) == []


def test_ids_are_the_u32_the_client_sends():
    assert ZL.rect_key("z6k0") == 812332666 and ZL.key_name(812332666) == "z6k0"
    assert ZL.rect_key("zmrq") == 1903324538          # the server's hard-coded Mog House exit
    assert ZL.zone_code(236) == "6k" and ZL.zone_code(106) == "2y" and ZL.zone_code(400) == "b4"
    assert ZL.free_id(236, {"z6k0", "z6k1"}) == "z6k2"
    assert ZL.ry_to_rot(ZL.rot_to_ry(97)) == 97 and math.isclose(ZL.rot_to_ry(64), math.pi / 2)


def test_validator_names_the_field():
    errs = "\n".join(ZL.validate_action({"id": "zone_lines.x", "type": "zone_lines", "zone": BASTOK, "exits": [
        {"id": "auto", "pos": [1, 2, 3]},
        {"id": "y6k0", "pos": [1, 2, 3]},
        {"id": "z6k0"},
        {"id": "z6k9", "pos": [1, 2], "size": [1, 0, 1], "rot": 300},
        {"id": "z6ka", "to": {"zone": GUSTA}},
        {"id": "z6kb", "to": {"zone": 0, "rot": 0}},
    ]}))
    assert "exits[0]: an auto exit needs a name" in errs and "exits[0]: a new exit needs to" in errs
    assert "exits[1].id must be \"auto\" or a zone line id" in errs
    assert "exits[2]: the entry changes nothing" in errs
    assert "exits[3].pos must be [x, y, z]" in errs and "exits[3].size must be" in errs and "exits[3].rot" in errs
    assert "exits[4].to.pos is where the player arrives" in errs
    assert "exits[5]" not in errs                          # the Mog House needs no arrival point


def test_list_command_and_its_schema(game):
    from xi.xi_cli import cli
    r = CliRunner().invoke(cli, ["zone", "lines", str(BASTOK), "--json"], catch_exceptions=False)
    assert r.exit_code == 0, r.output
    out = json.loads(r.output)
    assert errors(load("zone_lines_list.json"), out) == []
    lines = {x["id"]: x for x in out["lines"]}
    assert set(lines) == {"z6k0", "z6k1"}
    assert lines["z6k0"]["role"] == "exit" and lines["z6k0"]["dest"] == "z2y1"
    assert lines["z6k0"]["server"] == {"zone": GUSTA, "pos": [660.0, -2.478, 306.236], "rot": 190}
    assert lines["z6k1"]["role"] == "marker" and lines["z6k1"]["server"] is None
    r = CliRunner().invoke(cli, ["zone", "lines", str(BASTOK), "--all"], catch_exceptions=False)
    assert r.exit_code == 0 and "_6k0" in r.output and "-> zone 106 at 660.00 -2.48 306.24 rot 190" in r.output


def test_add_auto_then_rebuild_and_undo(game):
    before_b, before_g = dat(game, BASTOK_DAT), dat(game, GUSTA_DAT)
    prepare({"zone": BASTOK, "exits": [AIRSHIP]})
    r = build()
    assert r.exit_code == 0, r.output
    got = rects(game, BASTOK_DAT)
    assert "z6k2" not in got                           # the server's table has z6k2 from another zone
    new = got["z6k3"]
    assert new["dest"] == "z2y2" and new["pos"] == [20.0, 7.5, -40.0] and new["size"] == [6.0, 6.0, 2.0]
    assert new["rot"] == 64 and new["zone_no"] == BASTOK and new["arrow"] == 0 and new["section"] == "t_ba"
    marker = rects(game, GUSTA_DAT)["z2y2"]
    assert marker["dest"] is None and marker["arrow"] == 1 and marker["pos"] == [100.0, -1.0, 50.0]
    assert marker["rot"] == 128 and marker["zone_no"] == GUSTA and marker["section"] == "f_gu"
    # the root section grew by one entry; the section after it is intact
    from xi.entity.anim.xi_export import parse_sections
    secs = {s.name: s for s in parse_sections(dat(game, BASTOK_DAT))}
    assert secs["t_ba"].size == len(rid_section(b"t_ba", [b""] * 0)) + 3 * ZL.ENTRY
    nxt = secs["next"]
    assert dat(game, BASTOK_DAT)[nxt.data_start:nxt.data_start + 20] == b"after the zone lines"
    sql = Path("projects/bastok.sql").read_text(encoding="utf-8")
    assert ("REPLACE INTO `zonelines` (`zoneline`, `fromzone`, `tozone`, `tox`, `toy`, `toz`, `rotation`) "
            f"VALUES ({ZL.rect_key('z6k3')}, 236, 106, 100.000, -1.000, 50.000, 128);") in sql
    assert "-- z6k3 (zone 236 -> zone 106): a second way out" in sql and "restart it" in sql
    recs = action()["result"]["roots"]["dir"]
    assert {(e["id"], e["role"], e["created"]) for e in recs} == {("z6k3", "exit", True), ("z2y2", "marker", True)}

    after_b, after_g = dat(game, BASTOK_DAT), dat(game, GUSTA_DAT)
    assert build().exit_code == 0                      # a rebuild keeps z6k3 / z2y2
    assert dat(game, BASTOK_DAT) == after_b and dat(game, GUSTA_DAT) == after_g

    undo()
    assert dat(game, BASTOK_DAT) == before_b and dat(game, GUSTA_DAT) == before_g
    assert not Path("projects/bastok.sql").exists()


def test_move_a_retail_exit_and_its_marker(game):
    before_b, before_g = dat(game, BASTOK_DAT), dat(game, GUSTA_DAT)
    prepare({"zone": BASTOK, "exits": [{"id": "z6k0", "pos": [150.3, 5.93, 2.0], "rot": 0,
                                        "to": {"zone": GUSTA, "pos": [661.0, -2.5, 300.0], "rot": 64}}]})
    r = build()
    assert r.exit_code == 0, r.output
    exit_ = rects(game, BASTOK_DAT)["z6k0"]
    assert exit_["pos"] == [150.3, 5.93, 2.0] and exit_["rot"] == 0
    assert exit_["size"] == [24.0, 6.0, 8.0] and exit_["dest"] == "z2y1"       # the rest is kept
    marker = rects(game, GUSTA_DAT)["z2y1"]
    assert marker["pos"] == [661.0, -2.5, 300.0] and marker["rot"] == 64 and marker["size"] == [1.0, 6.0, 5.0]
    sql = Path("projects/bastok.sql").read_text(encoding="utf-8")
    assert "VALUES (812332666, 236, 106, 661.000, -2.500, 300.000, 64);" in sql
    undo()
    assert dat(game, BASTOK_DAT) == before_b and dat(game, GUSTA_DAT) == before_g


def test_mog_house_door_and_a_zone_with_no_dat(game):
    prepare({"zone": BASTOK, "exits": [
        {"id": "auto", "name": "mh", "pos": [1, 2, 3], "to": {"zone": 0}},
        {"id": "auto", "name": "markets", "pos": [4, 5, 6], "to": {"zone": 235, "pos": [7, 8, 9]}},
    ]})
    r = build()
    assert r.exit_code == 0, r.output
    got = rects(game, BASTOK_DAT)
    mh, markets = got["z6k3"], got["z6k5"]
    assert mh["zone_no"] == ZL.MOG_HOUSE_ZONE_NO and mh["dest"] == "z6k4" and "z6k4" not in got
    assert markets["dest"] == "z6j0" and markets["size"] == ZL.DEFAULT_SIZE
    assert "zone 235 has no zone DAT in this install, so its arrival marker z6j0 is left out" in r.output
    sql = Path("projects/bastok.sql").read_text(encoding="utf-8")
    assert f"VALUES ({ZL.rect_key('z6k3')}, 236, 0, 0.000, 0.000, 0.000, 0);" in sql
    assert "-- z6k3 (zone 236 -> the Mog House)" in sql


def test_reset_leaves_the_zone_dat_and_undo_still_restores(game):
    before = dat(game, BASTOK_DAT)
    prepare({"zone": BASTOK, "exits": [AIRSHIP]})
    assert build().exit_code == 0
    after = dat(game, BASTOK_DAT)
    r = build("bastok", "--reset")
    assert r.exit_code == 0, r.output
    assert dat(game, BASTOK_DAT) == after
    assert {e["id"] for e in action()["result"]["roots"]["dir"]} == {"z6k3", "z2y2"}
    undo()
    assert dat(game, BASTOK_DAT) == before


def test_prepare_list_merge_and_dry_run(game):
    before = dat(game, BASTOK_DAT)
    prepare([AIRSHIP], "bastok", "--type", "zone_lines", "--zone", str(BASTOK))
    moved = dict(AIRSHIP, pos=[21.0, 7.5, -40.0])
    prepare({"zone": BASTOK, "exits": [moved, {"id": "z6k0", "size": [30, 6, 8]}]},
            "bastok", "--id", action()["id"], "--merge")
    a = action()
    assert [x.get("name") or x["id"] for x in a["exits"]] == ["to_gusta", "z6k0"]
    assert a["exits"][0]["pos"] == [21.0, 7.5, -40.0]
    r = build("bastok", "--dry-run")
    assert r.exit_code == 0, r.output
    assert dat(game, BASTOK_DAT) == before and "zone 236" in r.output
    r = build()
    assert r.exit_code == 0, r.output
    assert rects(game, BASTOK_DAT)["z6k0"]["size"] == [30.0, 6.0, 8.0]


@pytest.mark.parametrize("ex, says", [
    ({"id": "z6kz", "pos": [1, 2, 3]}, "zone 236 has no zone line z6kz; a new one needs pos and to"),
    ({"id": "z6k1", "pos": [1, 2, 3]}, "z6k1 in zone 236 is not a zone line's trigger"),
])
def test_build_errors_name_the_exit(game, ex, says):
    prepare({"zone": BASTOK, "exits": [ex]})
    r = build()
    assert r.exit_code != 0 and says in r.output and "exits[0]" in r.output


def test_grow_then_remove_is_byte_exact():
    data = bastok()
    entry = ZL.encode_rect("z6kq", "z2yq", [0, 0, 0], 0, ZL.DEFAULT_SIZE, BASTOK, 0)
    grown, grew = ZL.put_rect_grew(data, entry)
    assert grew and len(grown) == len(data) + ZL.ENTRY
    assert ZL.remove_rect(grown, "z6kq", shrink=True) == data
    kept = ZL.remove_rect(grown, "z6kq")               # without shrink the slot stays, zeroed
    assert len(kept) == len(grown) and ZL.put_rect_grew(kept, entry) == (grown, False)
