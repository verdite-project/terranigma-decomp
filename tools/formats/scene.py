"""The scene loader's data: what each map loads (docs/formats/maps.md).

A map number leads through the table at C6:959C to a load script; scripts can go on in, or call, the
numbered scripts of the table at C6:A28C. The interpreter is C6:86ED.

    tables(rom)              -> {name: file offset of the script}, "Map012" or "Script034"
    parse(rom, o)            -> ([Command], offset behind the script)
    areas(rom)               the five lists that hold all scripts
    area_text / area_data    such a list as text and back to bytes

A script names data with three bytes that are no address: see `decode_pointer`.
"""
from rom import u16, u24, off

MAP_TABLE = 0x06959C            # 3 bytes for each map
MAPS = 1104
SCRIPT_TABLE = 0x06A28C         # 3 bytes for each numbered script
SCRIPTS = 211
AREAS = (0x100000, 0x1A8000, 0x1B0000, 0x2E0000, 0x358000)      # where the scripts lie
SONG_RECORD = 0x1A8000


class SceneError(ValueError):
    pass


def view_bank(o):
    """The bank through which the loader reads the byte at file offset o: $C0-$FF for the lower half
    of a bank, $80-$BF for the upper half."""
    return o >> 16 | (0x80 if o & 0x8000 else 0xC0)


def decode_pointer(value, script):
    """File offset a script's three bytes name (C6:90E7). value: the 24-bit number, script: file offset
    of the script. Bits 15-22 count banks from the bank the script is read in, bits 0-14 are the place in
    a half bank; banks below $C0 mean the upper half, the others the lower half."""
    bank = view_bank(script) + (value >> 15) & 0xFF
    if bank < 0x80:
        raise SceneError("bank $%02X" % bank)
    return off(bank, value & 0x7FFF | (0x8000 if bank < 0xC0 else 0))


def encode_pointer(target, script):
    return (view_bank(target) - view_bank(script) & 0xFF) << 15 | target & 0x7FFF


# name, bytes before the pointer, bytes behind it; the first bytes are named for the text
class Kind:
    def __init__(self, name, fields, after=()):
        self.name, self.fields, self.after = name, fields, after


TILES = Kind("tiles", ("from", "to", "layer"), ("vram", "unused"))
PALETTE = Kind("palette", ("from", "to", "at"))
BLOCKS = Kind("blocks", ("from", "to", "at", "layer"))
TILEMAP = Kind("tilemap", ("layer",))
PICTURE = Kind("picture", (), ("a", "b"))
SOUND = Kind("sound", ("kind", "song"))
SPRITE = Kind("sprites", ("slot", "a", "b"))
DATA_KINDS = {k.name: (bit, k) for bit, k in (
    (0x80, TILES), (0x40, PALETTE), (0x20, BLOCKS), (0x10, TILEMAP), (0x04, PICTURE), (0x02, SOUND), (0x01, SPRITE))}
# second byte of a control command ($08) -> (name, sizes of its operands)
CONTROL = {0xFF: ("goto", (2,)), 0xFE: ("label", (2,)), 0xFD: ("if", (2, 2)), 0xFC: ("song", (1, 1)),
           0xFA: ("then", (2,)), 0xF9: ("call", (2,)), 0xF8: ("return", ()), 0xFB: ("nothing", ())}
PLAIN = {"display": (1, 1, 1)}       # these say their second byte themselves
CONTROL_CODE = {name: (code, sizes) for code, (name, sizes) in CONTROL.items()}


class Command:
    """name; args: numbers in the order of the bytes; at: file offset; target, field: file offsets of the
    data it names and of the three bytes that name it (None without)."""
    __slots__ = ("name", "args", "at", "target", "field", "first")

    def __init__(self, name, args, at, target=None, field=None, first=0):
        self.name, self.args, self.at, self.target, self.field, self.first = name, args, at, target, field, first


def tables(rom):
    out = {}
    for name, table, count, digits in (("Map", MAP_TABLE, MAPS, 3), ("Script", SCRIPT_TABLE, SCRIPTS, 3)):
        for i in range(count):
            p = u24(rom, table + 3 * i)
            if p >> 16:                                     # bank 0: no script
                out["%s%0*X" % (name, digits, i)] = off(p >> 16, p & 0xFFFF)
    return out


def parse(rom, o):
    """The commands from o up to an end ($00). -> ([Command], offset behind it)."""
    out = []
    while True:
        at, first = o, rom[o]
        o += 1
        if first == 0:
            out.append(Command("end", (), at))
            return out, o
        top = 0x80
        while not first & top:
            top >>= 1
        if top == 0x08:
            code = rom[o]
            o += 1
            if code == 0x00:
                name, sizes, o = "display", (1, 1, 1), o - 1
            elif code in CONTROL:
                name, sizes = CONTROL[code]
            else:
                raise SceneError("control $%02X at %06X" % (code, at))
            args = []
            for n in sizes:
                args.append(int.from_bytes(rom[o:o + n], "little"))
                o += n
            out.append(Command(name, tuple(args), at, first=first))
            continue
        kind = next(k for bit, k in DATA_KINDS.values() if bit == top)
        nf, na = len(kind.fields), len(kind.after)
        args = tuple(rom[o:o + nf])
        field = o + nf
        target = decode_pointer(u24(rom, field), at)
        o = field + 3 + na
        out.append(Command(kind.name, args + tuple(rom[field + 3:o]), at, target, field, first))


