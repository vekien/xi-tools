# Mog houses: a custom zone in place of one

A mog house is not a zone. It has no zone id, no `zone_settings` row and no event, dialog
or NPC file found by zone id: the server names a **model number** and the client loads
that one model DAT. So a custom mog house is made as an ordinary custom zone (id 400 and
up, tested with `!zone 400`), and then its model is put where a mog house's model is.

| Mog house | Model | File id | DAT |
|---|---|---|---|
| Jeuno | 256 | 356 | `ROM/1/20` |
| San d'Oria (rental) | 257 | 357 | `ROM/1/21` |
| Bastok (rental) | 258 | 358 | `ROM/1/22` |
| Windurst (rental) | 288 | 388 | `ROM/1/23` |
| San d'Oria | 289 | 389 | `ROM/1/45` |
| Bastok | 290 | 390 | `ROM/1/46` |
| Windurst | 291 | 391 | `ROM/1/47` |

The file ids are measured: each resolves to that DAT in a retail FTABLE
(`tests/test_bridge_mog_house.py` checks them against the install). The model number is
the file id less 100, the number people use for these ("256 is Jeuno's"); zone 256 is a
different thing (Western Adoulin, `ROM9/0/3`).

## In the zone editor

1. **Copy the mog house.** Open it (the *Rooms* group of the zone list) and choose
   File ▸ Duplicate. A DAT with no zone id shows a **Settings From** picker: the new zone
   takes its `zone_settings` and `zone_weather` rows and its event, dialog and NPC files
   from the zone picked there (the mog house's city by default), since the mog house has
   none of its own. The model is the mog house's. The copy is a zone at the lowest free id
   from 400.
2. **Edit it** like any zone. For an outdoor one, pick a donor in the SKY tab's
   **Weather** picker ([weather.md](weather.md)) and Publish. Test with `!zone <id>`.
3. **Put it in place of a mog house.** File ▸ Package Changes ▸ Replace a Mog House, pick
   the mog house, Replace. The zone's model, as it is in the game now, is written at the
   mog house's DAT: in the install (the original is kept as `<file>.base`) and, with the
   box ticked, in the DATs folder (`FFXI_PIVOT_DIR`). From then on a Publish of the zone
   updates the mog house too, into the same places. **Restore Original** takes it back
   out: the install's `.base` goes back and the DATs folder's copy is deleted.

Only the model moves. The mog house keeps its own events, dialogue and moogle, and
everyone who enters that mog house gets the new model.

## What is recorded

The replacement is a `copy` action ([dats/README.md](../dats/README.md)) in the editor
project's `dats.json`, one per mog house, so it is committed with the workspace and built
the same on another install:

```json
{
  "id": "copy.mog_house.rom_1_20",
  "type": "copy",
  "description": "Outdoor Mog in place of Jeuno Mog House",
  "target": {"path": "ROM/1/20.DAT"},
  "resources": {"file": "ROM10_2_5/5.DAT.edited"}
}
```

`resources.file` is the workspace's copy of the zone's model (`<dat>.edited`, what a
Publish leaves), relative to `dats.json`. No file id is registered: file id 356 already
points at `ROM/1/20.DAT`.

From the command line the same thing is:

```bash
xi dats prepare path/to/zone.DAT --project outdoor_mog --type copy --target ROM/1/20.DAT
xi dats build outdoor_mog --dry-run        # then without --dry-run; --pivot for the DATs folder
xi dats undo outdoor_mog
```

## Bridge methods

| Method | Params | Does |
|---|---|---|
| `zone.duplicate` | `zone`, `name`, and `sourceZoneId` or (for a DAT with no zone id) `settingsZoneId` | The copy at a new zone id; with `settingsZoneId` the result and `zone-meta.json` carry `sourceDat` |
| `zone.mogHouses` | `zone` (optional) | `houses: [{dat, name, fileId, model, installed, here, description}]`, `pivot` |
| `zone.installMogHouse` | `zone`, `house`, `name`, `publishPivot` | Writes the action and builds it: `{ok, action, house, name, targets, log, error?}` |
| `zone.restoreMogHouse` | `house` | Undoes and drops the action: `{ok, removed, house, warnings}` |

`zone.export` (Publish) returns `mogHouses: [{house, name, ok, error?}]` when the zone
stands in for any.

## Not yet checked in game

- That the client draws a sky inside a real mog house. `!zone <id>` shows the zone as a
  zone; whether the mog house state forces indoor lighting is not known.
- A model much larger than a mog house (the client's mog house camera and furniture
  placement assume the original room).
