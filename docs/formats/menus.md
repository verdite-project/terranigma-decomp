# Shops, spell prices, cursor places, dungeon plans

Tables of the menus and the shops as text files. Codec: `tools/formats/menus`, ranges: `db/assets/menus.txt`, engine: module `menu` ([menus.md](../menus.md)).

```
python tools/formats/menus/cli.py verify      # ROM -> files -> bytes: 5 ranges, 7183 bytes, all equal
python tools/formats/menus/cli.py stats       # the counts on this page
python tools/formats/menus/editproof.py       # edits in four files, a --mod build, three short games with pictures
```

| File in `assets/menus` | Range | Holds | Reader |
|---|---|---|---|
| `shops.txt` | `Shop_Records` D9:CE26 | 61 shops, 50 lists with 282 goods | shop scripts, D2:E300, D2:E33F |
| `spell_costs.txt` | `Shop_SpellCosts` D2:EBEF | Magirock for each of 16 spells | shop, D2:E669; `StatusPage_CountMagirock` |
| `cursor_places.txt` | `Menu_PlaceLists` D2:BE51 | 120 places on 11 screens | `Cursor_FindPlace`, `Cursor_ReadPad` |
| `plan_maps.txt` | `Plan_OfMap` D9:EA76 | 199 maps with a plan | `Plan_IsAvailable`, `Plan_Load` |
| `plans.txt` | `Plan_Records` D9:F046 | 24 plans, 189 rooms, 30 areas | `Plan_DrawRooms`, `Plan_FindArea` |

A `;` starts a comment. Numbers of maps, flags and items are hexadecimal, places and counts decimal, prices the digits that the game shows.

Records can be added and removed; the pointers follow. A bank that is full is an error of the `--mod` build with the number of bytes that are missing. Bank D9 has only the zeros at its end (D9:FDE0-DA:0000, a few hundred bytes):
what makes a shop or a plan longer than that has to be taken from another one. `Menu_PlaceLists` and `Shop_SpellCosts` lie in bank D2.

## shops.txt

```
shop map 123 flag 045 x 6 y 7 keeper 8 goods NAME        ; invented values
NAME:
    item 10 price 99 once
```

| Field | Bytes | Meaning |
|---|---|---|
| `map` | 2 | map with the shop; $FFFF ends the records |
| `flag` | 2 | script flag that must be set; 0: none is asked for |
| `goods` | 2 | address of the list in bank $99; two shops may share one |
| `x`, `y` | 1, 1 | place of the keeper in tiles of 16 pixels |
| `keeper` | 1 | number of the texts (`shopKeeper`, 7E:0DE8); 3: goods cost Magirock as well as money |

Every record of the current map whose flag is right starts a keeper, so two records with different flags do not exclude each other.

A list has four bytes for each thing and $FF at the end: `item` (1), `price` (2, BCD, for one piece), `once` (1: left out while the player has the thing).

## spell_costs.txt

A word for each spell, BCD. Only the keeper with number 3 asks for it. The status page adds up what the player's spells have cost. The word of spell 0 is not read; in the original it holds a digit that is none.

## cursor_places.txt

`screen N` is the value of `menuScreen`. A place has its pixels in the picture of the menu, and the number of the place that each direction leads to; `-`: the cursor stays. The number of a place is the value of the cursor cell of that screen
(`mainCursor`, `itemCursor` and so on), so places cannot change their order without the code: in the rooms 0-2 are the doors, 3 is the trash, and from 4 on come the places of the things.

Bytes: 11 words, the addresses of the lists (0: none), then `MenuPlace` records of 12 bytes: x, y, and four addresses of records in the same bank.

## plan_maps.txt

For maps $100 to $3E7 a word: low byte the number of the plan, high byte a script flag from $258 on that must be set. From $28 on the high byte asks for nothing; the original has $A8 everywhere. Maps that are not in the file have no plan.

## plans.txt

30 addresses in bank $99 (0: no such plan), then for each plan:

| Part | Bytes | Fields |
|---|---|---|
| `blocks`, `tilemap` | 3, 3 | addresses of packed data: block definitions and the picture of the plan |
| `room` | 10 | x with bit 14 set, y; map number with the shape in bits 14-15; two script flags, `-` = $FFFF = counts as set |
| `area` | 11 | left, top, width, height in pixels; address of a text in 3 bytes |
| end | 2 | $FFFF |

The rooms are two blocks each on layer 1, over the picture; which ones follows from the shape, the two flags and whether the map was visited (`Plan_RoomBlocks`). The room of the map that the player is in gives the
cursor its first place; without one the cursor and the picture stand where the last plan left them, as on ten maps of the original (16C-16E, 178, 17A, 181, 183, 187, 188, 1A2). Areas are looked through from the first on; a large one belongs at the end. A text or a picture is named by the label of its range, or by its address in the original ROM.

## What the build must know

`tools/formats/menus/hooks.py` gives the pointers of these ranges to the generic tools, for the original and for edited files. In an edited range it takes away the `unit` lines, which say that a table cannot grow, and a pointer that the
trace sees at D9:F9EA: it is the entry in front of the song table, whose index starts with 1.

Not tried: an edit of the texts of bank D2 in front of a text that an area names, together with an edit of `plans.txt`.
