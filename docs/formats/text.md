# Text

The script, the menus, the names, the staff roll and the font, as text files and pictures. Codec: `tools/formats/text`, ranges: `db/assets/text.txt`, engine: module `text` (`db/modules/text`,
`python tools/show.py Text1_Step`).

```
python tools/formats/text/cli.py verify      # ROM -> files -> bytes: 1424 ranges, 285806 bytes, all equal
python tools/formats/text/cli.py stats       # the counts on this page
python tools/formats/text/editproof.py       # two edits, a --mod build, pictures of the first scene
```

## Two engines

| | Stream 1, window | Stream 2, sprites |
|---|---|---|
| Step | `Text1_Step` (C5:915A) | `Text2_Step` (C5:869B) |
| Pointer | `textPtr`, `textBank` | `text2Ptr`, `text2Bank` |
| Drawn on | BG3: glyphs built in `textTiles`, map in `windowMap`, copied by the NMI (`Text1_NmiCopy`) | 16x16 sprites in `overlaySprites`; each glyph is queued for its VRAM slot |
| Used for | talk, menus, descriptions | names of maps and places, chapter titles, texts over pictures |
| Started by | `COP_SHOW_TEXT` $1B, `_FAR` $1C, `COP_START_TEXT` $1D, `_FAR` $1E; `Text1_RunToEnd` | `COP_SHOW_TEXT2` $6B, `_FAR` $6C; `Text2_RunToEnd` |
| Run by | `COP_RUN_TEXT` $1F (the world stands still), `COP_WAIT_TEXT` $20 | `COP_RUN_TEXT2`, `COP_WAIT_TEXT2` |

A step draws characters until one has to be waited for, or runs one control code that takes time. It returns with carry set and the number of frames to wait, or with carry clear when the text is over. Stream 1
waits while the NMI has not yet copied the last step (`textTileBytes`, `textMapBytes`).

`COP_SET_TALK_TEXT` is no text service: it stores the script that runs when the player talks to an actor; that script shows the text.

## Bytes

| Bytes | Meaning |
|---|---|
| `$00-$7F` | character: picture n of `Font` |
| `$80-$BF` + 1 byte | picture n & $3FFF of 64 bytes from B6:8000 on, in the upper halves of the banks. No text uses it |
| `$C0-$FF` | control code |

Characters:

| Code | | Code | | Code | |
|---|---|---|---|---|---|
| `$20` | space | `$6D` | `!` | `$74` `$75` | `“` `”` |
| `$21-$3A` | A-Z | `$6E` | `,` | `$76` | `'` |
| `$41-$5A` | a-z | `$6F` | `:` | `$77` `$79` | `=` `%` |
| `$60` | `?` | `$70` `$71` | → ← | `$7A` `$7B` `$7C` | `*` `+` `-` |
| `$61` `$62` | `(` `)` | `$72` `$73` | ↑ ↓ | `$7D` `$7E` `$7F` | `/` `&` `.` |
| `$63-$6C` | 0-9 | `$40` `$78` | the pairs `ed`, `bs` for the name entry | `$3B` `$3C` `$3E` `$5F` | ü ä ö ß |

The four German letters have no picture. They stand only in German texts that nothing refers to.

## Control codes

b = byte, w = word. "Used" counts the texts that something refers to and the leftovers, first stream 1, then stream 2. Evidence for each line is the handler: `Text1_Codes` (C5:91E4) and `Text2_Codes` (C5:8763) hold 39
addresses each, for $C0 to $E6. A handler has the name that is given here with `Text1Code_` or `Text2Code_` in front; its header repeats the parameters.

