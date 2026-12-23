# Menus

Module `menu`: the box that Select opens, with its rooms, windows and doors; the plan of the dungeons; the save RAM. Every routine has a header; `python tools/show.py <name>` prints it. The change of the picture is in [scene.md](scene.md)
("Menus"), the texts are in module `text` ([formats/text.md](formats/text.md)), the tables that can be edited in [formats/menus.md](formats/menus.md).

| File | From | Holds |
|---|---|---|
| open_close | C5:A188 | opens and closes the box; one controller script for each screen |
| screen_loaders | C5:A487 | tiles, maps and colours of each screen; sorting of the rooms |
| plan_screen | C5:AA20 | cursor, marks, compass and text box of the plan |
| main_room | C5:ACC7 | what the buttons do in the main room |
| item_room, armor_room, weapon_room | C5:ADCC, B0DA, B22C | the same for the rooms with things; `Item_ChooseAction` for all three |
| spell_page | C5:B37E | the same for the spells |
| room_help | C5:B4A3 | texts while L is held |
| demonstrations | C5:B531 | books of attacks and actions |
| options, status_page, color_wave | C5:BC37, C2D1, C4E5 | windows over the main room and the bands of colour behind them |
| cursor, cursor_moves, worn_mark | C5:C675, CB47, D0A3 | the cursor, its flight, the mark on what is worn |
| door_leaves, doors | C5:C784, CCC5 | the doors and the way through them |
| trash_rules, item_icons | C5:CEE8, CF36 | what cannot be thrown away; pictures of the things |
| plan_picture | CD:A07F | draws the plan, finds rooms and areas |
| save_ram | CD:A6FB | saved games: write, read, copy, check |

`python tools/show.py --unnamed menu` prints the names that are missing: 0.

## How the parts work together

Three scripts run while the box is open:

- The **controller** (the actor that otherwise waits for buttons on the map) shows a screen: `Menu_OpenScript` once, then for each `menuScreen` the script from `Menu_ScreenScripts`. It calls the loaders in forced blank and then draws the status
  display in every frame (not on the plan and the page of the spells).
- The **menu actor** (`Menu_Script`) reads the pad. It runs the script of the screen from `Menu_RoomScripts`, shows the texts and asks the questions. To change the picture it gives the controller another script.
- The **cursor** is an actor of its own. Every screen has a cell with the number of its place (`Cursor_ScreenCells`) and a list of places (`Menu_PlaceLists`). `Cursor_ReadPad` follows a direction to the next place; `Cursor_Send` lets the
  cursor fly there on an arc.

| `menuScreen` | Screen | Cell | Leaves with |
|---|---|---|---|
| 0 `MENU_MAIN` | main room | `mainCursor` | Select |
| 1 `MENU_PLAN` | plan of the dungeon | `planCursorX`, `planCursorY` | B |
| 2 `MENU_ITEMS` | item room | `itemCursor` | door, Select |
| 3 `MENU_ARMOR` | armour room | `armorCursor` | door, Select |
| 4 `MENU_WEAPONS` | weapon room | `weaponCursor` | door, Select |
| 5 `MENU_SPELLS` | page of the spells | `spellCursor` | B |
| 8, 9, 10 | windows in the main room: attacks, actions, button setup | `attackCursor`, `actionCursor`, `optionRow` | B, row "No" |

6 and 7 are not used. Options and status page keep `menuScreen` = 0.

**Opening.** `Menu_OpenByButton` stands in the controller scripts of the map (C4:88F6, 8A1B, 8B06, 8BF1). It needs script flag $FE, which says that the player has the box. The map is not kept: `Menu_SaveScene` notes what was
loaded, and `Menu_CloseScript` loads it again.

**Rooms.** The main room and the three rooms of things are the four screens of one map of 2 by 2 screens. A door runs `Door_GoThrough`: a square turns and shrinks into the door while the picture outside is black, the new room is loaded, and the
square grows out of the door by which the player comes.

**Things.** `chosenItem` and `chosenCount` are what lies under the cursor. `Item_ChooseAction` asks by the kind of the number:

| Number | Kind | Question |
|---|---|---|
| $01-$0F | spell | page of the spells only |
| $10-$2F | usable | use or equip; only $10-$1A exist (below) |
| $30-$7B | held | equip |
| $7C-$7F | passive | none, a text |
| $80-$9F | weapon | wear |
| $A0-$BF | armour | wear |

What is worn stands in `activeItem`, `activeWeapon`, `activeArmor`; C5:F555 works out the values of the player. The loader of a room sorts its places: the first 27 things by number, weapons and armour by their value, the best first. The first four
places of `weaponPlaces` and `armorPlaces` belong to $9C-$9F and $BC-$BF and are not sorted.

**Trash.** Place 3 of each room. A thing with a byte other than 0 in front of its description stays (`Trash_IsImportant`), and so do the last weapon and the last armour.

**Spells.** A spell can be cast when the player has it, script flag $FF is clear, the map has `MAPF_ACTION` or the spell works without it (CD:DAED), and it would change something (CD:D8FB). Then `PS_SPELL` is set, the box closes, and
`Menu_PlayerCastsScript` starts the spell.

**Plan.** From the main room, on maps with `MAPF_ACTION` for which `Plan_OfMap` has a number. Layer 2 is a drawn picture, layer 1 has two blocks for each room.

## Shops

