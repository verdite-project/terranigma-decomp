# Chests, camera limits, changes by flags, screen settings, places of the vehicles

Tables of bank D9 as text files. Codec: `tools/formats/mapdata`, ranges: `db/assets/mapdata.txt`, module `maplists`.

```
python tools/formats/mapdata/cli.py verify      # ROM -> files -> bytes: 8 ranges, 7766 bytes, all equal
python tools/formats/mapdata/cli.py stats       # the counts on this page
python tools/formats/mapdata/editproof.py       # edits in three files, a --mod build, the same short game on both ROMs
```

| File in `assets/mapdata` | Range | Holds | Reader |
|---|---|---|---|
| `chests.txt` | `Map_Chests` D9:D859 | 132 chests in 98 lists | `Map_ApplyChests`, `Cell_FindUsable`, `Player_OpenOrLift` |
| `flag_changes.txt` | `Map_FlagChanges` D9:D4E7 | 74 flags, 92 pieces, 18 blocks | `Map_ApplyFlagChanges` |
| `camera.txt` | `Camera_Limits` D9:C57A | 877 maps of 1110 | `Camera_SetLimits` |
| `screens.txt` | `Screen_Settings` D9:C2AE | 64 records | `Screen_ApplySettings` |
| `landings.txt` | `World_Landings` D9:FADA | 3 places | `WorldPlane` code at C4:F997 |
| `ports.txt` | `World_Ports` D9:FAF3 | 37 ports | `World_FindPort` |
| `routes.txt` | `World_Routes` D9:FCFA | 3 routes | `WorldRoute_Begin`, `WorldRoute_Step` |
| `flights.txt` | `World_Flights` D9:FD2C | 9 flights | `WorldBird_Steer` |

A `;` starts a comment. Numbers of maps, flags, items and blocks are hexadecimal, places and counts decimal, money the digits that the game shows.

Records can be added and removed, the pointers follow. What makes a table longer comes out of the zeros at the end of the bank (`MapTables_Unused`, D9:FDE0); when they are used up the `--mod` build says how many bytes are missing.
A changed range moves the tables behind it, and save states of the emulator hold no address of them, but the start states for a test are best made on the new ROM (`tools/emu/mkstate.py --rom`).

## chests.txt

```
others
map 012 013
    chest x 3 y 4 item 10 flag 5F0                             ; invented values
    chest x 7 y 7 if 124 item 10 then item 11 flag 5F2
```

`map` with one or more numbers starts a list, `others` is the list of all maps that are not named; it has no chests in the original.
The chest itself, closed or on the ground, is a block of the map; a record without such a block does nothing, a block without a record cannot be opened.

| Field | Bytes | Meaning |
|---|---|---|
| `x`, `y` | 1, 1 | block of the map; $FF as x ends the list |
| kind | 1 | bit 7: `needs`; bit 6: `if .. then`; bits 3-4: `great`; the other bits are 0 |
| `needs` / `if` | 2 | only with bit 7 or 6: a script flag |
| `item` / `money` | 2 | item number (00: empty), or bit 15 and up to four BCD digits of money |
| `then` | 2 | only with bit 6: what is inside when the flag is set |
| `flag` | 2 | the chest's own flag less $500 |

- With `needs` the chest stays shut until the flag is set. With `if` the first thing is inside while the flag is clear. No chest of the original uses `if`; the code for it is complete.
- `great` goes to `ActorHooks::attackKind` of the player while the thing is held up and picks the pose; the original has 0 and 1.
- An opened chest is drawn open when the map is loaded (`Map_OpenChest`: block $F0 becomes $F1, any other $F9). A chest whose own flag is 500 is never drawn open.
- Two maps may have chests with the same flag: the same room in two states.

## flag_changes.txt

```
flag 280
    piece map 123 layer 1 fromX 9 fromY 9 width 2 height 3 toX 4 toY 5    ; invented values
    block map 123 layer 2 number 0C8 toX 4 toY 5
```

The table has no flag numbers. `Map_ApplyFlagChanges` goes through the script flags from $280 on and takes the next group of records for each one, so the flags in the file are numbered without a gap and a group cannot be taken out of the middle.
A new flag comes at the end. Changes are applied when the map is loaded, not when the flag is set.

| Field | Bytes | Meaning |
|---|---|---|
| `map`, `layer` | 2 | bits 0-12 map, bit 13 layer 2 (`PIECE_LAYER2`), bit 14 belongs to the flag of the record before (`PIECE_SAME_FLAG`); bit 15 ends the table |
| `fromX`, `fromY` | 1, 1 | place of the piece in blocks; both $FF: one block |
| `width`, `height` | 1, 1 | size; for one block its number, as a word |
| `toX`, `toY` | 1, 1 | where it goes |

## camera.txt

`left`, `top`, `width`, `height` in screens of 256 pixels. A map without a line has $FF $FF: the camera can go everywhere. Two bytes for each map: the first `width` in the high half and `left` in the low half, the second `height` and `top`.

## screens.txt

The header of a map (C2/C3 lists, [../actors-spawn.md](../actors-spawn.md)) has a byte for the screen: bits 0-5 are the number here, bits 6-7 one of the four layouts of VRAM. Number 64 therefore cannot be reached.

| Field | Meaning |
|---|---|
| `main`, `sub`, `select`, `math` | TM and TMW, TS and TSW, CGWSEL, CGADSUB |
| `bits` | bit 0, 1: the tiles of BG1, BG2 have priority; bits 4-5: priority of the coins that enemies leave (`coinPriority`); bit 6: height $100 instead of $E0; bit 7 clear: the priority bits are put into the blocks |
| `maps` | bits 0-1, 2-3, 4-5: size of the maps of BG1, BG2, BG3; bit 6: BG2 moves by itself (`LAYER_DRIFT`); bit 7: BG1 and BG2 change places |
| `mode` | BGMODE |
| `moveX`, `moveY` | movement of the second layer: its share of the way of the camera, two halves of a byte as a ratio; with bit 6 of `maps` the pixels and the frames of its own movement, signed |

## Places of the vehicles

All on the world map; tiles are 16 pixels.

- **landings.txt:** the plane can come down when it is low and over the field. `outX`, `outY` are in the ROM, but nothing reads them: `WorldPlane` computes the place from the field.
- **ports.txt:** the player goes aboard or ashore on a port tile when the pad and the look have the direction `pad`. A `map` that is not 000 makes a map change of it; the last three ports of the original have one.
- **routes.txt:** the ship sails the legs by itself, `worldPlace2` is the number of the route. At the end comes a map change.
- **flights.txt:** `worldPlace5` is the number, `goalX`, `goalY` the place in pixels that the bird steers to.

`kind`, `arrival`, `x`, `y` are those of every map change ([maps.md](maps.md)).

## Proof

`editproof.py` changes the chest of map 103, the limits of its camera, adds a chest to map 00B and a change by a new flag, builds with `--mod` and opens the chest on both ROMs. It compares the item, the flag, the money, the camera limit and the blocks
in work RAM with what the two sets of text files say, and fails when a value was not seen or did not change. Not proved by a run: routes, flights, ports and landings of an edited file; their pointers are checked by the round trip only.

## What is left over in the original

- D9:FD98-FDDF is a second copy of the end of the flights, one byte off (`World_FlightsUnused`). No script asks for a flight above 8.
- The sets of 15 bytes at D9:E507-EA76 (`MapExtra_ValuesOfMap`) are copied to RAM for 246 maps, and nothing reads the copy.
