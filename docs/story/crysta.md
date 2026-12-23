# Crysta

The village at the end of the game: [crysta_return_end.md](crysta_return_end.md).

Module `crysta`, bank C8. Maps `$00A`-`$022`: `$00A` village, `$00C`-`$00E` the Elder's house, `$00F` Ark's room, `$010`, `$011` houses, `$013`-`$015` the weavers, `$017` mill, `$01B`-`$01C` domicile, `$01D` Magishop, `$01E` merchant, `$01F` fortunes, `$021` cellar with the box.

## Events in order

1. Elle wakes Ark and gives him the Jewel Box and clothes (`$020`, `Crysta_ElleWakesArkScript`).
2. The Elder scolds him and wants an apology (`$026`); until then `Crysta_ElderHouseBarrierScript` keeps him in the house. He apologizes to the forewoman of the weavers (`$028`).
3. The boys at the blue door ask for help (`$027`). A thrown pot breaks the door in two hits (`$292`, `Crysta_BlueDoorScript`); a voice speaks and the boys run. If Ark says no twice, the boys push the door themselves and vanish (`$02F`); a girl wakes Ark (`$042`), and he has to break the door all the same.
4. In the cellar the box throws Ark back until it is hit once and the voice has spoken: `$022`. Yomi comes out, the tour of the box (`$041`, see [others.md](others.md)), then Elle comes in and freezes with the whole village (`$023`). Ark now has the box (`$0FE`).
5. The Elder explains (`$021`) and sends Ark to the five towers (`$296`). The hole out of the village opens (`Crysta_GateHoleScript`).
6. Each tower wakes a part of the village: `$101` weavers, `$103` mill, `$105` domicile, `$107` the Elder's house and `$010`, `$109` everybody outside.
7. With the first four towers done, Elle takes the Crystal Thread (`$029`). Sleeping begins the night in which she finishes the cape (`$02A`); Ark hears her prayer (`$030`), talks to her (`$02B`), sleeps again, and it is morning (`$02C`). She gives him the cape (`$02D`).
8. After the fifth tower the Elder sends Ark on to the upper world and leaves (`$074`).

## Small things

- `Crysta_NightScript` colours all maps in the night of the cape; two doors are locked then.
- Chickens fly up when a pot hits them; the women in `$011` and `$01B` scold when their pots break.
- The lever of the mill (`$035`) stops wheels and colours; miller, helper and the girl at the Elder's speak of it.
