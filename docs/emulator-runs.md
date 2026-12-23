# Runs of the game under the emulator

What there is to run, how it is run, and the numbers it gives. The tools themselves are described in the toolkit
(`docs/emulator.md` there); the plug-in for this game is `tools/game/emu.py`, and its first lines say how each action works.
Everything below works from the tracked files, the ROM (`baserom.sfc`) and `make setup`. Nothing under `build/` is tracked.

## In short

```
make sample                     # 59 jobs on the original and on three moved ROMs, about 5 minutes with 6 workers
make milestone                  # 452 jobs, 25 minutes at the speed of the sample
python tools/emu/jobcmp.py lint tools/emu/joblists/maps.jsonl               # checks a list without an emulator
```

Both build the ROMs `rot` (`rotate`), `pad` (`pad=16,data=16`) and `shf` (`shuffle=1`), make the start states, play the jobs with 8 emulators (`WORKERS=6` for fewer) and end with one line per ROM: identical, shifted, explained, different
([below](#three-verdicts)). Exit status 0: no job is different and each did what it has to do. A run that was stopped goes on with the same command.

| list | jobs | frames per ROM | code bytes run | of those of all lists |
|---|---:|---:|---:|---:|
| `sample.txt` | 59 | 49,747 | 105,293 | 63 % |
| `milestone.txt` | 452 | 308,751 | 160,391 | 96 % |
| all | 1,957 | 1,241,840 | 166,259 | |

`python tools/emu/jobcmp.py sample tools/emu/joblists/{maps,flags,extra,legit,menu,spells}.jsonl --states build/cmp/states --out FILE --jobs N` chose them
(N = 55 and 450; it prints these numbers) from the stored results of the original for all jobs: first the cheapest jobs that show every kind of action, then those that run the most new code per frame.
The lines `by hand` in the two files are jobs that show something which the choice does not look for; the code bytes are without them. How many wrong pointers the lists would find has not been measured (`faults.py`).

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
| `extra.jsonl` | 86 | 63,960 | forced | the menu (12), every item (53), fights with eight weapons (strength 64, so that each is won), the maps of eight strong enemies, loading, copying and erasing saved games, the title sequence, a defeat |
| `legit.jsonl` | 7 | 6,100 | legit | from the start states with nothing but the pad |
| `menu.jsonl` | 27 | 29,540 | forced | the rooms of the box, a shop ([menus.md](menus.md)) |
| `spells.jsonl` | 15 | 19,500 | forced | the 15 spells ([battle.md](battle.md)) |

`python tools/emu/joblists/make.py` prints the first three number columns of its four lists; `python tools/emu/jobcmp.py lint LIST` checks a list.

`legit` means that only the pad was used: what such a run shows can happen in the game. Everything that begins with an
action or writes to work RAM is `forced`: it shows what the code does when it is started, not that a player gets there.
The two coverage sets are kept in separate files, `merged.cov.tsv` and `merged_forced.cov.tsv`.

Every job with an action has a requirement that proves it: the map ran with the change to it finished, the thing is
in the bag, the menu's own loop ran, experience was won, the enemy with that number was there,
the list of saved games and then the saved room ran. Three maps (15F, 1EB, 3FB; with the flags of its job also 005) ask for the next one before the change to them is over; there the next one has to run (`PASSES_ON`). A job whose requirement is not met has failed, whatever else it did.

### Maps

A map number is a word; the door lists (81:8000) have $450 entries. 911 of them have a list of actors, and those are the
maps of the list: `make.py` counts them. 852 are reached through a door, 12 more from a script; the other 47 get a point in
the corner, where the player may stand outside of the picture.

## How much of the code runs

```
for l in maps flags extra legit menu spells; do
    python tools/emu/jobcmp.py run tools/emu/joblists/$l.jsonl build/cmp/base/$l --states build/cmp/states --workers 8; done
python tools/emu/joblists/coderun.py build/cmp/base/*
```

Without `--b` only the original is played; `maps` and `flags` take 7 to 8 minutes each. Of the 291,234 bytes of code in the code map 166,240 ran (57.1 %). `coderun.py` prints the share of each module; the large ones:

| Modules | Share |
|---|---|
| `sound`, `menu` | 95 % |
| `shop`, `common`, `scene`, `effects`, `system`, `screen` | 86 to 90 % |
| `text`, `save`, `battle` | 77 to 80 % |
| `player` | 66 % |
| `enemy` | 48 % |
| `travel`, `opening`, `ending`, `revival_scenes` | 13 to 28 % |
| the maps (`src/maps/`) | from 5 % (`canyon`) to 93 % (`mosque`); what they lack are mostly scenes that start at one point of the story |

One executed byte is not in the code map, C5:D26F: the second byte of the `BRK` at C5:D26E, a trap for a weapon that is worn and in no place of the bag. `flags_015` runs into it because the job
puts the weapon on without having it.

What a player can reach with the pad alone is in `legit.jsonl` and in the scripts: `story.inp` traced with `python tools/emu/run.py ... --trace` (14 minutes), then `python tools/emu/coverage.py merge` and `report`.
Which instruction ran with which register widths only a trace says; `python tools/emu/batch.py run NAME` makes one of a list.

## The same jobs on moved ROMs

`make sample` does all of this for its list. By hand, for a complete list and for a third ROM:

```
make moved BUILD=build/play                     # build/play-rot and build/play-pad
python tools/build.py --build-dir build/play-r256 --shift rotate=256
python tools/emu/mkstate.py --rom baserom.sfc --states build/cmp/states/base
for r in rot pad r256; do python tools/emu/mkstate.py --rom build/play-$r/terranigma.sfc --states build/cmp/states/$r; done
B="--b rot=build/play-rot/terranigma.sfc --b pad=build/play-pad/terranigma.sfc"
python tools/emu/jobcmp.py run tools/emu/joblists/maps.jsonl build/cmp/maps --states build/cmp/states $B --workers 8
python tools/emu/joblists/verdict.py build/cmp/maps $B --known tools/emu/joblists/stray_bytes.txt --apart C5:FB8A \
    --explained tools/emu/joblists/explained.txt
```

A run can be split: `touch build/cmp/maps/STOP` ends it after the jobs that are being played, and the same command without that file goes on. `--ids @FILE` plays a part of a list,
and `verdict.py` takes several folders. `maps.jsonl` on two ROMs takes 17 to 26 minutes with 8 workers.

### Three verdicts

`jobcmp.py` compares frame by frame. Moved code takes another number of cycles, so on `rot` nearly three quarters of the map jobs differ in some frame. `verdict.py` decides from the values of all frames whether the ROM does something else:

- **identical**: no difference in any channel.
- **shifted**: the same pictures in the same order, the same maps, the running hash of all writes to the sound ports equal again at an equal number of writes, and VRAM, CGRAM and OAM equal again, both within the last 30 frames.
- **different**: anything else. Only this counts.

Two options replay a job that is different, to test one cause each. `--known`: bytes of picture memory that are explained. `--apart C5:FB8A`: the NMI writes `$2142` in every frame; when a wait for the sound CPU
ends a frame earlier, that write stands at another place among the others. The job is shifted when all other writes are the same in the same order. `explained.txt` holds what is left, with the cause: two jobs.

One thing the rule lets pass: bytes of picture memory that differ for a while, are never seen in the picture and are written anew before the end. On `rotate=256`, where timing hardly plays a part, `ppubytes.py` lists every byte that
ever differs, and that check finds them.

The rule finds real faults. A fade that read the word behind a palette (`map_115` on pad) and a row built from the bytes behind a map (`spell_02` on rot) were `different` by their picture memory alone, with the same picture in every frame.
Both ranges are units now ([survey.md](survey.md#what-keeps-its-place)). In `map_38D` on pad the sound CPU got another song: C7:883D reads the table of songs from 4 bytes in front of it, and the database took that address for the end of the table before.

Five tools say why a job differs:

| Tool | Says |
|---|---|
| `tools/emu/firstdiff.py` | the first instruction that is not the same place in both, jobs in groups |
| `tools/emu/joblists/verdict.py OUT` | which jobs do something else, and in which channel from which frame on |
| `tools/emu/joblists/auditjobs.py LIST` | addresses that the jobs use on the original and the database does not know, without a moved ROM. Finds a missing table in one run, with the line for `db/` |
| `tools/emu/joblists/ppubytes.py OUT --b NAME=ROM --known tools/emu/joblists/stray_bytes.txt` | every byte of VRAM, CGRAM and OAM that ever differs in the jobs whose `ppu` differs, and which jobs have others than the known ones |
| `tools/emu/diverge.py` | one job or script in detail |

On `rotate=256` every address keeps its low byte. What differs on `rotate` and not on `rotate=256` depends on that byte only: it is timing, not a wrong address.

### Which moved ROMs

| Layout | Moves | What it is for |
|---|---|---|
| `rotate` | 3.7 MB | each bank goes round by one file, so whole files change place |
| `pad=16,data=16` | 0.5 MB | small distances, and hardly any timing: every job should be identical |
| `shuffle=1` | 3.8 MB, 8,830 neighbours parted | every routine and table has another neighbour. It moves half banks that the first two leave alone (DD:8000, DE:8000), and by odd distances |
| `rotate=256`; `shuffle=1,keep=256` | 1.2 MB; 0.8 MB | low bytes of addresses stay, and with them the timing. Most code moves, but few neighbours are parted: they tell timing from a fault and are no test of their own here. Not part of `make sample` |
| `shuffle=2,labels` | 3.8 MB | also cuts tables at the names inside them. For a change of the names of tables |

`shuffle=1` found what the others had let pass on the same jobs: a set of the player's tiles that is read $220 bytes past its end (`spell_02`, `boss_123`; [survey.md](survey.md#what-keeps-its-place)).

An edited game moves as well. This one shows the longer texts, and is equal to the edited game that did not move in video, apu, spc and ppu:

```
python tools/formats/text/editproof.py
python tools/build.py --build-dir build/text-shf --mod --assets build/text-edit/tree --shift shuffle=1
python tools/emu/compare.py --a build/text-edit/terranigma.sfc --b build/text-shf/terranigma.sfc --inputs inputs/scout.inp --channels video,apu,spc,ppu
```

### State

The complete lists were played at commit 9607480: all of `maps.jsonl`, `extra.jsonl`, `legit.jsonl`, `menu.jsonl` and `spells.jsonl`, and 329 of the 911 jobs of `flags.jsonl` (every fourth and those of the two short lists):

| List | Jobs | pad: identical | explained | rot: identical | shifted | explained |
|---|---:|---:|---:|---:|---:|---:|
| `maps.jsonl` | 911 | 911 | | 249 | 661 | 1 |
| `flags.jsonl`, part | 329 | 328 | 1 | 97 | 231 | 1 |
| `extra.jsonl` | 86 | 86 | | 51 | 35 | |
| `legit.jsonl` | 7 | 7 | | 7 | | |
| `menu.jsonl` | 27 | 27 | | 26 | 1 | |
| `spells.jsonl` | 15 | 15 | | 15 | | |

No job is `different`. The two short lists were played again at commit c722060, whose moved ROMs lay the files out differently (`make sample`, `make milestone`):

| List | Jobs | pad: identical | explained | rot: identical | shifted | explained |
|---|---:|---:|---:|---:|---:|---:|
| `sample.txt` | 59 | 59 | | 25 | 33 | 1 |
| `milestone.txt` | 452 | 451 | 1 | 164 | 286 | 2 |

The other 582 jobs of `flags.jsonl` were compared after the merge of all modules (c722060): pad 582 identical; rot 156 identical, 425 shifted, 1 explained (flags_38C). On `rotate=256` (9607480) the 452 jobs of `milestone.txt`: 316 identical, 135 shifted, 1 explained (flags_112).
Of the 136 that differ there, 133 differ at the two known bytes of VRAM only. The others are flags_112 and two that are never seen in the picture:

- **flags_026**: 8 bytes of VRAM for 56 frames. CD:850A copies rows of a world map from the bank in `$0883`, and on this map that is 0: the rows come from bank 0, where work RAM and code lie, on the original too.
- **flags_2CD**: 14 bytes in one frame that ends while the row of a world map is on its way to VRAM (C6:A66E).

**Shuffled ROMs**, played with the facts that they found in the database (`verdict.py`, `ppubytes.py`):

| List | ROM | Jobs | identical | shifted | explained |
|---|---|---:|---:|---:|---:|
| `sample.txt` | `rotate` / `pad` / `shuffle=1` | 59 | 25 / 59 / 22 | 33 / 0 / 37 | 1 / 0 / 0 |
| `milestone.txt` | `shuffle=1` | 452 | 230 | 221 | 1 (flags_112) |
| every third job of `maps.jsonl` that is not in `milestone.txt` | `shuffle=3` | 218 | 149 | 69 | |
| the same | `shuffle=2,labels` | 218 | 148 | 70 | |

In the 218 map jobs the picture memory differs at the known bytes only, but for one byte in one frame (map_10E). In `milestone.txt` seven more jobs differ in one frame, by the bytes of a transfer under way: each holds the value of the frame before or
behind. The rest are flags_026 and flags_112 (below).

`start.inp`, `scout.inp` and `walk.inp` with `python tools/emu/compare.py --a baserom.sfc --b ROM --inputs inputs/NAME.inp --channels video,apu,spc,ppu,wram_safe`: no difference on `rotate`, `rotate=256`, `pad`, `shuffle=1` and `shuffle=1,keep=256`.
`auditjobs.py` over `maps.jsonl` and `flags.jsonl` (at commit ecaf47a) found no address that the database does not know.

### Differences that remain, and why

- **`apu`, `spc`, `spcio` on rot, and `ppu` in single frames there** (shifted). Where `firstdiff.py` was run, it finds the same instructions in both ROMs or detours after which both go on alike, but for the loop at 86:9207 (`Cache_TestTiles`).
  It looks in the asset cache at `$041E` for free slots, and a dropped slot keeps the low byte of an old address, so it runs
  another number of rounds. The sound CPU is spoken to some cycles earlier or later, and a transfer that is under way at the end of a frame has got to another byte.
- **map_38D on rot** (explained). C7:8817 runs frames until the sound driver takes a command, and on rot that is two frames fewer. The 6,031 writes of the others are the same. The pictures come two frames earlier; for 20 frames
  those that also depend on `frameCounter` are other ones.
- **flags_112 on pad, rot and shf** (explained). An actor is drawn once before its first animation has given it a list of pieces. `Oam_DrawActor` (C0:EE68) then takes the list from address $000C of work RAM, counts 256 pieces and
  gets into the stack, where return addresses lie: some stray sprites for one frame, on the original too, and other ones when the code has moved.
- **flags_1EB, flags_3D9 on rot** (shifted with `--apart`). A transfer to the sound CPU begins at another place between two writes of the NMI; the picture is the same in every frame.
- **`ppu` on r256, rot and shf, VRAM $82D3, $82D4, $8253 and $8254 only.** The address of the last glyph, read from work RAM by a copy that runs over the end of bank A2 ([survey.md](survey.md#what-keeps-its-place)). The DMA at C5:FC7C sends it.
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
