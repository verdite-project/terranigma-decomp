# Maps

```
python tools/formats/cli.py extract scenes      # assets/scenes/LoadScripts*.txt: what each map loads
python tools/formats/cli.py list Map00F         # the assets one map names itself
python tools/formats/cli.py picture 00F a.png   # the map as its two layers show it
python tools/formats/plans.py                   # the tables in bank D9, walked to the end
```

## From the map number to its data

$0480 holds the map number times 2, $047E the number. All tables below are indexed with it. Map numbers go up to $455.

| Table | Entries | What | Reader |
|---|---|---|---|
| C6:959C | 1104 of 3 bytes | address of the load script; bank 0: none | C6:9010 |
| C6:A28C | 211 of 3 bytes | load scripts by number, for `goto`, `then`, `call`, `if` | C6:902C, C6:9035 |
| C2:8000, C3:8000 | 1110 words each | header, actor list and name of the map, in the bank of the table; one of the two is 0 | C6:955C, C0:F3F1 |
| C1:8000 | 1110 words | exits, in bank C1; 0: none | CD:87B2 |
| D9:C57A | 1110 of 2 bytes | camera limits | C6:9371 |
| D9:CE26 | 61 of 9 bytes | shops: `Shop_Records` | D2:E300 (`Shop_SpawnerScript`) |
| D9:D859 | 1110 words | chests | CD:912B, C7:93B8, C7:C869 |
| D9:E507 | 246 of 4 bytes | map and the address of 15 bytes that go to $098A | CD:B8AA |
| D9:EA76 | 744 of 2 bytes | from map $100 on: low byte = overview plan | CD:A09A, CD:A0C7 |
| CD:B841 | 1 of 5 bytes | map and the address of packed tiles that take the place of others | CD:B870 |

## Load scripts

The interpreter is C6:86ED, called from CD:8BF0 at each map change. The scripts lie in five areas:
D0:0000-0AFE (147 records), DA:8000-91C5 (199), DB:0000-13C9 (275), EE:0000-0C44 (166), F5:8000-8FFE (116).
A record is a map number (word), commands, and $00. A word $FFFF closes an area. The table at C6:959C names the byte behind the map number,
the table at C6:A28C the byte behind a `label` command; that holds for all 1107 entries. The first record of DA:8000 is for map 0 and lists the songs; it belongs to the sound codec ([sound.md](sound.md)).

The first byte of a command has one bit for its kind. `address` stands for three bytes (see below).

| Byte | Text | Operands | What it does |
|---|---|---|---|
| $80 | `tiles` | from, to, layer, address, vram, one unused | tiles from * 512 to to * 512 of the set go to VRAM. vram & $7E is the high byte of the address; bit 7: unpack to 7E:5000 first; bits 4-6 pick the place where the loader remembers what is loaded. A third operand of $FF: mode 7 tiles |
| $40 | `palette` | from, to, at, address | colours from-to of the table go to the palette copy at 7F:0600, colour `at` on |
| $20 | `blocks` | from, to, at, layer, address | block definitions or, with bit 7 of layer, attributes; units of 64 bytes |
| $10 | `tilemap` | layer, address | block numbers of layer 1 (bit 0) or 2 (bit 1); the first two bytes of the data are its size |
| $08 | see below | | |
| $04 | `picture` | address, two | one use |
| $02 | `sound` | kind, song, address | a song; `song` commands of the map pick it from the list of map 0 |
| $01 | `sprites` | slot, a, b, address | slot 0: a frame set to 7E:7000; slot n: a path set to 7F:4000 + $1000 * n |

An asset that is still in RAM or VRAM is not loaded again: C6:9145 and C6:916E compare its address with the one kept at $0418 to $044E.

Commands with first byte $08; the second byte says which:

| Byte | Text | Operands | Meaning |
|---|---|---|---|
| $FF | `goto N` | word | goes on in script N |
| $FE | `label N` | word | nothing; script N starts behind it |
| $FD | `if F N` | two words | goes to script N when flag F is not set; with bit 15 in F, when it is set |
| $FC | `song A B` | two bytes | song from the list of map 0 |
| $FA | `then N` | word | script N runs when this one has ended |
| $F9 | `call N` | word | runs script N and comes back at its `return`; with bit 15 it comes back at the next `label` |
| $F8 | `return` | - | |
| $FB | `nothing` | - | |
| $00 | `display A B C` | the $00 and two more | the third byte is a settings byte, as in the header of the map (C6:8C5D) |

