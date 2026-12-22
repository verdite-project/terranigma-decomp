# Sound

The sound of the game is a program for the sound CPU (SPC700), 59 songs, 81 effects and 57 samples. All of it is
extracted to `assets/sound/` and built from there:

| Files | Contents |
|---|---|
| `driver/*.s` | the program of the sound CPU |
| `songs/song_NN.txt` | a song: instruments, order list, patterns, tracks |
| `effects.txt` | all sound effects, with their instruments |
| `samples/NN.wav`, `NN.blocks` | a sample |

The tools are in `tools/formats/sound/`; the ranges are in `db/assets/sound.txt`, the 65816 code in `db/modules/sound/`.
The driver belongs to the N-SPC family. What is said here was read from its code and from the ROM.

    python tools/formats/sound/cli.py verify             extract, build, compare every range with the ROM
    python tools/formats/sound/cli.py stats              the counts of this document
    python tools/formats/sound/selftest.py errors        edits that must be refused

## In the ROM

| Address | Length | Contents |
|---|---|---|
| C6:AC42 | $C94 | `Sound_Driver`: upload blocks |
| C8:2191 | $AE1 | `Sound_Effects`: the effect pack |
| D1:6C03 | $AE1 | `Sound_EffectsCopy`: the same bytes; no reference to it is known |
| D9:F9EE | $EC | `Sound_SongTable`: 59 entries of 4 bytes |
| DA:8002 | $162 | `Sound_SongScript`: 59 entries of 6 bytes |
| FA:8000, FB:8000, FC:8000 | $8000 each | `Sound_Samples`: the sample stream |
| FD:8000 | $D38 | its end |
| banks DC-F4 | 119,865 bytes | `Sound_Song00` to `Sound_Song58`, one range each (`db/assets/sound.txt`) |
| E3:D000 | $3000 | `Sound_Spare`: unused bytes, room for songs that outgrow their place |

`verify` prints the sum: 69 ranges, 243,221 bytes, 12,288 of them the spare bytes.

**Song table**: 24-bit address of the pack, then the echo delay of the song. The delay is needed before the song is
sent (see `$F0` below). In all 58 songs with an `echo_setup` it equals the delay given there; song 0 has none.

**Song script**: load command 2 of the scene loader for each song: `02 01`, song number, packed pointer. A packed
pointer counts 32 KB banks from the bank of the script: bank = script bank + (p >> 15), address = $8000 | (p & $7FFF).

**Sample stream**: each sample is a length word and its BRR blocks, one behind the other through the upper halves of
four banks. There is no table: `Sound_UploadPack` walks over all samples in front of the one it wants.

## Main CPU

| Routine | What it does |
|---|---|
| `Sound_UploadDriver` C6:AA9C | sends the driver to the IPL ROM after the reset |
| `Sound_UploadPack` C6:AAA9 | sends the blocks of a pack, then the samples it lists |
| `Sound_SendBlocks` C6:ABB0 | the upload protocol |
| `Sound_GetEchoDelay` C6:AC26 | reads the last byte of a song table entry |
| `SongChange_Init`, `SongChange_Run` CD:950A | actor script: stop, wait, send, start |
| `SongChange_Upload` CD:956E | runs in each frame; sends the song in `songRequest` |

A song arrives in one of two ways. A scene names it with load command 2 (C6:8F37), which follows the packed pointer.
An event script calls COP $32 (C0:913C), which starts the song change actor; that one uses the song table.

RAM: `mapSong` 7E:04B2 is the song of the map (COP_PLAY_SONG plays another one without changing it), `loadedPack` 7E:044E the address of the pack in the memory of the sound CPU, `songRequest`
7E:04B8 the number + 1 of the song to send ($FFFF: sent), `soundPort2` 7E:04B6 and `soundPort3` 7E:04B7 two effect numbers. The NMI (C5:FB7C)
sends them to ports 2 and 3 in every second frame and clears them.

COP calls of event scripts: $32 change the song (1 byte, $FF = the same again), $33 wait until it is sent, $34 music
volume, $35 tempo add, $36 effect on port 3, $37 effect on port 2, $38 effects on both ports.

### Upload protocol

It is that of the IPL ROM, and the driver's loader (host command $FF) speaks it too. The sound CPU shows $BBAA in
ports 0-1. The main CPU writes the destination to ports 2-3, a value other than 0 to port 1 and $CC to port 0; each is
answered by the same value in port 0. Then each byte goes to port 1 with a counter in port 0, which is echoed. A 0 in
port 1 at the start of a block ends the upload; for the IPL ROM the destination is then the start address.

A block in the ROM is a length word, a destination word and the bytes. Length 0 ends the list.

### Commands after the upload

Port 0 = command, port 1 = parameter. The driver acts on a pair when it changes, and shows it in ports 0-1 when it is
done. Ports 2-3 show 1 while a song plays.

