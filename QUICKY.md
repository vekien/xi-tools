# xi quick command list

Paths can be ROM-relative, for example `ROM/1/41`, and resolve against `FFXI_DIR`.

An import reads what its export wrote (`exports/<area>/…`); `--source-dir DIR` points `tex import`,
`ui tex si`, `mesh import`, `gear import`, `anim import` and `zone import` at another folder.

This lists the current public CLI command surface. Hidden compatibility aliases are not included.

## Top Level

```text
xi anim
xi audio
xi batch
xi bridge
xi dats
xi entity
xi event
xi dll
xi ftable
xi fx
xi gear
xi launcher
xi mesh
xi misc
xi model
xi mount
xi object
xi run
xi server
xi tex
xi ui
xi utils
xi zone
```

## Bridge (zone editor backend)

```text
xi bridge
xi bridge --host 127.0.0.1 --port 8777 --idle-secs 90
```

WebSocket at `ws://HOST:PORT/ws`. Used by xi-zone-editor; exits after idle-secs with no clients.

## Dats Packages

```text
xi dats json
xi dats prepare
xi dats build                    # --pivot: into FFXI_PIVOT_DIR instead of FFXI_DIR
                                 # applies on top; --reset: the tables it edits reset to the install's .base first
                                 #   (--reset --pivot: the install's .base, else its file, into the pivot folder)
xi dats build --list [--reset]   # the projects of projects/build_list.json (NAME --list: projects/NAME.json)
                                 #   in order; --reset resets every table they edit once, first
xi dats build LIST.json          # a build list file is built as one without --list
                                 # anim actions: --hd also edits FFXI_HD_DIR's own copy of the model
                                 # abilities: --apply-db [--db-row ID] --clone-from X --server-id ID
                                 #   --menu-record [--menu-name T] --lua-stub (docs/dats/README.md)
xi dats new                      # --pivot: the same for the wizard
xi dats package                  # an ability's client menu record ships with it (114.DAT + names)
xi dats release
xi dats changelog
xi dats undo                     # --apply-db: also revert an ability's DB row and delete its Lua stub;
                                 #   without it the manifest is kept (actions marked undone) while they remain
```

### Example: custom mesh end-to-end

```text
# 1. Export source DAT to editable GLB (+ split textures + FBX)
xi mesh export ROM/351/102 --split-tex --fbx
xi mesh export ROM/93/114 --all-parts     # weapon / armor: rigged to its race's skeleton (--race to override)

# 2. Prepare a project manifest — writes projects/battle_worn_byakko.json
xi dats prepare exports/mesh/rom/351/102/102_schema.json --project battle_worn_byakko --replace

# 3. Build (auto-resolves projects/battle_worn_byakko.json) — writes DAT + patches FTABLE
xi dats build battle_worn_byakko
```

## Model / Mesh / Anim

```text
xi model search
xi model json

xi mesh export
xi mesh import
xi mesh json

xi anim export
xi anim import
xi anim list
xi anim ws                     # weapon-skill animation number -> per-race motion DAT
xi anim json
xi anim schedule
xi anim schedule list
xi anim schedule add
xi anim schedule create
xi anim schedule copy
xi anim schedule edit
```

## Ability presentations (motion + VFX + sound timelines)

