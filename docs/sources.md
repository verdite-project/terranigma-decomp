# Sources

What this project says about the game comes from the ROM: from its code, from its data, and from runs of the game under an emulator. No other disassembly of the game was used, and no page, header or commit
message of the project names an outside document as the origin of a fact about it (`git grep -nE "https?://" -- docs db tools/formats tools/game` finds none).

General knowledge of the machine was used. It is common and public; no single document was noted for it. Each point is checked by something in this repository:

| Knowledge | Where it is used | Checked by |
|---|---|---|
| 65816 instructions, SNES memory map, names of the hardware registers | `toolkit/snesdis/`, everywhere in the source | the build: every byte equals the ROM |
| meaning of the PPU, DMA and pad registers | [scene.md](scene.md), headers of `engine/screen` | runs under the emulator, for the effects that the page says were seen |
| SPC700 instructions | [formats/sound.md](formats/sound.md), `tools/spc700/` | `python tools/spc700/selftest.py`; the driver assembles to the bytes of the ROM |
| transfer protocol of the IPL ROM in the sound CPU | headers of `engine/sound` | the driver has the same protocol in its own loader |
| BRR samples | `toolkit/snesdis/codec/brr.py` | `python tools/formats/sound/cli.py verify` |
| "N-SPC family" for the driver | [formats/sound.md](formats/sound.md) | a remark only; the format was read from the driver's code |

The packing ([formats/packing.md](formats/packing.md)) and all other formats were read from the routines of the game that use them. Names of people, places and items are those of the game's own English texts; where the
game gives no name, a page says that the name is ours.

Programs: the assembler and linker (cc65), fetched and pinned by `python tools/setup.py`, and the emulator Mesen, by `python tools/emu/setup.py`.

A new fact from outside gets a line here, with the address of the page and what in the ROM confirms it.
