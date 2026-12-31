"""`xi mesh export` on weapons and armor: a gear DAT has no skeleton of its own, so the
export rigs it to the skeleton of the race it belongs to."""
from types import SimpleNamespace

import pytest
from click.testing import CliRunner

from xi.gear.xi_core import race_from_headers


def _headers(*names, type_code=0x01):
    return [SimpleNamespace(name=n, type_code=type_code) for n in names]


@pytest.mark.parametrize("names, race", [
    (("1hf_", "ef_b"), None),              # two races with different skeletons
    (("1hf_",), "HumeFemale"),             # armour: slot digit + code
    (("00hm", "hm_b"), "HumeMale"),        # weapon
    (("60em", "em_s"), "ElvaanMale"),
    (("3tf_",), "TaruFemale"),
    (("4tf_", "4tr_"), "TaruFemale"),      # the Taru pair share one skeleton
    (("5tf_", "pc_s"), "TaruFemale"),      # a header that names no race
    (("rgal",), None),
    ((), None),
])
def test_race_from_headers(names, race):
    assert race_from_headers(_headers(*names)) == race


def test_texture_names_do_not_name_the_race():
    assert race_from_headers(_headers("hf_m", type_code=0x20)) is None


@pytest.fixture
def game(root, monkeypatch):
    """The real install in every module on the export's path: one first imported while
    another test had FFXI_DIR pointed at a temp folder keeps that folder."""
    import xi.entity.mesh.xi_export as mesh
    import xi.ftable.xi_core as ftable
    import xi.gear.xi_export as gear
    import xi.xi_config as cfg
    for mod in (cfg, ftable, gear, mesh):
        monkeypatch.setattr(mod, "FFXI_DIR", str(root), raising=False)


def _export(dat, out, *args):
    from xi.entity.mesh.xi_export import cmd
    return CliRunner().invoke(cmd, [str(dat), "--output", str(out), "--all-parts", *args])


@pytest.mark.parametrize("slot", ["body", "main"])
def test_gear_dat_exports_on_its_race_skeleton(game, tmp_path, slot):
    from xi.entity.mesh.xi_export import export_dat
    from xi.gear.xi_export import race_skeleton_dat, resolve_gear_dat
    dat = resolve_gear_dat("ElvaanFemale", slot, 47)
    res = _export(dat, tmp_path / "auto")
    assert res.exit_code == 0, res.output
    assert "using the ElvaanFemale skeleton" in res.output
    want = export_dat(dat, tmp_path / "want", fbx=False, all_parts=True,
                      skeleton_dat=race_skeleton_dat("ElvaanFemale"))[0]
    assert (tmp_path / "auto" / want.name).read_bytes() == want.read_bytes()


def test_loose_gear_file_uses_headers_then_race_option(game, tmp_path, monkeypatch):
    from xi.gear import xi_core
    from xi.gear.xi_export import resolve_gear_dat
    loose = tmp_path / "cloak.DAT"
    loose.write_bytes(resolve_gear_dat("ElvaanFemale", "body", 47).read_bytes())
    res = _export(loose, tmp_path / "headers")
    assert res.exit_code == 0 and "using the ElvaanFemale skeleton" in res.output

    monkeypatch.setattr(xi_core, "race_from_headers", lambda sections: None)
    res = _export(loose, tmp_path / "none")
    assert res.exit_code != 0 and "--race" in res.output
    res = _export(loose, tmp_path / "race", "--race", "elvaanfemale")
    assert res.exit_code == 0 and "using the ElvaanFemale skeleton" in res.output
    res = _export(loose, tmp_path / "bad", "--race", "Elf")
    assert res.exit_code != 0 and "Unknown race" in res.output