| Command | Parameter | Effect |
|---|---|---|
| $F0 | echo delay of the next song | stops the song at once, then moves the echo buffer |
| $F1 | the same | fades out slowly, then stops |
| $F2 | | mutes all voices |
| $F3 | voices | mutes these voices |
| $F4 | | starts the song in memory |
| $F5 | volume | music volume |
| $F6 | value | is added to the tempo |
| $F7, $F8 | | stereo, mono |
| $FF | | starts the loader |

$FE is used inside the driver. $F9-$FD have no handler; the driver would jump through the words behind its table.
Writes to port 2 start an effect on channel $10 (voice 6), to port 3 on channel $12 (voice 7).

`python tools/formats/sound/portlog.py ROM INPUTS.inp --names baserom.sfc` shows this traffic for a recorded input:
each command, effect and upload by name, and the patterns the driver comes to.

## Driver

Three pieces: $01E0 the vectors for `tcall`, $0300 the program, $FF16 the short routines for `pcall`; 3,220 bytes with
the block headers. The source is made from the ROM and `driver.map`, which holds the names and comments. After that it
is an asset: edit `assets/sound/driver/*.s`. The free memory between the pieces is in the source as `.res`. The first
piece may grow to $0200, the second to $0F00, the third to $FFAB, and the driver as a whole not beyond its place in the ROM.

Timer 2 (2 ms) drives the main loop. A song has (tempo + tempo add) * 500 / 256 ticks in a second. Effects have their
own clock, timer 0, with a tick every 8 ms. Faults of the original that an edit may run into:

* `Command_Lengths` gives `envelope` one parameter, but it reads three. The look-ahead for a tie (`Channel_Gate`) takes
  the other two for notes or lengths.
* The branch for the last tick of a volume or pan fade (`Fade_Tick`) never runs, so a fade ends where its rounded steps lead.
* Before the first `mastervolume` of a song the main volume is not written and no effect plays.

### Memory of the sound CPU

| Address | Contents |
|---|---|
| $0000-$02F1 | variables (named in `driver.map`) |
| $0300-$0EF4 | program |
| $0F00 | sample directory, 4 bytes for each slot |
| $0FE8 | 8 durations, 16 velocities |
| $1000 | instruments, 6 bytes for each slot |
| $10FC | address of the word in front of the order list |
| $10FE | end of the samples |
| $1100 | effects: sequence, then samples |
| $76AA | song: sequence, then samples |
| up to $FEFF | echo buffer, $800 bytes for each step of the echo delay |
| $FF16, $FFAB, $FFC0 | `pcall` page, instrument map, `tcall` vectors |

## Packs

A pack is a list of upload blocks, then a count and that many sample numbers (bit 7 would leave one out; none has it):

| Block | To (song) | To (effects) |
|---|---|---|
| instruments | $1048 | $1000 |
| durations and velocities | $0FE8 | $0FE8 |
| sequence | $76AA | $1100 |
| sample directory | $0F30 | $0F00 |
| address of the sequence | $10FC | |
| end of the samples | $10FE | |
| instrument map | $FFAB | |

The end mark holds the address for the first sample. Songs 29, 53, 55 and 57 use the places of the effect pack, slot 0
and up. They overwrite the effects, and the driver plays none with them.

In the text:

    song 5
    memory shared                    `all`: the song replaces the effects
    table_echo_delay 5               last byte of the song table entry
    durations ... velocities ...     8 and 16 factors, 252 = nearly all
    instrument sample=2 loop=0 adsr=15,7,7,0 gain=$B8 tuning=$01A0
    instrument effect_slot=11        an instrument of the effects

The instruments have the numbers 0, 1, ... in this order. `loop` is a block of the sample; whether it loops is said in
its `.blocks`. `adsr` is attack, decay, sustain level, sustain rate; `off,` in front leaves the voice to `gain`. `tuning`
/ 256 is the factor for the pitch table, in which $1000 plays 32,000 values in a second. Addresses, the directory, the
map and the sample list are calculated.

## Sequences

    order:
        play p1
    loop:
        play p2
        repeat forever loop          or `repeat 3 loop`
        stop
    pattern p1: t1 t2 - - - - - -    eight tracks, `-` = silent
    t1:
        instrument 0
        l24,7,15 c4 d4 ~ r           length in ticks, duration 0-7, velocity 0-15
        end

A pattern is over when one of its tracks ends. In the bytes, the order list is words: an address of eight track
pointers, 0 for the end, or a count (1-255) and an address in the order list. A count of N
goes back N times; from 129 on it never ends, and `forever` is 255. A track is:

| Byte | Text | |
|---|---|---|
| $00 | `end` | end of the track, or return from `call` |
| $01-$7F | `lN` or `lN,D,V` | length; if the next byte is below $80 it holds duration and velocity |
| $80-$C7 | `c1` ... `b6` | note |
| $C8 | `~` | the last note goes on |
| $C9 | `r` | rest |
| $CA-$DF | `p0` ... `p21` | percussion: instrument (`percussion` + N) at a fixed pitch |