class Record:
    """One entry of a script area: a map number and commands up to an end. at: file offset of the number."""
    __slots__ = ("at", "number", "commands", "end")

    def __init__(self, at, number, commands, end):
        self.at, self.number, self.commands, self.end = at, number, commands, end


def areas(rom):
    """{start of an area: ([Record], offset behind the closing $FFFF)}."""
    out = {}
    for start in AREAS:
        o, records = start, []
        while u16(rom, o) != 0xFFFF:
            commands, end = parse(rom, o + 2)
            records.append(Record(o, u16(rom, o), commands, end))
            o = end
        out[start] = (records, o + 2)
    return out


def ranges(rom):
    """[(start, [Record], end)] of what the codec rewrites: the areas, without the first record of DA:8000.
    That one belongs to map 0 and only lists the songs; it is a range of the sound codec."""
    out = []
    for start, (records, end) in areas(rom).items():
        if start == SONG_RECORD:
            records = records[1:]
        out.append((records[0].at, records, end))
    return out


def everything(rom):
    """{offset of a script: (names, [Command] up to the goto, return or end it stops at, offset behind)} for
    all entries of the two tables, in ROM order."""
    place = {}
    for records, _end in areas(rom).values():
        for r in records:
            for i, c in enumerate(r.commands):
                place[c.at] = (r, i)
    out = {}
    for name, o in tables(rom).items():
        if o in out:
            out[o][0].append(name)
            continue
        r, i = place[o]
        run = []
        for c in r.commands[i:]:
            run.append(c)
            if c.name in ("goto", "return", "end"):
                break
        out[o] = ([name], run, r.end)
    return dict(sorted(out.items()))


def area_text(records, name_of):
    """The text of a script area. name_of(offset): the name of the data there."""
    out = ["# What the maps load, one after the other. `map N:` starts map N, `label N` is where goto, then and call",
           "# N go on. docs/formats/maps.md describes the commands. Numbers: $ hexadecimal, else decimal."]
    for r in records:
        out += ["", "map $%03X:" % r.number]
        for c in r.commands:
            words = [c.name]
            if c.name in DATA_KINDS:
                bit, kind = DATA_KINDS[c.name]
                if c.first != bit:
                    raise SceneError("two kinds in one command at %06X" % c.at)
                words.append(name_of(c.target))
                words += ["%s=$%02X" % (f, v) for f, v in zip(kind.fields + kind.after, c.args)]
            elif c.name != "end":
                if c.first != 0x08:
                    raise SceneError("two kinds in one command at %06X" % c.at)
                words += ["$%0*X" % (2 * n, v) for n, v in zip(sizes_of(c.name), c.args)]
            out.append("    " + " ".join(words))
    return "\n".join(out) + "\n"


def sizes_of(name):
    return PLAIN[name] if name in PLAIN else CONTROL_CODE[name][1]


def number(text):
    return int(text[1:], 16) if text.startswith("$") else int(text)


def area_data(text, start, address_of):
    """-> the bytes of the area that starts at file offset `start`. address_of(name): offset of the data."""
    out, ended = bytearray(), True
    for nr, line in enumerate(text.splitlines(), 1):
        words = line.split("#")[0].split()
        if not words:
            continue
        try:
            name, words = words[0], words[1:]
            if name == "map":
                if not ended:
                    raise SceneError("the map before has no end")
                out += number(words[0].rstrip(":")).to_bytes(2, "little")
                ended = False
                continue
            if ended:
                raise SceneError("a command outside a map")
            if name == "end":
                out.append(0)
                ended = True
            elif name in DATA_KINDS:
                bit, kind = DATA_KINDS[name]
                given = dict(w.split("=", 1) for w in words[1:])
                if set(given) != set(kind.fields + kind.after):
                    raise SceneError("needs " + " ".join(kind.fields + kind.after))
                at = start + len(out)
                out.append(bit)
                out += bytes(number(given[f]) for f in kind.fields)
                out += encode_pointer(address_of(words[0]), at).to_bytes(3, "little")
                out += bytes(number(given[f]) for f in kind.after)
            elif name in CONTROL_CODE or name in PLAIN:
                sizes = sizes_of(name)
                if len(words) != len(sizes):
                    raise SceneError("needs %d numbers" % len(sizes))
                out.append(0x08)
                if name in CONTROL_CODE:
                    out.append(CONTROL_CODE[name][0])
                for n, w in zip(sizes, words):
                    out += number(w).to_bytes(n, "little")
            else:
                raise SceneError("unknown command")
        except (ValueError, IndexError, KeyError, OverflowError) as e:
            raise SceneError("line %d: %s: %s" % (nr, line.strip(), e))
    if not ended:
        raise SceneError("the last map has no end")
    return bytes(out) + b"\xFF\xFF"


def fields_and_labels(data, start):
    """Of the bytes of one area: ([(position of the three bytes, file offset they name)], {name: position})."""
    padded = bytes(start) + data
    fields, labels, o = [], {}, start
    while u16(padded, o) != 0xFFFF:
        commands, end = parse(padded, o + 2)
        labels["Map%03X" % u16(padded, o)] = o + 2 - start
        for c in commands:
            if c.field is not None:
                fields.append((c.field - start, c.target))
            elif c.name == "label":
                labels["Script%03X" % c.args[0]] = c.at + 4 - start
        o = end
    return fields, labels
