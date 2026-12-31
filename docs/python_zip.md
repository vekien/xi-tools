# python.zip: xi-tools without uv or Python

xi-tools releases after v1.20.0 have a second asset, `python.zip`: a Windows Python with all of
xi-tools' packages already installed. Unpacked over the xi-tools folder, it runs `xi` on a
machine that has no uv, no Python and no pip. Windows x64 only; Linux still uses uv.

```bat
venv\Scripts\xi --help
```

XI Model Viewer downloads and unpacks it during Install / Update. XI Zone Editor unpacks an
asset of this name too, and uses `python\python.exe` from it when it has no Python of its own.

## What is in it

| Path | What |
|---|---|
| `python/` | CPython 3.14 (python-build-standalone, the build uv installs), without Tk, headers, pip or the library's own tests |
| `python/Lib/site-packages/` | the packages, at the exact versions in `uv.lock` |
| `python/Lib/site-packages/xi-tools.pth` | puts the xi-tools `src` folder on the path, as a relative path so the folder can be moved |
| `venv/Scripts/xi.cmd` | runs `python -m xi` with that Python, ignoring `PYTHONHOME` and `PYTHONPATH` from the machine |

`xi.cmd` is in `venv/Scripts` because the viewer looks for `xi` in the folder itself, then
`.venv`, then `venv`. A folder that was set up with uv has a `.venv` and keeps using it.

## Building it

The release workflow (`.github/workflows/xi-tools-deploy.yml`) builds it in its own Windows
job. To build it yourself, on Windows with uv installed:

```bash
uv run --no-project python misc/scripts/build_python_zip.py --output dist/python.zip
```

It takes about half a minute and makes a zip of about 32 MB. Before zipping, the script runs
`xi --help` and imports every package from a folder with a space and an `&` in its name, with
nothing but Windows itself on the PATH, and stops if either fails.

A new dependency only has to be in `pyproject.toml` and `uv.lock` (and `requirements.txt`, as
before): the packages are installed from the lock file. They have to ship as wheels.
