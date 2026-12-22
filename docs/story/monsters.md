# Monsters of bank D8, and the guards of Dragoon Castle

Module `monster`. The names are ours, except Dungun and Dignal, which texts of the game use. Statistics come from the graphics record of the actor list, see [../battle.md](../battle.md).

| Script | Maps | What it does |
|---|---|---|
| `Monster_LeapingFish` | `$12E`-`$137`, `$23A` | swims in cells of type `$13`, leaps at the hero |
| `Monster_BudShooter`, `Monster_RedBud` | `$12E`-`$135`; `$23A`-`$248` | harmless and unhurt while closed, shoots seeds |
| `Monster_BudCharger` | `$12D`-`$244` | whirls along a line |
| `Monster_ApePair` (Dignal) | `$12E`, `$133`, `$134` | two apes, one throws the other |
| `Monster_Ape` | `$12D`-`$135` | jumps beside the hero and attacks slantwise |
| `Monster_Golem`, `Monster_GolemBoulder` | `$14E`-`$158` | rushes in a line; some look like boulders until the hero is near |
| `Monster_Lizard`, `Monster_BladeLizard` | `$15E`-`$166` | comes out of the bush; throws its blade |
| `Monster_Dungun` | `$15E`-`$165` | rolls from wall to wall, blows up when it dies; neither in the rain (`$130`) |
| `Monster_WalkingGun` | `$103`, `$104`, `$12B` | marches along one axis, thrusts |
| `Monster_IceCrystal` | `$172`-`$17F` | circles round a point that follows the hero |
| `Monster_FlameSoldier` | `$250` | eight flames |
| `Monster_GunSoldier` | `$22C`, `$22D` | aims and follows the line |
| `Monster_MortarSoldier` | `$28A`-`$295` | shell on half an arc, then straight |
| `Monster_BombSoldier` | `$25D`-`$268` | bombs on an arc |
| `Monster_ForestBlob` | `$2D2` | splits into four when it dies |

Texts of monsters are tasks of their own that show only when `textBank` is 0, i.e. when no other text runs.

Not used: `Monster_OldFish`, `Monster_OldBudGroup` (five buds with words of their own), `Monster_OldGolemStatue`. Their headers lie among the others; no list names them.

## Guards

Module `dragoon_guards`, maps `$41F` (walks at random), `$420` (patrol), `$42C` (follows the wall), `$431` (stands). A guard on the screen carries a light: a polygon as colour window (`DragoonGuards_LanternScript`), outside of it the picture is darkened. The hero in the light, on the same level, at most 80 pixels ahead: back to map `$41E`.
