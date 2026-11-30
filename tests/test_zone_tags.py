"""``xi zone tags`` (xi.zone.xi_tags): the tag section on synthetic DATs, what it refuses, and,
with FFXI_DIR, scratch copies of a retail zone: the bytes the client reads stay the same, and a
publish that adds sections keeps them inside the root with the tags still last."""
import json
import struct

import pytest
from click.testing import CliRunner

from _minischema import errors, load
from xi.entity.anim.xi_export import parse_sections
from xi.zone import xi_tags as T


def _sec(type_code: int, body: bytes = b"") -> bytes:
    body = body + bytes(-(16 + len(body)) % 16)
    return b"sec " + struct.pack("<I", type_code | (((16 + len(body)) // 16) << 7)) + bytes(8) + body


ZONE = _sec(0x01) + _sec(0x01) + _sec(0x20, bytes(40)) + _sec(0x00) + _sec(0x2E, bytes(64)) + _sec(0x00)
MIRROR = {"xi_mirror": {"tags": ["mirror"], "props": {"reflect": 0.9}}}


def client_walk(data: bytes) -> list:
    """(start, type) of every section the retail loader reaches: 0x10073240 stops at the 0x00
    that closes the root directory."""
    out, pos, depth = [], 0, 0
    while True:
        info = struct.unpack_from("<I", data, pos + 4)[0]
        out.append((pos, info & 0x7F))
        if info & 0x7F == 1:
            depth += 1
        elif info & 0x7F == 0:
            depth -= 1
            if depth <= 0:
                return out
        pos += (info >> 7 & 0x7FFFF) * 16


def test_roundtrip_is_out_of_the_clients_reach():
    out = T.with_tags(ZONE, MIRROR)
    assert out[:len(ZONE)] == ZONE and len(out) % 16 == 0
    assert T.read_tags(out) == MIRROR
    assert client_walk(out) == client_walk(ZONE)
    last = parse_sections(out)[-1]
    assert (last.start, last.type_code, last.start + last.size) == (len(ZONE), 0x0D, len(out))


def test_replace_remove_split():
    out = T.with_tags(T.with_tags(ZONE, MIRROR), {"glass": ["glass"]})
    assert T.read_tags(out) == {"glass": {"tags": ["glass"]}}
    assert sum(s.type_code == T.TAG_TYPE for s in parse_sections(out)) == 1
    assert T.split_tags(out) == (ZONE, {"glass": {"tags": ["glass"]}})
    assert T.with_tags(out, {}) == ZONE
    assert T.with_tags(ZONE, {}) == ZONE and T.read_tags(ZONE) == {}


def test_another_0x0d_section_is_left_alone():
    z = ZONE + _sec(0x0D, b"something else entirely")
    out = T.with_tags(z, MIRROR)
    assert out[:len(z)] == z and T.strip_tags(out) == z


def test_refuses_where_the_client_or_a_reader_would_trip():
    with pytest.raises(T.TagError, match="never closed"):
        T.with_tags(_sec(0x01) + _sec(0x20, bytes(16)), MIRROR)
    with pytest.raises(T.TagError, match="not at the end of the file"):
        T.with_tags(ZONE + b"tail", MIRROR)
    with pytest.raises(T.TagError, match="not at the end of the file"):
        T.with_tags(ZONE + bytes(16) + ZONE, MIRROR)      # a zero-size section ends every walk
    with pytest.raises(T.TagError, match="the limit is"):
        T.with_tags(ZONE, {f"m{i}": {"props": {"t": "x" * 120}} for i in range(3000)})


def test_damaged_section_is_reported_and_still_strippable():
    out = bytearray(T.with_tags(ZONE, MIRROR))
    out[len(ZONE) + 0x10 + T.TAG_HEADER] = ord("!")
    with pytest.raises(T.TagError, match="isn't valid JSON"):
        T.read_tags(out)
    assert T.strip_tags(out) == ZONE
    struct.pack_into("<I", out, len(ZONE) + 0x10 + 8, 0x7FFFFFFF)
    with pytest.raises(T.TagError, match="has room for"):
        T.read_tags(out)


@pytest.mark.parametrize("bad", [
    {"": ["mirror"]}, {"a_name_too_long_x": ["mirror"]}, {"m": ["two words"]}, {"m": "mirror"},
    {"m": {"tag": ["mirror"]}}, {"m": {"props": {"a": [1]}}}, {"m": {"props": {"a": float("nan")}}},
    {"m": {"props": {"a": "x,y"}}}, ["m"],
])
def test_bad_tags(bad):
    with pytest.raises(T.TagError):
        T.clean_tags(bad)


def test_text_form():
    rec = T.parse_tag_text(" Mirror, reflect=0.9, steps=4, tint=true , mirror, kind=old glass")
    assert rec == {"tags": ["mirror"], "props": {"reflect": 0.9, "steps": 4, "tint": True, "kind": "old glass"}}
    assert T.parse_tag_text(T.format_record(rec)) == rec
    assert T.parse_tag_text(" , ") == {}


def test_schema_examples():
    schema = load("zone_tags.json")
    for ex in schema["examples"]:
        assert errors(schema, ex) == []
        assert T.clean_tags(ex["meshes"]) == ex["meshes"]


# ── against the install (scratch copies only) ───────────────────────────────

@pytest.fixture
def zone_copy(root, tmp_path):
    """Lower Jeuno's pristine model in a scratch folder."""
    src = root / "ROM" / "1" / "41.DAT"
    base = src.with_name(src.name + ".base")
    src = base if base.is_file() else src
    if not src.is_file():
        pytest.skip("ROM/1/41 not in this install")
    dat = tmp_path / "41.DAT"
    dat.write_bytes(src.read_bytes())
    return dat


@pytest.fixture
def keys(root):
    from xi.zone.xi_decrypt import load_key_tables
    return load_key_tables(root / "FFXiMain.dll")


def test_command_on_a_retail_zone(root, zone_copy, keys, monkeypatch):
    import xi.xi_config as cfg
    from xi.zone.xi_tags import cmd
    monkeypatch.setattr(cfg, "FFXI_DIR", root)      # an earlier test may have left its own here
    before = zone_copy.read_bytes()
    mesh = sorted(T.mesh_names(before, *keys))[0]

    def run(*args):
        return CliRunner().invoke(cmd, [str(zone_copy), *args])

    r = run("--set", f"{mesh}=mirror, reflect=0.9", "--dry-run")
    assert r.exit_code == 0, r.output
    assert "Dry run" in r.output and zone_copy.read_bytes() == before
    r = run("--set", "no_such_mesh=mirror")
    assert r.exit_code != 0 and "no mesh 'no_such_mesh'" in r.output and zone_copy.read_bytes() == before

    r = run("--set", f"{mesh}=mirror, reflect=0.9")
    assert r.exit_code == 0, r.output
    after = zone_copy.read_bytes()
    assert after[:len(before)] == before and client_walk(after) == client_walk(before)
    assert zone_copy.with_name("41.DAT.base").read_bytes() == before
    doc = json.loads(run("--json").output)
    assert errors(load("zone_tags.json"), doc) == []
    assert doc["meshes"] == {mesh: {"tags": ["mirror"], "props": {"reflect": 0.9}}}
    assert run("--clear").exit_code == 0 and zone_copy.read_bytes() == before


def test_publish_keeps_tags_last(root, zone_copy, keys):
    """A publish onto a tagged DAT that splices a mesh in from another zone: the new sections land
    inside the root (the client must reach them), the tags stay, and only meshes it has are kept."""
    from xi.zone.xi_apply_changes import apply_changes_data
    from xi.zone.xi_check import check_zone
    before = zone_copy.read_bytes()
    names = T.mesh_names(before, *keys)
    mesh = sorted(names)[0]

    r = apply_changes_data(zone_copy, {"meshTags": {mesh: {"tags": ["mirror"]}, "gone": ["wet"]}})
    assert r["meshTags"] == {"tagged": 1, "missing": ["gone"]}
    assert zone_copy.read_bytes() == T.with_tags(before, {mesh: ["mirror"]})

    donor_rel = "ROM/0/108.DAT"
    donor = root / donor_rel
    if not donor.is_file():
        pytest.skip(f"{donor_rel} not in this install")
    other = sorted(T.mesh_names(donor.read_bytes(), *keys) - names)[0]
    add = {"op": "add", "name": other, "sourceZone": donor_rel,
           "pos": [0, 0, 0], "rot": [0, 0, 0], "scale": [1, 1, 1]}
    apply_changes_data(zone_copy, {"placements": [add]})          # no meshTags: the DAT's own stay
    data = zone_copy.read_bytes()
    assert T.read_tags(data) == {mesh: {"tags": ["mirror"]}}
    assert parse_sections(data)[-1].type_code == T.TAG_TYPE
    root_end = client_walk(data)[-1][0] + 16
    reachable = T.mesh_names(data[:root_end], *keys)
    assert reachable == T.mesh_names(data, *keys) and len(reachable) == len(names) + 1
    assert check_zone(data, *keys)["problems"] == []

    apply_changes_data(zone_copy, {"meshTags": {}})
    assert T.read_tags(zone_copy.read_bytes()) == {}
    untagged = zone_copy.read_bytes()
    with pytest.raises(T.TagError):
        apply_changes_data(zone_copy, {"meshTags": {mesh: ["two words"]}})
    assert zone_copy.read_bytes() == untagged