```text
xi ability inspect ja:N          # job-ability animation N -> flattened main timeline
xi ability inspect spell:N       # spell index N
xi ability inspect ws:N[:RACE]   # weapon-skill animation N (per race)
xi ability inspect ROM/x/y       # any DAT; --routine TAG, --all, --json
xi ability recipe SPEC           # starter recipe reproducing one source
xi ability compose recipe.json   # recipe -> new DAT(s) (motion A + vfx B + sound C)
                                 #   a weapon skill: one DAT per race in retail's folders, hf_1 { <dir> {…, main}
                                 #   hf_1 {clips, traces} } (docs/ability/mixer.md#folders)
                                 #   recipe "generators" / "curves": in-place edits to the carried particle
                                 #   generators (tint, scale, spawn rate, texture id) and keyframe curves,
                                 #   by lane + source name (docs/ability/mixer.md#generator-edits)
                                 #   recipe "textures": a PNG (data: URI, or a .png beside the recipe) in place of a
                                 #   lane's 0x20 texture (by id, plus its 16-char "name" where a DAT repeats an id),
                                 #   DXT3 via texconv; --json lists replacements and renames
                                 #   (docs/ability/mixer.md#textures)
                                 #   an event with no "from" is a lock, hit or link added by hand: its own "raw"
                                 #   bytes, in every race's DAT; a link the game won't find is a warning
                                 #   (docs/ability/mixer.md#locks-hits-and-links)
xi ability publish L.mix.json    # = dats prepare --type ability + dats build (--dry-run first; --animation-from N)
                                 #   a mix file: *.mix.json (the old *.recipe.json is still read everywhere)
                                 #   a custom-band weapon skill from non-weapon-skill motion registers retail's
                                 #   160-byte [dumm] placeholder as each race's two waist companions
                                 #   leaves projects/abilities/<slug>/: the SQL, a copy of every DAT
                                 #   placed at its ROM path, placements.json (docs/ability/mixer.md#the-publish-folder)
                                 #   --apply-db --clone-from fire: update / insert the server row (xi-tools .env XI_DB_*)
                                 #   --menu-record: the client menu record at the same id (blank retail rows only)
                                 #   --lua-stub: the server script for a row it created (XI_SERVER_DIR)
                                 #   (docs/ability/mixer.md#database-update-client-menu-record-lua-stub)
xi ability slots [--pivot]       # weapon-skill numbers 264–271 + the custom band 272–527: free, or what holds each
xi dats new                      # wizard: "Ability" content type; or: xi dats prepare L.mix.json --project P
xi mv update --only abilities    # the mixer's pick list (mv/lists/abilities.json)
```

## Spell / command menu records (new spell and job-ability ids)

```text
xi dats prepare X.spell.json --project P     # a definition (schema/spell_definition.json): clone retail spell N + names/fields
xi dats prepare X.command.json --project P   # same for a job ability / weapon skill row (schema/command_definition.json)
xi dats build P [--dry-run] [--pivot]        # grows ROM/118/114.DAT, writes the record + EN/JP names/help, records the id
xi dats new [--pivot]                        # wizard: "Spell menu record" / "Command menu record"
xi ui spells search NAME [--abilities]       # id, MP, cast/recast, learnable jobs (decoded records; --pivot)
# ids past 1023 (spells) / 2815 (commands) need a client plugin such as cexislots — the build warns
```

## Database records (item, key item, title … edits — docs/database/README.md)

```text
xi dats prepare edits.json --project P [--merge]   # a list of edits (schema/database.json) -> action database.<name>
xi dats build P [--dry-run] [--pivot]              # patches the records (EN + JP, legacy or retail DATs), writes P.sql (proposed, never run)
                                                   #   an edit with "add": whole new items from fields into any item table
xi dats new [--pivot]                              # wizard: "Database records" — table, id, then field=value lines
xi dats undo P                                     # every record back to what it held; its SQL section removed
xi database grow ROM/181/72.DAT 4096               # a table grown once (d_msg, item or event-message), its .base too
xi database json mobSkills --search breath        # a table's rows as JSON (mob skills joined with the server's rows)
xi database search mobSkills "foot kick"          # find rows by id or text
                                                   #   --fill-from ROW | --fill-hex HEX, --pivot, --dry-run
# spellData / abilityData: {"table": "spellData", "id": 1, "set": {"mp": 5, "levels": {"RDM": 1}}}
# a new record: "copy_from": <id> (was "like"); exact bytes: "hex" (a whole record)
# by path: {"table": "ROM/181/72.DAT", "id": 5, "strings": {"sub0": "…"}}
#          {"table": "ROM/288/80.DAT", "layout": "armor", "id": 1030, "set": {"level": 75}}
```

## Zone dialog lines (docs/dialog/zone_dialog.md)

