# Graphics, palettes, sprites, animations

Files are under `assets/gfx`, `assets/palettes`, `assets/sprites` and `assets/anims`. `tools/formats/cli.py` reads and writes them; `gfx.py`, `sprites.py` and `anims.py` hold the formats.

## Tiles (`gfx`)

`python tools/formats/cli.py list tiles4` (also `tiles2`, `tiles8`, `mode7`) prints them all: 249 sets of 16-colour tiles, 3 of 4 colours, 15 of 256 colours and 24 of mode 7.

A set is a PNG sheet, 16 tiles wide, in the layout of the PPU. **The file must stay indexed.** In a 16-colour sheet a pixel is palette * 16 + colour. The colours are the ones the game uses with the tiles:
for the tiles of a map those of its palettes, and each tile is drawn with the palette of the first block that shows it; for an actor those of its graphics set.
On the way back only the colour in a palette counts, so a tile may be painted with any row of the palette. The PNG palette itself is not read; `assets/palettes` holds the colours.

`python tools/formats/cli.py picture 00F room.png` draws a map with everything it loads.

Mode 7 sets have one byte for each pixel. The load script sends them to the high bytes of VRAM; the numbers of the tiles are a separate asset (`mode7map`).

## Palettes (`palettes`)

Text: red, green, blue (0 to 31) for each colour, 16 in a line; `!` marks a colour with bit 15 set. 305 ranges; tables that loaders read in overlapping parts are one file. The colour file at F1:E971 has eight rows;
behind it are 768 bytes that the drawing program wrote there, and nothing reads them.

## Graphics set of an actor

The records in C2 and C3 behind the actor lists. The parts are read by C0:FA65, FB5A, FBE4 and FCD2; a part that starts with $FFFF is missing: what is loaded stays.

| Part | Fields |
|---|---|
| frames | address (24 bits, packed), a byte, a byte |
| paths | address (24 bits, packed); not there when the bits 4-6 of the first byte behind the frames address are 2 |
| palette | a byte; with bit 7 its bits 0-5 are a number in the table at C0:FC72 (32 addresses); else an address follows; then three bytes |
| tiles | three bytes; with bit 7 in the last one a byte follows, number * 3 in the table at C0:FDA4 (32 addresses); else an address |

### Frame set

Offsets count from the start of the set. Text file: the lists by animation, then the frames.

1. a word for each animation, the offset of its list, and one more word, the offset of the first frame;
2. lists of 4 bytes: frames to wait, effect number, offset of a frame (word); a word $FFFF ends a list;
3. frames: origin (x, x when mirrored, y, y when upside down), a box of 12 bytes, the number of pieces, and 7 bytes for each piece:
   size, x, x when mirrored, y, y when upside down, tile word. A word $FFFF ends the frames.

### Path set

A word for each path (0 for none) up to a word $FFFF, then the paths: steps of two words, frames and value, a word $FFFF, and the address of the first step, where it goes on.
The table names the word in front of the first step. These are addresses in the RAM that the set is unpacked to; a set at 7E:4000 + $1000 * slot, which a load script names, counts from there.
A path without its last word pair would run on, so the text has the steps only and the codec adds the rest.

Sets that are not packed: E9:C2F4 (named by 12 actor lists), ED:8000 (C3:88B5), F2:87D9 (things to lift, C7:96CD; their tiles are at E6:C278, C7:970A).

## Tiles of the player and of items

Their tiles are not in VRAM as a whole; C0:F189 copies those of the current frame. The table C0:A24F has ten pairs of addresses, frames and tiles, with the number in 7F:2016.
F1:E571 has $400 bytes, F0:FCA8 goes with E3:C000 ($1000), number 8 reads tiles that are already in RAM (7F:E000), number 9 is the item icons (EA:8000, E4:8000).

## Scenes over the map

$0918 = 1 to 15 picks a scene, $091A its step. The six tables at CD:9A61 have 15 records of 4 bytes each: a size and an address of

| Reader | Table | Goes to |
|---|---|---|
| CD:983A | 0 | tiles, VRAM $3000, size in 256 bytes |
| CD:9897 | 1 | sprite tiles, VRAM $4B00, size in 256 bytes |
| CD:9908 | 2, 3 | screens, VRAM $6000 and $6400; the low half byte counts screens of $800 bytes |
| CD:9A0E | 4, 5 | colours 32 on (7F:0640) and 240 on (7F:07E0); the byte is the count less 1 |

## Animations

**Palettes** (DC:8000-DC:B607, E0:8000-E0:885E; reader CD:9331, started by COP $8A). A bank is a table of words, lists, colours; the words are addresses in the bank.
A step of a list has 6 bytes: ticks, address of the colours (word), first colour, bytes less 1, times; ticks of 0 end the list. With a length byte of 3 the bytes are values for COLDATA instead of colours.
Text: labels take the place of the addresses, so lists can grow.

**Tiles** (DD:8000-DD:FBE0, DE:8000-DE:F6AB; reader CD:93D8). A table of 63 words at the start of each bank leads to lists of 8 bytes: ticks, offset of the tiles, VRAM address, length, times.
A word of DD with bit 15 means the list is in DE. Offsets count from the start of the bank, so the bank moves as a whole and its parts keep their sizes.

## Not decoded

- `Text2_EffectPaths` (F2:E26C-F2:E4F4): two paths for each of 13 kinds, words counted from the start, read by `Text2_StartEffect`; it moves as one piece.
- F7:8000-F7:FFFF and F8:8000-F8:FFFF are the font of the Japanese edition, 16 by 16 pixels, 2 bits a pixel; no reader was found. F6:8000 is the font in use (4 colours, sent by C7:8067).
- `python tools/formats/cli.py list | grep "no use"`: assets that are in the format of their kind but that nothing found so far names.
