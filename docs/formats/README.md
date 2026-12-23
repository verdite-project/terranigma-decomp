# Data formats and codecs

Data that a codec knows is not in git. `tools/build.py` takes it from the ROM into `assets/` (ignored by git), as text and pictures, and builds the ROM from those files. `db/assets/<codec>.txt` lists the ranges of each codec.

| Codec | Kinds | Page |
|---|---|---|
| `gfx` | tiles2, tiles4, tiles8, mode7: PNG | [graphics.md](graphics.md) |
| `palettes` | palette: text | [graphics.md](graphics.md) |
| `sprites` | frames, paths: text | [graphics.md](graphics.md) |
| `anims` | palanims, animtable, steps: text | [graphics.md](graphics.md) |
| `maps` | tilemap, blocks, attributes, screen, mode7map, picture, worldmap, input: text | [maps.md](maps.md) |
| `scenes` | load scripts of all maps: text | [maps.md](maps.md) |
| `sound` | driver, songs, effects, samples | [sound.md](sound.md) |
| `stats` | levels, weapons, armour, spells, ailments, monsters: text | [stats.md](stats.md) |
| `menus` | shops, prices of the spells, places of the menu cursor, plans of the dungeons: text | [menus.md](menus.md) |
| `maplists` | exits and actor lists: one text file for each map | [maplists.md](maplists.md) |
| `mapdata` | chests, camera limits, changes by flags, screen settings, places of the vehicles: text | [mapdata.md](mapdata.md) |

Packing: [packing.md](packing.md).

```
python tools/formats/cli.py verify       # every range through its codec and back: ranges and bytes of each codec, packed blocks
python tools/formats/cli.py rommap       # share of each bank and of the ROM that is assets, unused or something else
python tools/formats/cli.py list         # all assets: address, packed and unpacked size, kind, name, who uses it
python tools/build.py --build-dir build/x --strict-assets     # the ROM from these files; an unused codec range is an error
python tools/build.py --build-dir build/y --mod               # with edited files
```

A name is made from the first user of an asset: `Map00E_Tiles0`, `Script06F_Tilemap0`, `Actor_Frames118`, `Overlay_Screen000`, `Anim_TileSteps001`; `Extra_TilesE6C278`, with the address, is for data that code names or that has no known use.
`input` is a recording of the pads (CE:057D). `tools/formats/code_refs.txt` lists by hand what only code names.

## Addresses

`python tools/formats/pointers.py` writes `db/modules/data/trace.txt`: every address of an asset in tables, records and code, the tables that must stay in one piece, and the unused areas.
Run it again when more code has been traced: a constant in traced code needs another kind of line. `--check` says whether the file is up to date.
