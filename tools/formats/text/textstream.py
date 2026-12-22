"""The byte streams of the text engine: characters, control codes, dictionary, and their written form.

Two engines read almost the same stream: `window` (85:915A, text in a frame on layer 3) and `sprite`
(85:869B, text made of sprites). They share the characters and most codes. The table of codes with what each
does is in docs/formats/text.md.

    parse(rom, start, kind)     -> (items, end)      items: [(offset, code, parameters)]
    Writer(...).lines(...)      items -> lines of a text file
    Reader(...)                 lines -> items -> bytes, with the places of labels and pointers
"""
import re

NEWLINE = 0xCF
WORD1, WORD2 = 0xE5, 0xE6       # a word of the first, of the second dictionary

# code: (name, parameters). b: byte; w: word, written in hex; p: address in the same bank; q: address and bank
COMMON = {
    0xC0: ("clear", ""), 0xC3: ("at", "bb"), 0xC5: ("wait", "b"), 0xC6: ("colour", "b"), 0xC7: ("voice", "b"),
    0xC8: ("speed", "b"), 0xC9: ("skip", "b"), 0xCA: ("palette", "bw"), 0xCB: ("jump", "p"), 0xCC: ("call", "q"),
    0xCD: ("number", "w"), 0xCE: ("pick", "wp"), 0xCF: ("line", ""), 0xD0: ("font2", ""), 0xD1: ("font1", ""),
    0xD2: ("speaker", "b"), 0xD3: ("end", ""), 0xD4: ("return", ""), 0xD5: ("page", ""), 0xD6: ("key", ""),
    0xD7: ("close", ""), 0xD8: ("bcd", "w"), 0xD9: ("sound", "b"), 0xE3: ("button", "w"),
    0xE4: ("word0", "b"), 0xE5: ("word1", "b"), 0xE6: ("word2", "b"),
}
CODES = {
    "window": {**COMMON, 0xC1: ("window", ""), 0xC2: ("window-at", "bbbb"), 0xC4: ("frame", "b"), 0xDA: ("window-away", ""),
               0xDB: ("window-map", ""), 0xDC: ("plain", ""), 0xDD: ("add", "ww"), 0xDE: ("count", "w"),
               0xDF: ("window-top", "")},
    "sprite": {**COMMON, 0xC1: ("setup", ""), 0xC2: ("setup-at", "bbwb"), 0xDD: ("effect-start", ""),
               0xDE: ("effect", "bb"), 0xDF: ("effect-scroll", "bb"), 0xE0: ("setup-by-player", "wwwb"),
               0xE1: ("effect-repeat", "bbb"), 0xE2: ("advance", "b")},
}
SIZE = {"b": 1, "w": 2, "p": 2, "q": 3}
# the engine reads nothing behind these
STOPS = {"window": {0xD3, 0xD4, 0xD7, 0xCB}, "sprite": {0xD3, 0xD4, 0xCB}}
# a line of the file that ends with one of these has no line break of the game
BREAKS = {"clear", "window", "window-at", "window-away", "window-map", "window-top", "setup", "setup-at", "setup-by-player",
          "page", "end", "return", "close", "jump"}

CHARS = {0x20: " ", 0x3B: "ü", 0x3C: "ä", 0x3E: "ö", 0x5F: "ß", 0x60: "?", 0x61: "(", 0x62: ")", 0x6D: "!", 0x6E: ",",
         0x6F: ":", 0x70: "→", 0x71: "←", 0x72: "↑", 0x73: "↓", 0x74: "“", 0x75: "”", 0x76: "'", 0x77: "=", 0x79: "%",
         0x7A: "*", 0x7B: "+", 0x7C: "-", 0x7D: "/", 0x7E: "&", 0x7F: "."}
CHARS.update({0x21 + i: chr(65 + i) for i in range(26)})
CHARS.update({0x41 + i: chr(97 + i) for i in range(26)})
CHARS.update({0x63 + i: chr(48 + i) for i in range(10)})
CODE_OF = {c: b for b, c in CHARS.items()}
NAMES = {k: {n: (c, spec) for c, (n, spec) in t.items()} for k, t in CODES.items()}


class TextError(Exception):
    pass


