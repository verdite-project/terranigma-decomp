"""Where the sound data sits in the ROM and in the memory of the sound CPU.

The numbers were read from the code that uses them; docs/formats/sound.md names the instruction for each.
File offset = address & $3FFFFF. The ranges of the ROM themselves are listed in db/assets/sound.txt.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
MANIFEST = os.path.join(ROOT, "db", "assets", "sound.txt")

# ---- ROM
DRIVER = 0xC6AC42              # block list: the program of the sound CPU
SONG_TABLE = 0xD9F9EE          # 59 x 4 bytes: 24-bit address of the song pack, echo delay
SONG_SCRIPT = 0xDA8002         # 59 x 6 bytes: load commands of the scene loader, one for each song
EFFECTS = 0xC82191             # block list and sample list: the sound effects
EFFECTS_COPY = 0xD16C03        # the same bytes once more; nothing is known to read this copy
SAMPLES = 0xFA8000             # 57 samples one after the other, in the upper halves of banks $FA-$FD
SPARE = 0xE3D000               # unused bytes to the end of the bank: songs that outgrow their place

SONG_COUNT = 59
SAMPLE_COUNT = 57
EFFECT_COUNT = 81

# the scene loader's packed pointers count 32 KB banks from this one
SCRIPT_BANK = 0x9A
LOAD_COMMAND = (0x02, 0x01)    # command 2, start the song after the upload

# ---- memory of the sound CPU
ARAM_LEVELS = 0x0FE8           # 8 note durations, 16 note velocities
ARAM_ORDER = 0x10FC            # address of the word in front of the order list
ARAM_ECHO = 0x10FE             # first byte after the samples: the echo buffer lies above it
ARAM_ECHO_END = 0xFF00         # the echo buffer ends here (Echo_SetDelay) ...
ECHO_STEP = 0x800              # ... and has this many bytes for each step of the echo delay
ARAM_MAP = 0xFFAB              # instrument numbers of the sequence -> instrument slots
ARAM_EFFECT_SEQ = 0x1100
ARAM_SONG_SEQ = 0x76AA         # directly after the samples of the effects
ARAM_INSTRUMENTS = 0x1000      # 6 bytes for each slot
ARAM_DIRECTORY = 0x0F00        # 4 bytes for each slot
EFFECT_SLOTS = 12              # slots 0-11 belong to the effects
LEVEL_BYTES = 24


def rom_offset(addr):
    return addr & 0x3FFFFF


def fast(addr):
    """The mirror bank the game's own pointers use for an address in the upper half of a bank."""
    return addr & 0x3FFFFF | 0x800000


def packed(addr):
    """Address -> the 24-bit pointer of the scene loader, relative to SCRIPT_BANK."""
    bank, low = (addr >> 16 & 0x3F) | 0x80, addr & 0xFFFF
    if low < 0x8000 or bank < SCRIPT_BANK:
        raise ValueError("%06X cannot be reached from script bank $%02X" % (addr, SCRIPT_BANK))
    return (bank - SCRIPT_BANK) << 15 | low & 0x7FFF


def ranges():
    """{base name of the built binary: (address, length)} from db/assets/sound.txt."""
    out = {}
    with open(MANIFEST, encoding="utf-8") as f:
        for line in f:
            t = line.split("#")[0].split()
            if len(t) >= 3 and t[1].startswith("+$"):
                name = os.path.splitext(os.path.basename(t[2]))[0]
                out[name] = (int(t[0].replace(":", ""), 16), int(t[1][2:], 16))
    return out