The shops are a module of their own, `shop` (D2:E2F3-EB09). They use `chosenItem`, `chosenCount`, `Armor_DefenseFar` and `Weapon_AttackFar`, and the tables of [formats/menus.md](formats/menus.md):

| Address | What it does |
|---|---|
| D2:E2FC | starts a keeper for each record of the current map whose flag is set or 0 |
| D2:E33F | keeper: goes to his tile, counts his goods |
| D2:E3E2 | talk |
| D2:E454 | choice: left and right the thing (D2:E5D3), up and down the number 1-9 (D2:E634), L description, A buys, B leaves |
| D2:E669 | total price, BCD, to 7E:09CB; with keeper 3 the Magirock to 7E:09CF |
| D2:E6CD | leaves out things for sale only once that the player has |
| D2:E792, D2:E4B9 | may he buy; pays and gives the things |

## Saved games

Three slots of $500 bytes from 30:6100 on, a second copy of each $1000 behind it, and the number of the slot used last at 30:7FFE. Struct `SaveSlot` in `db/modules/menu/structs.txt` has all fields.

| Offset | From | Holds |
|---|---|---|
| $000-$1FF | 7E:0600-07FF | place to go on, name, play time, buttons, values of the player, cursors, options, script flags, `clearedFlags`, Magirock |
| $200-$4F9 | 7F:8000-82F9 | things, weapons, armour, spells (pairs of number and count), `placesVisited`, `gameVars2` |
| $4FA | | sum of the $27D words in front, from $5236 on |
| $4FC | | exclusive or of the same words, from $5236 on |
| $4FE | | copied, never set |

The first word is $FFFE when the slot was deleted. `Save_Write`, `Save_Read`, `Save_Copy` and `Save_Check` are the whole interface. The code around them is in module `player`:

| Caller | Does |
|---|---|
| C7:87F2 | save point: writes; the play time stops at $58000 seconds |
| C7:8229, C7:830F, C7:8342 | list of the saved games: load, copy, delete (writes $FFFE itself) |
| C7:CB08 | draws the list. Checks both copies: a damaged slot is taken from its copy, the copy of a good slot is written again |

So a slot that breaks is repaired by the list, not by `Save_Read`.

## RAM

`db/modules/menu/ram.txt` has the cells. The cursors, `menuSettings`, `menuScreen` and `statusLayout` lie in 7E:0600-07FF and are saved with the game. While the box is open 7E:4500-4557 and 7E:474E hold the state of the map, 7E:5000-51BF the colour
bands behind the options and the status page, 7E:3F00 the blocks of the icons.

`statusLayout` is 1 while the box is open. The choice of the player is in `menuStatusLayout` meanwhile; `Options_ChangeGauge` changes that one.

## Defects of the original

- The texts for the last weapon and the last armour are exchanged: the armour room says that you cannot fight unarmed (D2:AEE6), the weapon room speaks of leaving the fight (D2:AF08).
- The button setup never looks at L (`ButtonSetup_FindPressed`), so L keeps its action.
- `ActionDemo_JumpScript`: the running jumps down and up begin with the picture for running to the side.
- `Trash_IsLastWeapon` counts places, not pieces: with two pieces of one weapon and no other, none can be thrown away.
- Ten maps have a plan but no room in it, so the cursor starts where the last plan left it ([formats/menus.md](formats/menus.md)).
- `Save_Read` does not try the second copy.
- `Menu_LoadScreen` with 6, 7 or 8 would crash; nobody passes these. Number 11 is a second entry for the closing loader and is not used.
- The table of the item scripts (CD:C71C) has 11 entries, $10 to $1A. $1B to $2F have a placeholder as their name; the menu lets the player use one, and the game crashes.
- No path leads to the BRK at C5:CED2. The byte at CD:A07F is not read.

## Runs

```
python tools/emu/mkstate.py --rom baserom.sfc --states build/emu/states
mkdir -p build/emu/batch/box; cp tools/emu/joblists/menu.jsonl build/emu/batch/box/jobs.jsonl
python tools/emu/batch.py run box --workers 4
```

27 jobs go through every room with things put into the bag, and one shop. Together with the `menu_*` and `games_*` jobs of `extra.jsonl` they run every routine and entry of the module on the original. They are `forced`: things and flags
come from the job, not from play. Pictures of such runs confirmed the names of the screens, the doors, the parts of the plan and the exchanged texts.

On moved ROMs (`tools/emu/jobcmp.py run tools/emu/joblists/menu.jsonl`, as in [emulator-runs.md](emulator-runs.md)) the 27 jobs are identical on pad and 24 of them on rot. The other three, `box_status`, `box_actions` and
`box_demonstrations`, show the same picture and hold other bytes in VRAM for some frames. These are tiles of the player's figure that no sprite shows: sets of tiles that go on from E1:BFFF to E1:C000, where the rotation cuts the bank, and
one that the original seems to read past the end of bank E2.

## Open

- C5:D197-D28F, better or worse than what is worn and the marks on it, belong here but are in module `battle`: they lie behind the end of the range.
- Script flag $FF ("no spells here") is set in the fights with the bosses (Parasite, Gossie, Dark Morph, Dark Gaia, the old lion) and in some scenes, and cleared behind them: `python tools/game/mapscripts.py flags 0FF`.
- The word at +$4FE of a slot has no known use.
- Which story hides behind keeper numbers other than 3: they pick texts.
