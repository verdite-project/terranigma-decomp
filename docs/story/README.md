# The towns: maps, people, events

One page for each region, for the scripts of the banks C8 to CC. Flags stand as number and name; their constants (`FLAG_...`) are in the `consts.txt` of the module.

| Page | Module | Region |
|---|---|---|
| [crysta.md](crysta.md) | `crysta` | the village of the underworld |
| [lhasa.md](lhasa.md) | `lhasa` | Lhasa, camp of the nomads, Gobi |
| [louran.md](louran.md) | `louran` | Louran while it seems alive |
| [loire.md](loire.md) | `loire` | Loire, toll gate, Norfest, Storkolm, the house of Rich |
| [litz.md](litz.md) | `litz`, `voyage` | Litz and the voyage over the sea |
| [freedom.md](freedom.md) | `freedom` | Freedom |
| [nirlake.md](nirlake.md) | `nirlake` | Nirlake, bridge on the Colorado |
| [yunkou.md](yunkou.md) | `yunkou` | Yunkou and Fyda's nightmare |
| [neotokio.md](neotokio.md) | `neotokio_town`, `mosque` | Neotokio by day, Mosque |
| [suncoast.md](suncoast.md) | `suncoast` | Suncoast and its zoo |
| [others.md](others.md) | `shop`, `jewelbox`, `penginea`, `visions`, `mermaids`, `mapcommon` | shops, inside the box, Penginea, visions |

`python tools/game/mapscripts.py map 34B` prints who stands on a map and when; `table`, `flags`, `list` and `looks` of the same tool answer the other questions (its docstring).

## Two kinds of flags

`$000`-`$01F` are cleared whenever a map is built. The scripts of a scene give each other cues with them. All others stay and are saved.

## What makes a town grow

`D4:FC73` runs on the world map. When the flags of a row are set, and the player has not just come out of that town and is not beside it, it sets the flags behind the arrow; the exits of the world map and other scripts then lead to the later maps.

| Town | Needs | Sets |
|---|---|---|
| Loire, Louis elected | `$082` | `$25C` |
| Loire, Jean elected | `$081` | `$078`, `$406` |
| Loire, city | `$20F` Eddy's light, `$0D9` wine, `$0DC` painting, `$0E3` camera, `$2A5` clothes | `$079`, `$2BD`, `$407` |
| Litz | `$20E` cannery, `$0B6` crystal, `$09D` Royal Letter | `$415` |
| Freedom | `$09B` Eddy's machine, `$209` Bell's thanks, `$09C` Kidsgart | `$404` |
| Freedom, city | `$20F`, `$22A` telephone, `$0B5` plane | `$405` |
| Nirlake burns | `$0EA` Mick's dish, `$207` Bell is well, `$0B9` Neotokio is dead | `$0EB`, `$3B6`, `$413` |
| Nirlake, city | `$20F` and all nine letters `$210`-`$218` | `$0EC`, `$414` |
| Suncoast, airfield | `$20D` plans | `$40F` |
| Suncoast, resort | `$20F`, `$20D`, `$20B` meat, `$250`-`$252` the three tourist offices | `$416` |
| bridge | `$0E9` nine logs | `$2B1` |

## Points

The same deeds also add points (BCD) to words of `gameVars2`; the growth does not depend on them; people whose scripts are in bank D6 report them. Word 0 Loire (20 each), 2 Litz (50), 4 Freedom (20), 6 the fund of Nirlake (10), 8 logs for the bridge (1), 10 Suncoast (20).

## The nine letters of Nirlake

`Nirlake_LetterWriter` hands them over (`$0DD`). The readers: Rich `$210`, Matis `$211`, Marily `$212`, Eddy `$213`, Bell `$214`, Pierre `$215`, the winery `$216`, the cannery of Litz `$217`, Will `$218`.