def parse(rom, start, kind, stop=None):
    """The items of one text and the offset behind it. A text ends with a code of STOPS, or at `stop`."""
    codes, ends = CODES[kind], STOPS[kind]
    out, o = [], start
    limit = start | 0xFFFF
    while o <= limit:
        if o == stop:
            return out, o
        c = rom[o]
        if c < 0x80:
            out.append((o, c, b""))
            o += 1
            continue
        if c < 0xC0:
            out.append((o, c, bytes(rom[o + 1:o + 2])))
            o += 2
            continue
        if c not in codes:
            raise TextError("%06X: code $%02X has no meaning in %s text" % (o, c, kind))
        n = sum(SIZE[x] for x in codes[c][1])
        out.append((o, c, bytes(rom[o + 1:o + 1 + n])))
        o += 1 + n
        if c in ends:
            return out, o
    raise TextError("%06X: the text runs over the end of its bank" % start)


def targets(items, kind):
    """[(offset of the 16-bit field, offset it names, code)] of the jumps, calls and tables in a text."""
    out = []
    for o, c, args in items:
        if c < 0xC0:
            continue
        at = 0
        for x in CODES[kind][c][1]:
            if x == "p":
                out.append((o + 1 + at, o & 0x3F0000 | args[at] | args[at + 1] << 8, c))
            elif x == "q":
                out.append((o + 1 + at, (args[at + 2] & 0x3F) << 16 | args[at] | args[at + 1] << 8, c))
            at += SIZE[x]
    return out


# ------------------------------------------------------------------------------------------- the dictionary
def _joins(c):
    """After these characters no word of the dictionary begins: letters and the full stop."""
    return 0x21 <= c <= 0x5A or c == 0x7F


class Dictionary:
    """512 words of the two tables; each stands with the space behind it. words: [[bytes] * 256] * 2.

    The rule of the original: at the start of a word (nothing, a control code, or a character that is no letter
    and no full stop before it) the longest entry that fits is taken. Entries that begin with a full stop are
    never taken."""

    def __init__(self, words):
        self.code = {}
        for table, code in zip(words, (WORD1, WORD2)):
            for n, w in enumerate(table):
                self.code.setdefault(w, (code, n))
        self.first = {}
        for w in self.code:
            if w and w[0] != 0x7F:
                self.first.setdefault(w[0], []).append(w)
        for v in self.first.values():
            v.sort(key=len, reverse=True)

    def pack(self, run, before):
        """Bytes of a run of one-byte characters; before: the character in front of it, or None."""
        out, i = bytearray(), 0
        while i < len(run):
            if before is None or not _joins(before):
                w = next((w for w in self.first.get(run[i], ()) if run.startswith(w, i)), None)
                if w is not None:
                    out += bytes(self.code[w])
                    before = w[-1]
                    i += len(w)
                    continue
            before = run[i]
            out.append(before)
            i += 1
        return bytes(out)


# ------------------------------------------------------------------------------------------ bytes -> lines
def plain(chars):
    return "".join(CHARS.get(c, "<char $%02X>" % c) for c in chars)


class Writer:
    def __init__(self, words, fields):
        self.words = words              # [[bytes] * 256] * 2
        self.fields = fields            # offsets of the words that are pointers; others are written as numbers

    def token(self, o, c, args, kind):
        name, spec = CODES[kind][c]
        out, at = [name], 0
        for x in spec:
            v = int.from_bytes(args[at:at + min(2, SIZE[x])], "little")
            if x == "b":
                out.append("%d" % v)
            elif x == "w":
                out.append("$%04X" % v)
            elif x == "p":
                out.append("%06X" % (0xC00000 | o & 0x3F0000 | v) if o + 1 + at in self.fields else "$%04X" % v)
            else:
                if args[at + 2] & 0xC0 != 0x80:
                    raise TextError("%06X: call into bank $%02X" % (o, args[at + 2]))
                out.append("%06X" % (0xC00000 | (args[at + 2] & 0x3F) << 16 | v))
            at += SIZE[x]
        return "<%s>" % " ".join(out)

    def lines(self, items, kind, heads):
        """Lines of the items. heads: {offset: line to write where a label stands}, except the first one."""
        out, cur = [], ""
        for o, c, args in items:
            if o in heads:
                if cur:
                    out.append(cur + "\\")
                    cur = ""
                out.append(heads[o])
            if c < 0x80:
                cur += plain([c])
            elif c < 0xC0:
                cur += "<glyph $%04X>" % ((c & 0x3F) << 8 | args[0])
            elif c in (WORD1, WORD2):
                cur += plain(self.words[c - WORD1][args[0]])
            elif c == NEWLINE:
                out.append(cur[:-1] + "<space>" if cur.endswith(" ") else cur)
                cur = ""
            else:
                cur += self.token(o, c, args, kind)
                if CODES[kind][c][0] in BREAKS:
                    out.append(cur)
                    cur = ""
        if cur:
            out.append(cur + "\\")
        return out


