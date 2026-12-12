# xi anim schedule

Create the **`0x07` scheduler routine** a cutscene needs to play a clip.

```bash
uv run xi anim schedule add    <dat> --clip tlk0 [--tag NAME] [--loop/--no-loop] [--loops N]
                                       [--dur N] [--blend N] [--trans-in N] [--trans-out N]
uv run xi anim schedule create <dat> [--tag NAME] [--clip A --clip B …]
                                       [--loop-last/--no-loop-last] [--blend N]
uv run xi anim schedule edit   <dat> <tag> [--blend N] [--trans-in N] [--trans-out N]
                                       [--loop/--no-loop] [--loops N] [--dur N]
uv run xi anim schedule copy   <dat> <src_tag> <dst_tag>
uv run xi anim schedule list   <dat>
```

## Why this exists

A cutscene dispatches animation with event opcode **`0x2C SetAction`**, which fires a
4-char **action tag** against the actor's *resident* resources. The client only ever
schedules **`0x07` routine** tags — a 9-zone survey of retail event DATs found *only*
routine tags scheduled (`clp0`/`tlk0`/`dead`/`sit2`…), **never** a raw `0x2B` clip id
like `at00`/`idl0`. See [../cutscene_authoring.md](../cutscene_authoring.md).

So a freshly imported clip (`anim import`) is **invisible to the cutscene author** — the
"Anim" dropdown lists the model's routines (via `list_look_animations` → `_model_motions`),
not raw clips. Wrapping the clip in a routine makes it selectable and playable.

```
anim import  → adds the tlk0 CLIP   (0x2B)   ← plays nothing on its own
anim schedule → adds the tlk0 ROUTINE (0x07)  ← what a cutscene can SetAction
```

## `schedule add`

Clones the model's cleanest single-clip routine (e.g. `corp` — sec2 is just *start →
play one clip → end*) and retargets it: renames the section to `--tag`, points its
`0x05` command at `--clip`, sizes its playback window, and sets its loop mode. The new
routine is spliced in beside the donor so its clip reference resolves the same way.

- `--clip NAME` *(required)* — the `0x2B` clip to play (must already be in the DAT).
- `--tag NAME` — the routine/action tag the cutscene fires (≤4 chars). **Default = the
  clip name** (`tlk0`). This is what shows in the dropdown.
- `--loop / --no-loop` *(default `--loop`)* — **loop forever** (`maxLoops=0`; plays
  until the cutscene issues the next action) vs **play once** and hold the last frame
  (`maxLoops=1`). Overridden by `--loops N`. Loop is *baked into the routine* — that's
  why the editor has no loop toggle; set it here.
- `--loops N` — `maxLoops` as a full u16: `0` = forever, `N` = play N times then hold
  (retail cast uses e.g. `28`). Overrides `--loop`/`--no-loop`.
- `--dur N` — playback window (u16). Default = `2 × clip length` (natural speed).
- `--blend N` *(default `15`)* — **animation blending**: crossfade in AND out, in
  frames (30/s) — the `0x05` command's `transIn`/`transOut` fields (`+24`/`+28`).
  This is the client's own blend mechanism — retail routines use 8-20 (a tiger's
  `ati0`/`atf0` are `10/10`/`8/8`, `dead` fades in over 20). `0` = hard snap.
- `--trans-in N` / `--trans-out N` — override one side of `--blend` (e.g.
  `--blend 8 --trans-out 20` = snappy entry, slow release). ★ The clone must SET
  these: snap-style donors (`corp`/`gurd` pose instantly by design) carry `0/0`,
  and inheriting that made every scheduled custom clip POP instead of blending
  from the idle.

**Additive:** operates on the DAT as-is (the clip must already be imported) — it does
**not** restore `.base` first, so your imported clip is kept. Re-running with the same
`--tag` replaces that routine.

