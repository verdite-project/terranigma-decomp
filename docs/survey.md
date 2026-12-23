# Survey of the ROM

What lies where in the 4 MB, how the code map was completed, and which jumps have no list of targets. Addresses with a bank from $C0 up are those of the database, with $80-$BF those the code runs at.

## The code map

```
python tools/dis/trace.py --check             # code bytes, places that look like code, open jumps
python tools/dis/dispatch.py                  # each open jump
python tools/dis/dispatch.py --untraced       # places outside the map that look like code
python tools/game/survey.py                   # the table below
```

The trace starts at the five vectors and at the scripts, and follows calls, branches and COP services. The starting points and the addresses in data come from four places:

| File | Made by | Holds |
|---|---|---|
| `db/services.txt` | hand | the COP services: number, name, parameters |
| `db/seeds.txt` | hand | vectors, tables of code addresses, jumps through RAM, single constants |
| `db/actors/trace.txt` | `tools/game/actors.py --write` | all actor lists of the maps ([actors-spawn.md](actors-spawn.md)) |
| `db/cops/trace.txt` | `tools/game/cops.py all` | COP calls with parameters of variable length or form, code addresses stored in actor fields |
| `db/tables/trace.txt` | `tools/game/tables.py --write` | tables of data addresses that end where their first target starts; the exits of the maps |

The addresses of pictures, maps and load scripts are lines of `db/modules/data/trace.txt` (`tools/formats/pointers.py`); run it again when the code map has grown.

`cops.py all` runs the tools in turn with `trace.py` until nothing changes. After it: `python tools/dis/reloc.py`.

The upper half of each script bank is two files, `bank_xx_hi.s` and `bank_xx_end.s`, cut in front of a script: a bank of one file does not move in a ROM built with `--shift rotate`, and nothing in it would be tested. The lists of exits and actors (C1:8000, C2:8000, C3:8000) are cut in the same way in front of a list.

No branch, `JMP`, `JSR` or `JSL` of the map leads outside it: what is not in the map is reached by none of the known code.

All of it is tier 1: `trace.py` reports 0 bytes of tier 2 and 3 and 0 operand-width conflicts, so every byte is reached from a vector, a list, a declared table or a COP parameter, and no two paths read it differently.
`python tools/emu/coverage.py report` says how much of it ran in the recorded inputs, and that nothing ran outside it.

| Half bank | Code | COP calls | Scripts of the lists |
|---|---|---|---|
| C0:8000 | 29682 | 24 | - |
| C4:8000 | 24515 | 3233 | 8 |
| C5:8000 | 28645 | 950 | - |
| C6:8000 | 22085 | 845 | 10 |
| C7:8000 | 22757 | 1355 | 24 |
| C8:8000 | 4682 | 1886 | 64 |
| C9:8000 | 4052 | 1493 | 85 |
| CA:8000 | 4727 | 1921 | 66 |
| CB:8000 | 4434 | 1839 | 82 |
| CC:8000 | 4247 | 1716 | 96 |
| CD:8000 | 22323 | 1055 | - |
| CE:8000 | 20416 | 3558 | 54 |
| CF:8000 | 19366 | 2665 | 17 |
| D0:8000 | 12532 | 3246 | 143 |
| D1:8000 | 7674 | 2213 | 109 |
| D2:8000 | 2175 | 72 | 1 |
| D3:8000 | 5815 | 1843 | 97 |
| D4:8000 | 5936 | 2271 | 92 |
| D5:8000 | 6196 | 2053 | 85 |
| D6:8000 | 4420 | 1713 | 101 |
| D7:8000 | 5619 | 1688 | 107 |
| D8:8000 | 10854 | 2332 | 69 |
| D9:8000 | 13000 | 1704 | 14 |
| all | 286152 | 41675 | 1324 |

## Bank by bank

| Bank | Lower half (0000-7FFF) | Upper half (8000-FFFF) |
|---|---|---|
| C0 | packed data | vectors' entry points (8000-8016, run in bank 00), the engine ([engine.md](engine.md)), ROM header |
| C1 | packed data | table of the exits of each map (81:8000, 1110 words), their lists up to F3EE (`tools/game/tables.py`), a small table without a reader, sines (F422: 320 bytes, 256 steps; F562: 640 words, 512 steps) |
| C2, C3 | packed data | actor lists and map names (C2:8000-E96D, C3:8000-EB8C), graphics sets behind them: module `maplists` |
| C4 | packed data | scripts of the player |
| C5 | packed data | text windows (85:869B, 85:915A), menus, fights (C5:D319, D3A4), status display, NMI (C5:FA27) |
| C6 | packed data | pads, multiply and divide, unpacker (86:83BE), start-up (86:B8D6), sound upload (`sound` module), scene loader (86:9010) with its two tables of addresses (86:959C, 86:A28C) |
| C7 | packed data | window effects, travel, scripts for all maps |
| C8-CC | packed data | scripts of the maps, each with its texts |
| CD | packed data | map change (8D:86F8), exits (8D:8797), scrolling (8D:9BC9), menus of the player |
| CE, CF | packed data | scripts of the enemies and bosses ([enemies.md](enemies.md)) |
| D0, D1, D3-D8 | packed data | scripts of the maps with their texts |
| D2 | data | tables of texts (92:81A4, 8EA4, C5CD, C793, D2BB), map regions with their names (92:BC4B), the menus (92:C407), little code |
| D9 | data | enemies and bosses of the towers (`enemy`), tables by map number (`maplists`: D9:C2AE), song table (D9:F9EE) |
| DA-FF | packed data, songs, samples | the same |

