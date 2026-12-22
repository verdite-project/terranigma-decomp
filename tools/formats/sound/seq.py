"""Music and effect sequences <-> text.

A sequence is what the sound CPU gets at $76AA (songs) or $1100 (effects and the four songs that
replace them): the order list, the pattern tables and the tracks. The text keeps the order of the
bytes, so every sequence comes back exactly. Addresses are never written: they are labels.

    order:                       which patterns are played
        play p1
    loop:
        play p2
        repeat forever loop      or: repeat 3 loop
        stop
    pattern p1: t1 t2 - - - - - -          eight tracks, `-` = the channel is silent
    t1:
        tempo 40
        instrument 0
        l24,7,15 c4 d4 e4 ~ r              note length in ticks[, duration 0-7, velocity 0-15]
        end                                end of a track, or return from `call`

A sequence is read as labels, notes and commands (COMMANDS). In a line of notes: c1 c#1 ... b6 are the
notes $80-$C7, `~` ties ($C8), `r` rests ($C9), `p0`-`p21` are the percussion notes $CA-$DF.
"""
import re

NAMES = ("c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b")
TIE, REST, PERC, FIRST_COMMAND = 0xC8, 0xC9, 0xCA, 0xE0
TICKS_PER_LINE = 192
TRACKS = 8

# byte: (name, parameters). u = 0-255, s = -128..127, h = written in hexadecimal, a = address (a label)
COMMANDS = {
    0xE0: ("instrument", "u"),
    0xE1: ("pan", "h"),
    0xE2: ("panfade", "uu"),
    0xE3: ("vibrato", "uuu"),
    0xE4: ("vibrato_off", ""),
    0xE5: ("mastervolume", "u"),
    0xE6: ("mastervolume_fade", "uu"),
    0xE7: ("tempo", "u"),
    0xE8: ("tempo_fade", "uu"),
    0xE9: ("transpose_all", "s"),
    0xEA: ("transpose", "s"),
    0xEB: ("tremolo", "uuu"),
    0xEC: ("tremolo_off", ""),
    0xED: ("volume", "u"),
    0xEE: ("volume_fade", "uu"),
    0xEF: ("call", "au"),
    0xF0: ("vibrato_fade", "u"),
    0xF1: ("bend_after", "uus"),
    0xF2: ("bend_before", "uus"),
    0xF3: ("bend_off", ""),
    0xF4: ("tune", "u"),
    0xF5: ("echo", "hss"),
    0xF6: ("echo_off", ""),
    0xF7: ("echo_setup", "usu"),
    0xF8: ("echo_fade", "uss"),
    0xF9: ("slide", "uun"),
    0xFA: ("percussion", "u"),
    0xFF: ("envelope", "huu"),
}
BY_NAME = {name: (op, args) for op, (name, args) in COMMANDS.items()}
NOTE = re.compile(r"^([a-g]#?)([1-6])$")
LABEL = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class SeqError(Exception):
    pass


def word(data, o):
    return data[o] | data[o + 1] << 8


