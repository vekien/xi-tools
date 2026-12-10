"""``xi zone weather`` (xi.zone.xi_weather): a zone takes another zone's ``weat`` subtree, on
synthetic DATs in a temp game folder: an indoor zone with two flagged environments, an
outdoor donor with a sky mesh and the sections a copy must leave out, and a zone with no
weather at all. The rotation copy runs against the fake DB of the server tests."""
import struct

import pytest
from click.testing import CliRunner

from _fakedb import FakeConn
from xi.entity.anim.xi_export import parse_sections
from xi.zone import xi_weather as W


def _sec(name: str, type_code: int, body: bytes = b"") -> bytes:
    body = body + bytes(-(16 + len(body)) % 16)
    return (name.encode("ascii").ljust(4, b"\x00")
            + struct.pack("<I", type_code | (((16 + len(body)) // 16) << 7)) + bytes(8) + body)


def _dir(name: str, *children: bytes) -> bytes:
    return _sec(name, 0x01) + b"".join(children) + _sec("end", 0x00)


def _env(name: str, indoors: int, mark: int) -> bytes:
    return _sec(name, 0x2F, struct.pack("<I", indoors) + bytes([mark]) * 60)


MESH = _sec("room", 0x2E, bytes(48))

# A mog-house-like zone: weather folders whose environments are all flagged indoor.
INDOOR = _dir("m_ju",
              _dir("weat", _dir("suny", _env("0000", 1, 1), _env("1200", 1, 2)),
                   _dir("fine", _env("0000", 1, 3))),
              MESH, _sec("m_ju", 0x36, bytes(32)))

# An outdoor donor: environments, a sky mesh with its texture, and the effect generator,
# sound and water sections a copy leaves behind.
DONOR = _dir("f_yu",
             _dir("weat",
                  _dir("suny", _env("0000", 0, 7), _env("1200", 0, 8),
                       _sec("sun ", 0x2E, b"\x11" * 32), _sec("sun ", 0x20, b"\x22" * 32),
                       _sec("~101", 0x05, bytes(16)), _sec("se01", 0x3D, bytes(16))),
                  _dir("rain", _env("0000", 0, 9), _sec("wasi", 0x25, bytes(16)),
                       _sec("line", 0x3E, bytes(16)))),
             _sec("hill", 0x2E, bytes(48)))

BARE = _dir("d_oz", MESH)


def _types(data: bytes) -> list:
    return [s.type_code for s in parse_sections(data)]


@pytest.fixture
def game(tmp_path, monkeypatch):
    import xi.xi_config as cfg
    root = tmp_path / "game"
    (root / "ROM" / "1").mkdir(parents=True)
    paths = {}
    for stem, data in (("20", INDOOR), ("41", DONOR), ("60", BARE)):
        paths[stem] = root / "ROM" / "1" / f"{stem}.DAT"
        paths[stem].write_bytes(data)
    monkeypatch.setattr(cfg, "FFXI_DIR", str(root))
    monkeypatch.setattr(cfg, "_REDIRECT_DIR", None)
    return paths


def _run(*args):
    return CliRunner().invoke(W.cmd, [str(a) for a in args])


def test_summary_counts_what_a_copy_carries():
    assert W.weather_summary(DONOR) == {"weathers": ["suny", "rain"], "envs": 3, "outdoor": 3,
                                        "meshes": 1, "textures": 1, "dropped": 4}
    assert W.weather_summary(INDOOR)["outdoor"] == 0
    assert W.weather_summary(BARE) is None


def test_copy_replaces_the_weather_and_keeps_base(game):
    before = game["20"].read_bytes()
    r = _run(game["20"], "--from", game["41"], "--no-apply-db")
    assert r.exit_code == 0, r.output
    assert "Environments: 3 (0 outdoor) -> 3 (3 outdoor)" in r.output
    assert game["20"].with_name("20.DAT.base").read_bytes() == before
    after = game["20"].read_bytes()
    s = W.weather_summary(after)
    assert (s["weathers"], s["outdoor"], s["dropped"]) == (["suny", "rain"], 3, 0)
    # The donor's sky came across; its effect, sound and water sections did not; the zone's
    # own room mesh and 0x36 are where they were.
    assert b"\x11" * 32 in after and b"\x22" * 32 in after
    assert not {0x05, 0x3D, 0x25, 0x3E} & set(_types(after))
    assert after.endswith(MESH + _sec("m_ju", 0x36, bytes(32)) + _sec("end", 0x00))
    assert _types(after).count(0x01) == _types(after).count(0x00)
    assert game["41"].read_bytes() == DONOR


def test_copy_again_changes_nothing_and_reset_restores(game):
    from xi.zone.xi_reset import reset_dat
    assert _run(game["20"], "--from", game["41"], "--no-apply-db").exit_code == 0
    once = game["20"].read_bytes()
    assert _run(game["20"], "--from", game["41"], "--no-apply-db").exit_code == 0
    assert game["20"].read_bytes() == once
    reset_dat(game["20"])
    assert game["20"].read_bytes() == INDOOR


def test_dry_run_writes_nothing(game):
    r = _run(game["20"], "--from", game["41"], "--dry-run")
    assert r.exit_code == 0, r.output
    assert "Would copy 2 weather(s)" in r.output and "suny, rain" in r.output
    assert game["20"].read_bytes() == INDOOR
    assert not game["20"].with_name("20.DAT.base").exists()


def test_a_zone_with_no_weather_gets_one_inside_its_root(game):
    r = _run(game["60"], "--from", game["41"], "--no-apply-db")
    assert r.exit_code == 0, r.output
    assert "had no weather of its own" in r.output
    after = game["60"].read_bytes()
    assert W.weather_summary(after)["envs"] == 3
    assert after.startswith(_sec("d_oz", 0x01) + MESH + _sec("weat", 0x01))
    assert after.endswith(_sec("end", 0x00) * 2)


def test_refuses_a_donor_without_weather_and_the_zone_itself(game):
    r = _run(game["20"], "--from", game["60"])
    assert r.exit_code != 0 and "has no weather" in r.output
    r = _run(game["20"], "--from", game["20"])
    assert r.exit_code != 0 and "the zone itself" in r.output
    assert game["20"].read_bytes() == INDOOR


def test_publish_path_writes_the_given_file_only(game, tmp_path):
    out = tmp_path / "published.DAT"
    out.write_bytes(INDOOR)
    r = W.copy_zone_weather(game["20"], game["41"], target_path=out)
    assert r["output"] == str(out) and r["was"] == {"envs": 3, "outdoor": 0}
    assert W.weather_summary(out.read_bytes())["outdoor"] == 3
    assert game["20"].read_bytes() == INDOOR


def test_rotation_copies_the_donors_row():
    conn = FakeConn([(r"SELECT weather FROM `zone_weather`", [(b"\x42\x08",)]),
                     (r"DELETE FROM `zone_weather`", 1),
                     (r"INSERT INTO `zone_weather`", 1)])
    assert W.copy_weather_rotation(400, 105, conn) == {"zone": 400, "donor": 105}
    assert [p for _sql, p in conn.log] == [(105,), (400,), (400, b"\x42\x08")]


def test_rotation_leaves_the_zone_alone_when_the_donor_has_no_row():
    conn = FakeConn([(r"SELECT weather FROM `zone_weather`", [])])
    with pytest.raises(ValueError, match="no zone_weather row"):
        W.copy_weather_rotation(400, 105, conn)
    assert len(conn.log) == 1


def test_editor_publish_copies_the_weather_after_the_change_set(game, tmp_path, monkeypatch):
    """``zone.export`` with ``weather.sourceZone`` in the change-set: the copy lands on the
    DAT the publish wrote, and the standard leg copies the rotation. The change-set apply,
    the workspace and the DB are stand-ins."""
    import xi.zone.xi_apply_changes as AC
    import xi.zone.xi_bridge as B
    ws = tmp_path / "ws"
    ws.mkdir()
    monkeypatch.setattr(B, "_workspace_dir", lambda rel, create=True: ws)
    monkeypatch.setattr(B, "_touch_active_project", lambda: None)
    monkeypatch.setattr(B, "_save_version", lambda rel, changes: {"version": 1})
    # By hand: resolve_dat_path joins the FFXI_DIR its module froze at import, not this game.
    monkeypatch.setattr(B, "_resolve_dat", lambda rel: game[rel.split("/")[-1].split(".")[0]])
    monkeypatch.setattr(B, "_resolve_zone_id",
                        lambda rel: ({"ROM/1/20.DAT": 400, "ROM/1/41.DAT": 105}.get(rel), None))
    monkeypatch.setattr(AC, "apply_changes_data",
                        lambda dat, changes, **kw: {"output": str(dat)})
    copied = []
    monkeypatch.setattr(W, "copy_weather_rotation", lambda zid, did: copied.append((zid, did)))

    r = B._export({"zone": "game/ROM/1/20.DAT", "skipVersion": True,
                   "changes": {"zone": "game/ROM/1/20.DAT",
                               "weather": {"sourceZone": "game/ROM/1/41.DAT"}}})
    w = r["weather"]
    assert (w["sourceZone"], w["weathers"], w["outdoor"]) == ("ROM/1/41.DAT", ["suny", "rain"], 3)
    assert w["was"] == {"envs": 3, "outdoor": 0}
    assert copied == [(400, 105)] and "zone 105 copied to zone 400" in w["db"]
    assert W.weather_summary(game["20"].read_bytes())["outdoor"] == 3
    assert (ws / "20.DAT.edited").read_bytes() == game["20"].read_bytes()
