# xi zone

Tools for FFXI **zones** — the static area geometry, placements, and effects baked into
a zone DAT (`ROM/<dir>/<dat>.DAT`). Mirrors the `xi zone` command group.

## Whole-zone

| Command | Doc | What it does |
|---|---|---|
| `zone json` | [zones.md](zones.md) | List every FFXI zone and its DAT path (via FTABLE) |
| `zone json --dev` | [prototype-zones.md](prototype-zones.md) | Also list the unreleased dev/prototype maps in `ROM/0/` — read this before parsing or publishing to one |
| — | [prototype-collision.md](prototype-collision.md) | Worked example: getting a `0x54` prototype zone playable — stride conversion, collision limits, what not to try |
| — | [viewer-prototype-town.md](viewer-prototype-town.md) | How the model viewer renders prototype/town DATs (ROM10/2/12): dual meshes, windmills, shadows, TOD |
| `zone export` | [export.md](export.md) | Export a whole zone (meshes + placements + textures) to GLB/FBX |
| `zone import` | [import.md](import.md) | Import an edited whole-zone GLB (move/rotate/scale/delete + mesh-merge) |
| `zone import-json` | [import-json.md](import-json.md) | Apply a JSON change-set from the web level editor |
| `bridge` | [import-json.md](import-json.md) | WebSocket backend the [xi-zone-editor](https://github.com/vekien/xi-zone-editor) talks to (`xi bridge --port 8777`) |
| `zone edit` | [edit.md](edit.md) | Recolour an existing zone in place: colours, per-texture settings, lighting and fog (`zone reset` undoes it) |
| `zone weather` | [weather.md](weather.md) | Give an existing zone another zone's weather: sky, lighting and fog in the DAT, the rotation in the server DB. Turns an indoor zone's environments into outdoor ones |
| (zone editor) | [mog_houses.md](mog_houses.md) | A custom zone in place of a mog house: the model numbers and DATs, Duplicate on a mog house, Replace a Mog House (a `copy` action) |
| `zone tags` | [tags.md](tags.md) | Show or set renderer tags stored in the DAT by mesh name (`mirror, reflect=0.9`), for VanaCore; the game ignores them |
| `zone lines` | [lines.md](lines.md) | List a zone's zone lines and where the server sends each; a `zone_lines` dats action moves or adds them (the box in the DAT, the `zonelines` row as SQL) |
| `zone reset` | [reset.md](reset.md) | Restore a zone DAT to pristine (undo all edits) |
| `zone new` | [templates.md](templates.md) | Create a custom zone (**requires** `--template <id>`; see [templates.md](templates.md)); optional `--sky <DAT>` to splice atmosphere |
| `zone delete` | — | Remove a custom zone (ID ≥ 400) — deletes DAT, zeros FTABLE10, prints server SQL |
| `zone package` | [package.md](package.md) | Bundle custom zones — DATs, FTABLE10/VTABLE10 in the game folder **and** every Ashita override tree, `zone.lua`, `scripts/zones/<name>/` — into one zip with a manifest |
| `zone patch-proto` | [prototype-zones.md](prototype-zones.md#converting-a-zone-so-the-client-can-read-it) | Convert a pre-production zone's `0x54` placement records to the `0x64` stride the retail client reads (idempotent) |
| `zone build-from-manifest` | — | Assemble a custom zone from a Godot designer `build_manifest.json`; reads biome + size from the manifest |
| `zone json --fx` | [../fx/README.md](../fx/README.md) | Inspect the zone's `0x05` VFX generators as JSON |
| `zone export --collision` | [collision.md](collision.md) | Export the player-collision mesh (MZB) to `.collision.obj` + `.mtl` + `.collision.json` |
| `zone import --add-collision` | [collision.md](collision.md) | Append new collision blockers from an authored `.obj` |
| `zone import-collision` | [collision.md](collision.md#replace-the-whole-collision--xi-zone-import-collision) | Replace (or append) the whole collision from an authored `.obj`; `--compact-buckets` for dense meshes |
| `zone navmesh` | [navmesh.md](navmesh.md) | Bake a server navmesh (`.nav`) from the zone's collision (native Recast/Detour) |
| `zone navmesh-info` | [navmesh.md](navmesh.md) | Inspect/validate a Detour `.nav` (ours or stock) |

`zone export` defaults to what the client actually draws: collision-only proxies,
far-distance stand-in copies are filtered out (`--with-collision-proxies`, `--with-far-lod`
add them back; `--no-subareas` drops the sub-area stand-ins, `--sub-areas` also writes each
sub-area as its own `<stem>_<id>` file, or with `--objects` a `<stem>_<id>/` folder of its
objects). `--zero-coords` puts every FBX at 0,0,0 with no rotation and records where each
goes back in the `.zone.json` — see [export.md](export.md#options).

## Individual objects — `object …`

The top-level [`object`](../object/README.md) group adds, edits, inspects, and removes single
placements: `json`, `export`, `import`, `clone`, `replace`, `set-placement`,
`swap-placement`, `delete`. The old `xi zone object` group remains as a hidden
compatibility alias.

## Reference

- **[format.md](format.md)** — the FFXI zone binary format (`0x2E` mesh, `0x1C` ZoneDef,
  decryption, the visibility structures).
- **[subareas.md](subareas.md)** — sub-areas (shop / building interiors, Ru'Aun's island
  platforms): the `0x36` trigger volumes, the stand-in file-id link, sub-area DAT
  resolution, every zone that has them, `zone export --sub-areas`, the editor and viewer.
- **[elevators.md](elevators.md)** — elevators / lifts: the `'@'` RID record, the two floor
  heights (`param/256 + record.Y`), paired antiphase motion, and viewer playback.
- **[doors.md](doors.md)** — doors: the `'_'` RID volume, the `wt_b/door/<rid>/open|clos`
  `0x07` routines that swing/slide the leaves, and how to drive an open/close-all toggle.
- **[collision.md](collision.md)** — player-collision mesh (MZB): export, edit, and append new blockers.
- **[navmesh.md](navmesh.md)** — server navmesh (`.nav`): bake from collision via the bundled
  native Recast/Detour lib, install, and validate. Built lib lives in
  [../../misc/tools/xi-navmesh/](../../misc/tools/xi-navmesh/README.md).

## Typical workflows

```bash
# Browse + edit visually, then write back
uv run xi bridge                         # backend for xi-zone-editor: move/rotate/scale, copy/paste, delete
#   → Changes ▸ Export JSON ▸ zone-changes.json
uv run xi zone import-json zone-changes.json

# Ship a custom zone (DATs + tables + override-tree tables + server Lua) as one zip
uv run xi zone package --zone 403 --dry-run
uv run xi zone package --zone 403

# Add a new prop from a model
uv run xi object export ROM/1/41 gaitou01     # get a GLB to base it on
uv run xi object import ROM/1/41 gaitou01.glb --name lamp --pos -8.8 0 -7.7 --rot 3.142 1.044 3.142

# Export collision mesh + edit + append blockers
uv run xi zone export ROM/1/41 --collision  # <stem>.collision.obj overlays the zone .glb
# author new blocker geometry in DCC (same (-x,-y,z) frame), export as blocker.obj
uv run xi zone import ROM/1/41 --add-collision blocker.obj

# Bake a server navmesh from the (edited) collision, then validate it
uv run xi zone navmesh ROM/1/41             # -> exports/zone/rom/1/41/41.nav
uv run xi zone navmesh-info exports/zone/rom/1/41/41.nav
#   copy to the server as navmeshes/<ZoneName>.nav (e.g. Lower_Jeuno.nav)

# Start over
uv run xi zone reset ROM/1/41
```