"Packed data" means that graphics sets of the actors or scene data name addresses there; `python tools/game/survey.py --packed` prints the range for each bank. What each piece holds is the business of the format documents.

## Tables of code addresses

Each has a `codetable` line in `db/seeds.txt` with the reason for its length: the limit of the test in front of the jump, or the first target, which starts right behind the table.
The tables behind COP $1A and $22, and the parameters of $C7-$CA, are found for each call by `tools/game/cops.py`; the script addresses in lists by `tools/game/actors.py`.

## Jumps without a list of targets

`dispatch.py` lists 25 places. They are of four kinds.

**Scripts that go on.** 80:C726, C745, C7B8, C7D2, C823, C842, C899, C8B8, C91F, C93E (actors) and 80:E8F4, E932, E967, E99A (tasks) push the address in +$0A with the bank in +$0C and return to it.
The field is filled from the actor lists, by COP services, and by constants. The lists are parsed, the services have `cop` lines with their code parameters, the constants are found by `cops.py` (`stored_code`).
The services that store the place behind their own call need no line, because the trace goes on there anyway.

**The same with another field.**

- 85:E190 and 85:E1E2 go back to the script that a hit interrupted; its address was saved in +$7F1026/1028 at 80:CA3A and 80:CA55. 85:E1E2 pushes the address without subtracting one, 85:E190 subtracts it.
- 87:934E starts the script in +$7F0020, which only COP $21 sets (80:8CCF; parameter `code16=0`). $FFFF at 80:B0C7 switches it off.

**The copy routine in RAM.** 80:9B20, 80:FC50, 86:92A5, 86:E8AB, 8D:853E, 8D:93CE, 8D:9A37 and 8D:9A5C call $0402: `PHB`, `MVN`, `PLB`, `RTS`. The start code writes the opcodes with the words of the table 86:B93F
(86:B904, entries for $0402 and $0406); each caller writes the two banks to $0404 and $0405. It never leads elsewhere, and X and Y are addresses that the caller loads.

The part of the frame at `JMP ($049E)` (80:805A) has three targets, 80:805D, 808D and 80BE. The cell is set only with constants (at 80:81F4, 81FE, 8205 and 8D:8B50); an `ijump` line names them.

## Numbers that are addresses

Records name other records by address, and the reader subtracts the base of the table to get an index: `SBC #$C2AE / TAX / LDA $99C2AE,x`. Offsets count from a base that the reader adds. In both cases the base is a plain number in the code.
Each such place has a `ptrimm` line, here or in `tools/formats/pointers.py` (`BASES`); a new reader of a table needs one too. `python tools/emu/joblists/auditjobs.py LIST` finds it when a job of the list runs it.
The index has 16 bits, so a record that lies below its table would be looked for in the next bank: a `unit` keeps table and records in one piece (`db/seeds.txt`).

Scripts run with DB = $81. Where the trace does not know that, a `ptrimm` line gives the bank of `LDA $F422,y` and its like.

An address can also be the argument of a routine, with its bank as a constant of its own:

| Routine | Address | Bank |
|---|---|---|
| 8D:B7C2, 8D:B7D8, 8D:928A, 8D:9274 | Y: table of an HDMA channel | low half of A (`ptrarg`) |
| 8D:92C3 | Y: the same | high half of A, loaded apart (`ptrimm` at each call) |
| 87:CD0E, 87:CD38 | Y: text of a menu | 92 (`ptrimm` at each call) |
| 87:9313 | Y: where the caller goes on, less one | 87 (`ptrimm ... minus1`) |

The reverse case: `LDX #$E080` at C5:FAA2 is the Y of a sprite out of sight, not an address in bank 81, though it is stored in a cell that is used as a pointer elsewhere. A line in `db/modules/screen/operands.txt` says so.

COP $65 with $FFFF as its first parameter has no address there. A `COP $01` at the end of a script can stand in front of a table (CD:E311, CD:EB77) or a text; `cops.py` takes the bytes behind it as code only when no reader of a table names them.
Six `BRK` are in the map. The vector C0:8013 leads to 85:FB99, which writes A to FF:8000 (ROM) and returns with `RTI`, so the code goes on two bytes behind the `BRK`.
Five are the last case of comparisons (C5:CED2, C5:D20F, C5:D26E, C5:ED17, CD:C794); C0:9E12 is where COP $6A goes when no task is free.

## What keeps its place

A `unit` holds things together that the game reaches from one address; `python tools/build.py --shift ...` never parts one. The larger ones:

