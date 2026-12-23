# Grecliff and Zue

Modules `grecliff` and `zue`, bank D0. Grecliff: `$145` Periton's nest, `$147`-`$15D`; Zue: `$15E`-`$171`, with the altars `$16C`-`$16E`. A plant in Guiana (`$208`) shows the way.

## Grecliff, the birds

1. The Sharp Claws (item `$7D`) glitter in the nest on `$145`.
2. `$156`: the floor falls in pieces while the monster Quaker shakes the ground (`$01E`).
3. `$157`: when the hero has taken weapon `$83`, a boulder shuts him in (`$19E` `FLAG_GRECLIFF_BOULDER_BROKEN`). Only this weapon breaks such boulders; others are on `$154` and, in Zue, on `$165`.
4. `$15A`, `$15B`: a fall in which left and right steer.
5. `$14D`: Dark Twins. World map scene 7 brings the birds back (`$15F`).

## Zue, the animals

- The weather changes every 3600 frames between sun and rain (`$130` `FLAG_ZUE_RAIN`); some monsters behave differently in the rain. In a part of Zue whose altar is served the sun stays.
- Twelve souls sit in things that break. Each speaks once and is then on its altar:

| Altar | Souls | Ritual | Opens |
|---|---|---|---|
| 1, `$16C` | `$707` `FLAG_ZUE_SOUL_1`-`$70A` `FLAG_ZUE_SOUL_4` from `$161`-`$164` | `$14A` `FLAG_ZUE_ALTAR1_DONE`, then the rain on `$171` | green on `$161`-`$164` (`$150` `FLAG_ZUE_GREEN_SEEN`) |
| 2, `$16D` | `$70B` `FLAG_ZUE_SOUL_5`-`$70E` `FLAG_ZUE_SOUL_8` from `$165`-`$167` | `$14B` `FLAG_ZUE_ALTAR2_DONE` | the two stumps on `$167` can be pushed into the channel |
| 3, `$16E` | `$70F` `FLAG_ZUE_SOUL_9`-`$712` `FLAG_ZUE_SOUL_12` from `$168`-`$16B` | `$14C` `FLAG_ZUE_ALTAR3_DONE` | the stump in the river on `$169` is gone |

- The weak wall on `$167`: the hero sees that it looks weak (`$1A3` `FLAG_ZUE_WALL_HINT`); he gets through when a monster throws him against it (`$2BC` `FLAG_ZUE_WALL_BROKEN`). After Altar 2 it is whole again.
- `$170`: Storm Master. World map scene 7 brings the animals back (`$160`).
