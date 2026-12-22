# Runs of the game under the emulator

What there is to run, how it is run, and the numbers it gives. The tools themselves are described in the toolkit
(`docs/emulator.md` there); the plug-in for this game is `tools/game/emu.py`, and its first lines say how each action works.
Everything below works from the tracked files, the ROM (`baserom.sfc`) and `make setup`. Nothing under `build/` is tracked.

## In short

```
python tools/emu/mkstate.py --rom baserom.sfc --states build/emu/states     # the start states of the jobs (13 s)
python tools/emu/jobcmp.py lint tools/emu/joblists/maps.jsonl               # checks a list without an emulator
```

A short sample for every day and one for milestones are not chosen yet: `jobcmp.py sample` wants the result of the
original for every job of the lists, and the full lists have been compared in part only (below).

## Input scripts

All begin at power-on, unless the table says otherwise. A script is played with
`python tools/emu/run.py --rom baserom.sfc --inputs inputs/NAME.inp --name NAME [--trace] [--shot-every 300]`;
`save NAME` in a script writes a state.

| script | frames | what happens |
|---|---:|---|
| `start.inp` | 4,093 | title, name, the first talk, out of the bed (state `control`); to the desk, a game saved there (state `saved`) |
| `story.inp` | 56,925 | the houses, the friends, pots thrown at the blue door, the box and its rooms, the first weapon taken and worn, the frozen village, the way under the ground, the first tower with fights and a stone |
| `scout.inp`, `walk.inp` | | the first runs: up to the first room |
| `menu.inp`, `games_*.inp`, `save_again.inp` | | begin at a job's start state; played by the jobs that name them |

`story.inp` saves the states `village`, `box`, `underworld`, `tower`, `fight` and `stone`. The jobs do not start from
them, because each moved ROM would have to play the whole script first.

## Job lists

`tools/emu/joblists/make.py` writes the lists from the tables in the ROM. They are tracked, so that a job keeps its name and its meaning.

| list | jobs | frames | set | content |
|---|---:|---:|---|---|
| `maps.jsonl` | 911 | 546,600 | forced | one per map that has a list of actors: the game's own map change to the first door that leads there, armed; then from one actor to the next |
| `flags.jsonl` | 911 | 546,600 | forced | the same with three in eight of the story flags set at random |
| `extra.jsonl` | 86 | 63,960 | forced | the menu (12), every item (53), fights with eight weapons, the maps of eight strong enemies, loading, copying and erasing saved games, the title sequence, a defeat |
| `legit.jsonl` | 7 | 6,100 | legit | from the start states with nothing but the pad |

`python tools/emu/joblists/make.py` prints the first three number columns; `python tools/emu/jobcmp.py lint LIST` checks a list.

`legit` means that only the pad was used: what such a run shows can happen in the game. Everything that begins with an
action or writes to work RAM is `forced`: it shows what the code does when it is started, not that a player gets there.
The two coverage sets are kept in separate files, `merged.cov.tsv` and `merged_forced.cov.tsv`.

Every job with an action has a requirement that proves it: the map ran with the change to it finished, the thing is
in the bag, the menu's own loop ran, experience was won, the enemy with that number was there,
the list of saved games and then the saved room ran. Three maps (15F, 1EB, 3FB) ask for the next one before the change to them is over; there the next one has to run (`PASSES_ON`). A job whose requirement is not met has failed, whatever else it did.

### Maps

A map number is a word; the door lists (81:8000) have $450 entries. 911 of them have a list of actors, and those are the
maps of the list: `make.py` counts them. 852 are reached through a door, 12 more from a script; the other 47 get a point in
the corner, where the player may stand outside of the picture.

## How much of the code runs

```
for s in start walk scout story; do python tools/emu/run.py --rom baserom.sfc --inputs inputs/$s.inp --name $s --trace; done
for l in maps flags extra legit; do mkdir -p build/emu/batch/$l; cp tools/emu/joblists/$l.jsonl build/emu/batch/$l/jobs.jsonl
    python tools/emu/batch.py run $l --workers 4; done
python tools/emu/coverage.py merge; python tools/emu/coverage.py report
```

