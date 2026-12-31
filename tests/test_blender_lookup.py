"""Which Blender ``--fbx`` runs (xi.common.xi_blender), against made-up installs."""
import subprocess
import sys

import pytest

import xi.xi_config as cfg
from xi.common import xi_blender as B

windows = pytest.mark.skipif(sys.platform != "win32", reason="Windows install locations")
EXE = "blender.exe" if sys.platform == "win32" else "blender"


@pytest.fixture
def pc(tmp_path, monkeypatch):
    """A computer with no Blender: empty registry, folders, Steam and PATH."""
    monkeypatch.setattr(B, "_reg_value", lambda *a: "")
    monkeypatch.setattr(B, "_reg_names", lambda *a, **k: [])
    for var in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)", "LOCALAPPDATA"):
        monkeypatch.setenv(var, str(tmp_path / var))
    monkeypatch.setattr(B.shutil, "which", lambda name: None)
    monkeypatch.setattr(B.Path, "home", classmethod(lambda cls: tmp_path / "home"))
    monkeypatch.setattr(cfg, "BLENDER_PATH", "")
    monkeypatch.setattr(B, "_starts", lambda exe: "broken" not in exe.read_text())
    B._detect.cache_clear()
    yield tmp_path
    B._detect.cache_clear()


def install(folder, version, text="ok"):
    """A Blender ``version`` in ``folder``; ``version`` None leaves its data folder out."""
    folder.mkdir(parents=True)
    if version:
        (folder / version).mkdir()
    (folder / EXE).write_text(text)
    return folder / EXE


def foundation(pc):
    return (pc / "ProgramFiles" / "Blender Foundation") if sys.platform == "win32" else pc / "home"


def name(version):
    return f"Blender {version}" if sys.platform == "win32" else f"blender-{version}"


@pytest.mark.parametrize("version", ["2.93", "3.6", "4.3", "5.1", "5.3", "10.0"])
def test_any_version_is_found(pc, version):
    exe = install(foundation(pc) / name(version), version)
    assert B.find_blender() == exe


def test_newest_wins_by_number_not_by_text(pc):
    for v in ("4.3", "5.3", "10.0", "5.1"):
        install(foundation(pc) / name(v), v)
    assert [B.blender_version(p) for p in B.installed_blenders()] == [(10, 0), (5, 3), (5, 1), (4, 3)]


def test_version_comes_from_blender_not_from_a_renamed_folder(pc):
    renamed = install(foundation(pc) / name("5.1"), "5.3")
    install(foundation(pc) / name("5.2"), "5.2")
    assert B.find_blender() == renamed


def test_version_from_the_folder_name_when_there_is_no_data_folder(pc):
    assert B.blender_version(install(pc / "Blender 4.3", None)) == (4, 3)
    assert B.blender_version(install(pc / "somewhere", None)) == (0, 0)


def test_one_that_does_not_start_is_passed_over(pc, capsys):
    install(foundation(pc) / name("5.3"), "5.3", "broken")
    good = install(foundation(pc) / name("4.3"), "4.3")
    assert B.find_blender() == good
    assert "Using Blender 4.3" in capsys.readouterr().err


def test_a_set_path_wins_over_a_newer_install(pc, monkeypatch, capsys):
    install(foundation(pc) / name("5.3"), "5.3")
    mine = install(pc / "mine", "4.3")
    for given in (mine, mine.parent, f'"{mine}"'):
        monkeypatch.setattr(cfg, "BLENDER_PATH", str(given))
        assert B.find_blender() == mine
    assert capsys.readouterr().err == ""


def test_a_set_path_that_is_gone_falls_back_and_says_so(pc, monkeypatch, capsys):
    exe = install(foundation(pc) / name("5.3"), "5.3")
    gone = str(foundation(pc) / name("4.3") / EXE)
    monkeypatch.setattr(cfg, "BLENDER_PATH", gone)
    assert B.find_blender() == exe
    err = capsys.readouterr().err
    assert gone in err and "using Blender 5.3" in err


def test_none_installed_says_what_to_do(pc, monkeypatch):
    with pytest.raises(B.BlenderNotFound, match="was not found on this computer.*blender.org.*BLENDER_PATH"):
        B.find_blender()
    monkeypatch.setattr(cfg, "BLENDER_PATH", str(pc / "gone" / EXE))
    with pytest.raises(ValueError, match="which is not there"):
        B.find_blender()


def test_none_starts_names_them(pc):
    exe = install(foundation(pc) / name("5.3"), "5.3", "broken")
    with pytest.raises(B.BlenderNotFound) as e:
        B.find_blender()
    assert "would not start" in str(e.value) and str(exe) in str(e.value)