| Code | In the file | Parameters | Stream 1 | Stream 2 | Used |
|---|---|---|---|---|---|
| $C0 | `<clear>` | | `Clear`: empties the window, cursor to the start | `Clear`: takes the sprites away, cursor to the start | 563, 2 |
| $C1 | `<window>` / `<setup>` | | `Window`: 28 tiles, 4 lines, bottom of the screen | `SetupDefault`: state for names of maps | 1075, 0 |
| $C2 | `<window-at x y w h>` | b b b b | `WindowAt`: column, row, width, height in tiles | | 122 |
| | `<setup-at x y vram slots>` | b b w b | | `Setup`: place in pixels, VRAM word address and number of the glyph slots | 33 |
| $C3 | `<at x y>` | b b | `MoveTo`: column (2 a tile), line | `MoveTo`: pixels | 10, 0 |
| $C4 | `<frame b>` | b | `Frame`: 0 = no frame, background transparent, for the windows that follow | not used | 2389 |
| $C5 | `<wait b>` | b | `Wait`: frames | the same | 892, 0 |
| $C6 | `<colour b>` | b | `Color`: palette bits; palette b / 4 | `Palette`: sprite palette b / 2 | 170, 46 |
| $C7 | `<voice b>` | b | `Sound` of the characters: 0 on, 255 off, else the number | the same | 218, 42 |
| $C8 | `<speed b>` | b | `Speed`: frames a character, 255 = the player's setting | `Speed`; 255 has no special meaning | 666, 14 |
| $C9 | `<skip b>` | b | `Skip`: b * 4 pixels to the right | b pixels | 272, 0 |
| $CA | `<palette b w>` | b w | `PaletteColor`: colour w into entry b of `paletteBuffer` | `Color` | 89, 0 |
| $CB | `<jump text>` | w | `Jump`: goes on there, same bank | the same | 179, 0 |
| $CC | `<call text>` | w, b bank | `Call`: until its $D4 | the same | 682, 0 |
| $CD | `<number w>` | w RAM | `Number`: binary word, up to 5 digits | the same | 59, 0 |
| $CE | `<pick w table>` | w RAM, w | `CallByTable`: calls entry (byte at RAM) of a table in the same bank | the same | 29, 6 |
| $CF | line break | | `NewLine`: next line; behind the last the window scrolls, in two steps | 16 pixels lower | 13038, 31 |
| $D0 $D1 | `<font2>` `<font1>` | | `Font2On`, `Font2Off`: pictures from F6:A000, which is empty | the same | 0, 0 |
| $D2 | `<speaker b>` | b | `Speaker`: calls entry b of `SpeakerNames` | the same | 1446, 1 |
| $D3 | `<end>` | | `EndByButton`: waits for any button but R, Start, Select, closes the window, ends the text | waits for any button | 2201, 4 |
| $D4 | `<return>` | | `End`: back to the calling text; in the outermost text the end, the window stays | the same | 1105, 370 |
| $D5 | `<page>` | | `Page`: blinking mark, waits for A or L, empties the window | waits for A or B | 3181, 0 |
| $D6 | `<key>` | | `WaitButton`: any button | the same | 6, 0 |
| $D7 | `<close>` | | `Close`: closes the window at once, ends the text | as $C0, the text goes on | 230, 0 |
| $D8 | `<bcd w>` | w RAM | `BcdNumber`: 4 digits, with bit 15 of w 5 digits from 3 bytes | 5 digits | 3, 0 |
| $D9 | `<sound b>` | b | `SoundEffect`: number for `soundPort2` | the same | 0, 0 |
| $DA | `<window-away>` | | `WindowAway`: as $C1, at the top when the player stands low | not used | 1167 |
| $DB | `<window-map>` | | `WindowMap`: 22 tiles, 4 lines | not used | 27 |
| $DC | `<plain>` | | `ColorNormal`: colour 0 | not used | 505 |
| $DD | `<add w n>` | w RAM, w | `AddToRam`: adds n to a word | | 15 |
| | `<effect-start>` | | | `EffectStart`: what follows starts outside the screen | 9 |
| $DE | `<count w>` | w RAM | `Count`: as $CD, nothing for 0 and 1 | | 3 |
| | `<effect n delay>` | b b | | `Effect`: moves the glyphs since $DD, each `delay` frames after the one before | 10 |
| $DF | `<window-top>` | | `WindowTop`: as $C1, at the top | | 8 |
| | `<effect-scroll n delay>` | b b | | `EffectScroll`: moves the first line away and the others up | 17 |
| $E0 | `<setup-by-player x y vram slots>` | w w w b | none | `SetupAtPlayer`: as $C2, from the player's place | 13 |
| $E1 | `<effect-repeat n delay times>` | b b b | none | `EffectRepeat` | 1 |
| $E2 | `<advance b>` | b | none | `Advance`: pixels from glyph to glyph, 128 = the normal 12 | 0 |
| $E3 | `<button w>` | w | `ActionButton`: name of the button that has the task w (`buttonActionA` ..) | the same | 8, 5 |
| $E4 | `<word0 b>` | b | `WordE4`: as $E5 | the same | 0, 0 |
| $E5 $E6 | the word itself | b | `Word1`, `Word2`: dictionary | the same | 3142, 6 |

The original has two faults here. In stream 2, $E3 goes on in stream 1 when no button has the task (C5:8CDD, `jmp Text1_FetchCode`). Description D2:A135 has no end code, so the game shows the next description behind it; the file shows this too.

**Calls.** $CC, $CE, $D2, $E3 and the dictionary are calls. They push address and bank on `textReturns` (`textDepth`) or `text2Returns`; $D4 takes them back. $D3 and $D7 end everything.

**Numbers.** A digit is a character, so it waits like one: the handler sets Y back to the code and keeps the rest in `textNumber`; `TEXT_IN_NUMBER` says that the code runs again.

**Speed.** A window starts with `textSpeedSetting`. Speed 0 draws the whole text in one step. **Sound.** Every character but the space sends `textSound` to `soundPort3`; opening a window sets it to $28.