```text
xi dats prepare lines.json --project P [--merge]    # {"zone": 245, "lines": [...]} (schema/zone_dialog.json)
xi dats prepare lines.json --project P --type zone_dialog --zone 245   # a bare list of lines
xi dats build P [--dry-run] [--pivot]               # the zone's EN + JP dialog tables; "new" lines grow both
xi dats new [--pivot]                               # wizard: "Zone dialog" — zone, line id, new text (old=>new)
```

## Zone NPCs (docs/zone/zone_npcs.md)

```text
xi dats prepare npcs.json --project P [--merge]     # {"zone": 245, "npcs": [...]} (schema/zone_npcs.json)
xi dats build P [--dry-run] [--pivot]               # the zone's name table; npc_list rows -> P.sql (proposed, never run)
xi dats new [--pivot]                               # wizard: "Zone NPCs" — rename by id, or new (name, model, status)
```

## Zone lines (docs/zone/lines.md)

```text
xi zone lines 236 [--all] [--json]                  # a zone's exits, their arrival markers, where the server sends each
xi dats prepare lines.json --project P [--merge]    # {"zone": 236, "exits": [...]} (schema/zone_lines.json)
xi dats build P [--dry-run] [--pivot]               # the 0x36 boxes in both zones; zonelines rows -> P.sql (proposed, never run)
xi dats new [--pivot]                               # wizard: "Zone lines" — move one by id, or new (box, to zone + point)
```

## Zone events (docs/events/zone_events.md)

```text
xi dats prepare cutscene.json --project P [--zone N] [--camera ROM10/490/55.DAT]   # one cutscene -> the zone's action
xi dats prepare events.json --project P [--merge]   # {"zone": 243, "events": [...]} (schema/zone_events.json)
xi dats build P [--dry-run] [--pivot]               # event + EN/JP dialog tables, camera scene DAT; P.lua + P.sql (never run)
xi dats new [--pivot]                               # wizard: "Zone events" — zone, then a cutscene file or a dialogue
xi event cutscene compile cs.json [--dry-run]       # the same, prepared + built (project: the zone's name)
xi event dialogue new 245 --json lines.json --actor 0x010F5022   # a dialogue event, prepared + built
xi dats undo P                                      # every block and line back; camera DATs removed
```

## Copy a file as it is (docs/dats/README.md)

```text
xi dats prepare rom/ROM/119/51.DAT --project P --type copy   # target guessed from the path: ROM/119/51.DAT
xi dats prepare music067.bgw --project P --type copy --target sound9/win/music/data/music067.bgw
xi dats prepare 206.DAT --project P --type copy --target ROM10/20/0.DAT --file-id 424764   # a new DAT: register its file id
xi dats build P [--dry-run] [--pivot]               # written as it is; the install keeps <file>.base
xi dats new [--pivot]                               # wizard: "Copy a file as it is"
xi dats undo P                                      # install: .base back; pivot: the copy deleted
```

## A clip for a model, and the routine that fires it (docs/anim/schedule.md)

```text
xi dats prepare ROM6/0/4 --type anim --source-clip wz60 --target ROM/3/59 --clip gbw0 --project P
                                                    # a bank's clip into the goblin, routine gbw0
                                                    #   (--tag T --loops N --blend N --no-schedule)
xi dats prepare 59_wave.gltf --target ROM/3/59 --clip wav0 --project P   # a .gltf: no --type needed
xi dats build P [--dry-run] [--pivot] [--hd]        # --hd: the HD pack's own copy too (its .base kept)
xi dats new [--pivot]                               # wizard: "Animation"
xi dats undo P                                      # each copy's own clip and routine back
```

## Entity

```text
xi entity list
xi entity inject
xi entity recommend
xi entity recolor
xi entity look
xi entity mesh export
xi entity mesh import
```

## Gear

```text
xi gear search
xi gear list
xi gear json
xi gear export
xi gear pose
xi gear import
xi gear edit
xi gear character
xi gear inject
xi gear import-json
xi gear recolor
```

