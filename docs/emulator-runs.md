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
the list of saved games and then the saved room ran. A job whose requirement is not met has failed, whatever else it did.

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
make moved BUILD=build/play
for r in base rot pad; do python tools/emu/mkstate.py --rom ROM --states build/cmp/states/$r; done
python tools/emu/jobcmp.py run tools/emu/joblists/maps.jsonl build/cmp/maps --states build/cmp/states \
    --b rot=build/play-rot/terranigma.sfc --b pad=build/play-pad/terranigma.sfc --workers 4
python tools/emu/joblists/firstdiff.py build/cmp/maps --states build/cmp/states --b pad=build/play-pad/terranigma.sfc
```

ROM is `baserom.sfc`, `build/play-rot/terranigma.sfc` and `build/play-pad/terranigma.sfc`. At present `mkstate.py` ends with an
error on both moved ROMs, because they do not get to the state `saved`; `control` is made before that, and it is the
only one that `maps.jsonl` and `flags.jsonl` need.

`firstdiff.py` plays every differing job again on both ROMs, logs the instructions around the first differing
frame, and puts the jobs into groups by the first instruction that is not the same place in both.

### State of the moved ROMs built from 5481e7f

The scripts, with `python tools/emu/compare.py --a baserom.sfc --b ROM --inputs inputs/NAME.inp --channels video,apu,spc,ppu,wram_safe`:
`walk.inp` is identical on both (9,788 frames); `start.inp` differs from frame 3,656 on rot and from 3,700 on pad.

The jobs: the first 181 of `maps.jsonl` on rot, of which 2 are identical, and the first 252 on pad, of which 180 are identical
(`jobcmp.py summary OUT` prints them). The causes that `firstdiff.py` led to, each an address that the database
does not know as one:

| ROM | jobs | where | what does not move |
|---|---:|---|---|
| rot | nearly all | the lists of actors, 82:8000 and 83:8000 | the lists move; the far addresses in their entries (script header, graphics, task) do not |
| rot | 1, `start.inp` | C4:87FE | entries of the jump table behind the first ones |
| rot | `start.inp` | C8:E43F | far address behind a COP command in a script |
| rot | 1 | C7:8DA1, C7:8DA6 | an address in two halves: `adc #$8000`, and the bank `lda #$B6` |
| pad | 40 | C4:DD47, D2:E5A4, C7:F4BA, D0:919A and others | calls in code that is not in the code map |
| pad | 5 | C0:D116, C0:D11B | `lda #$E11C` and its bank `$80` |
| pad | 3 | C4:C287 | `adc #$E981`: palettes in bank B1 |
| pad | 2 | F1:E971 | the bytes put in front of it cut a set of tiles that is addressed as one |

The asset cache at `$041E` keeps the low byte of an address when an entry is dropped, so its loops may run another
number of times on a moved ROM. This changes nothing that is seen; `firstdiff.py` passes over it.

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