The long ones are `story.inp` (14 minutes traced) and the lists `maps` and `flags` (about 50 minutes each with three
workers). A batch can be stopped (`build/emu/batch/NAME/STOP`) and goes on with the same command. Do not make start states
while a batch runs: a job whose state is missing at that moment goes on from the job before it.

Of the 81,314 bytes of code in the code map at 5481e7f these ran:

| set | bytes | share |
|---|---:|---:|
| `legit`: the four scripts and `legit.jsonl` | 49,914 | 61.4 % |
| both sets | 64,650 | 79.5 % |

`flags.jsonl` is in these numbers with 455 of its 911 jobs. Besides, 37,546 instructions (85,201 bytes with their operands) ran
that the code map does not have, most of them scripts of actors, and 146 instructions ran with other register widths than
the code map says. The report lists both.

## The same jobs on moved ROMs

```
make moved BUILD=build/play                     # build/play-rot and build/play-pad
python tools/build.py --build-dir build/play-r256 --shift rotate=256
python tools/emu/mkstate.py --rom baserom.sfc --states build/cmp/states/base
for r in rot pad r256; do python tools/emu/mkstate.py --rom build/play-$r/terranigma.sfc --states build/cmp/states/$r; done
python tools/emu/jobcmp.py run tools/emu/joblists/maps.jsonl build/cmp/maps --states build/cmp/states \
    --b rot=build/play-rot/terranigma.sfc --b pad=build/play-pad/terranigma.sfc --b r256=build/play-r256/terranigma.sfc --workers 4
python tools/emu/jobcmp.py summary build/cmp/maps
python tools/emu/firstdiff.py build/cmp/maps --states build/cmp/states --b r256=build/play-r256/terranigma.sfc
```

Four tools say why a job differs:

| Tool | Says |
|---|---|
| `tools/emu/firstdiff.py` | the first instruction that is not the same place in both, jobs in groups |
| `tools/emu/joblists/auditjobs.py LIST` | addresses that the jobs use on the original and the database does not know, without a moved ROM. Finds a missing table in one run, with the line for `db/` |
| `tools/emu/joblists/ppubytes.py OUT --b NAME=ROM --known tools/emu/joblists/stray_bytes.txt` | every byte of VRAM, CGRAM and OAM that ever differs in the jobs whose `ppu` differs, and which jobs have others than the known ones |
| `tools/emu/diverge.py` | one job or script in detail |

On `rotate=256` every address keeps its low byte. What differs on `rotate` and not on `rotate=256` depends on that byte only: it is timing, not a wrong address.

### State

Every eighth job of `maps.jsonl` and the maps 101, 106 and 170 (117 jobs, 600 frames each), `extra.jsonl` and `legit.jsonl`: jobs identical in `video`, `apu`, `spc`, `map`, `ppu` and `spcio`.

| ROM | maps, 117 | extra, 86 | legit, 7 | in the others |
|---|---:|---:|---:|---|
| pad | 117 | 86 | 7 | |
| rotate=256 | 75 | 53 | 7 | `ppu` at the two known bytes (all others, `ppubytes.py`), and `spc` for one or two frames in two of them |
| rot | 29 | 51 | 7 | the differences below; `video` in two of them |

`start.inp`, `scout.inp` and `walk.inp` with `python tools/emu/compare.py --a baserom.sfc --b ROM --inputs inputs/NAME.inp --channels video,apu,spc,ppu,wram_safe`: no difference on the three ROMs.
The complete lists `maps.jsonl` and `flags.jsonl` have been played on the original, by `auditjobs.py`, which found no address that the database does not know; on the moved ROMs not yet.

### Differences that remain, and why

