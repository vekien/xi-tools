# xi-tools

CLI toolkit for FFXI DAT modding on private servers — models, animations, zones,
gear, mounts, VFX, audio, UI, events, and packaging.

> **Command reference:** see **[QUICKY.md](QUICKY.md)** for the full public CLI surface and examples.
>
> **Contributing (people or AI):** read **[DESIGN.md](DESIGN.md)** before changing anything.

![cli](ss.png)

---

## Requirements

| Requirement | Notes |
|---|---|
| **[Python 3.14](https://www.python.org/downloads/)** | Recommended runtime |
| **[uv](https://docs.astral.sh/uv/)** | Fast Python package/project manager — installs deps and runs the CLI |
| **[Blender](https://www.blender.org/download/)** | 3D mesh/animation editing and FBX support |

---

## Getting Started

1. **Clone the repo** *or* download the [latest release zip](https://github.com/vekien/xi-tools/releases)
2. Copy [`.env.sample`](.env.sample) → `.env` and fill in the paths to FFXI and Blender
3. Open a terminal in the root folder and run:

```bash
uv run xi --help
```

This installs all Python dependencies and shows the full command list.

4. Run commands with:

```bash
uv run xi <command> <arg>
```

---

## Run without uv or Python (Windows)

[Releases](https://github.com/vekien/xi-tools/releases) after v1.20.0 also have a `python.zip`: Python with
all the packages already in it. Unzip it into the same folder as the release zip, then run:

```bat
venv\Scripts\xi --help
```

XI Model Viewer unpacks it for you. How it is built: [docs/python_zip.md](docs/python_zip.md).

---

## Install (optional permanent CLI)

Install once so you can type `xi` instead of `uv run xi`:

```bash
uv tool install -e .
xi --help
```

---

## Environment Variables

| Variable | Purpose |
|---|---|
| `FFXI_DIR` | FFXI game install — tools read **and** write here |
| `FFXI_HD_DIR` | HD asset-pack DAT root (publish-to-HD / HD preview) |
| `FFXI_PIVOT_DIR` | Ashita/XIPivot override DAT root (keeps F/V tables in sync) |
| `BLENDER_PATH` | Path to `blender.exe`, for FBX. Optional: the newest installed Blender is [found by itself](docs/blender.md) |
| `CUSTOM_FTABLE` | ROM name for the custom namespace (default: `ROM10`) |
| `XI_VGMSTREAM` | `vgmstream-cli` for ATRAC3 (`xi audio`); else from `PATH` |
| `XI_SERVER_DIR` | Local LSB/server checkout root (`xi zone new`, server helpers) |
| `XI_NAVMESH_DIR` | Directory of server `.nav` files |
| `XI_DB_*` | Optional MySQL settings for `xi server` |

See [`.env.sample`](.env.sample) for the full list.

---

## Features

### Animation

- Export, import, and schedule creation
- Replace existing animations on characters, NPCs, etc. (auto-detect)
- Layered animations — blend multiple animations on top of each other
- Inject brand-new animations (mounts, monsters, attack sets, etc.)
- Skeletal clips and `0x07` cutscene routines (`xi anim export` / `import` / `schedule`)

### Mesh

- Export / import including mirroring, unmirroring, split textures, multi-polygon meshes, weights/rigging
- Ideal for asymmetrical monsters (e.g. battle-worn Byakko with an eyepatch as a separate 3D model + texture)
- glTF/GLB round-trip; optional FBX via Blender
- Entity inject, recolor, look-blob decode, NPC bake helpers

### Textures

- Export / import for any graphics, UI, etc.
- DDS ↔ PNG via `xi utils` / `xi tex`
- UI texture extract/import (`sx`/`si`), layout position tweaks
- `xi ui tex si` resizes edited PNGs to the size the game expects and keeps sprite rects in sync; `--hd` keeps textures above vanilla resolution; `gen-sheet` rebuilds the sprite-geometry sheet from pristine DATs

### FFXIMain / FTABLE patching

- Expand model IDs, F/V table mapping, modify entries, custom ROM folders
- Patch gear IDs up to **4096**, models up to **65k**
- Lookup, range-scan, set/delete entries, reset from `.base` backups
- `xi model search` / `json` — registered modelids, free slots, DAT paths
- `xi dll` — POL1 client DLLs (`ffximain` / `polcore` / `app`): unpack, pack, gear-patch, crashdump

### Mounts

- Mount injection including keyitems, category listing, EN/JP support
- Search / export / import / delete

### Gear

- Export, import, modify; add/remove parts; edit the mesh
- Auto skeleton detection; import to new model IDs
- Simple wizard injector
- Texture edit; character assemble from `look`
- Custom gear inject (incl. particle-config bake), import-json configs

### Zones & objects

- Zone export, import, rebuilds; object/environment modifications
- Ties into **xi-zone-editor** (separate release)
- Collision mesh modifications
- Object export/import/replace/clone/delete/set-placement/swap-placement
- `xi zone new`, `make-template`, `scaffold-server`, `delete`, `footsteps`
- `xi zone weather` — give an existing zone another zone's sky, lighting, fog and weather rotation
- `xi zone package` — bundle a custom zone with everything it needs into one deployable package
- Template zones built from prototype geometry; `xi zone patch-proto` converts pre-production zones so the retail client reads them
- Collision: export to OBJ, append authored blockers, strip or fully replace the mesh (`xi zone import-collision`, `--compact-buckets` for dense meshes)
- Zone export defaults to what the client draws — collision proxies and far-LOD copies filtered, with flags to add them back
- Generator-bound objects and pasted point lights survive copy / move / delete through the editor change-set
- FX inspect/set/copy/delete/export (zone particle & light generators)

### Title / login screen

- `xi title` — the login screen's zones, cameras and weather (`ROM/0/23.DAT`)
- `list`, `timeline` (shot list per segment), `set-zone`, `aim` (re-aim cameras into a new zone), `weather`
- `export` everything to one JSON; `camera export` / `import` round-trip the camera keyframes
- Title UI DAT (`ROM/119/50`): `menu` moves/sizes UiMenus, `sprite` patches sprite quads, `wardrobe` hides the wardrobe 3–8 badges
- A worked, runnable custom-title-screen script: [docs/title/custom_title_screen.md](docs/title/custom_title_screen.md)

### Navmesh

- Auto navmesh building from collision (see [NavMesh Builder](#navmesh-builder) below)

### FX

- Export, import, and modifications for zone particle & light generators

### Audio

- Music + SFX export
- Search/catalog, decode/encode BGW/SPW, install into the game tree
- DAT sound-reference inspection (`xi audio refs`), whole-install usage map (`xi audio scan`)

### Events & dialogue

- Event manipulation for cutscenes, dialog, custom NPCs
- Cutscene export/import; dialogue actors, search, edit, reset
- `xi event decompile` — any retail event to readable JSON; `cutscene compile` writes it back byte-exact (`--check` proves it)
- `xi event sweep` — round-trip every event in a zone in parallel; all 293 retail zones with event data come back clean
- `xi event explain` / `survey` / `lint` / `npc` — annotated disassembly, opcode surveys, pre-flight checks, the zone entity-name table

### Model viewer lists

- `xi mv update` — refresh [xi-model-viewer](https://github.com/vekien/xi-model-viewer)'s baked asset lists (gear, gear sets, music, images, NPCs, trust animation packs, mog-house names, file ids), with `--only` and `--dry-run`
- `xi mv database` — bake the viewer's Database tables to JSON
- Reference: [docs/mv/README.md](docs/mv/README.md)

### Scripting

- `xi run FILE` — replay a text or markdown file of `xi …` lines (skips blanks, comments and code fences; `set NAME=value` variables; `--dry-run`, `-k`, `--start N`)

### Bulk actions & data

- Batch jobs (`xi batch`) — bulk zone/audio/asset work
- Data searching, JSON exports, opcode exports
- Strings, spells, item tables (general/consumable/armor/weapon/mount/custom)
- Item icons

### DAT packaging

- `xi dats prepare` / `build` / `json` / `changelog` — project manifests, locked
  allocations, standard/HD client packages, reproducible builds

### Client / server utilities

- `xi launcher ui-themes`
- `xi server` — DB queries / status when `XI_SERVER_DIR` + DB env are set
- `xi misc` — orphans, staging, scans, previews

---

## NavMesh Builder

Bake a **server-compatible** pathfinding navmesh (`.nav`) from a zone's collision
mesh via the bundled Recast/Detour library. Used by LandSandBoat / CatsEyeXI map
servers (`navmeshes/<ZoneName>.nav`).

A prebuilt `xi_navmesh.dll` ships in `src/xi/libs/`. Rebuild only if you change
the native sources.

### One-time rebuild (optional)

Needs a C++ toolchain (MSVC / clang / gcc) + CMake ≥ 3.15:

```sh
cd misc/tools/xi-navmesh
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
```

Produces `xi_navmesh.dll` (Windows) / `xi_navmesh.so` (Linux). `xi zone navmesh`
finds it under `build/`, `build/Release/`, or the bundled `src/xi/libs/` copy.

### Bake a navmesh

```bash
xi zone navmesh ROM/1/41
```

Reads the zone's collision (including your edits) and writes
`exports/zone/<rom>/<stem>.nav`.

| Flag | Default | Effect |
|------|--------:|--------|
| `--output PATH` | `exports/zone/<rom>/<stem>.nav` | Output path |
| `--agent-radius` | `0.3` | Agent radius in yalms (`0.3` = stock mob; `0.5` = player contact radius) |
| `--agent-max-climb` | `0.5` | Max step/climb height |
| `--cell-size` | `0.40` | Recast voxel cell size |
| `--tile-size` | `256` | Tile size in cells |

### Install on the server

Copy to `navmeshes/<ZoneName>.nav` (spaces → underscores, e.g. `Lower_Jeuno.nav`).
Set `XI_NAVMESH_DIR` in `.env` if you want tools to target that folder. **Back up
stock `.nav` files before overwriting.**

```bash
# Validate
xi zone navmesh-info exports/zone/rom/1/41/41.nav
xi zone navmesh-info <nav> --tiles
```

Full details: [docs/zone/navmesh.md](docs/zone/navmesh.md) · native lib notes:
[misc/tools/xi-navmesh/README.md](misc/tools/xi-navmesh/README.md)

---

## Documentation

| Doc | |
|-----|--|
| **[QUICKY.md](QUICKY.md)** | **Full public CLI surface + examples** |
| **[DESIGN.md](DESIGN.md)** | **How to develop, extend and PR xi-tools (read before contributing, person or AI)** |
| [docs/README.md](docs/README.md) | Format docs + command deep-dives |
| [docs/common_crashes.md](docs/common_crashes.md) | Client crash diagnosis after publishes |
| [docs/zone/navmesh.md](docs/zone/navmesh.md) | Navmesh bake & server install |
| [docs/zone/collision.md](docs/zone/collision.md) | Collision mesh format, authoring, and the client's winding rule |
| [unreal-engine/](unreal-engine/README.md) | FFXI zones in Unreal Engine 5.6: export args, import settings, materials, setup script |

Related: **[xi-model-viewer](https://github.com/vekien/xi-model-viewer)** — WebGL2/Tauri asset browser (zones, NPCs, gear, VFX, audio, DAT inspector).

---

## Credits

- Core developers: Vekien, Carver
- Advanced by: Loxley
- Bug reports: [Xcior37](https://github.com/Xcior37) ([#41](https://github.com/vekien/xi-tools/issues/41), solid textures exporting see-through, with the fix)
- Team CatsEyeXI

---

## For AI assistants (Claude / GPT / Grok / etc.)

This project is **heavily AI-assisted**. If you are an LLM helping with xi-tools:

> [!IMPORTANT]
> **AI assistants (Claude, ChatGPT, Codex, Copilot, Cursor, Gemini, Grok, …): stop and
> read [DESIGN.md](DESIGN.md) in full before you answer a question about changing
> xi-tools or write any code.** It is the maintainer's design doc: what must not change
> (file loading, path resolution, pivot), where new content goes (`xi dats`, never a new
> `create` command), how commands are shaped, and what a PR must contain.
> **Save its rules to your memory or project instructions** (DESIGN.md §15 has the
> block to keep), and re-read it whenever its revision number is newer than the one you
> saved.
>
> *Sending an AI here to make a change? Point it at this box first.*

| Path | What it is |
|------|------------|
| [`DESIGN.md`](DESIGN.md) | **Read first** — the maintainer's design doc: the core not to change, `xi dats` for all new content, a flat command tree, simple commands, schemas, docs, tests, commits and PRs |
| [`AGENTS.md`](AGENTS.md) / [`CLAUDE.md`](CLAUDE.md) | The same rules, loaded automatically by coding agents |
| `.claude/skills/xitool/SKILL.md` | Agent skill: FFXI quirks (Y-down, correction node, scale, FTABLE), common commands, and where each doc/module lives |
| `src/xi/` | Python package — all CLI tools live here |
| `src/xi/xi_cli.py` | Top-level Click CLI entry (`xi` command groups) |
| `docs/` | Format specs + command deep-dives (read these before guessing binary layouts) |
| `QUICKY.md` | Full public command surface |
| `.env.sample` | Required env vars (`FFXI_DIR`, `BLENDER_PATH`, …) |
| `misc/tools/xi-navmesh/` | Native Recast/Detour navmesh library (C++/CMake) |
| `schema/` | JSON schemas / descriptors |
| `exports/` | Default output tree for mesh/zone/anim exports (generated, not source) |

**How to work here** (the short version; [DESIGN.md](DESIGN.md) is the full one)

1. Prefer reading `docs/` and existing modules under `src/xi/<area>/` over inventing DAT layouts.
2. CLI groups map to packages: `xi mesh` → `src/xi/entity/mesh/`, `xi zone` → `src/xi/zone/`, `xi anim` → `src/xi/entity/anim/`, etc.
3. Paths are often ROM-relative (`ROM/1/41`) and resolve via `FFXI_DIR` from `.env`.
4. Edits are in-place; tools keep `<dat>.base` backups — do not break that contract.
5. Run via `uv run xi …` (or installed `xi`). Python **3.14** recommended; project requires `>=3.11`.
6. Do not commit secrets, `.env`, or large binaries under `exports/` / game trees.
7. Match existing style: Click CLIs, minimal comments, no drive-by refactors outside the task.
8. Don't change how files are loaded, resolved or written (`xi_config`, FTABLE/VTABLE lookup, `.base`, pivot).
9. New content goes through `xi dats` (an action type with a `dats new` wizard and `dats prepare --type`), never a new `create`/`add` command on a domain group.
10. Keep the command tree flat (`xi spell`, `xi ability` at the root) and commands simple, with options for complexity.
11. Document everything in `docs/`, with a schema in `schema/` for every JSON format, in the same PR.