**Window.** `Text1_DrawFrame` draws the frame with the tiles $10-$17. The colours of the background come from HDMA lists that a helper actor of every map starts (`TextBackground_Script`, `windowColorSetting`). While a
window is open, the two map rows of the status display are kept in `savedStatusMap`.

**Choices.** `COP_CHOICE` calls `Choice_Step` with the number of a menu in `ChoiceMenus` (D2:C407: 12 addresses, then entries of 10 bytes). An entry: row (bit 7: relative to the window), column, and the addresses of the
entries above, below, left and right of it, 0 = none. The text beside the cursor is part of the normal text. `choiceResult` is the entry + 1, or 0 for B.

## Dictionary

`Dictionary1` (D2:C793, code $E5) and `Dictionary2` (D2:D2BB, code $E6) hold 256 words each. Every word contains the space behind it. The encoder needs no notes in the text files, because the original follows one rule:

> At the start of a word (nothing, a control code, or a character that is no letter and no full stop stands in front) take the longest entry that fits. Entries that begin with a full stop are never taken.

`verify` proves it: every string in the ROM gives the same bytes. An edited word list is used for all texts at the next build.

## Where texts are

| Referred to by | Pointers |
|---|---|
| parameters of `COP_SHOW_TEXT` and the others in scripts | 3160 |
| tables: item names and descriptions, speakers, `<pick>` | 901 |
| `<jump>`, `<call>`, `<pick>` in texts | 893 |
| the place behind the end of a map's actor list: name of the map (`Map_AddStartActor`) | 299, no pointer |
| records of the area map (bank D9) and `PlaceRecords` | 54 |
| constants in code | 18 |

Text stands between the scripts of the upper halves of the banks C4-D9, and in one block at D2:8000-E2F3. `cli.py stats` prints: 1422 ranges with 277358 bytes, 4464 texts, 27 tables.

Nothing refers to 85 of the texts (3131 bytes): 26 are a single end code, the rest are lines that were cut, German lines and texts of a sound test. They are in the files, with "nothing refers to it", and are
good for room. In front of each item description stands a byte that the menu reads; it is `flag` in the file. A map without a name has a single $D4, which is left out.

## Files

`assets/text/`: `map_XXX.txt` for the scripts of a map (lowest number, when several maps share a script), `status.txt` for scripts that more than 20 maps use, `items.txt`, `item_use.txt`, `menus.txt`, `system.txt`,
`places.txt`, `speakers.txt`, `opening.txt`, `dictionary.txt`, `staff.txt`.

```
; a comment
[Map123_Text1]                       range of db/assets/text.txt
@C81234 window   ; COP $1B C8:1200   number of the text, engine, who shows it
<frame 1><window>
First line
second line<page>
third line<end>
```

- The number is a name. `<jump C81234>`, `<call ..>`, `<pick $0680 C81300>` and the lines of a `table` use it. It stays when the text moves.
- The end of a line is $CF, except behind `<page>`, `<end>`, `<return>`, `<clear>`, `<jump>`, `<close>`, the window and the setup codes, where it means nothing. `\` at the end takes the line break away. An empty
  line is a $CF; empty lines behind the end of a text do not count.
- `<space>` is a space at the end of a line; `<char $XX>` a character without a letter; `<glyph $XXXX>` the two-byte form.
- A line has 18 characters in the normal window. Nothing breaks lines by itself.
- In `dictionary.txt` the space behind each word is not written. In `staff.txt` `<colour n>`, `<page>`, `<pause>` and `<end>` stand for the codes of `StaffRoll_DrawPage`.
- Texts whose place is computed have a fixed length (the slots of the save menu); the codec stops when they change size.

**Longer texts.** Build with `--mod`. What stands behind the text in its bank moves, and the pointers follow. The scripts behind it must be known to the database for that; until they are, take the room from a text beside it, as
`editproof.py` does. Bank D2 has no free byte: a longer menu text needs a shorter one in D2:8000-FFFF. A place name of a map cannot change its length while the `unit` lines of the actor lists contain it.

## Font

`font.png` is `Font` (F6:8000, 128 pictures of 64 bytes): 16x16 pixels, two bits a pixel, tiles in the order top left, top right, bottom left, bottom right. Colour 3 is the background; without a frame it becomes
transparent. There is no width table: every character is 12 pixels wide in stream 1 (`Text1_PlaceGlyph`), and `text2Advance` pixels, normally 12, in stream 2. So the right 4 columns must stay empty. F6:A000-BFFF, the
second font, is empty ($FF).

`cursor.png` is `TextCursor` (CD:7A98), the four pictures of the page mark; `MarkSequence` gives their order. The letters of the staff roll, the window frame and the choice cursor are tiles of the graphics codec.
