# Places, people, events

One page for each region: which maps, who stands there, what happens in which order, which flags. Flags stand as number and name; the constants (`FLAG_...`) are in the `consts.txt` of the modules, those of the
scripts in banks D0 to D4 together in `db/modules/underworld/consts.txt`.

```
python tools/game/mapscripts.py who 34B        # who stands on a map, and when
python tools/game/mapscripts.py flags 21       # who sets, clears and tests a flag
python tools/game/mapscripts.py maps           # the maps with their names; table, list, map, looks: see --help
```

## Below, and the way up

| Page | Modules | What |
|---|---|---|
| [crysta.md](crysta.md) | `crysta` | the village of the underworld, the box |
| [towers.md](towers.md) | `underworld`, `towers`, `revival` | Hole, Portal, the five towers, how life comes back |
| [others.md](others.md) | `jewelbox`, `visions`, `penginea`, `mermaid_tower`, `shop`, `mapcommon` | inside the box, visions, Penginea, shops |
| [crysta_return_end.md](crysta_return_end.md) | `crysta_return`, `crysta_last_day` | Crysta at the end: the way back, the last day |

## Plants, birds, animals

| Page | Modules | What |
|---|---|---|
| [evegreen_ratree.md](evegreen_ratree.md) | `evegreen`, `ra_tree_cave`, `souls` | Evegreen, the cave of Ra Tree |
| [grecliff_zue.md](grecliff_zue.md) | `grecliff`, `zue` | the cliff of the birds, the altars |
| [birds.md](birds.md) | `sanctuar`, `kingnest`, `windvale`, `stopover` | birds, gulls, the wind |
| [safarium.md](safarium.md) | `safarium` | animals and the den of the lions |
| [canyon.md](canyon.md) | `canyon` | the test of the lion cub |
| [eklemata.md](eklemata.md) | `eklemata` | snow, Yeti, goats |

## People

| Page | Modules | What |
|---|---|---|
| [lhasa.md](lhasa.md) | `lhasa` | Lhasa, the nomads, Gobi |
| [louran.md](louran.md), [louran_night.md](louran_night.md) | `louran`, `louran_night` | Louran as it seems, and as it is |
| [norfest_storkolm.md](norfest_storkolm.md) | `norfest` | the wood of Norfest, Storkolm |
| [loire.md](loire.md), [loire_castle.md](loire_castle.md) | `loire`, `loire_castle` | the town through its ages; the castle of the King |
| [sylvain_castle.md](sylvain_castle.md) | `sylvain_castle` | the Queen, the four jewels |
| [dragoon_castle.md](dragoon_castle.md) | `dragoon_castle` | the way in, the pit, the flight |
| [litz.md](litz.md) | `litz`, `voyage` | Litz, the voyage over the sea |
| [freedom.md](freedom.md) | `freedom` | Freedom |
| [nirlake.md](nirlake.md) | `nirlake` | Nirlake, the bridge |
| [suncoast.md](suncoast.md) | `suncoast` | Suncoast and its zoo |
| [liotto.md](liotto.md) | `liotto` | Liotto |
| [yunkou.md](yunkou.md) | `yunkou` | Yunkou, Fyda's nightmare |
| [neotokio.md](neotokio.md) | `neotokio`, `mosque`, `quintet` | Neotokio by day, Mosque |
| [people_of_the_towns.md](people_of_the_towns.md) | the files `late_townspeople` of the towns, `loire`, `sleep`, `advice` | who comes when a town has grown; the flat, beds, advice |

## To the end

| Page | Modules | What |
|---|---|---|
| [lakes_and_mermaids.md](lakes_and_mermaids.md) | `great_lakes`, `mermaid_tower` | the lakes, the tower of the mermaids |
| [mu_astarica.md](mu_astarica.md) | `mu`, `astarica` | Mu, Polynese, Astarica |
| [wilderness.md](wilderness.md) | `wilderness`, `beruga_cult` | the Starstones in the deserts |
| [berugas_lab.md](berugas_lab.md) | `berugas_lab` | Beruga's lab |
| [labtower_airship.md](labtower_airship.md) | `neotokio`, `lab_tower`, `sun_corridor`, `airship` | sewer, lab tower, airship |
| [rebirth.md](rebirth.md) | `rebirth` | Ark is born again |

## In many places

| Page | Modules | What |
|---|---|---|
| [games_food_inns.md](games_food_inns.md) | `minigame`, `foodstand`, `inn`, `freedom`, `quintet` | games, food, inns, lottery, the makers |
| [small_places.md](small_places.md) | `quatros`, `tourist_office`, `town_growth`, `props` | caravan, dancers, tourist offices, things to push |
| [monsters.md](monsters.md) | `enemy`, `dragoon_castle` | the monsters of bank D8, the guards with lights |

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

`Nirlake_LetterWriterScript` hands them over (`$0DD`). The readers: Rich `$210`, Matis `$211`, Marily `$212`, Eddy `$213`, Bell `$214`, Pierre `$215`, the winery `$216`, the cannery of Litz `$217`, Will `$218`.