## Mounts

```text
xi mount search
xi mount list
xi mount json
xi mount export
xi mount import
xi mount inject
xi mount delete
```

## Zones / Objects / FX

```text
xi zone search
xi zone list
xi zone json
xi zone export
xi zone tree
xi zone import
xi zone import-json
xi zone inject              # hidden alias: a zone_clone dats action (prepare + build)
                            # files of your own instead of the retail zone's: dats prepare <recipe> --zone-file model=PATH
xi zone reset
xi zone build-from-manifest
xi zone navmesh
xi zone navmesh-info
xi zone new
xi zone make-template
xi zone scaffold-server
xi zone delete
xi zone footsteps
xi zone package             # bundle custom zones (DATs, tables, override-tree tables, server Lua) into one zip
xi zone patch-proto         # convert a prototype zone's 0x54 placement records to retail 0x64
xi zone import-collision    # replace/append the whole collision from an OBJ (--compact-buckets, --reset)
xi zone edit                # recolour an existing zone in place (--hue, --texture, --range, --fog-tint …)
xi zone weather             # give an existing zone another zone's weather (--from ZONE, --no-apply-db, --dry-run)
xi zone check               # a zone model's structure + the client's limits (--all, --base ZONE, --json)
xi zone tags                # renderer tags in a zone DAT, by mesh (--set "xi_mirror=mirror, reflect=0.9", --clear, --json)
xi zone lines               # a zone's zone lines and their server rows (--all, --json); change them with a zone_lines action
xi zone fx
xi zone fx list

# zone export defaults to what the client draws; add the filtered classes back:
xi zone export ROM/23/95 --with-collision-proxies --with-far-lod
# drop the sub-area stand-ins (closed shop rooms, Ru'Aun's low-poly island platforms)
xi zone export ROM/1/41 --no-subareas
# + each sub-area from its own DAT as <stem>_<id>: 41 + 41_454 ... 41_466 (Ru'Aun: 107 + 107_524 ... 107_539)
xi zone export ROM/1/41 --sub-areas --fbx
# one file per mesh, and each sub-area's meshes in a 41_<id>/ folder
xi zone export ROM/1/41 --objects --sub-areas --fbx
# every FBX at 0,0,0 with no rotation; 41.zone.json says where each goes back (also mesh export / gear pose)
xi zone export ROM/1/41 --unreal --objects --sub-areas --zero-coords
# for Unreal/Unity/Godot: un-mirrored, CCW winding, mirrored tiles baked, terrain welded across UV seams
xi zone export ROM/0/127 --fbx --right-handed --weld-seams
# Unreal preset (= --right-handed --opaque --fbx + raw linear vertex colours + hidden duplicate tris dropped
#   + foliage split into cutout/solid materials, wind weights in UV channel 1, one PNG per texture)
# then import + run unreal-engine/ffxi_zone_setup.py - see unreal-engine/README.md
xi zone export ROM/0/124 --unreal --no-sky --no-vfx
# (Test) Alpha Split Mesh: two FBX (opaque base + separated ground decals) so decals stop z-fighting in Unreal
xi zone export ROM/1/41 --alpha-split-mesh --right-handed

xi object json
xi object export
xi object import
xi object replace
xi object clone
xi object delete
xi object set-placement
xi object swap-placement

# also available as xi zone object …
xi zone object list
xi zone object export
xi zone object import
xi zone object replace
xi zone object clone
xi zone object delete
xi zone object set-placement
xi zone object swap-placement

xi fx json
xi fx list
xi fx dump
xi fx set
xi fx copy
xi fx copy-group
xi fx delete
xi fx delete-group
xi fx export
```

## Audio

```text
xi audio search
xi audio json
xi audio export
xi audio decode
xi audio info
xi audio refs
xi audio scan
xi audio import
xi audio install

xi audio music list
xi audio music export
xi audio sfx list
xi audio sfx export
```

## Textures / UI