If the model has no clean single-clip routine to clone, a routine of markers and plays only
is cloned instead with its plays cut down to the one (a goblin's `@tl0`, see
[below](#as-a-dats-action-every-copy-of-the-model); not yet verified in game).

### A model with no routine to clone: built from scratch

A model with neither, only routines that run sub-routines, sounds or effects (or none at all),
gets the routine built from scratch. A qiqirn (model ids 1581 / 1736, `ROM4/2/53` /
`ROM/189/39`) is one: its only routines are `pop0`, which runs other routines, and `init`,
markers only.

Nothing in the built routine is guessed. Every retail single-clip routine measured has the same
160 bytes (195 routines in 153 model DATs, every 13th model id), apart from the tag, the
play's delay, window, clip, blend and loops, and `totalDelay`:

| Offset | Bytes |
|---|---|
| `0x20` | sec1 / sec2 / sec3 at `0x40` / `0x50` / `0x90`, then `totalDelay` |
| `0x40` | sec1: an end marker (`00 01`) |
| `0x50` | sec2: a start marker (`01 02`, 8 bytes) |
| `0x58` | the play (`05 0a`, 40 bytes; the f32s at `+16` / `+20` are `1.0`) |
| `0x80` | sec2: an end marker (`00 02`, 8 bytes) |
| `0x90` | sec3: an end marker (`00 01`) |

175 of the 195 wait out their play (delay = window = `totalDelay`), so a built routine does
too. It goes after the model's last routine, where retail keeps them (before its first clip
when it has none). The console line says `built from scratch` where it would name the routine
it cloned. Once the model has a built routine, a later `add` or `create` clones that one.
Not yet verified in game.

## `schedule create` — chain several clips

One routine can play **several clips in sequence** — sec2 is a timed command list, and
each `0x05` play command carries its own delay/window/loops/blend. That's how retail
does *transition, then loop*: the sit routine `ssit` plays the sit-down clip (`mi2`)
once, then the sitting idle (`mi3`); a tiger's `dead` is `ded0 → cor0` (die, then hold
the corpse pose).

```bash
uv run xi anim schedule create rom9/25/40                          # interactive wizard
uv run xi anim schedule create rom9/25/40 --tag sit0 --clip sitd --clip siti
```

The wizard asks for the routine tag, then clips in play order (Enter to finish),
whether the last clip loops, and offers an optional per-clip tuning pass. With `--clip`
flags it runs non-interactively on the same defaults:

