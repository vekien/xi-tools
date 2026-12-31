"""Build ``python.zip``: a ready-to-run Windows Python with xi-tools' packages in it.

The release workflow attaches it to every release, beside ``xi-tools-vX.Y.Z.zip``.
XI Model Viewer and XI Zone Editor look for an asset of that name and unpack it over
the xi-tools folder, so a player needs no uv, no Python and no pip.

What is in it, relative to the xi-tools folder:

    python/                                   CPython (python-build-standalone), trimmed
    python/Lib/site-packages/                 the packages pinned in uv.lock
    python/Lib/site-packages/xi-tools.pth     puts ../../../src on sys.path
    venv/Scripts/xi.cmd                       runs `python -m xi`

``venv/Scripts`` and not the root: it is a place the viewer already looks for `xi`,
after ``.venv``, so a folder that was set up with uv keeps using its own environment.

Run it on Windows with uv installed (it is a build tool here, not something the
result needs):

    uv run --no-project python misc/scripts/build_python_zip.py --output dist/python.zip
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PYTHON_VERSION = "3.14"   # the version the README recommends

# Not needed to run xi: Tk, the C headers and import libraries, pip's bootstrap and
# the standard library's own tests.
TRIM = (
    "include", "libs", "tcl", "share", "Scripts",
    "Lib/ensurepip", "Lib/idlelib", "Lib/test", "Lib/tkinter", "Lib/turtledemo",
    "DLLs/_tkinter.pyd",
)
TRIM_GLOBS = ("DLLs/tcl*.dll", "DLLs/tk*.dll", "**/*.pdb", "**/__pycache__")

# .pth lines are relative to the folder the .pth is in. The path stays relative so the
# xi-tools folder can sit anywhere, or be moved.
PTH = "../../../src\n"

# PYTHONHOME / PYTHONPATH from the player's machine would point this Python at another
# one's library. PYTHONUNBUFFERED and PYTHONIOENCODING must get through (the viewer
# sets them), so not `python -E`. `-s` leaves out the user's own site-packages.
XI_CMD = (
    "@echo off\r\n"
    "setlocal\r\n"
    'set "PYTHONHOME="\r\n'
    'set "PYTHONPATH="\r\n'
    '"%~dp0..\\..\\python\\python.exe" -s -m xi %*\r\n'
)


def _run(*args: str | Path, **kw) -> str:
    return subprocess.run([str(a) for a in args], check=True, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8", **kw).stdout


def write_launcher(root: Path) -> None:
    """The two files that tie the bundled Python to the xi-tools folder it lands in."""
    site = root / "python" / "Lib" / "site-packages"
    site.mkdir(parents=True, exist_ok=True)
    (site / "xi-tools.pth").write_text(PTH, encoding="utf-8", newline="")
    scripts = root / "venv" / "Scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts / "xi.cmd").write_text(XI_CMD, encoding="ascii", newline="")


def build_tree(root: Path, work: Path) -> None:
    """Lay the bundle out under ``root``, as it will sit in the xi-tools folder."""
    # Into a folder of its own, and unregistered: this must not become the machine's Python.
    pythons = work / "uv-python"
    env = {**os.environ, "UV_PYTHON_INSTALL_DIR": str(pythons)}
    _run("uv", "python", "install", "--no-bin", "--no-registry", PYTHON_VERSION, env=env)
    # uv also leaves a cpython-3.14-… link to the full version's folder, hence resolve().
    found = {p.resolve().parent for p in pythons.glob(f"cpython-{PYTHON_VERSION}*/python.exe")}
    if len(found) != 1:
        raise SystemExit(f"expected one Python {PYTHON_VERSION} from uv, found: {sorted(found)}")
    source = found.pop()

    python = root / "python"
    shutil.copytree(source, python)
    shutil.rmtree(python / "Lib" / "site-packages", ignore_errors=True)
    for rel in TRIM:
        path = python / rel
        shutil.rmtree(path) if path.is_dir() else path.unlink(missing_ok=True)
    for pattern in TRIM_GLOBS:
        for path in list(python.glob(pattern)):
            shutil.rmtree(path) if path.is_dir() else path.unlink(missing_ok=True)

    # The lock file's exact versions, not whatever PyPI has on the day.
    reqs = work / "requirements.lock.txt"
    reqs.write_text(_run("uv", "export", "--frozen", "--no-dev", "--no-emit-project",
                         "--project", REPO), encoding="utf-8")
    site = python / "Lib" / "site-packages"
    _run("uv", "pip", "install", "--python", python / "python.exe", "--target", site,
         "--only-binary", ":all:", "-r", reqs, env=env)
    shutil.rmtree(site / "bin", ignore_errors=True)
    (site / ".lock").unlink(missing_ok=True)
    write_launcher(root)


def smoke_test(root: Path, work: Path) -> None:
    """Run the bundle the way a player's machine would: beside ``src``, with nothing on PATH."""
    install = work / "xi tools & test"   # a space and an & catch a quoting mistake in xi.cmd
    shutil.copytree(root, install)
    shutil.copytree(REPO / "src", install / "src", ignore=shutil.ignore_patterns("__pycache__"))
    system = os.environ["SYSTEMROOT"]
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "COMSPEC", "TEMP", "TMP", "USERPROFILE")
           if k in os.environ}
    env["PATH"] = rf"{system}\System32"
    env["PYTHONIOENCODING"] = "utf-8"
    xi = install / "venv" / "Scripts" / "xi.cmd"
    out = subprocess.run([str(xi), "--help"], env=env, cwd=work, capture_output=True,
                         text=True, encoding="utf-8")
    if out.returncode or "Usage: xi" not in out.stdout:
        raise SystemExit(f"xi.cmd --help failed ({out.returncode}):\n{out.stdout}{out.stderr}")
    # --help loads the commands lazily or not at all; import what they need as well.
    mods = "click, prompt_toolkit, pefile, capstone, PIL.Image, pymysql, numpy, xi.xi_cli"
    subprocess.run([str(install / "python" / "python.exe"), "-s", "-c", f"import {mods}"],
                   env=env, cwd=work, check=True)


def write_zip(root: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(root.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                z.write(path, path.relative_to(root).as_posix())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--output", type=Path, default=REPO / "dist" / "python.zip")
    args = ap.parse_args()
    if sys.platform != "win32":
        raise SystemExit("python.zip holds a Windows Python: build it on Windows.")
    with tempfile.TemporaryDirectory(prefix="xi-python-") as tmp:
        work = Path(tmp)
        root = work / "bundle"
        root.mkdir()
        build_tree(root, work)
        smoke_test(root, work)
        write_zip(root, args.output)
    print(f"{args.output} ({args.output.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
