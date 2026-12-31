"""misc/scripts/build_python_zip.py: how python.zip ties its Python to the folder it lands in.

The full build downloads a Python and runs it, and the release workflow does that. Here a
venv stands in for the bundled Python's place, so the launcher and the .pth are run for real."""
import importlib.util
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def builder():
    path = REPO / "misc" / "scripts" / "build_python_zip.py"
    spec = importlib.util.spec_from_file_location("build_python_zip", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_pth_points_at_the_folder_the_bundle_is_unpacked_into(builder, tmp_path):
    builder.write_launcher(tmp_path)
    pth = tmp_path / "python" / "Lib" / "site-packages" / "xi-tools.pth"
    line = pth.read_text(encoding="utf-8").strip()
    assert not os.path.isabs(line)
    assert (pth.parent / line).resolve() == (tmp_path / "src").resolve()


def test_launcher_sits_where_the_viewer_looks_after_a_uv_venv(builder, tmp_path):
    builder.write_launcher(tmp_path)
    assert (tmp_path / "venv" / "Scripts" / "xi.cmd").is_file()
    assert not (tmp_path / "xi.cmd").exists()      # the root would win over .venv


@pytest.mark.skipif(sys.platform != "win32", reason="xi.cmd is a Windows launcher")
def test_launcher_passes_arguments_exit_code_and_ignores_the_machines_python(builder, tmp_path):
    root = tmp_path / "xi tools & test"
    builder.write_launcher(root)
    pkg = root / "src" / "xi"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "__main__.py").write_text(
        "import os, sys\n"
        "print(sys.argv[1:], os.environ.get('PYTHONHOME'), os.environ.get('PYTHONPATH'))\n"
        "sys.exit(7)\n")
    # python.exe in a venv finds its own library through pyvenv.cfg, beside or above it.
    base = Path(sys.base_prefix)
    python = root / "python"
    (python / "pyvenv.cfg").write_text(f"home = {base}\n", encoding="utf-8")
    exe = Path(sys.base_prefix) / "Lib" / "venv" / "scripts" / "nt"
    launcher = next((p for p in (exe / "venvlauncher.exe", exe / "python.exe") if p.is_file()), None)
    if launcher is None:
        pytest.skip("this Python has no venv launcher to stand in for python.exe")
    (python / "python.exe").write_bytes(launcher.read_bytes())

    env = {**os.environ, "PYTHONHOME": r"C:\nowhere", "PYTHONPATH": r"C:\nowhere"}
    out = subprocess.run([str(root / "venv" / "Scripts" / "xi.cmd"), "zone", "a b", "50%"],
                         env=env, capture_output=True, text=True)
    assert out.stdout.strip() == "['zone', 'a b', '50%'] None None", out.stderr
    assert out.returncode == 7


def test_zip_paths_are_relative_to_the_xi_tools_folder(builder, tmp_path):
    root = tmp_path / "bundle"
    builder.write_launcher(root)
    cache = root / "python" / "__pycache__"
    cache.mkdir()
    (cache / "x.pyc").write_bytes(b"")
    out = tmp_path / "dist" / "python.zip"
    builder.write_zip(root, out)
    assert sorted(zipfile.ZipFile(out).namelist()) == [
        "python/Lib/site-packages/xi-tools.pth", "venv/Scripts/xi.cmd"]