```text
xi tex json
xi tex list
xi tex export
xi tex import
xi tex normals              # name normal maps for VanaCore texture packs (docs/tex/normals.md)

xi ui tex
xi ui tex export
xi ui tex import
xi ui tex list
xi ui tex sx
xi ui tex si

# Title/login screen (titlwin 1024×1024, expansion logos ex1us/ex2us/ex5us)
xi ui tex sx ROM/119/50.DAT
xi ui tex si ROM/119/50.DAT

# Lobby (xilogo — PlayOnline/FFXI logo, JP expansion logos)
xi ui tex sx ROM/0/2.DAT
xi ui tex si ROM/0/2.DAT

# --ffxi overrides FFXI_DIR for one command (e.g. edit the pivot/override copy)
xi ui tex sx ROM/119/50.DAT --ffxi "<FFXI_PIVOT_DIR>"
xi ui tex si ROM/119/50.DAT --ffxi "<FFXI_PIVOT_DIR>"

# Edited PNGs are resampled to the size the game expects (titlwin -> 1024, ex1us -> 256)
xi ui tex si ROM/119/50.DAT
xi ui tex si ROM/119/50.DAT --no-resize        # import textures, leave rects alone
xi ui tex si ROM/119/50.DAT --repair-rects     # rebuild rects from the reference sheet
xi ui tex si rom/ROM/119/50.DAT --source-dir content/title   # PNGs from another folder (only read)

# Go past vanilla resolution: keep a bigger PNG and scale its sprite rects to match
xi ui tex si ROM/119/50.DAT --hd
xi ui tex si ROM/119/50.DAT --hd-only ex1us

# Rebuild the sprite-geometry sheet from PRISTINE (retail) DATs
xi ui gen-sheet
xi ui gen-sheet ROM/119/50.DAT ROM/119/51.DAT ROM/280/15.DAT

xi title
xi title export                               # everything -> exports/title/data.json
xi title list                                 # title screen zones, cameras, weather
xi title weather --section 12
xi title timeline                             # shot list per segment (--json to save)
xi title set-zone 12 115                      # swap a segment's zone
xi title aim 12                               # re-aim a segment's cameras into its new zone
xi title swap-sections 4 12                   # exchange two whole segments (see docs/HANDOVER.md §1.6)
xi title camera export                        # -> exports/title/camera.json (exact round trip)
xi title camera import                        # <- exports/title/camera.json
xi title import exports/title/data.json       # cameras (+ --timing) back from the full export

# Title UI DAT (ROM/119/50): menus, sprites, wardrobe badges
xi title menu ROM/119/50.DAT                  # list / move / size / nav the loby UiMenus
xi title sprite ROM/119/50.DAT --list-owners  # 0x31 sprites: dest quads + src rects (--dx/--dy/--hide …)
xi title wardrobe ROM/119/50.DAT              # list the wardrobe 3-8 icons + digits
xi title wardrobe ROM/119/50.DAT --hide       # …and hide them (--no-icons / --no-digits)

xi ui layout
xi ui layout damv-pos
xi ui layout menu-pos
xi ui layout mnc2-pos
xi ui layout sel-pos

xi ui strings
xi ui strings list
xi ui strings search
xi ui strings import
xi ui strings export

xi ui spells
xi ui spells search
xi ui spells export
xi ui spells import
```

## UI Items

```text
xi ui items
xi ui items search
xi ui items export

xi ui items icon
xi ui items icon export
xi ui items icon import

xi ui items general
xi ui items general search
xi ui items general export
xi ui items general json
xi ui items general import
xi ui items general inject
xi ui items general new

xi ui items consumable
xi ui items consumable search
xi ui items consumable export
xi ui items consumable json
xi ui items consumable import
xi ui items consumable inject
xi ui items consumable new

xi ui items puppet
xi ui items puppet search
xi ui items puppet export
xi ui items puppet json
xi ui items puppet import
xi ui items puppet inject
xi ui items puppet new

xi ui items armor
xi ui items armor search
xi ui items armor export
xi ui items armor json
xi ui items armor import
xi ui items armor inject
xi ui items armor new

xi ui items weapon
xi ui items weapon search
xi ui items weapon export
xi ui items weapon json
xi ui items weapon import
xi ui items weapon inject
xi ui items weapon new

xi ui items monstrosity
xi ui items monstrosity search
xi ui items monstrosity export
xi ui items monstrosity json
xi ui items monstrosity import
xi ui items monstrosity inject
xi ui items monstrosity new

xi ui items mount
xi ui items mount search
xi ui items mount list
xi ui items mount export
xi ui items mount export-all
xi ui items mount inject
xi ui items mount import
```

