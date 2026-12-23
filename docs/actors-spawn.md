# How a map gets its actors

Every script of the game starts from a list of the map (or from another script). This page gives the format of the lists as far as the code map needs it: where each script address stands.
The design around it (records, passes, services) is in [engine.md](engine.md), names are those of `db/modules/system`.

`tools/game/actors.py` reads all lists, checks that they leave no gap, and writes `db/actors/trace.txt`: a `ptrfield` for each address in a list, a `seed` for each script, a `unit` over each script header and its first instruction.

```
python tools/game/actors.py              # counts of lists, entries, scripts and graphics sets
python tools/game/actors.py --scripts    # each script with the lists that start it
python tools/game/actors.py --write      # db/actors/trace.txt; --check compares only
```

## From the map to its list

`Map_SpawnActors` (80:F3F1) takes the map number times 2 from $0480 and reads one word from the table at 82:8000 and one from the table at 83:8000. Both have 1110 words.
For a map that exists exactly one of the two is not 0; it is the address of the list in the bank of its table. The lists fill C2:8000-C2:E96D and C3:8000-C3:EB8C completely (the tool stops when a byte is left over).
As files to read and to edit: codec `maplists`, [formats/maplists.md](formats/maplists.md).

A list is two bytes of header, entries up to $FF, then the name of the map, a text that ends with $D4. The address behind $FF goes to 7F:0806 for the script 85:8008, which shows it.

## Entries

`b` is a byte, `w` a word, `l` a 24-bit address. The number behind each kind is how many there are (first command above).

| First byte | Fields behind it | Number | What it makes |
|---|---|---|---|
| other | x b, y b, param b, script l, graphics l | 2864 | actor; the first byte goes into `oamAttr` |
| the same with both bits $C0 in param | .. and break script l, flag w, b | 34 of them | the break script has no header; it goes to +$7F1018 |
| $FE | param b, script l | 292 | helper without a place |
| $FD | x b, y b, param b, script l | 1283 | helper with a place |
| $FB | b, script l | 860 | task ($0E00-$0EFF) |
| $FC | - | | the next entry goes behind the player in the list of actors |
| $FA | condition w.., address w | 147 | jump inside the list when the script flags say so |
| $F0 | b, b, b, data l | 4 | turned background of a mode 7 map |
| $FF | - | | end |

The words of a condition ($FA) end with the first one that has bit 15 set or none of the bits $7800; bits 12-14 say how a flag goes with the next one ([formats/maplists.md](formats/maplists.md)). The address behind them is in the bank of the list. Some of these targets lie behind the last list of the bank: the
continuation of a list whose own place was too short. The tool follows them, so those pieces count as part of the list.

## Script addresses

**The address of a script in a list is that of a header, not of code.** The code starts behind it:

| Entry | Header | Code at |
|---|---|---|
| actor, $FE, $FD | animation b, `flags` w, `flags2` w | address + 5 |
| task $FB | b, w (to +$04) | address + 3 |
| break script | none | address |

The code runs with 16-bit A and index. The loader puts the address of the code in `script` (+$0A) and its bank in +$0C and again in +$7F2020: services that jump inside a script take the bank from there.
The header is read right in front of the code by position, so each header is one `unit` with its first instruction. 1324 different scripts start from the lists, in banks $84 to $99.

## Graphics

An actor names a graphics set. For an address in a bank below $90 it is a record, from bank $90 on the address is the picture data itself; 0 means those of the entry before. A record has four parts, each may be the word $FFFF for "nothing":

1. frame set: l (packed), b, palette place b;
2. velocity table: l (packed); it is missing when the low half of the first part's place is 2;
3. palette: b, then either nothing more (bit 7: number of an entry of `Gfx_CommonPalettes`, 80:FC72, 32 of 3 bytes) or l; then b, w;
4. tiles: b, b, b, then l; or, with bit 7 of the third byte, one byte that is the offset of an entry in `Gfx_CommonTiles` (80:FDA4, 32 of 3 bytes).

521 records are used. Readers: `Gfx_LoadRecord` and what it calls (80:FA4E, FA65, FB5A, FBE4, FCD2, FE8F).

## Scripts that the lists do not name

A script starts others. The addresses are operands of COP services (`db/services.txt`), or a constant that is stored in a field of a record. `tools/game/cops.py` finds the second kind:

- `script` of an actor whose record another cell names ($0DEA, $0DEE, $0DF4, $0DF6, $04BC and others), or through three small routines: 84:D6C1 (actor in $0DF4), 84:BD83 ($0DF6), 99:A9EB (Y);
- the hooks +$7F1000 to +$7F1016 that events start, +$7F0000 (loop), +$7F0004 (return), +$7F001C.

Tables of script addresses with an index are `codetable` lines in `db/seeds.txt`: 8D:895B and 84:FC46 (the player's script by $0490), 84:F73F, 84:F77F and 87:DE1F (32 positions of a circle for the actor in $0DEC).
