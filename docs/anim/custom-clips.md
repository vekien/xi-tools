# Making a new clip from a script

How to give a monster a motion it never had, by posing its bones in Python and writing the
result as a new `0x2B` clip. Worked out on The Shadow Lord (`ROM/7/80`) and Ifrit
(`ROM/97/68`): a jump, a run, a leaping slam, a spin attack, a taunt, and three scenes with
both models at once. The scripts are in
[`examples/custom_clips/`](examples/custom_clips/README.md), and the bones are in
[monster-rigs.md](monster-rigs.md).

To animate by hand in Blender instead, use [import.md](import.md). The `0x2B` layout is in
[format.md](format.md).

## Try it

The scripts need `FFXI_DIR` (and `FFXI_HD_DIR` for the HD copies). They read the game's DATs
and write only to the `out/` folder beside them, never to the game.

```bash
cd docs/anim/examples/custom_clips/shadow_lord
uv run python jump.py sheet 0,20,30,44,58,70 -35,-90   # still frames -> out/jump_sheet.png
uv run python jump.py gif                              # moving preview -> out/shadow_lord_jump.gif
uv run python jump.py write                            # the model with the clip added -> out/*.DAT
```

The preview is drawn on the CPU with numpy, so it is safe while the game is running.

## The steps

1. **Map the bones.** See [monster-rigs.md](monster-rigs.md).
2. **Study the model's own clips.** Speed, stance, how far the torso turns, what the free arm
   does. `watch.py` draws a sheet of any clip.
3. **Choose a real starting point.** For anything with footwork, carry over a real clip from
   the game (below) instead of inventing one.
4. **Write key poses**, then let curves join them.
5. **Look at still frames from two sides**, then at the moving preview. Many faults only show
   when it moves.
6. **Run the checks** (below).
7. **Write the DAT**, normal and HD.

## Posing

Clip tracks are local to each bone's parent, which is no way to think about a pose. The
scripts work in the model's own space and convert at the end:

- A turn is measured from the idle pose, about the body's axes. For a model facing +X with
  Y down: +z leans forward (and swings a hanging limb back), +x tilts to its right, +y turns to
  its right.
- Parents carry children: the chest carries arms, neck and head.
- Feet are targets on the floor. Thigh and shin are solved from hip and ankle (two-bone IK),
  so a planted foot stays planted while the body moves.
- Arms are easiest as directions seen from the chest: ahead, down, out.
- Helper bones follow their driver by a fixed share (kneecap 40% of the knee).
- In the air, the centre of mass follows a parabola and the body moves around it.

Then `local = parent_world⁻¹ · world`, and the stored key is the difference from the bind
pose: `rotation = local ⊗ bind⁻¹`, `translation = local − bind`. Flip a quaternion's sign when
it points away from the one before it.

### Curves

| Curve | Use |
|---|---|
| `curve` (monotone cubic) | Never overshoots, stops at each turning point. Feet, contacts, switches from 0 to 1. |
| `spline` (smooth acceleration) | Runs through every key without stopping. Bodies, arms, weapons. |

A stop-start look usually means the wrong one of the two.

### Carrying a real clip over to another model

`galka_run.py` puts the Galka run (`ROM/3/3`, `run0` + `run1`) on The Shadow Lord:

- Both rigs stand facing +X with Y down, so a bone's turn away from its standing pose carries
  over as it is, once the limbs are lined up to start in the same direction.
- Hip and foot paths scale by leg length (3.05 here).
- A bigger body swings slower: 36 ticks for two steps instead of 28.

`titan_run.py` then pushes it towards a giant: more lean, a roll over the landing foot, more
shoulder twist, a hard drop on each step. Five runs keyed by hand were worse than this one.

## Two models in one scene

Make one clip per model, the same length and with the same name, and start both on the same
tick with the models facing each other at a fixed distance.

