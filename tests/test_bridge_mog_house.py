"""A custom zone in place of a mog house, from the zone editor (xi.zone.xi_bridge_dats): a
``copy`` action of the project's ``dats.json`` that puts the zone's model at the mog house's
DAT, follows the zone's publishes and is taken back out; and Duplicate Zone on a mog house,
which has no zone id of its own. On the synthetic game folder of test_dats_zone_events."""
import json
from pathlib import Path

import pytest

from test_dats_zone_events import game  # noqa: F401 — the fixture
from xi.zone import xi_bridge as B
from xi.zone import xi_bridge_dats as BD

HOUSE = "ROM/1/20.DAT"
ZONE = "ROM10/2/5.DAT"
RETAIL, MINE = b"retail mog house", b"my outdoor mog house"


@pytest.fixture
def ws(game, tmp_path: Path, monkeypatch):  # noqa: F811
    folder = tmp_path / "workspaces" / "0123456789abcdef"
    folder.mkdir(parents=True)
    (folder.parent / "projects.json").write_text(json.dumps(
        {"projects": [{"id": folder.name, "name": "Mog Houses"}]}), encoding="utf-8")
    monkeypatch.setattr(B, "_ACTIVE_WS_ROOT", folder)
    for rel, data in ((HOUSE, RETAIL), (ZONE, MINE), ("ROM10/2/6.DAT", b"another zone")):
        p = game / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    # The editor's DAT resolver joins the FFXI_DIR its module kept at import: this folder's.
    monkeypatch.setattr(B, "_resolve_dat", lambda rel: game / rel)
    return folder


def actions(ws: Path) -> list[dict]:
    return json.loads((ws / "dats.json").read_text(encoding="utf-8")).get("actions", [])


def test_the_mog_houses_are_the_named_ones():
    from xi.zone.xi_list import MOG_HOUSE_NAMES
    assert set(BD.MOG_HOUSE_FILE_IDS) == set(MOG_HOUSE_NAMES)
    jeuno = BD.mog_houses()[0]
    assert jeuno == {"dat": HOUSE, "name": "Jeuno Mog House", "fileId": 356, "model": 256}
    assert BD.mog_house_dat("rom/1/20") == HOUSE and BD.mog_house_dat("ROM/1/41.DAT") is None


def test_the_file_ids_are_the_install_s(root):
    """Against a real install: each mog house DAT is what its file id resolves to."""
    from xi.ftable.xi_core import load_all_tables, scan_file_ids
    tables = load_all_tables()
    for dat, fid in BD.MOG_HOUSE_FILE_IDS.items():
        hits = scan_file_ids([fid], tables)
        assert hits and hits[0]["dat"].upper() == dat.upper(), (dat, fid, hits)


def test_install_puts_the_zone_s_model_at_the_mog_house(game, ws):
    r = BD.install_mog_house(ZONE, "ROM/1/20", "Outdoor Mog", pivot=False)
    assert r["ok"], r
    assert r["action"] == "copy.mog_house.rom_1_20" and r["house"] == HOUSE and r["targets"] == ["dir"]
    assert (game / HOUSE).read_bytes() == MINE
    assert (game / (HOUSE + ".base")).read_bytes() == RETAIL
    assert (game / ZONE).read_bytes() == MINE                       # the zone itself is only read
    [a] = actions(ws)
    assert a["type"] == "copy" and a["target"] == {"path": HOUSE}
    assert a["resources"]["file"].endswith("/5.DAT.edited")
    assert a["description"] == "Outdoor Mog in place of Jeuno Mog House"
    assert not Path(a["resources"]["file"]).is_absolute()

    listed = B._zone_mog_houses({"zone": "game/" + ZONE})
    jeuno, bastok = listed["houses"][0], listed["houses"][5]
    assert jeuno["installed"] and jeuno["here"] and jeuno["description"].startswith("Outdoor Mog")
    assert not bastok["installed"] and not bastok["here"] and listed["pivot"] is False
    assert not B._zone_mog_houses({"zone": "game/ROM10/2/6.DAT"})["houses"][0]["here"]


def test_a_publish_of_the_zone_reaches_the_mog_house(game, ws):
    assert BD.install_mog_house(ZONE, HOUSE, "Outdoor Mog", pivot=False)["ok"]
    assert BD.refresh_mog_houses("ROM10/2/6.DAT") == []              # another zone: nothing to do
    (game / ZONE).write_bytes(b"republished")
    BD.zone_mirror(ZONE).write_bytes(b"republished")                 # what a Publish leaves
    [done] = BD.refresh_mog_houses(ZONE)
    assert done == {"house": HOUSE, "name": "Jeuno Mog House", "ok": True}
    assert (game / HOUSE).read_bytes() == b"republished"
    assert (game / (HOUSE + ".base")).read_bytes() == RETAIL


def test_restore_puts_the_original_back_and_drops_the_action(game, ws):
    assert BD.install_mog_house(ZONE, HOUSE, "Outdoor Mog", pivot=False)["ok"]
    r = B._zone_restore_mog_house({"house": "game/" + HOUSE})
    assert r == {"ok": True, "removed": True, "house": HOUSE, "warnings": []}
    assert (game / HOUSE).read_bytes() == RETAIL
    assert actions(ws) == [] and BD.installed_mog_houses() == {}
    assert BD.restore_mog_house(HOUSE)["removed"] is False
    assert BD.zone_mirror(ZONE).read_bytes() == MINE                 # the workspace copy stays


