# Exits and actor lists of the maps

One text file for each map with its exits and everything that stands on it. Codec: `tools/formats/maplists`, ranges: `db/assets/maplists.txt`, module `maplists`.

```
python tools/formats/maplists/cli.py verify      # ROM -> files -> bytes: 988 ranges, 77551 bytes, all equal
python tools/formats/maplists/cli.py stats       # the counts on this page
python tools/formats/maplists/editproof.py       # edits on two maps, a --mod build, two short games on both ROMs
```

`assets/maplists/123.txt` is map $123. 915 of the 1110 map numbers have a file: 875 have exits (2085, of them 84 where flags choose), 911 have actors. `layout.txt` keeps the order of the exits in the ROM and is of no interest for an edit.

| Range | Holds | Reader |
|---|---|---|
| `Map_Exits` C1:8000 | the table and the exits of all maps, one range | `Map_CheckExits`, `Map_ChooseExit` |
| `MapActors_123`, `MapActors_123_2`, .. in C2 and C3 | one piece of an actor list each, 987 | `Map_SpawnActors`, `Scene_ReadHeader` |

The tables with the addresses of the actor lists (`MapActors_Table1`, `MapActors_Table2`) are source, and the names of the maps are texts (`assets/text/places.txt`): a name stands behind the $FF of its list as a range of the codec `text`.

A `;` starts a comment; extract writes the label of a script there. Maps, flags, params and bits are hexadecimal, places and counts decimal.

## Exits

```
exits                                                          ; invented values
    exit x 3 y 4 width 2 height 1 map 123 kind 00 leave 5 shift 5 toX 120 toY 88
    exit x 9 y 4 width 1 height 2 choose
        goal always map 125 kind 00 leave 5 shift 0 toX 8 toY 8
```

| Field | Bytes | Meaning |
|---|---|---|
| `x`, `y`, `width`, `height` | 1 each | the area in blocks. The player's block must be in it, and the place in pixels in an area that is 15 smaller: with `height 1` only the first row of pixels counts, which is right in front of a wall |
| `map` / `choose` | 2 | the new map, or bit 15 and the address of a list of goals |
| `kind` | 1 | `mapChangeKind`, way of the fades ([../scene.md](../scene.md)). With `choose` only its bit 7 counts: a flag then has to be clear. An exit with `choose` and no further fields has zeros here |
| `leave`, `shift` | 1 | low half: script with which the player walks out (`Map_LeaveScripts`; 0: none); high half: `arrivalAnim`, animation and shift of the place on arrival (`Map_ArrivalShifts`; 0: the number of `leave`) |
| `toX`, `toY` | 2, 2 | place on the new map in pixels |

A goal has the flag first (2 bytes) and then the fields from `map` on. The first goal whose flag is set is taken. The list ends with `goal always` (flag 0) or with `nowhere` ($FFFF: the exit is shut).

- `exits from MAP N` takes the exits of another map from number N on (counted from 0); one map of the original does.
- `spare N`: bytes $FF behind the end of a list that nothing reads. They can be deleted.
- `unused` in `layout.txt`: four lists of goals that no exit names. They can be deleted.
- A map without exits gets some with the word `exits`; so does a map that has no file yet.

## Actors

```
actors flags 00 screen 1 layout 0                              ; invented values
    jump gone if 123
    actor x 1 y 2 param 00 script 88:9234 graphics same
  gone:
```

The first line is the header: `flags` = high byte of `mapFlags` (`MAPF_..`), `screen` = record of `Screen_Settings` ([mapdata.md](mapdata.md)), `layout` = one of four layouts of VRAM. Then the entries in the order in which they are made:

| Line | Entry | Makes |
|---|---|---|
| `actor` | other | an actor with graphics. `attr` (bits $C1) goes into `oamAttr`; without the word it is 0 |
| `helper` | $FD | an actor with a place and without graphics; the player is one |
| `unplaced` | $FE | an actor without a place |
| `task` | $FB | a task |
| `behind` | $FC | the entry that follows comes behind the player in the chain of actors |
| `jump` | $FA | the list goes on at the name when the flags say so |
| `turned` | $F0 | background of a mode 7 map |

- `x`, `y` in blocks of 16 pixels. `param` goes to `spawnParam`; what it means is up to the script.
- With both bits $C0 in `param` an actor has three words more: `break` (script for its end, `same` = none), `flag` (`clearedFlag`), `change` (`mapChangeNo`).
- `script`: an address in the bank where the code runs, or a label of `db/modules`. It is the address of a header in front of the code ([../actors-spawn.md](../actors-spawn.md)), so a label ends in `Header` as a rule. A label that is renamed later breaks the file, an address does not.
- `graphics`: a set (`ActorGfx_000` to `ActorGfx_520` in C2 and C3) or, from bank $90 on, the picture; `same`: those of the entry before.
- `jump NAME if FLAG` or `unless FLAG`. More flags are joined with `or`, `and`, `xor`; the original has only one flag, or two with `xor`. An `xor` whose value so far is 0 with a clear flag ends at once with 0, as an `and` does with a clear one.
- `part 2` and higher are pieces of the list in another place of the bank; a jump to `part2` leads there. They have no header.

## What can be edited

- Entries and exits can be added, changed and removed; pointers inside the lists, to scripts and to graphics follow, also when the code moves. Exits have about 800 bytes of room at the end of bank C1, the actor lists 1600 bytes in C2 and 1700 in C3 (zeros that a `--mod` build may use). Everything behind an edited list moves.
- **Not possible by a file alone:** an actor list for one of the 199 map numbers that have none (it needs a line in `MapActors_Table1` or `MapActors_Table2`), one part more than the original has (a jump inside of the list does the same), a name for a map that has an empty one.
- A new script or graphics set is source; the file can name its label once it is in the database.

`editproof.py` adds an exit with goals, an actor and a jump on map 103 and the first exit of map 106, and compares the actors and the map at the end of the game on both ROMs. It fails when it has seen nothing or no difference.

## What is left over in the original

- C1:F3EE (`MapRecords_Unused`): a table like that of the exits for the maps $01E and $04D with records of 6 bytes. No code reads it.
- 52 of the 521 graphics sets are named by no list.
