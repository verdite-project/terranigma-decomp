"""What the main CPU sends to the sound CPU, from a run in the emulator.

    python tools/formats/sound/portlog.py ROM INPUTS.inp [--frames N] [--out FILE]

Prints one line for each command written to port 0 (frame, address of the instruction, command,
parameter), one for each effect number written to ports 2 and 3, and one for each upload: which
blocks went to which address of sound memory and, when the bytes are those of a song or effect set of
the ROM, which one. The bytes of an upload are not printed. `driver:` lines come from the driver's own
variables: the pattern of the order list it has come to, and the end of a song.

At the end sound memory is compared with everything the uploads put there, and the current song is named:
bytes that differ are ones the driver itself has changed.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(ROOT, "tools"))

import driver                    # noqa: E402
import layout as L               # noqa: E402
import pack                      # noqa: E402
import samples as smp            # noqa: E402

SONG_STATE, PATTERN_COUNT = 0x06, 0x22       # variables of the driver (driver.map)

LUA = """
local out = assert(io.open("%s", "w"))
local frame = 0
emu.addMemoryCallback(function(address, value)
  local lo = address & 0xFFFF
  if lo >= 0x2140 and lo <= 0x2143 and (address & 0x400000) == 0 then
    local s = emu.getState()
    out:write(string.format("%%d %%06X %%d %%02X\\n", frame, (s["cpu.k"] << 16) | s["cpu.pc"], lo & 3, value))
  end
end, emu.callbackType.write, 0x000000, 0xBFFFFF)
emu.addEventCallback(function() frame = frame + 1 end, emu.eventType.endFrame)
emu.addEventCallback(function() out:close() end, emu.eventType.scriptEnded)
"""


def record(rom, inputs, frames, log, home):
    from snesdis.emu import mesen
    from snesdis.emu import inputs as inp
    src = inp.InputSource.from_file(inputs)
    m = mesen.Mesen(home)
    m.load(os.path.abspath(rom))
    m.load_script("ports", LUA % log.replace("\\", "/"))
    n = frames or src.total_frames()

    def on_frame(m_, f):
        mask, _events = src.next(None)
        m_.set_input(inp.mask_to_names(mask or 0))
        state = m_.read_range(SONG_STATE, 1, mesen.MEM_SPC)[0], m_.read_range(PATTERN_COUNT, 1, mesen.MEM_SPC)[0]
        if not seen or seen[-1][1] != state:
            seen.append((f, state))
        return False
    seen = []
    m.set_input(inp.mask_to_names(src.next(None)[0] or 0))
    m.run(on_frame, n, timeout=1200)
    spc = m.read_range(0, 0x10000, mesen.MEM_SPC)
    m.close()
    return spc, seen


COMMANDS = {0xF0: "stop", 0xF1: "fade out", 0xF2: "mute all", 0xF3: "mute", 0xF4: "play", 0xF5: "volume",
            0xF6: "tempo add", 0xF7: "stereo", 0xF8: "mono", 0xFF: "loader"}


def known_blocks(rom):
    """{(destination, bytes): name} of all blocks of the ROM, {bytes: number} of the samples."""
    out = {}
    base = L.rom_offset(L.SAMPLES)
    stream = b"".join(rom[base + 0x10000 * i:base + 0x10000 * i + 0x8000] for i in range(4))
    t = L.rom_offset(L.SONG_TABLE)
    offs = [(L.rom_offset(int.from_bytes(rom[t + 4 * n:t + 4 * n + 3], "little")), "song %d" % n) for n in range(L.SONG_COUNT)]
    for off, name in offs + [(L.rom_offset(L.EFFECTS), "effects")]:
        for d, b in pack.read_pack(rom, off)[0]:
            if d in (L.ARAM_SONG_SEQ, L.ARAM_EFFECT_SEQ):
                out[(d, bytes(b))] = name
    for d, b in driver.read_blocks(rom, L.rom_offset(L.DRIVER))[0]:
        out[(d, bytes(b))] = "driver"
    return out, {b: n for n, b in enumerate(smp.split_stream(stream, L.SAMPLE_COUNT)[0])}


def original_address(rom):
    """Function: address of an instruction in this ROM -> its address in the original (shift-map.tsv of a moved ROM)."""
    path = os.path.join(os.path.dirname(os.path.abspath(rom)), "shift-map.tsv")
    if not os.path.isfile(path):
        return lambda pc: pc
    pieces = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("#"):
                a, b, new = line.split()[:3]
                a, b = int(a.replace(":", ""), 16), int(b.replace(":", ""), 16)
                pieces.append((int(new, 16) & 0x3FFFFF, b - a, a & 0x3FFFFF))

    def back(pc):
        v = int(pc, 16)
        for new, n, old in pieces:
            if new <= v & 0x3FFFFF < new + n:
                return "%06X" % (v & 0xC00000 | (v & 0x3FFFFF) - new + old)
        return pc
    return back


def events(path, back):
    """The log -> [(frame, address in the original, what, ...)]."""
    ports, block, dest, counted, known = [0] * 4, None, 0, False, {}
    for line in open(path, encoding="utf-8"):
        frame, pc, port, value = line.split()
        pc = known.get(pc) or known.setdefault(pc, back(pc))
        frame, port, value = int(frame), int(port), int(value, 16)
        ports[port] = value
        if port == 2 and block is not None:           # the next block is announced
            yield frame, pc, "block", dest, bytes(block)
            block = None
        if block is not None:
            if port == 0:
                counted = True
            elif port == 1 and counted:
                block.append(value)
                counted = False
        elif port == 0 and pc.startswith(("86AB", "86AC")):
            dest = ports[2] | ports[3] << 8
            if ports[1]:
                block, counted = bytearray(), False
            else:
                yield frame, pc, "end", dest, b""
        elif port == 0 and value >= 0xF0:
            yield frame, pc, "command", value, ports[1]
        elif port in (2, 3) and value and not pc.startswith("86A"):
            yield frame, pc, "effect", port, value


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("inputs", nargs="?")
    ap.add_argument("--frames", type=int)
    ap.add_argument("--names", default=os.path.join(ROOT, "baserom.sfc"), metavar="ROM",
                    help="ROM whose tables name the blocks (default: the original; a moved ROM has them elsewhere)")
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "emu", "portlog"))
    a = ap.parse_args()
    if not a.inputs and not a.frames:
        ap.error("give an input script or --frames")
    os.makedirs(a.out, exist_ok=True)
    log = os.path.join(a.out, "ports.txt")
    spc, seen = record(a.rom, a.inputs, a.frames, log, os.path.join(a.out, "home"))
    with open(a.names, "rb") as f:
        names, numbers = known_blocks(f.read())
    memory, current, samples = {}, "none", []
    played = [(f, "", "driver", *state) for f, state in seen]
    for frame, pc, what, x, y in sorted(list(events(log, original_address(a.rom))) + played, key=lambda e: e[0]):
        if what == "driver":
            print("%6d  driver: %s" % (frame, "pattern %d" % y if x and y else "song starts" if x else "no song"))
        elif what == "command":
            print("%6d  %s  command $%02X %-9s parameter $%02X" % (frame, pc, x, COMMANDS.get(x, "?"), y))
        elif what == "effect":
            print("%6d  %s  effect %d on channel $%02X" % (frame, pc, y, 0x10 + 2 * (x - 2)))
        elif what == "block":
            memory.update((x + i & 0xFFFF, b) for i, b in enumerate(y))
            if y in numbers:
                samples.append(numbers[y])
                continue
            name = names.get((x, y), "")
            current = name if name.startswith("song") else current
            print("%6d  %s  %5d bytes to $%04X  %s" % (frame, pc, len(y), x, name))
        else:
            print("%6d  %s  end, $%04X%s" % (frame, pc, x, "  samples %s" % samples if samples else ""))
            samples = []
    wrong = [i for i, b in memory.items() if spc[i] != b]
    print("sound memory at the end: %s; %d of %d bytes sent are still the same" % (
        current, len(memory) - len(wrong), len(memory)))


if __name__ == "__main__":
    main()