# ------------------------------------------------------------------------------------------ lines -> bytes
TOKEN = re.compile(r"<([^<>]*)>|([^<>])")


def number(text, top, where):
    try:
        v = int(text[1:], 16) if text.startswith("$") else int(text)
    except ValueError:
        raise TextError("%s: %r is not a number" % (where, text)) from None
    if not 0 <= v <= top:
        raise TextError("%s: %s is not between 0 and %d" % (where, text, top))
    return v


class Block:
    """The bytes of one range while they are put together."""

    def __init__(self, start, dictionary):
        self.start = start                      # file offset of the range in the ROM
        self.dictionary = dictionary
        self.data = bytearray()
        self.labels = {}                        # id -> place in data
        self.fields = []                        # (place of the word, id, where, place of the bank byte or None)
        self.word_places = []                   # a dictionary: (place of the word, place it names)
        self.run, self.before = bytearray(), None

    def flush(self):
        if self.run:
            last = self.run[-1]
            self.data += self.dictionary.pack(bytes(self.run), self.before) if self.dictionary else self.run
            self.before = last
            self.run = bytearray()

    def label(self, name, where):
        self.flush()
        if name in self.labels:
            raise TextError("%s: %s stands twice" % (where, name))
        self.labels[name] = len(self.data)

    def char(self, c):
        self.run.append(c)

    def raw(self, data):
        self.flush()
        self.before = None
        self.data += data

    def word_of(self, name, where, bank=False):
        """A pointer to a label: its value is filled in when all ranges are laid out."""
        self.flush()
        self.before = None
        self.fields.append((len(self.data), name, where, bank))
        self.data += bytes(3 if bank else 2)


def read_line(block, line, kind, where):
    """One line of a text -> True when the text ends with it."""
    go_on = line.endswith("\\")
    if go_on:
        line = line[:-1]
    last, stop, end = None, False, 0
    for m in TOKEN.finditer(line):
        if m.start() != end:
            break
        end = m.end()
        if stop:
            raise TextError("%s: nothing can follow <%s>" % (where, last))
        if m[2] is not None:
            if m[2] not in CODE_OF:
                raise TextError("%s: the font has no character %r" % (where, m[2]))
            block.char(CODE_OF[m[2]])
            last = None
            continue
        name, *args = m[1].split() or [""]
        last = name
        if name == "space" and not args:
            block.char(0x20)
        elif name == "char" and len(args) == 1:
            block.char(number(args[0], 0x7F, where))
        elif name == "glyph" and len(args) == 1:
            v = number(args[0], 0x3FFF, where)
            block.raw(bytes((0x80 | v >> 8, v & 0xFF)))
        elif name in NAMES[kind]:
            code, spec = NAMES[kind][name]
            if len(args) != len(spec):
                raise TextError("%s: <%s> takes %d value(s)" % (where, name, len(spec)))
            block.raw(bytes((code,)))
            for x, a in zip(spec, args):
                if x == "b":
                    block.raw(bytes((number(a, 0xFF, where),)))
                elif x == "w" or x == "p" and a.startswith("$"):
                    block.raw(number(a, 0xFFFF, where).to_bytes(2, "little"))
                else:
                    block.word_of(a, where, x == "q")
            stop = code in STOPS[kind]
        else:
            raise TextError("%s: %s text has no <%s>" % (where, kind, name))
    if end != len(line):
        raise TextError("%s: a < or > without its partner" % where)
    if not go_on and last not in BREAKS:
        block.raw(bytes((NEWLINE,)))
    return stop