def test_the_choice_is_made_once(pc, monkeypatch):
    install(foundation(pc) / name("5.3"), "5.3")
    calls = []
    monkeypatch.setattr(B, "_starts", lambda exe: calls.append(exe) or True)
    B.find_blender(), B.find_blender()
    assert len(calls) == 1


def test_on_path(pc, monkeypatch):
    exe = install(pc / "tools", "4.3")
    monkeypatch.setattr(B.shutil, "which", lambda n: str(exe) if n == "blender" else None)
    assert B.find_blender() == exe


def test_steam_library_on_another_drive(pc):
    library = pc / "Games" / "SteamLibrary"
    exe = install(library / "steamapps" / "common" / "Blender", "5.3")
    steam = pc / "Steam"
    (steam / "steamapps").mkdir(parents=True)
    escaped = str(library).replace("\\", "\\\\")
    (steam / "steamapps" / "libraryfolders.vdf").write_text(
        '"libraryfolders"\n{\n\t"1"\n\t{\n\t\t"path"\t\t"%s"\n\t}\n}\n' % escaped)
    assert str(exe.parent) in list(B._steam_paths([str(steam)]))


def registry(monkeypatch, values, names):
    """``values``: (key, name) → data; ``names``: key → subkeys or value names."""
    monkeypatch.setattr(B, "_reg_value", lambda root, key, name="": values.get((key, name), ""))
    monkeypatch.setattr(B, "_reg_names", lambda root, key, values=False: names.get(key, []))


@windows
def test_file_association_uses_blender_not_its_launcher(pc, monkeypatch):
    exe = install(pc / "D" / "Apps" / "B", "5.3")
    registry(monkeypatch,
             {(r"blender.5.3\shell\open\command", ""): f'"{exe.parent}\\blender-launcher.exe" "%1"'},
             {r".blend\OpenWithProgids": ["blender.5.3"]})
    assert B.find_blender() == exe


@windows
def test_uninstall_entry_app_path_and_store_package(pc, monkeypatch):
    un = install(pc / "un", "4.3")
    app = install(pc / "app", "4.4")
    store = install(pc / "store" / "Blender", "4.5")
    base = r"Software\Microsoft\Windows\CurrentVersion"
    packages = (r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion"
                r"\AppModel\Repository\Packages")
    registry(monkeypatch, {
        (rf"{base}\Uninstall\{{1}}", "DisplayName"): "Blender",
        (rf"{base}\Uninstall\{{1}}", "InstallLocation"): str(un.parent) + "\\",
        (rf"{base}\Uninstall\{{2}}", "DisplayName"): "Not Blender",
        (rf"{base}\Uninstall\{{2}}", "InstallLocation"): str(pc),
        (rf"{base}\App Paths\blender.exe", ""): str(app),
        (rf"{packages}\BlenderFoundation.Blender_4.5", "PackageRootFolder"): str(store.parent.parent),
    }, {rf"{base}\Uninstall": ["{1}", "{2}"], packages: ["Other.App", "BlenderFoundation.Blender_4.5"]})
    assert B.installed_blenders() == [store, app, un]


@pytest.mark.parametrize("command,exe", [
    (r'"C:\A b\blender-launcher.exe" "%1"', r"C:\A b\blender-launcher.exe"),
    (r"C:\A b\blender.exe %1", r"C:\A b\blender.exe"),
    ("", ""),
])
def test_command_exe(command, exe):
    assert B._command_exe(command) == exe


def test_starts_asks_the_program_itself(tmp_path, monkeypatch):
    fake = tmp_path / EXE
    fake.write_text("not a program")
    assert B._starts(fake) is False
    for out, code, ok in (("Blender 5.3.0\n", 0, True), ("something else", 0, False), ("Blender 5.3.0", 1, False)):
        monkeypatch.setattr(B.subprocess, "run",
                            lambda *a, **k: subprocess.CompletedProcess(a, code, out, ""))
        assert B._starts(fake) is ok


def test_every_blender_script_is_there():
    from xi.batch import xi_batch
    from xi.entity.anim import xi_export as anim
    from xi.entity.mesh import xi_export as mesh, xi_import
    for script in (xi_batch._ICON_SCRIPT, anim._GLTF_TO_FBX_SCRIPT, anim._GLTF_TO_FBX_BATCH_SCRIPT,
                   mesh._GLB_TO_FBX_SCRIPT, xi_import._FBX_TO_GLTF_SCRIPT):
        assert script.is_file(), script
