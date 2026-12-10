# Zone lines — `xi zone lines` and the `zone_lines` action

Where a zone line takes the player is decided by the **server**, not the DAT. The zone DAT
holds only the trigger box the player walks into; the client sends that box's id to the
server (packet `0x05E`), and the server's `zonelines` table says which zone and point it
leads to. So an exit is two pieces, and xi-tools writes both:

- the box, in the zone DAT's `0x36` ZoneInteraction section (and an arrival marker in the
  zone it leads to), written in place with `.base` kept;
- the `zonelines` row, written as proposed SQL beside the project. xi-tools never runs it.

```
xi zone lines 236                    # Port Bastok's exits, and where the server sends each
xi dats prepare lines.json --project bastok_exits
xi dats build bastok_exits --dry-run
xi dats build bastok_exits
```

Schemas: [`schema/zone_lines.json`](../../schema/zone_lines.json) (the action),
[`schema/zone_lines_list.json`](../../schema/zone_lines_list.json) (`xi zone lines --json`).
Library: `xi.zone.xi_lines`.

---

## `xi zone lines ZONE`

Lists a zone's zone lines: each trigger (`exit`), the arrival markers other zones' exits
lead to (`marker`), and the server row each exit has in `XI_SERVER_DIR`'s
`sql/zonelines.sql`. `ZONE` is a zone id or its DAT (`ROM/1/36`).

```
zone 236: …/ROM/1/36.DAT
  zmri  exit    at 59.97 5.92 -252.82  size 21.2x10x12.05  rot 0  arrives at zmrj  -> the Mog House at 0.00 0.00 0.00 rot 192
  zmrj  marker  at 60.00 3.40 -240.00  size 1x10x18  rot 192  [t_ba]
  z6k1  marker  at 142.00 4.97 -2.01  size 1x5x5  rot 96  [t_ba]
  z6k0  exit    at 150.30 5.93 6.33  size 24x6x8  rot 32  arrives at z2y1  -> zone 106 at 660.00 -2.48 306.24 rot 190
  z6k3  marker  at -194.01 -0.14 -76.24  size 1x4x10  rot 192  [t_ba]
  z6k2  exit    at -193.45 0.97 -84.05  size 24x6x8  rot 0  arrives at z6j3  -> zone 235 at -233.88 -2.22 86.78 rot 57
```

| Option | What |
|---|---|
| `--all` | Every entry of the zone's `0x36` sections: sub-areas, doors, lifts and fishing spots too. |
| `--json` | Print them as JSON (`xi.zone-lines.v1`). |

Without `XI_SERVER_DIR` (or without a row for an id) an exit shows `-> no server row`: in
game it turns the player back with "could not enter".

---

## The `zone_lines` action

```json
{
  "id": "zone_lines.port_bastok",
  "type": "zone_lines",
  "zone": 236,
  "exits": [
    {"id": "auto", "name": "airship_dock", "pos": [20.0, 7.5, -40.0], "size": [6, 6, 2], "rot": 64,
     "to": {"zone": 400, "pos": [0.0, 0.0, 0.0], "rot": 0}, "note": "to the Mog House airship"},
    {"id": "z6k0", "pos": [150.3, 5.93, 2.0]}
  ]
}
```

The first exit is new: a 6×6×2 box in Port Bastok, turned a quarter, that takes the player to
zone 400 (a custom zone from `xi zone new`). The second moves the retail exit to North
Gustaberg 4 yalms south; where it leads stays as the server has it.

Three ways in: write the action (or `{"zone", "exits"}`) and `xi dats prepare lines.json
--project P`. A bare list needs `--type zone_lines --zone N`, and `--merge` adds to the action
already there. Or use `xi dats new` → *Zone lines*: the zone, then an id to move or `new`.