Most maps load little themselves: a map gives its tilemap and goes on with a script that a whole region shares.

### The address of an asset

C6:90E7 reads three bytes v that are not an address: bits 15-22 are a distance in half banks from the bank that the script is read in, bits 0-14 the place in the half bank.

    bank = bank of the script + (v >> 15)        (8 bits)
    place = v & $7FFF, with bit 15 set when bank < $C0

Lower halves are read through banks $C0-$FF, upper halves through $80-$BF, so the bank tells which half is meant.
When a script or an asset moves, the number changes: the database knows this form as `ptr24 lin=BB`, and the codec reports each such field with it.

## Tilemaps, blocks, attributes

- **Tilemap** (615): width and height in screens of 16 by 16 blocks, then one word for each block (number in bits 0-8, attribute in bits 9-15), row by row over the whole width.
- **Blocks** (82): 8 bytes for each block, tile words for the top left, top right, bottom left and bottom right. In RAM at 7E:2000 (layer 1) and 7E:3000 (layer 2).
- **Attributes** (61): one byte for each block, in RAM at 7F:0000 and 7F:0200: how the block takes part in collision ([engine.md](../engine.md)).
- **Screen** (49): 32 by 32 tile words as the PPU reads them. **mode7map** (9): tile numbers of a mode 7 layer.

`python tools/formats/cli.py list KIND` prints them (`tilemap`, `blocks`, `attributes`, `screen`, `mode7map`).

World map: 256 by 256 blocks, upper half D9:0000-7FFF, lower half DB:8000-FFFF, and a small one of 64 by 64 at D8:0000-0FFF. They are not packed.
The actor lists at C3:88C0, C3:893A, C3:88FF and C3:92D2 name D9:0000 and D8:0000; CD:850A copies rows of both halves by address, without a pointer. Pieces that change with flags are at DA:0000-0BE0 (CD:855D): 190 records with the blocks behind them.

## Header

Two bytes in front of the actor list. The first goes to $048B. Bits 6-7 of the second pick one of four sets of 16 bytes at C6:8E5B (OBSEL, places of the layers in VRAM, windows);
bits 0-5 one of the 70 words at D9:C2AE, each the address of 9 bytes: TM, TS, CGWSEL, CGADSUB, a flag byte, and four for the layers.

Camera limits (D9:C57A): first byte left (low half) and width (high half), second byte top and height, in screens. $FF in the first byte: the whole map.

## Exits (C1:8000)

A list of 12 bytes for each exit, ended by $FF. CD:8797 compares the player's block and then the pixel place; CD:883E takes the exit.

| Byte | |
|---|---|
| 0-3 | x, y, width, height in blocks |
| 4-5 | the new map; with bit 15 the address of a list in bank C1 that flags choose from (CD:8911): flag, map, and bytes 6-11 of this table for it, 10 bytes each; flag 0 always, $FFFF no exit |
| 6 | to $0484; its low 3 bits pick a byte of the table CD:89C1 |
| 7 | to $0490: low half the player's script on the way out (CD:895B), high half the shift of the new place (CD:8985) |
| 8-11 | x and y in the new map, pixels |

## Tables in bank D9

`tools/formats/plans.py` describes each record in its header and proves the lengths: from D9:CE26 to D9:F9EE every list starts where another ends.

- **Shops:** 61 records, 50 lists, 282 items with price.
- **Map pieces** (D9:D4E7, 110 records): pieces of the tilemap that are copied when a flag is set.
- **Chests:** 98 lists, 132 entries.
- **Overview plans** (D9:F046, 24): blocks and tilemap of the plan, 189 rooms with place, map and flags, and 30 names whose text is in bank D2.
- **Ways of the vehicles:** landing places D9:FADA, ports D9:FAF3, routes D9:FCFA, flights D9:FD2C; read by the module `travel`, see [../player.md](../player.md).

`python tools/formats/plans.py plan 1` prints one.

## A changed map

`python tools/formats/editproof.py` changes a map, a tile set and a load script so that they grow, and builds the game with `--mod`. Its header has the command to run and photograph the result.
Data grows only inside its half bank, because the loader reads through one bank byte. `python tools/modbuild.py --room` prints the room that each has; in a full one something else must shrink or move.