- **`apu`, `spc`, `spcio` on rot, and `ppu` in single frames there.** Of the 86 jobs of the sample that differ on rot, `firstdiff.py` finds in 81 the same instructions in both ROMs, or detours after which both go on alike,
  in four the loop at 86:9207 (`Cache_TestTiles`) and in one another place of an interrupt (map_181). The loop looks in the asset cache at `$041E` for free slots, and a dropped slot keeps the low byte of an old address, so it runs
  another number of rounds. The sound CPU is spoken to some cycles earlier or later, and a transfer that is under way at the end of a frame has got to another byte.
- **`video` on rot in map_38D and map_2C5.** In map_38D the paths part in the loop that waits for the sound CPU (86:AB4F), and what follows comes two frames apart; in map_2C5 the same pictures come one frame apart.
  Both jobs have the same picture on r256 in every frame.
- **`ppu` on r256 and rot, VRAM $82D4 and $8254 only.** One byte of the address of the last glyph, read from work RAM by a copy that runs over the end of bank A2 ([survey.md](survey.md#what-keeps-its-place)).
- **`spc` for one or two frames on r256** (map_181, map_2C5) with the same `spcio` and `apu`: the sound CPU got the same bytes in the same order and stands at another instruction when the frame ends.
- **`wram_safe` in the job lists** is shown by `jobcmp.py` and not judged: `inputs/wram_exclude.txt` was learned from the scripts, and the jobs use more cells for addresses.

## Cells and tables that the plug-in relies on

Names are given in `db/`; here is what the runs and the code say. BCD: decimal digits, low byte first.

| place | meaning | evidence |
|---|---|---|
| `$047C`, `$047E` | map asked for, map that runs | COP #$14 (80:8A23) writes the first; CD:86F8 carries it out and copies it to the second |
| `$0484`, `$0490`, `$0492/4` | way of the fade, direction, arrival point of the change | operands of COP #$14 in this order |
| 81:8000 | a list of doors per map, 12 bytes each | CD:8797 compares the player's tile with the first four bytes |
| 82:8000, 83:8000 | a list of actors per map; one of the two is 0 | C0:F3F1 |
| `$049E` | address of the per-frame part of the main loop: 805D play, 80BE menu | 80:8043 jumps through it |
| `$045E` | pad bits that are ignored | not 0 in scenes, 0 as soon as the player can walk |
| `$0DC2` | not 0 while a message window is open | |
| `$0DEA`, `$0DFA` | the player's record, the first actor record ($40 bytes each) | COP commands that move the player start from the first |
| `$06C0` + n/8, bit n%8 | story flag n | C0:BB77 sets and clears, C0:BBA6 tests; COP #$07, #$09 |
| flag 0FE | the box can be opened with Select | set alone from the state `control` it is enough |
| `$0656` | level | C5:EB31 takes the row 11 x level of the table CD:B92A and compares its first three bytes with the experience |
| `$0657`, `$065D` | life at most, life now | a hit in the tower takes from the second; at 0 comes the defeat |
| `$0690` (3 bytes, BCD) | experience | C5:F3B1 adds word +$0B of the enemy's record |
| `$0694` (3 bytes, BCD) | money, at most 99999 | CD:95DB adds, CD:95FF takes; COP #$5C, #$5D |
| `$0648`, `$064A`, `$064C` | item, weapon, armour in use (number, 0 for none) | equipping the first weapon in the menu writes 81 to the second |
| `$0659`, `$065B` | attack and defence from what is worn | C5:F555, from the table CD:BB5B (4 bytes each, number - $80) |
| 7F:8000 | things: number and count (at most 9), 2 bytes each; weapons from +$48, armour from +$68 | CD:9732 gives the range of a number, CD:9653 adds, CD:96A0 takes; COP #$54, #$55 |
| 7F:1022 + actor | address in bank 8D of an enemy's record | COP #$D9 with the enemy's number, table CD:BCC3 |
| 30:6100 + $500 x n | saved game n (0-2), copy at +$1000: `$0600-$07FF`, then 7F:8000-82F9, two sums at +$4FA | CD:A6FB writes, CD:A764 reads, CD:A82E checks |
| 30:7FFE | the saved game used last | |
| `$7C`, `$80` | list of tasks, slots in use | 86:8380 |
