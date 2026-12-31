# Monster rigs: which bone is which

Bone maps for two monsters, and how to find the map of another one. A monster DAT names no
bones, so "the right forearm" has to be worked out from the file. The maps are used by the
scripts in [custom-clips.md](custom-clips.md).

In both models Y points down, the model faces +X, its right side is −Z, and the floor is
`y = 0`. Distances are yalms. Clips run at 30 ticks a second.

## Finding the bones of another model

[`detect.py`](examples/custom_clips/ifrit/detect.py) works it out from the file alone, for a
model with two arms and two legs:

```bash
cd docs/anim/examples/custom_clips/ifrit
uv run python detect.py ROM/97/68     # prints the map
uv run python detect.py --test        # against the hand-made Shadow Lord map: 19 of 19
uv run python skeleton.py             # labelled picture of Ifrit -> out/ifrit_skeleton.png
```

How it decides:

1. Every joint is paired with its mirror image across the body. What is left in the middle is
   the spine, neck and head.
2. Of the paired limbs, the one that reaches the floor is the legs. The heaviest one left
   above it (by skinned vertices, weapon left out) is the arms.
3. Down each limb, joints stacked on the same spot count as one: the one that carries mesh
   and turns in the model's own clips.
4. Where a limb splits up is a hand or a foot.
5. The toes say which way it faces, and that gives left and right.

Tried on these two models only. Look at the picture before trusting the map of a third.
Four-legged, winged or armless models need their own rules.

To see how the model really uses a bone, compare each bone with its idle pose through the
walk, run, attack and cast clips. That also shows the helper bones (armour, kneecaps) and
the driver each one follows ([`fit.py`](examples/custom_clips/shadow_lord/fit.py)).

## The Shadow Lord: `ROM/7/80`, `ROM/7/81` (76 bones)

Feet at `y = 0`, hips about 3 up, head about 5.5 up. The sword is in the right hand and
reaches 3.33 from hand to tip.

### Body

| Bones | What they are | Notes |
|---|---|---|
| 0, 1 | Root | No keys in any clip. Leave alone. |
| 2 | Pelvis | Turns the pelvis mesh only. Hips and waist do not hang from it. |
| 3, 12, 21 | Right hip, left hip, waist anchor | Position only. To move or tilt the body, move these together with 2. This is how he crouches, bobs and jumps. |
| 22, 23 | Lower torso, chest | 23 carries both arms, neck and back spikes. |
| 69, 70 | Neck, head | 71 to 74 are more head parts with no keys. |
| 75 | Chest front | No keys. |

### Legs (right / left)

| Bones | What they are |
|---|---|
| 4 / 13 | Thigh |
| 5 / 14 | Shin |
| 8 / 17 | Foot |
| 10 / 19 | Toes. Only the walk and run (and 10 in the attacks) key them. |
| 11 / 20 | Kneecap. Always 40% of the knee bend, exactly, in the clips sampled. |
| 7 / 16 | Ankle helper, moves with the shin |

### Arms (right / left)

| Bones | What they are |
|---|---|
| 27 / 50 | Collarbone. 25, 26 / 48, 49 follow it at 100% and 85 to 90%. |
| 29 / 52 | Upper arm |
| 30 / 53 | Forearm |
| 33 / 56 | Hand |
| 35 to 42 / 58 to 65 | Fingers. The right ones never move (they grip the sword). The left ones open and close. |
| 47 / 67 | Shoulder armour. Follows the upper arm loosely: best fit 90% / 65%, 12 to 15 degrees off on average. The scripts use 75% for both. |
| 46 / 66 | Biceps. Bulges by scale: x = 0.942 + 0.002 × elbow degrees, z = 0.907 + 0.0032 × elbow degrees. |
| 43, 44 | Sword. Scale 43 to 0 and the sword disappears (his `ark0` and `dft0` do this). |

6, 9, 15, 18, 24, 28, 31, 32, 34, 45, 51, 54, 55, 57 and 68 are spacers or attach points with
no mesh.

The hilt in the right hand's axes: towards the blade (.374, .879, .301), cutting edge
(.927, −.34, −.16), pommel .83 below the hand.

### How he moves

- Heavy and planted. In the attacks he keeps a wide stance and the torso turn does the work
  (the lower torso swings 69 to 77 degrees).
- The sword hangs low and forward, and the free arm swings for balance.
- Fastest bone in the attacks sampled: 41 to 54 degrees a tick.
- Head back more than about 30 degrees buries the horns in his back and hides his face.
- His run: 40 ticks for two steps, 0.2 yalms a tick, hips bounce 0.14 and sway 0.16 to each
  side.

## Ifrit (summon): `ROM/97/68` (72 bones)

Hovers about 0.2 above the floor in idle.

| Part | Bones |
|---|---|
| Whole body | 2. Position only: this is how he hovers, lunges and jumps. |
| Pelvis, waist, chest | 4, 29, 30. The pelvis carries the legs. The waist does not hang from it, so turn both. |
| Neck, head, jaw | 31 to 33, 34, 35. Leaning the jaw forward opens the mouth. |
| Right / left collarbone, upper arm, forearm, hand | 56, 58, 59, 60 / 40, 42, 43, 44 |
| Right / left claws | 63 64, 66 67, 69 70 / 47 48, 50 51, 53 54 (base and tip of each) |
| Right / left thigh, shin, hock, foot | 8, 11, 12, 13 / 19, 22, 23, 24. The knees bend forward and the hock is the backward joint, like a goat's leg. |
| Right / left toes | 15, 16 / 26, 27 |
| Small parts on the face, shoulder pieces | 36, 39 / 55, 71. They never turn in his own clips. |

The rest carry no mesh. Every bone has a track in all 17 of his clips, and only bone 2
changes position. Bone 2 hangs from a bone that is turned a quarter round, so a move of the
whole body goes through that parent's rotation: `Rp.T @ (wanted − Tp)`.