def test_another_zone_takes_the_same_mog_house_over(game, ws):
    assert BD.install_mog_house(ZONE, HOUSE, "Outdoor Mog", pivot=False)["ok"]
    r = B._zone_install_mog_house({"zone": "game/ROM10/2/6.DAT", "house": HOUSE, "name": "Second",
                                   "publishPivot": False})
    assert r["ok"], r
    assert (game / HOUSE).read_bytes() == b"another zone"
    assert (game / (HOUSE + ".base")).read_bytes() == RETAIL
    [a] = actions(ws)
    assert a["description"] == "Second in place of Jeuno Mog House"
    assert BD.refresh_mog_houses(ZONE) == []                         # the first zone no longer follows


def test_the_dats_folder_gets_it_too_and_restore_deletes_it_there(game, ws, tmp_path, monkeypatch):
    import xi.xi_config as cfg
    pivot = tmp_path / "pivot"
    pivot.mkdir()
    monkeypatch.setattr(cfg, "FFXI_PIVOT_DIR", str(pivot))
    r = BD.install_mog_house(ZONE, HOUSE, "Outdoor Mog", pivot=True)
    assert r["ok"] and r["targets"] == ["dir", "pivot"], r
    assert (pivot / HOUSE).read_bytes() == MINE and (game / HOUSE).read_bytes() == MINE
    assert B._zone_mog_houses({})["pivot"] is True
    BD.zone_mirror(ZONE).write_bytes(b"republished")
    assert BD.refresh_mog_houses(ZONE)[0]["ok"]
    assert (pivot / HOUSE).read_bytes() == b"republished"            # a publish follows into both
    assert BD.restore_mog_house(HOUSE)["removed"]
    assert not (pivot / HOUSE).exists() and (game / HOUSE).read_bytes() == RETAIL


def test_install_refuses_what_is_not_a_mog_house_and_a_mog_house_over_itself(game, ws):
    with pytest.raises(ValueError, match="not a mog house"):
        BD.install_mog_house(ZONE, "ROM/1/41.DAT", "x", pivot=False)
    with pytest.raises(ValueError, match="own model"):
        BD.install_mog_house(HOUSE, HOUSE, "x", pivot=False)
    with pytest.raises(ValueError, match="zone model not found"):
        BD.install_mog_house("ROM10/2/99.DAT", HOUSE, "x", pivot=False)
    assert not (ws / "dats.json").exists() and (game / HOUSE).read_bytes() == RETAIL


# ── Duplicate Zone on a mog house ────────────────────────────────────────────

@pytest.fixture
def dup(game, ws, monkeypatch):
    """zone.duplicate with its table, database and server steps stood in for."""
    import xi.ftable.xi_core as fc
    import xi.xi_config as cfg
    import xi.zone.xi_inject as inj
    import xi.zone.xi_new as new
    seen = {"registered": [], "sql": None}
    monkeypatch.setattr(fc, "load_all_tables", lambda: {})
    monkeypatch.setattr(fc, "scan_file_ids", lambda ids, tables: [])
    monkeypatch.setattr(inj, "_ensure_rom10", lambda: None)
    monkeypatch.setattr(inj, "_next_free_zone_id", lambda tables: 400)
    monkeypatch.setattr(inj, "_next_free_slot", lambda rom10, sub: 40)
    monkeypatch.setattr(inj, "register_zone_file", lambda fid, sub, slot: seen["registered"].append((fid, sub, slot)))
    monkeypatch.setattr(new, "_zone_migration_sql",
                        lambda new_id, name, src: seen.update(sql=(new_id, name, src)) or "-- sql\n")
    monkeypatch.setattr(new, "write_server_zone_scripts", lambda zid, name: "no server")
    monkeypatch.setattr(cfg, "DB_AUTOAPPLY", False)
    return seen


def test_duplicate_takes_a_mog_house_with_another_zone_s_settings(game, ws, dup):
    r = B._zone_duplicate({"zone": "game/" + HOUSE, "settingsZoneId": 245, "name": "Outdoor Mog"})
    assert r["zoneId"] == 400 and r["sourceZoneId"] == 245 and r["sourceDat"] == HOUSE
    assert Path(r["datPath"]).read_bytes() == RETAIL                 # the model is the mog house's
    assert dup["sql"] == (400, "Outdoor Mog", 245)                   # the settings are the zone's
    meta = json.loads((B._workspace_dir(r["datUrl"].removeprefix("game/")) / "zone-meta.json").read_text("utf-8"))
    assert meta["zoneId"] == 400 and meta["sourceZoneId"] == 245 and meta["sourceDat"] == HOUSE
    assert (game / HOUSE).read_bytes() == RETAIL and not (game / (HOUSE + ".base")).exists()


def test_duplicate_of_a_zone_is_as_it_was(game, ws, dup):
    r = B._zone_duplicate({"zone": "game/" + ZONE, "sourceZoneId": 401, "name": "Copy"})
    assert r["sourceZoneId"] == 401 and r["sourceDat"] is None and dup["sql"] == (400, "Copy", 401)
    meta = json.loads((B._workspace_dir(r["datUrl"].removeprefix("game/")) / "zone-meta.json").read_text("utf-8"))
    assert "sourceDat" not in meta


def test_duplicate_says_what_a_dat_with_no_zone_id_needs(game, ws, dup):
    with pytest.raises(ValueError, match="settingsZoneId"):
        B._zone_duplicate({"zone": "game/" + HOUSE, "name": "x"})
    assert dup["registered"] == []
