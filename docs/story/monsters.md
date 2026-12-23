# Monsters of bank D8, and the guards of Dragoon Castle

Module `enemy`, the files of bank D8 (`ape`, `bud`, `golem` ..); those of the banks CE and CF are in [../enemies.md](../enemies.md). The names are ours, except Dungun and Dignal, which texts of the game use. Statistics come from the graphics record of the actor list, see [../battle.md](../battle.md).

| Script | Maps | What it does |
|---|---|---|
| `Enemy_LeapingFishScript` | `$12E`-`$137`, `$23A` | swims in cells of type `$13`, leaps at Ark |
| `Enemy_BudShooterScript`, `Enemy_RedBudScript` | `$12E`-`$135`; `$23A`-`$248` | harmless and unhurt while closed, shoots seeds |
| `Enemy_BudChargerScript` | `$12D`-`$244` | whirls along a line |
| `Enemy_ApePairScript` (Dignal) | `$12E`, `$133`, `$134` | two apes, one throws the other |
| `Enemy_ApeScript` | `$12D`-`$135` | jumps beside Ark and attacks slantwise |
| `Enemy_GolemScript`, `Enemy_GolemBoulderScript` | `$14E`-`$158` | rushes in a line; some look like boulders until Ark is near |
| `Enemy_BushLizardScript`, `Enemy_BladeLizardScript` | `$15E`-`$166` | comes out of the bush; throws its blade |
| `Enemy_DungunScript` | `$15E`-`$165` | rolls from wall to wall, blows up when it dies; neither in the rain (`$130`) |
| `Enemy_WalkingGunScript` | `$103`, `$104`, `$12B` | marches along one axis, thrusts |
| `Enemy_IceCrystalScript` | `$172`-`$17F` | circles round a point that follows Ark |
| `Enemy_FlameSoldierScript` | `$250` | eight flames |
| `Enemy_GunSoldierScript` | `$22C`, `$22D` | aims and follows the line |
| `Enemy_MortarSoldierScript` | `$28A`-`$295` | shell on half an arc, then straight |
| `Enemy_BombSoldierScript` | `$25D`-`$268` | bombs on an arc |
| `Enemy_ForestBlobScript` | `$2D2` | splits into four when it dies |

Texts of monsters are tasks of their own that show only when `textBank` is 0, i.e. when no other text runs.

Not used: `Enemy_LeapingFishUnusedScript`, `Enemy_BudGroupUnusedScript` (five buds with words of their own), `Enemy_GolemStatueUnusedScript`. Their headers lie among the others; no list names them.

## Guards

File `guards` of the module `dragoon_castle`, maps `$41F` (walks at random), `$420` (patrol), `$42C` (follows the wall), `$431` (stands). A guard on the screen carries a light: a polygon as colour window (`Dragoon_LanternScript`), outside of it the picture is darkened. Ark in the light, on the same level, at most 80 pixels ahead: back to map `$41E`.
