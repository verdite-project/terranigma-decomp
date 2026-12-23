# Where is the code of ...?

The way from a question to a routine. Every routine has a header: `python tools/show.py <name>` prints it with the code and the callers.
After a build the source lies in `build/x/src`, in the folders named here.

| Looking for | Go to |
|---|---|
| a person | the place in [story/README.md](story/README.md), or `git grep -i <name> -- "db/modules/*/labels.txt"` |
| everybody on a map | `python tools/game/mapscripts.py who 34B` (`maps` lists the maps with their names) |
| a story flag, a door to a map | `python tools/game/mapscripts.py flags 21`, `map 21` |
| a monster or boss | the table in [enemies.md](enemies.md), or `python tools/game/enemies.py`: script, numbers and maps of each |
| a line of text | `assets/text/` after a build; `python tools/game/mapscripts.py list <range of a script>` prints texts beside the code that shows them |
| a service `COP_...` | [cop-services.md](cop-services.md) |
| a file under `assets/` | [formats/README.md](formats/README.md) |

## How the game runs

**Start.** The reset vector leads to `Main_Boot` (C0:8017). It sets up the registers and the RAM, sends the sound program to the sound CPU, asks for map 1 (the signs of the makers) and falls into `Main_Loop`.

**Main loop.** `Main_Loop` (C0:8043) runs once a frame: wait for the vertical blank, read the pads, change the map if one is asked for, then run every actor, test the fights, scroll, build the sprites.
Spells and menus have a frame of their own (`frameMode`). `Nmi_Main` copies the picture to the PPU in the blank. More: [engine.md](engine.md#one-frame), [scene.md](scene.md#the-vertical-blank).

**Actor.** Everything that lives on a map is an actor: the player, a person, a monster, a spark, an unseen helper. It is a record of $40 bytes at 7E:1000 with a script. A script is ordinary 65816 code that runs once a frame, with `X` =
its record, and ends its frame with `RTL`. What it wants done it asks for with a service call, `COP #n` and parameters: walk, wait, show a text, test a flag. A task is a small script without a place, for colours and waves.
More: [engine.md](engine.md#records).

**Map.** Someone writes a number to `nextMap`: an exit, or a script with `COP_CHANGE_MAP`. `Map_Build` loads tiles, colours, blocks and song by the load script of the map (`Scene_Load`), and `Map_SpawnActors` goes through its actor list: each
line gives a script, a place, a picture, and maybe flags that must be set. From then on the scripts are the map. More: [scene.md](scene.md#loading-a-map), [actors-spawn.md](actors-spawn.md).

**A person** is a pair of labels. `Freedom_PerelHeader` is what the actor list names; `Freedom_PerelScript` behind it is the code. The script sets up what happens on `A` (labels in `..Talk`), then stands or walks in a loop.
Tables in `..Answers` say where it goes on after a question. What a person says depends on story flags, `FLAG_...`.

## Where things are

| Folder of the source | Holds | Page |
|---|---|---|
| `engine/system` | main loop, actors, walls, sprites, the services | [engine.md](engine.md), [cop-services.md](cop-services.md) |
| `engine/scene`, `engine/screen` | loading a map, vertical blank, scrolling, window effects | [scene.md](scene.md) |
| `engine/text`, `engine/sound` | windows and letters; song changes | [formats/text.md](formats/text.md), [formats/sound.md](formats/sound.md) |
| `engine/effects`, `engine/common`, `engine/map_tools`, `engine/save` | lines and beams of the spells, camera, colour bands, saved games | [player.md](player.md) |
| `player`, `travel` | what the player does; the world map by foot, ship, plane, bird | [player.md](player.md) |
| `battle` | hits, damage, levels, items, spells | [battle.md](battle.md) |
| `enemy` | monsters and bosses, one file for each | [enemies.md](enemies.md), [story/monsters.md](story/monsters.md) |
| `menu`, `shop` | the box behind Select; shops | [menus.md](menus.md) |
| `maps/<place>` | the scripts of one place: people, doors, scenes | [story/README.md](story/README.md) |
| `maps/shared` | what stands in many places: inns, food, games, things to push, save points | [story/games_food_inns.md](story/games_food_inns.md), [story/small_places.md](story/small_places.md) |
| `opening`, `revival_scenes`, `ending` | signs of the makers, prologue, title, demo; the pictures of map 007; the pictures behind the names | [opening.md](opening.md), [player.md](player.md) |
| `maps/lists` | exits, actors, limits, chests of all maps, by map number | [formats/maplists.md](formats/maplists.md), [formats/mapdata.md](formats/mapdata.md) |
| `data`, `leftover` | assets; code and data that nothing uses | [formats/README.md](formats/README.md) |

The database has one folder for each module, without the groups: `engine/scene/loader.s` is described in `db/modules/scene/`. `db/modules.txt` says which file holds an address.

## Words

- **Ark** is the person, **the player** the actor that the pad moves.
- `..Header` / `..Script`: entry of an actor list and its code. `..Task`: a task. `..Talk`: when the player talks to it. `..Answers`: where a question leads.
- `Unused` in a name, or "Not used" in a header: nothing in the game leads there. `Leftover_`: remains of the makers' work.
- Flags `$000`-`$01F` belong to the map and are cleared with it; all others are the story and are saved.
- Names of labels, RAM and constants are in American spelling, as the game's texts are.