| Unit | Why |
|---|---|
| header of a script and the code behind it (`db/actors/trace.txt`) | a list names the header, the task starts behind it |
| E0:885E-E0:CA7D, E1:8000-E1:FFFF, E2:8000-E2:FFFF | five sets of tiles of the player, $4000 bytes each. C0:F136 copies the second row of a picture from $200 behind the first, so the last pictures of a set need what follows |
| F1:E571-F1:EB50, E3:C000-E3:D07F | the two small sets of `GfxSet_Table`, for the same reason: a set needs `tile * 32 + $240` bytes for the highest tile that its frames name (`assets/sprites/`), and has fewer |
| C5:E976-C5:E995 | `Status_FramePlaces`: offsets of records from the start of the table |
| CD:B841-CD:B847 | `MapExtra_PicturesOfMap`: records of 5 bytes, read up to the word $FFFF behind them |
| EA:E7E1-EA:F820, EB:8000-EB:903F | the two maps of spell 2: CD:9C3B builds one row more than they have, of the $40 bytes behind them |
| CF:18BC-CF:18FD | two palettes of 15 colours and the word behind them: the fade at D0:8ED0 counts 16 colours |
| DD:8000-DD:FBE0, DE:8000-DE:F6AB | tile animations: the tables hold offsets from the start of the bank |
| tables of records in banks 8D, 92 and 99 | the reader takes the base of the table off an address (above) |

The second row of the last pictures of E2 is read over the end of the bank, from A2:0000 on, which is work RAM. Among those bytes are $D3-$D5, the address of the glyph drawn last.
So a ROM in which the font (F6:8000) has moved writes another byte to VRAM $82D4 or $8254. This is what the original does with its own address; the picture is the same.

`fixed` in `db/modules.txt` are the header, D8:0000-D8:0FFF, D9:0000 and DB:8000: 8D:850A computes the address of a row of the world map from a bank and an offset. FD:8000-FD:8D37 is the end of the sample stream (below).

These half banks move in none of the builds `rotate`, `rotate=256` and `pad=16,data=16`. `shuffle=1` moves DD:8000 and DE:8000 of them, where it exchanges the unit with what is behind it:

| Half bank | Why |
|---|---|
| D9:0000, DB:8000 | world map, `fixed` |
| DD:8000, DE:8000, E1:8000, E2:8000, F5:0000 | one unit or one object fills the half bank |
| FA:8000, FB:8000, FC:8000, FD:8000-FD:8D37 | the stream of samples starts in FA and goes on at $8000 of each bank (C6:AB1E); a file of its own holds the end of it, so that the rest of FD moves |
| F7:8000, F8:8000 | font of the Japanese edition (`Font_Kanji1`, `Font_Kanji2`); no reader is known, so nothing can go wrong there |
| FE:0000, FF:0000 | filler |

## Code that nothing reaches

`dispatch.py --untraced` lists what decodes well outside the map. No address of these places stands in the bank's code or data as an operand, a table word or a branch.

| Place | What it is |
|---|---|
| C0:8297-C0:8378 | two routines that write digits into 7F:D294 and wait for 7F:0CB4: a test display |
| C0:C746, C8B9, C93F (13 bytes each) | behind the `RTL` of the script call: clears the step of the actor |
| C4:AAE9-C4:AB32 | test of three buttons that turns the actor's flags on and off |
| C4:E3C2-C4:E3E8 | the same with a counter in +$26 |
| C6:D56D-C6:D588 | writes one of two tile numbers |
| C6:E69A-C6:E6CD and three routines behind it | a reader of frame lists, and routines that fill and copy blocks of a map of 32 cells a row |
| CD:8DA6-CD:8DF8 | four steps of an index by a row or a column, siblings of the ones in use |
| CD:AB5F-CD:ABDA | one step of a velocity list; `Velocity_Update` in C0 does this now |
| CE:FEFA-CE:FF1E | asks whether the script of the actor in $0DEE stands at 84:B7E3 |
| D7:E1C0-D7:E223 | places by map number; in front of it (D7:E1AE) is a script header that no list names |
| D8:C742-D8:C752, D9:B29F-D9:B2B7 | a branch of a script whose test is gone |
| E9:E671, EC:DAD5, EC:E0DE, EF:D549 | no code: inside songs |

Behind a loop or an `RTL` of a script there are more pieces of a few instructions, mostly texts that are never shown and poses of scripts that were changed. `python tools/dis/discover.py` finds them, together with much
that is data; none of them is named anywhere either. They are not in the map: a seed there would only be a guess about the registers.

COP calls that show a text lie in such pieces too. No branch, COP parameter or table word names the piece around any of them, and each hole starts behind an `RTL`, a `BRA` or a text.
They are the variants of a dialogue whose test is gone. The texts themselves are in the text module.

## Register widths

`python tools/emu/coverage.py report` compares the recorded runs with the map. It names 62 instructions of the two recorded inputs that ran with another width than the map gives, and `length depends: 0`: none of them has an operand whose length depends on it.
They stand between a `PHP` and the `SEP`/`REP` behind it, or behind a `PLP`: the routine is called with both widths, and the map keeps the one that it saw at the first call.
