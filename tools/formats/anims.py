"""Palette and tile animations (docs/formats/graphics.md, "Animations").

A palette animation bank (DC:8000, E0:8000; read by CD:9331) is a table of words, lists of steps and the
colours they copy; all pointers in it are addresses in the bank. A tile animation bank (DD:8000, DE:8000;
read by CD:93D8 and CD:940D) has a table of words, lists of steps and tiles; places are counted from the
start of the bank, so its parts keep their sizes.
"""
from rom import u16

TILE_BANKS = {0x1D8000: 0x1DFBE0, 0x1E8000: 0x1EF6AB}          # start: end
ENTRIES = 63                    # words in the table of a tile animation bank; DE:8000 is read with the same numbers
FIXED = 3                       # a step of three bytes sets the fixed colour (COLDATA) instead of palette colours


class AnimError(ValueError):
    pass


# palette animations --------------------------------------------------------------------------------------------
def scan(data, start):
    """data: a bank from its table on, start: its address in the bank.
    -> (table, {offset of a list: [(ticks, address, colour, bytes, times)]}, {offset of colours: bytes of a step})."""
    table = [u16(data, i) for i in range(0, u16(data, 0) - start, 2)]
    lists, blocks = {}, {}
    for a in table:
        o = a - start
        if o in lists:
            continue
        steps = lists[o] = []
        while data[o]:
            steps.append((data[o], u16(data, o + 1), data[o + 3], data[o + 4] + 1, data[o + 5]))
            blocks.setdefault(u16(data, o + 1) - start, data[o + 4] + 1)
            o += 6
    return table, lists, blocks


def palette_text(data, start):
    table, lists, blocks = scan(data, start)
    name = {o: "List%03X" % o for o in lists}
    for o in blocks:
        if o in name:
            raise AnimError("colours and steps at %04X" % (o + start))
        name[o] = "Colours%03X" % o
    out = ["# Palette animations: `table` names the list of steps for each number.",
           "# step TICKS COLOURS first=N bytes=N times=N: copy so many bytes to the palette from colour N on; the next",
           "# time from where the last one ended. colours: 15-bit values; fixed: three values for COLDATA.", ""]
    out += ["table " + " ".join(name[a - start] for a in table[i:i + 8]) for i in range(0, len(table), 8)]
    marks = sorted(name)
    if marks[0] != 2 * len(table):
        raise AnimError("bytes between the table and the first list")
    for o, after in zip(marks, marks[1:] + [len(data)]):
        out += ["", name[o] + ":"]
        if o in lists:
            out += ["    step %d %s first=%d bytes=%d times=%d" % (t, name[a - start], c, n, k) for t, a, c, n, k in lists[o]]
            out.append("    end")
            o += 6 * len(lists[o]) + 1
            if o == after:
                continue
        piece = data[o:after]
        if blocks.get(o) == FIXED:
            out.append("    fixed " + " ".join("%02X" % v for v in piece))
        elif len(piece) & 1:
            out.append("    bytes " + " ".join("%02X" % v for v in piece))
        else:
            ws = ["%04X" % u16(piece, i) for i in range(0, len(piece), 2)]
            out += ["    colours " + " ".join(ws[i:i + 16]) for i in range(0, len(ws), 16)]
    return "\n".join(out) + "\n"


def palette_data(text, start):
    out, labels, fields = bytearray(), {}, []

    def pointer(name):
        fields.append((len(out), name))
        out.extend(b"\0\0")
    for nr, line in enumerate(text.splitlines(), 1):
        words = line.split("#")[0].split()
        if not words:
            continue
        try:
            op, args = words[0], words[1:]
            if op.endswith(":"):
                if op[:-1] in labels:
                    raise AnimError("the name is used twice")
                labels[op[:-1]] = len(out)
            elif op == "table":
                for a in args:
                    pointer(a)
            elif op == "step":
                kv = dict(a.split("=") for a in args[2:])
                out.append(int(args[0]))
                pointer(args[1])
                out += bytes((int(kv["first"]), int(kv["bytes"]) - 1, int(kv["times"])))
            elif op == "end":
                out.append(0)
            elif op == "colours":
                for a in args:
                    out += int(a, 16).to_bytes(2, "little")
            elif op in ("fixed", "bytes"):
                out += bytes(int(a, 16) for a in args)
            else:
                raise AnimError("unknown line")
        except (ValueError, KeyError, IndexError, OverflowError) as e:
            raise AnimError("line %d: %s: %s" % (nr, line.strip(), e))
    for o, name in fields:
        if name not in labels:
            raise AnimError("no list or colours are named " + name)
        out[o:o + 2] = (labels[name] + start).to_bytes(2, "little")
    return bytes(out)


def palette_pointers(rom, o, end):
    """[(file offset of a word, file offset it names)] of a palette animation bank."""
    data, start = rom[o:end], o & 0xFFFF
    table, lists, _blocks = scan(data, start)
    out = [(o + 2 * i, o + a - start) for i, a in enumerate(table)]
    for at, steps in lists.items():
        out += [(o + at + 6 * i + 1, o + s[1] - start) for i, s in enumerate(steps)]
    return sorted(out)


# tile animations -----------------------------------------------------------------------------------------------
def tile_parts(rom, o, end):
    """[(file offset, bytes, kind)] of a tile animation bank: its table, lists of steps, tiles between them."""
    marks = {}
    for i in range(ENTRIES):
        e = u16(rom, o + 2 * i)
        if e and not e & 0x8000:
            n = 0
            while rom[o + e + n]:
                n += 8
            marks[o + e] = n + 1
    out, at = [(o, 2 * ENTRIES, "animtable")], o + 2 * ENTRIES
    for m in sorted(marks) + [end]:
        if m > at:
            if (m - at) % 32:
                raise AnimError("%d bytes between two lists at %06X" % (m - at, at))
            out.append((at, m - at, "tiles4"))
        if m < end:
            out.append((m, marks[m], "steps"))
            at = m + marks[m]
    return out


def steps_text(data):
    out = ["# step TICKS from=N to=N bytes=N times=N: copy tiles from this place of the bank to a word address of VRAM;",
           "# the next time from where the last one ended."]
    for i in range(0, len(data) - 1, 8):
        out.append("step %d from=$%04X to=$%04X bytes=$%X times=%d" % (
            data[i], u16(data, i + 1), u16(data, i + 3), u16(data, i + 5), data[i + 7]))
    return "\n".join(out) + "\nend\n"


def steps_data(text):
    out = bytearray()
    for line in text.splitlines():
        words = line.split("#")[0].split()
        if not words or words[0] == "end":
            continue
        kv = {k: int(v.replace("$", "0x"), 0) for k, v in (w.split("=") for w in words[2:])}
        out.append(int(words[1]))
        for k in ("from", "to", "bytes"):
            out += kv[k].to_bytes(2, "little")
        out.append(kv["times"])
    return bytes(out) + b"\0"


def table_text(data):
    return "# number of the animation, place of its steps in the bank; $8003: it is in the bank DE\n" + "".join(
        "%02X $%04X\n" % (i // 2, u16(data, i)) for i in range(0, len(data), 2))


def table_data(text):
    rows = [line.split("#")[0].split() for line in text.splitlines()]
    return b"".join(int(r[1][1:], 16).to_bytes(2, "little") for r in rows if r)
