"""Finds the Blender that ``--fbx``, FBX import and icon rendering run.

``BLENDER_PATH`` wins when it names a file that exists. Otherwise every installed Blender
is looked up and the newest one that starts is used, so an upgrade (4.3 to 5.3) needs no
setting changed. A ``BLENDER_PATH`` left pointing at a removed version falls back the same
way and says so.

Where Windows keeps one:

- the ``.blend`` file association. Each version registers its own ProgID under
  ``.blend\\OpenWithProgids`` (``blender.5.1``), whose open command is the
  ``blender-launcher.exe`` beside ``blender.exe``; older versions used ``blendfile``;
- the uninstall entries and ``App Paths``;
- ``Blender Foundation\\*`` in the Program Files folders;
- every Steam library, the Microsoft Store package, and ``PATH``.

The version is read from Blender's own data folder (``5.1\\`` beside ``blender.exe``), not
from the install folder's name, which people rename.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

import click

import xi.xi_config as cfg

_VERSION_DIR = re.compile(r"^(\d+)\.(\d+)$")
_VERSION_IN_NAME = re.compile(r"(\d+)\.(\d+)")
#: Seconds a Blender gets to print its version. It takes about one.
_START_TIMEOUT = 60


class BlenderNotFound(ValueError):
    """No usable Blender. The message is written for the user."""


def blender_version(exe: Path) -> Tuple[int, int]:
    """``(major, minor)`` of an install, or ``(0, 0)`` when nothing tells."""
    try:
        found = [(int(m[1]), int(m[2])) for d in exe.parent.iterdir()
                 if (m := _VERSION_DIR.match(d.name)) and d.is_dir()]
    except OSError:
        found = []
    if found:
        return max(found)
    m = _VERSION_IN_NAME.search(exe.parent.name)
    return (int(m[1]), int(m[2])) if m else (0, 0)


def _as_blender(path: str) -> Path:
    """The ``blender`` to run for a path someone gave: the install folder and
    ``blender-launcher.exe`` (which returns at once and hides Blender's output) both mean
    the ``blender.exe`` in that folder."""
    p = Path(path)
    name = "blender.exe" if sys.platform == "win32" else "blender"
    if p.is_dir():
        return p / name
    if p.name.lower() == "blender-launcher.exe":
        return p.with_name("blender.exe")
    return p


# ── Windows registry ────────────────────────────────────────────────────────────

def _reg_value(root, key: str, name: str = "") -> str:
    import winreg
    try:
        with winreg.OpenKey(root, key) as k:
            value = winreg.QueryValueEx(k, name)[0]
    except OSError:
        return ""
    return os.path.expandvars(value) if isinstance(value, str) else ""


def _reg_names(root, key: str, values: bool = False) -> List[str]:
    """The subkeys of ``key``, or its value names."""
    import winreg
    out: List[str] = []
    try:
        with winreg.OpenKey(root, key) as k:
            while True:
                out.append(winreg.EnumValue(k, len(out))[0] if values
                           else winreg.EnumKey(k, len(out)))
    except OSError:   # past the last one, or no such key
        return out


def _command_exe(command: str) -> str:
    """The program in an ``open`` command line: ``"C:\\…\\blender.exe" "%1"``."""
    m = re.match(r'\s*(?:"([^"]+)"|(.+?\.exe)(?:\s|$))', command, re.IGNORECASE)
    return (m[1] or m[2]) if m else ""


def _registry_paths() -> Iterator[str]:
    import winreg
    classes, hklm, hkcu = winreg.HKEY_CLASSES_ROOT, winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER

    progids = _reg_names(classes, r".blend\OpenWithProgids", values=True)
    for progid in [*progids, _reg_value(classes, ".blend"), "blendfile"]:
        if progid:
            yield _command_exe(_reg_value(classes, rf"{progid}\shell\open\command"))

    windows = r"Software\Microsoft\Windows\CurrentVersion"
    windows32 = r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion"
    for root, base in ((hklm, windows), (hklm, windows32), (hkcu, windows)):
        yield _reg_value(root, rf"{base}\App Paths\blender.exe").strip('"')
        for sub in _reg_names(root, rf"{base}\Uninstall"):
            key = rf"{base}\Uninstall\{sub}"
            if _reg_value(root, key, "DisplayName").lower().startswith("blender"):
                yield _reg_value(root, key, "InstallLocation").strip('"')

    packages = (r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion"
                r"\AppModel\Repository\Packages")
    for name in _reg_names(hkcu, packages):
        if name.lower().startswith("blenderfoundation."):
            folder = _reg_value(hkcu, rf"{packages}\{name}", "PackageRootFolder")
            if folder:
                yield os.path.join(folder, "Blender")
                yield folder


def _steam_roots() -> List[str]:
    import winreg
    return [p for p in (
        _reg_value(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
        _reg_value(winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Valve\Steam", "InstallPath"),
    ) if p]


# ── The other places ────────────────────────────────────────────────────────────

def _steam_paths(roots) -> Iterator[str]:
    """Blender in each Steam library, read from Steam's own list of them."""
    for root in roots:
        libraries = [str(root)]
        try:
            text = (Path(root) / "steamapps" / "libraryfolders.vdf").read_text(
                encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        libraries += [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', text)]
        for library in libraries:
            yield os.path.join(library, "steamapps", "common", "Blender")


def _folder_paths() -> Iterator[str]:
    if sys.platform == "win32":
        for var in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(var)
            if not base:
                continue
            if var == "LOCALAPPDATA":
                base = os.path.join(base, "Programs")
            base = glob.escape(base)
            yield from glob.glob(os.path.join(base, "Blender Foundation", "*"))
            yield from glob.glob(os.path.join(base, "Blender*"))
    else:
        for base in ("/opt", str(Path.home())):
            yield from glob.glob(os.path.join(glob.escape(base), "blender*"))
        yield "/snap/bin/blender"


def _flatpak_wrapper() -> str:
    """``bin/blender-flatpak`` when the Flatpak Blender is installed (Linux)."""
    if sys.platform == "win32" or not shutil.which("flatpak"):
        return ""
    try:
        done = subprocess.run(["flatpak", "info", "org.blender.Blender"],
                              capture_output=True, timeout=_START_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return os.path.join(cfg.XI_TOOLS_DIR, "bin", "blender-flatpak") if done.returncode == 0 else ""


def installed_blenders() -> List[Path]:
    """Every Blender found on this machine, newest first."""
    paths: List[str] = []
    if sys.platform == "win32":
        paths += _registry_paths()
        paths += _steam_paths(_steam_roots())
    else:
        home = Path.home()
        paths += _steam_paths([home / ".steam" / "steam", home / ".local" / "share" / "Steam"])
        paths.append(_flatpak_wrapper())
    paths += _folder_paths()
    paths.append(shutil.which("blender") or "")

    found = {}
    for path in paths:
        if not path:
            continue
        exe = _as_blender(path)
        # lexists: a Microsoft Store alias is a link that is_file() can't follow.
        if exe.name.lower().startswith("blender") and os.path.lexists(exe) and not exe.is_dir():
            found.setdefault(os.path.normcase(os.path.abspath(exe)), exe)
    # Stable sort: at the same version, the order above decides.
    return sorted(found.values(), key=blender_version, reverse=True)


def _starts(exe: Path) -> bool:
    """Whether ``exe`` is a Blender that runs here (not a half-removed or foreign one)."""
    try:
        done = subprocess.run([str(exe), "--version"], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=_START_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return done.returncode == 0 and "blender" in (done.stdout or "").lower()


@lru_cache(maxsize=None)
def _detect(missing: str) -> Path:
    """The newest installed Blender that starts. ``missing`` is a ``BLENDER_PATH`` that
    isn't there, or empty. Cached: one command can convert thousands of files."""
    found = installed_blenders()
    for exe in found:
        if _starts(exe):
            major, minor = blender_version(exe)
            label = f"Blender {major}.{minor}" if major else "Blender"
            if missing:
                click.echo(f"Note: BLENDER_PATH ({missing}) is not there; using {label} at {exe}", err=True)
            else:
                click.echo(f"Using {label}: {exe}", err=True)
            return exe

    if found:
        what = "Blender was found but would not start: " + ", ".join(str(p) for p in found) + "."
    else:
        what = "Blender was not found on this computer."
    if missing:
        what += f" BLENDER_PATH is set to {missing}, which is not there."
    raise BlenderNotFound(
        f"{what} FBX needs it: install Blender from blender.org, or set BLENDER_PATH to your "
        f"blender.exe. In XI Model Viewer that is Settings > XI Tools > Blender. glTF exports "
        f"(.glb, .gltf) work without it.")


def find_blender() -> Path:
    """The Blender to run: ``BLENDER_PATH`` when it is there, else the newest installed one
    that starts. Raises :class:`BlenderNotFound` with a message for the user."""
    configured = str(cfg.BLENDER_PATH or "").strip().strip('"')
    if configured:
        exe = _as_blender(configured)
        if exe.is_file():
            return exe
    return _detect(configured)