- Work in one model's space. The other is turned half round and moved ahead:
  `(x, y, z) → (gap − x, y, −z)`.
- Decide who leads. Work out the leader first, then place the other so each blow really
  touches: his fist, his feet or the blade at the tick of the hit.
- When one holds the other, the held one hangs from the hand. For a limp body, `smash.py`
  puts each part on a spring behind the one before it and bounces it off the floor.
- End both in their idle where they started if it should loop. A clip that ends lying down
  needs a get-up or a death pose after it.

## What makes it look right

- **Weight is a wind-up and a recovery.** A big move needs both, but the wind-up has to
  happen inside the movement. Stop the body to wind up and it reads as a hop and a pause.
- **Don't blend from one pose to the next.** The move then appears out of nowhere.
- **The whole body is behind a blow.** Hips lead, then waist, chest, arm and weapon, a tick or
  two apart. If everything peaks on the same tick it looks rigid.
- **The attack starts before the feet land**, and the body follows the weapon down past the
  hit, then recoils. Nothing freezes after a hit.
- **Quick entries.** A long lead-in kills an attack. Shorten the motion as well as the time.
- **Runs:** bent knees all the way through, low hips and a hunched back read as sneaking.
  Keep the hips high, push off with a nearly straight leg, and land close under the body. Check
  the speed too: 6 yalms a second is only a brisk walk for legs that long.
- **Knees point outward** in wide stances.
- **No added shake.** Noise on the head or jaw reads as jitter, even in a roar.
- **A knocked-down body** should flop and trail, not curl up.
- **Slams go to both sides**, not one side repeatedly.

## Checks

| Check | How |
|---|---|
| Flicks | `smooth.measure` gives how sharply each bone's turning speed changes per tick. Compare it with the model's own clips (The Shadow Lord's run: about 11 degrees). |
| Floor | Lowest vertex per tick, body and weapon apart. |
| Sliding feet | A planted foot must not move. In a run it moves back at the ground speed. |
| Weapon through the body | Distance from the blade to each limb. |
| Joints | Legs asked to reach further than they are long (`stretch`). |
| Start and end | Against the idle pose, so it blends in and out. |
| Rest of the file | Every other section byte for byte the same. `write` prints this. |
| A second reader | `viewer_check.mjs` reads the clip with the model viewer's own code. |

## Writing the clip

`xi.entity.anim.xi_import._encode_animation_section` builds the section and
`rebuild_dat_multi` adds it after the last clip.

- One key per tick: `keyFrameDuration` 1.0, `numFrames` = ticks + 1.
- Use the same bone list as the model's own idle. A bone the model's clips leave without data
  needs the same "no data" entry (negative offsets), not an identity track.
- **Names:** four characters with a base no other clip has. The viewer merges clips whose
  names differ only in a last digit of 0, 1 or 2, so a second run can't be `run1`.
- **HD:** the client loads the HD folder's copy when there is one. Add the clip to that file's
  own bytes. Never copy the normal DAT over it.

## Getting it into the game

Not done yet for any of these clips: they have been checked in the renderer and with the
viewer's code, not in the game.

- `write` makes a whole model DAT in `out/`. That is for looking at, not for installing.
- New content goes in through an [`xi dats`](../dats/README.md) `anim` action, which also
  makes the `0x07` routine that plays the clip ([schedule.md](schedule.md)). Its source is a
  clip in a DAT in the game folder, or a `.gltf`. A DAT in `out/` isn't accepted as a source.
- The `.gltf` route keeps bone rotations only. The body moves in these clips (jumps, lunges,
  crouches) are positions, on bones 2, 3, 12 and 21 for The Shadow Lord and bone 2 for Ifrit,
  and would be lost. `xi anim import --trans-bones` does take positions for the bones it names,
  from a glTF exported by xi. That route hasn't been tried with these clips.
- In a two-model scene, something also has to start both clips on the same tick and keep the
  models the right distance apart.
