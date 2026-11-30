# `xi zone tags` — renderer tags in a zone DAT

Stores notes about a zone's meshes inside its DAT, for a custom renderer such as VanaCore:
"`xi_mirror` is a mirror". The game's own client never reads them. Tags go by **mesh
name**, so every placement of a mesh shares them; give an object its own mesh (a GLB
import) to tag it alone.

```bash
uv run xi zone tags ROM/1/41                                        # list
uv run xi zone tags ROM/1/41 --set "xi_mirror=mirror, reflect=0.9"  # set one mesh's tags
uv run xi zone tags ROM/1/41 --set xi_mirror=                       # remove them
uv run xi zone tags ROM/1/41 --clear --dry-run                      # remove every tag (preview)
uv run xi zone tags ROM/1/41 --json                                 # schema/zone_tags.json
```

| Option | Default | Meaning |
|---|---|---|
| `DAT` | — | Zone model DAT (ROM-relative or absolute) |
| `--set MESH=TAGS` | — | Replace one mesh's tags (repeatable). Words are **tags**, `key=value` are **properties**; nothing after the `=` removes them |
| `--clear` | off | Remove every tag first; alone, takes the tag section out of the DAT |
| `--force` | off | Allow `--set` on a mesh the DAT doesn't have |
| `--dry-run` | off | Report, write nothing |
| `--json` | off | Print the DAT's tags as JSON |

The DAT is edited in place with its `.base` kept; `xi zone reset` drops the tags with every
other edit. Tag and property names are 1-32 of `a-z 0-9 _ . : -`; a property is a number,
true/false, or text of up to 128 characters without commas. Nothing here gives a tag a
meaning: that is the renderer's business.

## From the zone editor

Select an object, type into **Tags** (`mirror, reflect=0.9`) and Publish. The change-set
carries them as `meshTags`, which [`zone import-json`](import-json.md) applies:

```json
"meshTags": {"xi_mirror": {"tags": ["mirror"], "props": {"reflect": 0.9}}}
```

| `meshTags` in the change-set | Result |
|---|---|
| present | the DAT ends up with exactly these tags (`{}` removes them all) |
| absent | the DAT keeps the tags it has |

A name the DAT has no mesh for is reported and skipped. Objects inside a sub-area live in
another DAT and can't be tagged from the parent zone.

## Where they are stored

One extra section at the very end of the file, **after** the `0x00` section that closes the
root directory:

| Offset | Size | Field |
|---|---|---|
| `0x00` | 4 | FourCC `xtag` |
| `0x04` | u32 | section info: type `0x0D` in bits 0-6, size / 16 in bits 7-25 |
| `0x08` | 8 | zero |
| `0x10` | 8 | magic `XIZTAGS1` |
| `0x18` | u32 | length of the JSON in bytes |
| `0x1C` | u32 | 0 |
| `0x20` | — | JSON (ASCII, `\u` escapes), zero-padded to 16 bytes |

```json
{"schema":"xi.zone-tags.v1","meshes":{"xi_mirror":{"tags":["mirror"],"props":{"reflect":0.9}}}}
```

**Reading them:** walk the sections to the **end of the file**, not to the end of the root
directory; take the one of type `0x0D` whose body starts with the magic; check the length
against the section's size; parse the JSON. The section isn't encrypted. Ignore tags and
properties you don't know. A mesh with detail levels is three meshes (`foo_h`, `foo_m`,
`foo_l`) and the editor tags the one it shows, so compare names without that ending.

## Why the client can't trip over it

Read from the unpacked 2026 `FFXiMain.dll`:

- The DAT loader (`0x10073240`) is the only caller of the section factory (`0x10071080`),
  and it leaves its loop at the `0x00` that closes the root directory (nesting count below
  1). A section after that is never turned into a resource.
- The same has been seen in game: meshes appended past that terminator load without error
  and are simply never drawn (the cross-zone copy note in [import-json.md](import-json.md)).
- If such a section ever did sit inside the root, type `0x0D` has no case in the factory's
  jump table (`0x10071724`). It becomes the plain base resource, the class every `0x00`
  terminator gets, whose open handler (`0x10071bc0`) is a bare `ret`; the per-type list it
  joins has `0x61` entries and clamps anything above (`0x10071e65`).

So the bytes the client reads are the same with and without tags, which the tests check on
a retail zone. `xi zone tags` refuses a DAT whose root directory isn't closed, or whose
sections don't run to the end of the file. **Verified in game
(2026-11-30):** a tagged HD Lower Jeuno (`ROM/1/41`) loads normally.

A tool that inserts sections "before the trailing `0x00`s" must take the tag section off
first (`xi.zone.xi_tags.strip_tags`) and put it back last (`with_tags`), or its own
sections land past the end too. `zone import-json` and the editor's Publish do.