def note_name(v):
    v &= 0x7F
    return "%s%d" % (NAMES[v % 12], v // 12 + 1)


def note_value(text):
    m = NOTE.match(text)
    if not m or m.group(1) not in NAMES:
        return None
    return 0x80 + NAMES.index(m.group(1)) + 12 * (int(m.group(2)) - 1)


# ---------------------------------------------------------------------------------- bytes -> text
def items_of(data, base, start, end):
    """The bytes of [start, end) as [(address, opcode or value, [parameters])]."""
    out, i = [], start - base
    while i < end - base:
        b = data[i]
        if b == 0:
            out.append((base + i, 0, []))
            n = 0
        elif b < 0x80:                                # length, and one more byte if it is below $80
            n = 1 if i + 1 < end - base and data[i + 1] < 0x80 else 0
            out.append((base + i, b, list(data[i + 1:i + 1 + n])))
        elif b < FIRST_COMMAND:
            out.append((base + i, b, []))
            n = 0
        else:
            if b not in COMMANDS:
                raise SeqError("byte $%02X at $%04X is no command" % (b, base + i))
            args = COMMANDS[b][1]
            n = sum(2 if k == "a" else 1 for k in args)
            if i + n >= end - base:
                raise SeqError("command $%02X at $%04X runs past the end" % (b, base + i))
            vals, j = [], i + 1
            for k in args:
                vals.append(word(data, j) if k == "a" else data[j])
                j += 2 if k == "a" else 1
            out.append((base + i, b, vals))
        i += 1 + n
    return out


def arg_text(kind, v, labels):
    if kind == "a":
        return labels[v]
    if kind == "h":
        return "$%02X" % v
    if kind == "s":
        return "%d" % (v - 256 if v & 0x80 else v)
    if kind == "n" and 0x80 <= v < TIE:
        return note_name(v)
    return "%d" % v


def track_lines(items, labels):
    """Text of a stretch of tracks. labels: {address: name}."""
    out, row, ticks, length = [], [], 0, 0

    def flush():
        nonlocal row, ticks
        if row:
            out.append("    " + " ".join(row))
        row, ticks = [], 0
    for addr, op, vals in items:
        if addr in labels:
            flush()
            out.append("%s:" % labels[addr])
        if op == 0:
            flush()
            out.append("    end")
        elif op < 0x80:
            length = op
            if vals and not vals[0] & 0x80:
                row.append("l%d,%d,%d" % (op, vals[0] >> 4, vals[0] & 15))
            else:
                row.append("l%d" % op)
        elif op < FIRST_COMMAND:
            row.append("~" if op == TIE else "r" if op == REST else "p%d" % (op - PERC) if op >= PERC
                       else note_name(op))
            ticks += length
            if ticks >= TICKS_PER_LINE or len(row) >= 24:
                flush()
        else:
            flush()
            name, args = COMMANDS[op]
            out.append("    " + " ".join([name] + [arg_text(k, v, labels) for k, v in zip(args, vals)]))
    flush()
    return out


def called(items):
    return [vals[0] for _a, op, vals in items if op == 0xEF]


def decode_song(data, base):
    """Sequence of a song -> lines of text."""
    end = base + len(data)
    first = word(data, 0)
    if first != base + 2:
        raise SeqError("the first word is $%04X, not the address after it" % first)
    # the order list
    orders, a = [], first
    while True:
        v = word(data, a - base)
        if v == 0:
            orders.append((a, "stop", None))
            a += 2
            break
        if v >> 8:
            orders.append((a, "play", v))
            a += 2
        else:
            orders.append((a, v, word(data, a + 2 - base)))
            a += 4
    # the pattern tables: from the end of the order list to the end of the last one that is played
    tables = sorted({t for _a, k, t in orders if k == "play"})
    stop = tables[-1] + 2 * TRACKS
    if tables[0] < a or any((t - a) % (2 * TRACKS) for t in tables):
        raise SeqError("the patterns are not one row behind the order list")
    pats, stale = [], []
    for p in range(a, stop, 2 * TRACKS):
        row = [word(data, p - base + 2 * i) for i in range(TRACKS)]
        if any(v and not stop <= v < end for v in row):
            if p in tables:
                raise SeqError("the pattern at $%04X has a track outside of the sequence" % p)
            stale.append(p)                           # never played, and its words lead nowhere
        pats.append((p, row))
    items = items_of(data, base, stop, end)
    known = {t for t, _o, _v in items}
    names = {}
    for n, (q, row) in enumerate(pats, 1):
        names[q] = "p%d" % n
        if q not in stale:
            for ch, v in enumerate(row, 1):
                if v:
                    names.setdefault(v, "p%dt%d" % (n, ch))
    for n, v in enumerate(sorted(set(called(items))), 1):
        names.setdefault(v, "sub%d" % n)
    loops = sorted({t for _a, k, t in orders if isinstance(k, int)})
    for n, t in enumerate(loops, 1):
        if t not in {o[0] for o in orders}:
            raise SeqError("a repeat of the order list leads to $%04X, outside of it" % t)
    loopname = {t: "loop" if len(loops) == 1 else "loop%d" % n for n, t in enumerate(loops, 1)}
    missing = [v for v in names if v >= stop and v not in known]
    if missing:
        raise SeqError("a track starts inside a command: $%04X" % missing[0])
    out = ["order:"]
    for a, k, t in orders:
        if a in loopname:
            out.append("%s:" % loopname[a])
        if k == "stop":
            out.append("    stop")
        elif k == "play":
            out.append("    play %s" % names[t])
        else:
            out.append("    repeat %s %s" % ("forever" if k == 0xFF else k, loopname[t]))
    out.append("")
    for q, row in pats:
        if q in stale:
            out.append("; never played: its words lead nowhere")
            out.append("words %s: %s" % (names[q], " ".join("$%04X" % v for v in row)))
        else:
            out.append("pattern %s: %s" % (names[q], " ".join(names[v] if v else "-" for v in row)))
    return out + [""] + spaced(track_lines(items, names))


def decode_effects(data, base):
    """Sequence of the sound effects -> lines of text."""
    first = word(data, 0)
    if first != base + 2:
        raise SeqError("the first word is $%04X, not the address after it" % first)
    ptrs, a = [], first
    while not ptrs or a < min(ptrs):
        ptrs.append(word(data, a - base))
        a += 2
    items = items_of(data, base, a, base + len(data))
    names = {}
    for n, v in enumerate(ptrs, 1):
        names.setdefault(v, "e%d" % n)
    for n, v in enumerate(sorted(set(called(items))), 1):
        names.setdefault(v, "sub%d" % n)
    known = {t for t, _o, _v in items}
    if not set(names) <= known:
        raise SeqError("an effect starts inside a command")
    out = ["effects:"]
    for i in range(0, len(ptrs), 8):
        out.append("    " + " ".join(names[v] for v in ptrs[i:i + 8]))
    return out + [""] + spaced(track_lines(items, names))


def spaced(lines):
    """An empty line in front of each label that follows an `end`."""
    out = []
    for i, line in enumerate(lines):
        if i and line.endswith(":") and lines[i - 1].strip() == "end":
            out.append("")
        out.append(line)
    return out


# ---------------------------------------------------------------------------------- text -> bytes
class Encoder:
    def __init__(self, base, where):
        self.base, self.where = base, where
        self.out = bytearray(b"\0\0")                 # the word in front, filled at the end
        self.labels, self.fixups = {}, []
        self.line = 0
        self.bare = False                             # the last byte is a note length without its second byte
        self.part = None
        self.out[0:2] = (base + 2 & 0xFF, base + 2 >> 8)

    def fail(self, text):
        raise SeqError("%s:%d: %s" % (self.where, self.line, text))

    def label(self, name):
        if not LABEL.match(name):
            self.fail("%r is no name for a label" % name)
        if name in self.labels:
            self.fail("label %s is there twice" % name)
        self.labels[name] = self.base + len(self.out)

    def ref(self, name):
        self.fixups.append((len(self.out), name, self.line))
        self.out += b"\0\0"

    def number(self, text, lo, hi, what):
        try:
            v = int(text[1:], 16) if text.startswith("$") else int(text)
        except ValueError:
            self.fail("%s: %r is no number" % (what, text))
        if not lo <= v <= hi:
            self.fail("%s: %d is outside %d..%d" % (what, v, lo, hi))
        return v

    def value(self, kind, text, what):
        if kind == "n":
            v = note_value(text)
            if v is not None:
                return v
        if kind == "s":
            return self.number(text, -128, 127, what) & 0xFF
        return self.number(text, 0, 255, what)

    def note(self, tok):
        if tok == "~":
            return bytes([TIE])
        if tok == "r":
            return bytes([REST])
        v = note_value(tok)
        if v is not None:
            return bytes([v])
        m = re.match(r"^p(\d+)$", tok)
        if m and int(m.group(1)) < FIRST_COMMAND - PERC:
            return bytes([PERC + int(m.group(1))])
        m = re.match(r"^l(\d+)(?:,(\d+),(\d+))?$", tok)
        if m:
            n = self.number(m.group(1), 1, 127, "note length")
            if m.group(2) is None:
                return bytes([n])
            return bytes([n, self.number(m.group(2), 0, 7, "duration") << 4
                          | self.number(m.group(3), 0, 15, "velocity")])
        self.fail("%r is neither a note nor a command" % tok)

    def statement(self, text):
        m = re.match(r"^(pattern|words)\s+(\S+):\s*(.*)$", text)
        if m:
            self.label(m.group(2))
            self.part = "tracks"
            row = m.group(3).split()
            if len(row) != TRACKS:
                self.fail("a pattern has %d tracks, not %d" % (TRACKS, len(row)))
            for t in row:
                if m.group(1) == "words":
                    self.out += self.number(t, 0, 0xFFFF, "word").to_bytes(2, "little")
                elif t == "-":
                    self.out += b"\0\0"
                else:
                    self.ref(t)
            return
        m = re.match(r"^([A-Za-z_]\w*):$", text)
        if m:
            name = m.group(1)
            if name in ("order", "effects"):
                self.part = name
                return
            if self.part == "effects":
                self.part = "tracks"
            self.label(name)
            return
        t = text.split()
        if self.part == "order":
            if t[0] == "stop" and len(t) == 1:
                self.out += b"\0\0"
                self.part = "tracks"
            elif t[0] == "play" and len(t) == 2:
                self.ref(t[1])
            elif t[0] == "repeat" and len(t) == 3:
                n = 255 if t[1] == "forever" else self.number(t[1], 1, 255, "repeat")
                self.out += bytes([n, 0])
                self.ref(t[2])
            else:
                self.fail("want: play PATTERN, repeat N|forever LABEL, or stop")
        elif self.part == "effects":
            for name in t:
                self.ref(name)
        elif t[0] == "end" and len(t) == 1:
            if self.bare:
                self.fail("a track cannot end directly after a note length")
            self.out.append(0)
        elif t[0] in BY_NAME:
            op, args = BY_NAME[t[0]]
            self.bare = False
            if len(t) - 1 != len(args):
                self.fail("%s takes %d parameters, not %d" % (t[0], len(args), len(t) - 1))
            self.out.append(op)
            for k, v in zip(args, t[1:]):
                if k == "a":
                    self.ref(v)
                else:
                    self.out.append(self.value(k, v, t[0]))
        else:
            for tok in t:
                b = self.note(tok)
                if self.bare and b[0] < 0x80:
                    self.fail("two note lengths in a row: the driver would read the second as duration and velocity")
                self.bare = b[0] < 0x80 and len(b) == 1
                self.out += b

    def finish(self):
        for o, name, line in self.fixups:
            self.line = line
            if name not in self.labels:
                self.fail("there is no label %s" % name)
            v = self.labels[name]
            self.out[o:o + 2] = (v & 0xFF, v >> 8)
        return bytes(self.out)


def encode(lines, base, where):
    """[(line number, text)] -> the bytes for memory address `base`."""
    e = Encoder(base, where)
    for n, raw in lines:
        text = raw.split(";")[0].strip()
        if text:
            e.line = n
            e.statement(text)
    return e.finish()