Two lengths in a row are refused: the driver would read the second as duration and velocity.

| Byte | Command | Parameters |
|---|---|---|
| $E0 | `instrument` | number |
| $E1 | `pan` | 0-20 in bits 0-4, 10 = centre; bits 7 and 6 turn the phase of a side |
| $E2 | `panfade` | ticks, pan |
| $E3 | `vibrato` | delay, rate, depth ($F1 and more: whole steps) |
| $E4 | `vibrato_off` | |
| $E5 | `mastervolume` | volume |
| $E6 | `mastervolume_fade` | ticks, volume |
| $E7 | `tempo` | tempo |
| $E8 | `tempo_fade` | ticks, tempo |
| $E9 | `transpose_all` | half tones |
| $EA | `transpose` | half tones, this channel |
| $EB | `tremolo` | delay, rate, depth |
| $EC | `tremolo_off` | |
| $ED | `volume` | 0-200 |
| $EE | `volume_fade` | ticks, volume |
| $EF | `call` | label, how often |
| $F0 | `vibrato_fade` | ticks |
| $F1 | `bend_after` | delay, ticks, half tones: away from each note |
| $F2 | `bend_before` | delay, ticks, half tones: towards each note |
| $F3 | `bend_off` | |
| $F4 | `tune` | 1/256 half tones |
| $F5 | `echo` | voices, left volume, right volume |
| $F6 | `echo_off` | |
| $F7 | `echo_setup` | delay (16 ms each), feedback, filter 0-4 |
| $F8 | `echo_fade` | ticks, left volume, right volume |
| $F9 | `slide` | delay, ticks, note |
| $FA | `percussion` | instrument of `p0` |
| $FF | `envelope` | ADSR1 without bit 7, sustain rate, sustain level |

$FB-$FE have no handler. `call`, `echo_fade`, `echo_off` and `vibrato_fade` occur nowhere in the ROM. `stats` counts
the rest.

Song 38 has a pattern that is never played, whose words lead nowhere (`words p...` in its text), and about 1,330 bytes
of tracks that nothing plays.

**Effects** have a list of tracks instead of an order list; effect 1 is the first. They use the same commands, but have
no `call`, and the commands for tempo and master volume are for songs.

## Samples

The WAV holds the values the sound chip decodes, without its interpolation: 16 bit, mono, 16 values for each block of 9
bytes. `NN.blocks` says whether the sample loops, and the shift and filter of each block. Several nibbles can decode to
the same value; where the ROM has another one than the encoder would take, the 16 nibbles follow.

The encoder uses this text only where it gives exactly the values of the WAV. Otherwise it tries every shift and filter
and takes the nearest result, and says for how many blocks. Nothing is copied from the ROM: what cannot be built is an
error. For a new sample write `loops yes` or `loops no` as the only line of `.blocks`.

The game has 57 samples in 101,688 bytes with their length words, and every one is used. That is also all the room.

## Editing

    python tools/build.py --build-dir build/sound-mod --mod --assets DIR

* A song that is longer than its place goes to `Sound_Spare`, and both tables get the new address. There are 12,288
  bytes for all such songs.
* Sequence and samples must end below the echo buffer, which starts at $FF00 - $800 * echo delay.
* The effect pack must fit its place in the ROM, and end below $76AA in the memory of the sound CPU.
* When the echo delay changes, change `table_echo_delay` too.

### Check of a longer song

    python tools/formats/sound/selftest.py longer build/sound/modtree
    python tools/build.py --build-dir build/sound-mod --mod --assets build/sound/modtree
    python tools/formats/sound/portlog.py baserom.sfc inputs/scout.inp
    python tools/formats/sound/portlog.py build/sound-mod/terranigma.sfc inputs/scout.inp

Song 27 (scene loader) and song 28 (song table) get one more pattern each. Song 27 comes to pattern 2 at frame 1150;
in the original it repeats pattern 1. Song 28 ends at frame 2414 instead of 2215. The effects and song 3 follow in the
same frames as in the original. (The number counts the `play` steps since the start of the song or of a
repeat. The `driver:` lines are read once in a frame, so one of them can differ by a frame.)

## Moving the data

The song table is a table of pointer fields, and the driver, the song table and the effect copy move in
`make moved`. These ranges keep their places (`align` lines in `db/modules/sound/trace.txt`):

* The 59 songs, because of the packed pointers at DA:8005 + 6 * N, and the effect pack, because of the one at F5:8009.
  The database has no pointer field for a packed pointer. Both tables are written by the codec when a song goes to
  `Sound_Spare`.
* `Sound_Spare`, whose address the codec writes into both tables.
* The samples, because the walk over the stream needs the upper halves of four banks in a row.
