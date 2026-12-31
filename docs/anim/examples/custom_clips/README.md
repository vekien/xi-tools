# Scripts for making clips

The working scripts behind [custom-clips.md](../../custom-clips.md). The bone numbers are in
[monster-rigs.md](../../monster-rigs.md).

Run each script from its own folder with `uv run python <script>`. They read the game's DATs
through `FFXI_DIR` / `FFXI_HD_DIR` and write only to the `out/` folder beside them, which git
ignores. To start a new clip, copy the folder to `projects/` and work on the copy.

Most take `sheet` (still frames), `check` (numbers), `gif` (moving preview) or `write` (the
DATs). The docstring at the top of each says which.

## `shadow_lord/`

| Script | What it does |
|---|---|
| `rig.py`, `pose.py`, `render.py` | Load a model, turn named controls into bone tracks (with leg IK), draw it on the CPU |
| `jump.py` | Standing jump, `jmp0`. The simplest one to copy. |
| `galka_run.py` | The game's Galka run carried over, `gkr0` |
| `titan_run.py` | That run made heavier, `hrn0` |
| `leap.py` | Run into a leap and a two-handed slam, `lep0` |
| `spin.py` | Spin attack with a sword flick, `spn0`. **Its `write` puts all of these in the DATs.** |
| `smooth.py`, `check.py` | Flicks; floor, sliding feet, sword against body, speed |
| `bonemap.py`, `watch.py`, `dump.py`, `fit.py` | Labelled skeleton picture; sheet of any existing clip; bones and how far each turns; how helper bones follow |

## `ifrit/`

| Script | What it does |
|---|---|
| `detect.py` | Finds the bones of a two-armed, two-legged model |
| `skeleton.py` | Labelled skeleton picture |
| `taunt.py` | Taunt, `tnt0` |

## `combo/`

Both models at once. Start the two clips on the same tick, face to face.

| Script | Clip | Frames | Apart | What happens |
|---|---|---|---|---|
| `headbutt.py` | `hdb0` | 117 | 4.95 | He grabs Ifrit by the horn and headbutts him flat. Ifrit ends lying down, 8.5 yalms back. |
| `smash.py` | `smh0` | 281 | 4.6 | He slams Ifrit about by the ankle, drops him and flexes. Ifrit ends lying down. |
| `fight.py` | `fgt0` | 253 | 7.5 | Sword against fists, both hitting and reacting. Both end in idle where they began, so it loops. |

`duo.py` draws the two together. Each `write` adds to the files of the one before, so run them
in this order: `../shadow_lord/spin.py`, `../ifrit/taunt.py`, `headbutt.py`, `smash.py`,
`fight.py`.

Known faults in the fight: the bodies cut into each other by up to about .6 yalms in close
(ticks 59 to 85, 98 to 105, 143 to 169), the sword by up to .48 while Ifrit holds the arm, and
his hands stop .4 to .75 short of closing round it.

## `viewer_check.mjs`

Reads the result with XI Model Viewer's own code:

```bash
node viewer_check.mjs <xi-model-viewer folder> combo/out/ifrit_custom.DAT fgt
```
