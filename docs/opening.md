# Prologue, title and the pictures of the revival

Two modules in bank C6 (they run as $86), and the first signs and the demo in C7:

| Module | Range | Holds |
|---|---|---|
| `opening` | C6:E932-FDF2, C7:979F-987C, C7:F357-F64E | signs of the makers, prologue, title, descent to the first tower, recorded demo |
| `revival_scenes` | C6:BB4A-E7EE | map 007: the pictures after each step of the revival of the world |

`python tools/show.py --unnamed opening` and `.. revival_scenes` print 0. Each entry has a header: `python tools/show.py <name>`. Scenes are maps of their own here: a map is loaded, one hidden actor of its list ([formats/maplists.md](formats/maplists.md)) is the director, and the others wait for a number in a cell.

## Order of the maps

| Map | Script | What is seen | Goes to |
|---|---|---|---|
| 001 | `GameLogo_Script` | signs of the makers; a warning on a console with 60 pictures a second | 022 |
| 022 | `Prologue_Script` | sun behind the red planet, desert, a watch in front of the ages of man, the city in flames, the earth, the title, a whirl with five lights | 023 |
| 023 | `Descent_Script` | five lights fly over the world below | 024 |
| 024 | `Tower_IntroScript` | the tower from the front, a light flies into its gate | 025 |
| 025 | `DemoPlay_Main` | recorded buttons are played, with the names of the makers | 001 |

`Prologue_SkipScript` stands in the lists of 022 to 025: after 64 frames Start, A, B, X or Y ends the story and leads to map 004.

## How the prologue is driven

`introStep` ($04CA) is the number of the picture; `Prologue_Script` counts it up, and helpers and tasks wait for it. $00-$0B are the pictures with the watch, $0C the earth, $32 and $33 the title, $3C the whirl, $3D the end. `introWatch` ($04BC) holds orders for the watch.
All fades are `Prologue_FadeIn` and `Prologue_FadeOut`, which count `introBrightness` ($04BE) along. The skip makes that cell negative: from then on they never return, and the skip owns the brightness.

The same cell $04CA is `revivalStep` in map 007; the two never run together.

## The revival (map 007)

`revivalScene` ($04CC) picks the scene. It is set by the script that ends a chapter, together with `nextMap` = 7.

| Scene | Script | Pictures | Set by | Goes to |
|---|---|---|---|---|
| 0 | `Revival_Eurasia` | snow over mountains | tower 1 (map 105) | 03C |
| 1 | `Revival_SouthAmerica` | a storm with lightning | tower 2 (map 10C) | 03D |
| 2 | `Revival_Africa` | the moon rises behind a plain | tower 3 (map 113) | 03E |
| 3 | `Revival_NorthAmerica` | stars turn above rocks | tower 4 (map 11A) | 03F |
| 4 | `Revival_Australia` | clouds over a table mountain | tower 5 (map 123) | 040 |
| 5 | `Revival_Plants` | a sprout, rain, a dandelion, its seeds fly | bank D7 | 047 |
| 6 | `Revival_Birds` | an egg cracks, an eagle, birds in front of the sun | bank D0 | 04C |
| 7 | `Revival_Animals` | cells under a microscope, animals in front of the sun | bank D0 | 053 |

The five continents begin with a common part (`Revival_Script`: the coast and the earth, each zoomed away into white) and end with a common one (`Revival_ShowMap`: an old map of the world in four sprites, the bare continent in mode 7 in front of it, and its name).
Scenes 5 to 7 set the flags of the plants ($15E), birds ($15F) and animals ($160, and $401, for which no reader was found).

Parts that other modules use: `Script_FadeInScreen`, `Script_FadeOutScreen`, `Script_ClearOthers`, `Colors_CopyLimited`, `Colors_Clear`, `Revival_ReloadText`. Several effects are HDMA tables that a task builds in work RAM: the header of the task says which register and where.

## Defects of the original

- `Revival_TurnSpiral` waits for `revivalStep` $0D, which nothing sets. `Revival_ClearScripts` deletes it.
- `Revival_CloudsPerspectiveTask` computes the same table in every frame.
- The seeds of `Revival_Seed` are never deleted; they stay in the list of actors until the scene ends.
- Three HDMA tables point at $090E, which nothing writes: they rely on its being 0.
- The two helpers for the coast and the two for the earth are the same code twice.
- Eight routines have no caller (`..Unused` and `Tilemap_DrawPictureA8`), among them `Revival_NextSceneUnused`, which would show all scenes in a circle, and a reader of pictures of an older form.

## Open points

- The meaning of the continents' names on the old map was read from the texts and the order of the towers, not from a run of the whole game: the scenes were seen with `revivalScene` set by hand on map 007.
- C6:FDF2-C7:0000 (`Opening_Unused`) has a few single bits set in zeros; no reader.