## FTABLE

```text
xi ftable expand
xi ftable expand entity
xi ftable expand gear
xi ftable expand --no-dll          # tables + gear windows, FFXiMain.dll left alone (cexidats patches it)
xi ftable reset
xi ftable json
xi ftable list
xi ftable tables
xi ftable info
xi ftable lookup
xi ftable range-scan
xi ftable compare
xi ftable delete
xi ftable set
```

## Model Viewer Lists

Refreshes the JSON catalogues in `mv/lists` that the model viewer loads. Every
target is append-only — curated names, labels and groupings are never rewritten.

```text
xi mv update
xi mv update --only gear,music
xi mv update --only images,npcs --dry-run
xi mv update --only file-ids
xi mv update --only zone-names          # curated mog-house names onto zones.json

xi mv database                          # item + d_msg tables -> mv/db/<table>.<lang>.json
xi mv database --only armor,weapons --lang en
```

Full reference: [docs/mv/README.md](docs/mv/README.md).

| Target | Source | What it adds |
|---|---|---|
| `gear` | FFXiMain race tables → FTABLE | missing gear model ids per race/slot (+ fishing rods as `rod: true` Ranged rows) |
| `gear-sets` | `gear_sets.json` + existing labels | `set` on each gear row (content set) |
| `gear-labels` | `(JOB Set)` label suffix | rewrites to `JOB - Name` |
| `ws-unreleased` | `FFXiMain.dll` extended WS bank | animations 256-271 as a **WS (Unreleased)** action category |
| `music` | `sound*/win/music/data` | unnamed `music*.bgw` |
| `sfx` | `sound*/win/se` | unnamed `se*` folders and `.spw` |
| `zone-music` | `zone_settings.sql` | full rebuild of the zone → BGM map |
| `effects` | spell / ability / weapon-skill animation → file_id | missing VFX DATs |
| `images` | DAT section scan (textures only) | missing map, UI and cutscene art |
| `npcs` | modelid → file_id → DAT, named from `mob_pools` / `npc_list` | missing entity models |
| `npc-anims` | `Directory (0x01)` sections in the model DAT | `anims` packs on trusts / multi-form monsters that borrow clips from other DATs |
| `zone-names` | `MOG_HOUSE_NAMES` in `xi.zone.xi_list` | hand-verified mog-house names on `zones.json` rows |
| `file-ids` | reverse FTABLE/VTABLE | `fileId` on every row in every list |
| `abilities` | every JA / spell / WS DAT + server SQL names | full rebuild of `abilities.json`, the Ability Mixer's pick list |
| _(always, last)_ | the lists themselves | `manifest.json` — what publishes a list to the model viewer |

VFX file_id bands (`offset + animation`): spells `2800`, job abilities `4412`,
weapon skills `4912`. `mob_skills` and `item_usable` animations are *not* file
ids — they index the caster's own motion set (for PC skeletons: the per-race
weapon-skill banks, `xi anim ws N`, docs/anim/weapon-skills.md).

`gear-sets` writes a single `set` field holding every bucket: Artifact, Relic
and Empyrean (read off the existing `(JOB Set)` label suffix), `Ebur / Furia /
Ebon` (one merged bucket, matched by name prefix), and the content sets Prime
Weapons, Aeonic Weapons, Mythic Weapons, Abjuration and Limbus (matched by name
against `src/xi/mv/gear_sets.json`). Omen has no bucket on purpose — see the
`_comment` in that file.