| Key | What |
|---|---|
| `id` | A zone line the zone has (`z6k0`: moved), a new id (`z` and three more characters), or `"auto"`. |
| `name` | An `auto` exit's name: the id a build took is kept under it on rebuilds. |
| `pos` | The trigger box's centre, in the game's coordinates (as `!pos` and the server show them; Y is down). Required for a new exit. |
| `size` | The box's full width, height and depth in yalms, before `rot` turns it. New exits default to `10 10 2`, the common retail trigger. |
| `rot` | The box's turn about Y, 0–255 like the server's rotations (64 = a quarter turn). |
| `to` | Where it takes the player: `zone`, `pos` (where they arrive), `rot` (which way they face). `zone: 0` is the player's Mog House in this zone. Required for a new exit; on an existing one it rewrites the server row and moves its arrival marker. |
| `marker` | `true` (default): put the arrival marker in the destination zone's DAT at `to.pos`, or move an existing exit's marker there. |
| `note` | Why: shown in the SQL. |

**Ids.** The server keys `zonelines` by the trigger's 4 characters read as a little-endian u32
(`z6k0` is 812332666; `zmrq`, 1903324538, is the server's hard-coded Mog House exit). Retail
ids are `z`, the zone in two base-36 digits (236 → `6k`, 400 → `b4`), and one more character.
`"auto"` takes the first such id that is in neither the zone's DAT nor the server's
`zonelines.sql` (the key is global there), and a rebuild keeps it. A new exit's arrival marker
takes the next free id of the zone it is in.

**The SQL** is a `REPLACE INTO zonelines` per exit with a `to`, in `<project>.sql` (or
`server.sql`) between the action's markers. The map server reads `zonelines` when it starts:
restart it after running the SQL.

**`--reset` leaves zone DATs alone.** A zone DAT holds the zone editor's work too, so
`xi dats build --reset` doesn't reset the zone DATs a `zone_lines` action edits. A build applies
the exits on top: an exit already as asked writes nothing, an `auto` exit keeps its id. An exit
taken out of the action stays in the DAT until `xi dats undo`.

**Undo** takes every entry back as it was, in both zones, byte for byte (a section a build grew
shrinks back), and drops the action's SQL section. An entry something else changed since is
left, and said.

---

## The format

Measured on the retail DATs against CatsEyeXI's (LandSandBoat's) `zonelines.sql`. The `0x36`
section layout is in [subareas.md](subareas.md#1-discovery--the-0x36-zoneinteraction-section).

- **Each exit is a pair.** The trigger (`z6k0` in Port Bastok, 24×6×8) has the id of an
  arrival marker in the destination zone at `0x28` (`z2y1` in North Gustaberg), its own zone id
  at `0x2C`, and `0` at `0x30`. The marker is a thin box (1 yalm wide) with no destination, its
  own zone at `0x2C` and `1` at `0x30` (`arrow_flag` in the PS2 symbols).
- **The marker sits at the server row's arrival point.** Port Bastok's `z6k1` is at
  142.00, 4.97, -2.01, and North Gustaberg's row for `z2y0` arrives at 142.002, 4.969,
  -2.008. Its `ry` is the row's rotation × 2π / 256 (3π/4 against rotation 97, 3π/2 against
  190).
- **Mog House doors** are `zmr?` pairs with 254 at `0x2C`. A `tozone 0` row sends the player
  into their Mog House in the same zone; leaving it is the server's own code, not a row.
- **A trigger needs a destination id.** A box without one is an arrival marker: players stand
  in one after every zone-in and no server logs an unknown line, so the client doesn't report
  them. That is inferred from the pairs, not traced in the client.
- **Where new entries go.** Retail keeps a zone's exits and sub-areas in its root section
  (`t_ba`, `f_gu`); doors and fishing spots have small sections of their own. A new entry
  goes in the section that already holds the most `z` / `m` entries, into a free slot if it
  has one, else the section grows by 64 bytes. Retail sections are exactly full.

## Not verified yet

- A new exit and a moved one have not yet been walked through in game.
- Whether the client needs the arrival marker at all is unknown. The server places the player
  either way, and retail always has one, so the build writes it.
- `0x34`–`0x3F` (the lift heights and `flag`) are zero on every retail zone line and stay so.
