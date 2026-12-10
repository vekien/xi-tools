# `xi zone weather` — give a zone another zone's weather

Copies the weather of one zone over another zone that already exists, retail or custom
(400+): the sky, lighting and fog in the model DAT, and the weather rotation in the server
DB. It is also how an indoor zone becomes an outdoor one (see
[Indoor to outdoor](#indoor-to-outdoor)).

```bash
uv run xi zone weather 400 --from 105 --dry-run
uv run xi zone weather 400 --from 105
uv run xi zone weather "My Snow Zone" --from "Batallia Downs"
uv run xi zone weather ROM10/2/4.DAT --from ROM/1/41 --no-apply-db
uv run xi zone reset ROM10/2/4                  # put the zone's pristine model back
```

| Argument / option | Default | Meaning |
|---|---|---|
| `ZONE_ID\|NAME\|DAT` | — | The zone to change: an id (`400`), a name (a unique part is enough) or its model DAT |
| `--from ZONE_ID\|NAME\|DAT` | required | The zone whose weather to copy. It must have a `weat` directory with environments in it |
| `--apply-db` / `--no-apply-db` | `XI_DB_AUTOAPPLY` | Also copy the donor's `zone_weather` row in the server DB. Needs both zones given by id or name |
| `--dry-run` | off | Show what would be copied; write nothing |

```text
ROM/1/20: …\ROM\1\20.DAT
  Would copy 4 weather(s) from ROM/1/41: suny, mist, fine, clod
  26 environment, 18 sky mesh, 26 texture section(s); 46 effect, sound and water section(s) left out
  Environments: 8 (0 outdoor) -> 26 (26 outdoor)
Dry run — nothing written.
```

## What a zone's weather is

Two things, and the command copies both so they keep agreeing:

- **The look, in the model DAT.** Everything under the zone's `weat/` directory: one
  directory per weather (`suny`, `fine`, `clod`, `mist`, `rain` …, see
  [the weather table](../events/weather.md)), each holding `0x2F` environment records
  (lighting, fog, sky dome, one per time of day), the sky meshes (`0x2E`) and their
  textures (`0x20`/`0x21`).
- **Which one shows, on the server.** The zone's `zone_weather` row is its rotation. The
  server tells the client a weather id, and the client looks for that weather's directory.

## What is copied

- The zone's whole `weat` subtree is replaced by the donor's. A zone that has none gets
  one, just inside its top-level directory.
- Left out of the copy: the donor's effect generators (`0x05`: rain, snow, and whatever
  else draws through them), sounds (`0x3D`) and water (`0x25`, `0x3E`). They point at
  resources outside `weat` in the donor, and carrying them over crashes the client. This
  is the same rule `xi zone new --sky` follows.
- The donor's `zone_weather` row replaces the zone's. The donor's row is read first, so a
  donor without one leaves the zone's row as it was. **Restart the map server** to load
  the new rotation.
- Nothing else: placements, collision, the zone's own meshes and `zone_settings` are
  untouched.

## How it writes

- It edits the zone's model DAT in place. The first edit keeps `<dat>.base`.
- It layers on the current bytes, so other zone edits are kept. Running it twice with the
  same donor writes the same bytes.
- `xi zone reset <dat>` restores the pristine model. The `zone_weather` row is not put
  back by a reset.

## Indoor to outdoor

Measured on the Jeuno and Bastok mog houses (`ROM/1/20`, `ROM/1/46`): an indoor zone is
not a zone without weather. Both have a `weat` directory with four weathers and a
top-level `0x36`, the same as an outdoor zone. The difference is in the environments:
all eight have bit 0 of their first u32 set (`is_shadow` in the PS2 client's `XiWeather`,
"indoors" in [the 0x2F layout](inject-legacy.md#environment-section-layout-0x2f)) and no
sky dome (the division count at `+0x5E` is 0). Lower Jeuno's 26 `weat` environments
(`ROM/1/41`) all have the bit clear and a dome of 10 or 16 divisions.

So copying an outdoor zone's weather into a mog house replaces its indoor environments
with outdoor ones, and brings the sky meshes. The `Environments:` line reports it
(`8 (0 outdoor) -> 26 (26 outdoor)`).

**Not yet checked in game.** Two things can still stand between that DAT and a visible
sky:

- [templates.md](templates.md) records a zone that kept showing no sky in game after a
  sky was put in it; that zone had no top-level `0x36`. A mog house has one.
- The sun, moon and cloud meshes may need the effect generators that are left out. The
  dome gradient, lighting and fog do not.

`zone_settings` (`zonetype`, `misc`) is the server's side of indoor and outdoor, and this
command leaves it alone.

## In the zone editor

The SKY tab's **Weather** picker stores the donor in the zone's change-set
(`"weather": {"sourceZone": "game/ROM/1/41.DAT"}`), and Publish runs this copy on the DAT
it has just written, then copies the `zone_weather` row. The viewport keeps drawing the
zone's old sky until the published DAT is loaded again. `xi zone import-json` does not
apply the `weather` key; from the command line, run `xi zone weather`.