`gear-labels` then rewrites `Wizard's Coat (BLM Artifact)` to
`BLM - Wizard's Coat`; the set is preserved in `set` first, so nothing is lost.
Only brackets starting with a real job code are touched — `(119 AG)`,
`(Stage 5)`, `(SU5)` and friends are left alone — and a job code paired with an
unknown set keyword is reported rather than renamed, since that is a typo in the
label rather than a set we lack.

## Batch

```text
xi batch zone_object_list_dump
xi batch zone_fbx
xi batch zone_asset_icons
xi batch pack_sprites
xi batch audio_music
xi batch audio_sfx
xi batch dat_header_dump
```

## Run (script of commands)

```text
xi run FILE                 # run each `xi …` line in FILE; skips blanks, `#` comments, ``` fences
xi run FILE --dry-run       # print the expanded commands only
xi run FILE -k              # keep going past a failing line
xi run FILE --start 12      # resume from line 12 (printed when a run stops)
```

`set NAME=value` lines define `%NAME%` (or `${NAME}`) for later lines, so a pasted
batch-style script such as `docs/title/custom_title_screen.md` runs as-is. Lines may start
with `xi`, `uv run xi` or the bare group; a trailing `\` or `^` continues onto the next line.

## Events

```text
xi event explain 243 Laityn                   # annotated disassembly of an NPC's events (--event N, --list)
xi event decompile 252 0x010FC08F --event 9506 -o oseem.json --check   # retail -> xi.cutscene.v1 JSON, prove the round trip
xi event sweep 243 --check --jobs 8           # decompile (+ recompile/compare) every event of a zone (--summary sweep.tsv)
xi event survey --op 0x71 --sub 0x12          # every use of an opcode across all zones
xi event lint 243 0x010F3075 --event 10196    # pre-flight checks before compiling
xi event npc list 243                         # zone entity-name table: ids, gaps, next free id
xi event npc add 243 "Name" --gap 10          # register a name for a new NPC id

xi event cutscene
xi event cutscene export
xi event cutscene import
xi event cutscene compile my_event.json       # JSON -> a zone_events action, built (docs/events/zone_events.md)

xi event dialogue
xi event dialogue actors
xi event dialogue new                          # a dialogue event through a zone_events action
xi event dialogue export
xi event dialogue search
xi event dialogue info
xi event dialogue edit
xi event dialogue reset
```

## Client DLLs (POL1) / Launcher / Utils

POL1-packed modules. Docs: `docs/reference/dll.md`, `ffximain.md`, `polcore.md`, `app.md`.

```text
xi dll list
xi dll ffximain unpack
xi dll ffximain pack
xi dll ffximain sig-audit OLD NEW --src DIR   # a project's byte patterns vs two builds
xi dll ffximain text-dump
xi dll ffximain gear-groups
xi dll ffximain gear-patch
xi dll ffximain crashdump
xi dll ffximain crashdump --list
xi dll polcore unpack
xi dll polcore pack
xi dll app unpack
xi dll app pack

# examples
xi dll polcore unpack --dll PATH --output misc/polcore_unpacked.dll
xi dll ffximain pack --unpacked misc/FFXiMain_unpacked.dll --template PATH
xi dll ffximain crashdump
xi dll ffximain crashdump path/to/pol.exe.1234.dmp

xi launcher ui-themes

xi utils dds2png
xi utils png2dds
```

## Misc / Server

```text
xi misc scan
xi misc trace
xi misc preview
xi misc stage
xi misc orphans
xi misc navmesh-prep

xi server db
xi server status
xi server npc-snapshot      # bake the offline npc_list fallback the editor uses without a DB
xi server check             # the local server setup, read-only: folder, DB (--no-db), tables, weapon-skill
                            #   widening (--no-binary skips the PDB probe); --json (docs/server/README.md)
xi server ws-widen          # write the C++ patch + SQL + README for weapon-skill animations above 255
                            #   into projects/patches/ws_animation_16bit/ (--out, --print, --json); edits nothing
```