- **delay auto-chains**: each clip starts when the previous clip's play window ends
  (`delay` = previous `dur`; sec2 delays are relative to the previous command, and the
  header's `totalDelay` is restamped to their sum — the retail invariant).
- **`dur`** = `2 × clip length` (one natural-speed play-through), per clip.
- **loops**: earlier clips play once and hold; the last loops forever
  (`--no-loop-last` = play once and hold instead).
- **blend**: crossfade in on the first clip and out on the last (`--blend`, default 15);
  the joins between chained clips hard-cut — their poses align by construction
  (retail `ssit` is `10/0 → 0/20`).

Like `add` it clones the donor routine, but replaces its single play command with one
per clip, shifting the sec1/sec2/sec3 header offsets and re-padding the section. A model
with no routine to clone gets one built from scratch, as `add` does. Re-using an existing `--tag` replaces that routine;
`schedule edit` can still tune blend afterwards (loops/dur are per-command, so `edit`
refuses them on chains — re-run `create` instead).

★ The editor's 3D preview resolves a routine to its **first** clip only — the full
chain plays in-game.

## `schedule list`

The model's schedulable routines and the clip each plays — exactly what the cutscene
author's Anim dropdown shows. A chained routine lists every clip; blend shows the
first clip's fade-in / the last's fade-out, loops the last clip's:

```
 routine  plays clip  blend in/out  loops
 ----------------------------------------
     ati0  at00        10/10f        x1
     dead  ded0→cor0   20/0f         ∞
     tlk0  tlk         10/10f        x1
```

## `schedule edit`

Patch an **existing** routine in place — no re-cloning, no clip needed:

```bash
uv run xi anim schedule edit rom9/25/40 tlk0 --blend 5          # snappier crossfade
uv run xi anim schedule edit rom9/25/40 tlk0 --trans-out 20     # keep in, slow release
uv run xi anim schedule edit rom9/25/40 tlk0 --no-loop --dur 60
uv run xi anim schedule edit rom9/25/40 tlk0 --loops 28         # play 28× then hold
```

Byte-surgical (u16 pokes at the `0x05` command's fixed offsets, section size
unchanged), so it works on **any** routine — your scheduled clips *and* the model's
retail ones (`ati0`, `dead`, …). Only the fields you pass change. A routine with
several play commands accepts blend edits (applied to all) but refuses
`--dur`/`--loop`/`--loops` (ambiguous per-command); a routine that only chains a
sub-routine has no play command to edit — edit the linked routine instead.

## `schedule copy`

Duplicate an existing routine under a new tag (byte-identical clone; only the section
name changes). Fork, then edit the copy without losing the original:

```bash
uv run xi anim schedule copy rom9/25/40 tlk0 tlk1
uv run xi anim schedule edit rom9/25/40 tlk1 --loops 1 --blend 8
```

Re-running with a destination tag that already exists replaces that routine.

## One-shot with import

`anim import --add-schedule` imports the clip **and** creates the routine in one step
(routine tag defaults to the clip name; `--schedule-tag` / `--loop` / `--no-loop` /
`--loops N` / `--blend N` to control it):

```bash
uv run xi anim import <dat> tlk yap.gltf --static-base --add-schedule --blend 12
uv run xi anim import <dat> --anim idl --add tlk --layer yap.gltf \
     --bones bone0007,bone0009 --add-schedule --blend 12 --loops 1
```

Then **hard-refresh the editor** (Ctrl+Shift+R) so it re-fetches the model's routine
list — `tlk0` will appear in the keyframe "Anim" dropdown.

## As a dats action: every copy of the model

`anim import` and `schedule add` edit the install's DAT only. To ship a clip as content (kept
in Git, rebuilt on another install, taken back out with `undo`), make it an `anim` action of
[`xi dats`](../dats/README.md#animation-a-clip-for-a-model-and-the-routine-that-fires-it)
([`schema/anim.json`](../../schema/anim.json)). One action puts the clip and its routine into
every copy of the model the client might load: the install's, the pivot folder's
(`--pivot`), and the HD pack's own copy in `FFXI_HD_DIR` (`--hd`), which the client loads
in place of the install's when it has one. The HD copy keeps its HD textures: the clip goes
into its own bytes, and its untouched bytes are kept as `.base` there.

A cutscene gesture from a bank DAT, put into the goblin model (`ROM/3/59`) and fired by the
server as `gbw0`:

```bash
uv run xi anim list ROM6/0/4                       # the bank's clips: wz60 (43 frames)
uv run xi dats prepare ROM6/0/4 --type anim --source-clip wz60 --target ROM/3/59 --clip gbw0 --loops 1 --project goblin
uv run xi dats build goblin --hd --dry-run
uv run xi dats build goblin --hd
```

```json
{
  "id": "anim.rom_3_59.gbw0",
  "type": "anim",
  "target": {"dat": "ROM/3/59.DAT", "animation": "gbw0"},
  "source": {"dat": "ROM6/0/4.DAT", "clip": "wz60"},
  "schedule": {"loops": 1}
}
```

Server side: `mob:entityAnimationPacket("gbw0")` (packet `0x038`, `RecvSchedulor` in the
PS2 client: it fires a routine by its tag, so the routine is what makes the clip playable).
The bank clip is copied as it is under the new name, so it must be made for the model's
skeleton: a clip that drives a joint past the model's skeleton is refused. Every goblin model
has the 56-joint `gob_` skeleton; of the banks the model viewer pairs with goblins,
`ROM6/0/4` `wz60` (joints up to 55), `ROM/302/90` and `ROM6/0/0` `wz00`–`wz20` (up to 32) and
`ROM/101/85` `jm00` / `jm10` / `jm20` (up to 17) fit, while `ROM/322/95`'s clips drive up to
joint 92 and are refused (measured on the retail DATs). A clip edited or authored in a DCC tool comes in as a `.gltf`
instead (`"resources": {"animation": "…/59_wave.gltf"}`; `xi dats prepare 59_wave.gltf
--target ROM/3/59 --clip wav0`), built as `anim import --add` builds it.

| Field | Default | Meaning |
|---|---|---|
| `target.dat` / `target.animation` | — | the model, and the clip's name there (a digit-less name is slot 0) |
| `source` (`dat`, `clip`) or `resources.animation` | — | where the clip comes from: a DAT's clip, or a `.gltf` |
| `schedule.tag` | the clip name | the routine tag the server or a cutscene fires |
| `schedule.loops` | `0` | times it plays, then holds the last frame; `0` loops until something else plays |
| `schedule.blend` | `15` | crossfade in and out, in frames (30 a second) |
| `schedule: false` | — | no routine |
| `options.template_anim` | `idl` | glTF: the clip whose rig translations and scales a new clip takes |
| `options.skeleton_dat` | — | glTF into a DAT with no skeleton: the model it was exported on |

A clip whose name the model already has replaces it: it gets no routine of its own unless
`schedule` is given (the model's routines already play it), and the window of the routine
that plays it grows to fit (`options.keep_routine_duration: true` keeps it). `undo` puts the
model's own clip and routine back.

The goblin model has no single-clip routine to clone: its only routines, `@tl0` and `@tr0`,
play `wlk?` then `idl?`. The routine is cloned from one of those with its run of plays
replaced by the one play (sec3's offset moves back by the bytes taken out, `totalDelay` is
restamped to the new play's delay), the way `schedule create` grows a routine for a chain.
`schedule add` and `schedule create` use the same fallback on a model like it.

A model with no routine to clone at all gets one
[built from scratch](#a-model-with-no-routine-to-clone-built-from-scratch).

### Example: a clip on both qiqirn models, with a routine built from scratch

The qiqirn NPC models, model ids 1581 (`ROM4/2/53`) and 1736 (`ROM/189/39`), have no routine
to clone. `ROM/258/81` (the bank the model viewer pairs with the Qiqirn) holds `wz00`, made
for their 108-joint skeleton (it drives joints up to 107). Put it into both as `gsa0`, played
once:

```bash
uv run xi dats prepare ROM/258/81 --type anim --source-clip wz00 --target ROM4/2/53 --clip gsa0 --loops 1 --project qiqirn
uv run xi dats prepare ROM/258/81 --type anim --source-clip wz00 --target ROM/189/39 --clip gsa0 --loops 1 --project qiqirn
uv run xi dats build qiqirn --hd --dry-run
uv run xi dats build qiqirn --hd
```

The two `prepare` commands write `projects/qiqirn.json`, the same file as
[examples/qiqirn.json](examples/qiqirn.json). To start from that file instead, copy it to
`projects/qiqirn.json` and run the two `build` commands (a build records its `result` in the
project file, so build a copy, not the file in `docs/`):

```json
{
  "schema": "xi.dats.v1",
  "name": "qiqirn",
  "version": 1,
  "roots": {"standard": "projects/ffxi", "hd": "projects/ffxi-hd", "resources": "projects/resources"},
  "actions": [
    {
      "id": "anim.rom4_2_53.gsa0",
      "type": "anim",
      "target": {"dat": "ROM4/2/53.DAT", "animation": "gsa0"},
      "source": {"dat": "ROM/258/81.DAT", "clip": "wz00"},
      "schedule": {"loops": 1}
    },
    {
      "id": "anim.rom_189_39.gsa0",
      "type": "anim",
      "target": {"dat": "ROM/189/39.DAT", "animation": "gsa0"},
      "source": {"dat": "ROM/258/81.DAT", "clip": "wz00"},
      "schedule": {"loops": 1}
    }
  ]
}
```

The HD folder has its own copy of both models, so build with `--hd`; without it the build
warns that the client loads the HD copy instead. The dry run on a retail install:

```text
Planned actions:
  anim.rom4_2_53.gsa0 (anim) [Base install]: ROM/258/81.DAT wz00 -> ROM4/2/53.DAT clip 'gsa0' (72 frames)
     - routine 'gsa0': plays 'gsa0', plays 1x then holds, blend 15 frames
     - routine 'gsa0' built from scratch: the model has no single-clip routine to clone
  anim.rom4_2_53.gsa0 (anim) [HD overlay]: ROM/258/81.DAT wz00 -> ROM4/2/53.DAT clip 'gsa0' (72 frames)
  …
  anim.rom_189_39.gsa0 (anim) [HD overlay]: ROM/258/81.DAT wz00 -> ROM/189/39.DAT clip 'gsa0' (72 frames)
     - routine 'gsa0': plays 'gsa0', plays 1x then holds, blend 15 frames
     - routine 'gsa0' built from scratch: the model has no single-clip routine to clone
```

Server side, `npc:entityAnimationPacket("gsa0")` fires it. A clip from another bank works
the same way: `xi anim list <bank DAT>` lists its clips, and one made for another skeleton is
refused. `--tag` names the routine apart from the clip, `--blend` sets the crossfade, and
`xi dats undo qiqirn` takes the clip and the routine back out of every copy.
[`tests/test_dats_anim.py`](../../tests/test_dats_anim.py) builds this file on synthetic
qiqirn models.

Not yet verified in game through this action, nor the cloned-down routine, nor a routine
built from scratch. The same edit
made by hand (a gesture from a cutscene bank put into the goblin model, fired with
`entityAnimationPacket`) was reported working on a CatsEyeXI server, with the HD pack's copy
edited too.

## Format reference

The `0x07` EffectRoutine layout (sec1/sec2/sec3, the `0x05` command's clip DatId @+8,
`dur` @+6, `maxLoops` @+30): [../fx/effect_system.md](../fx/effect_system.md) §3.
