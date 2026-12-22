"""The text files of the asset tree: writing them from the ROM, and building the ranges from them.

    write(rom, folder)              all text files
    Book(folder, manifest)          what the files hold: Book.blocks {name: stream.Block with its bytes}

A file holds sections, one for each range of db/assets/text.txt:

    [Map00A_Text1]
    @C88096 window                      ; who shows it
    <frame 1><window-away><speaker 7>
    Text of the first line
    Text of the second line<page>
    ...<end>

The number behind @ is a name (the address in the ROM); <jump>, <call>, <pick> and tables use it.
docs/formats/text.md describes the format.
"""
import glob
import os
import re

import textrefs as I
import textranges as X
import textstream as S
from textstream import TextError

SITE = "%02X:%04X"
LABEL = re.compile(r"@([0-9A-F]{6}) (window|sprite|table|words|staff)(?: flag (\d+))?$")
STAFF_CHARS = {0x3C: "(", 0x3E: ")"}          # the font has brackets there
STAFF_CODES = {v: k for k, v in STAFF_CHARS.items()}
CUT = "\\"


def site(o):
    return SITE % (0xC0 | o >> 16, o & 0xFFFF)


def label(o):
    return "%06X" % (0xC00000 | o)


# ------------------------------------------------------------------------------------------------ ROM -> files
def shown_by(text):
    refs = ["%s %s" % (why, site(f)) if f is not None else why for why, f in text.refs if why]
    if not refs:
        return "nothing refers to it"
    return ", ".join(refs[:4]) + (", %d more" % (len(refs) - 4) if len(refs) > 4 else "")


def preview(lines):
    return " ".join(x.strip("\\") for x in lines).strip()


class Exporter:
    def __init__(self, rom, inv):
        self.rom, self.inv = rom, inv
        self.writer = S.Writer(I.words(rom), inv.fields)
        self.flags = inv.flags()
        self.unended = set()

    def table(self, o):
        n, kind = self.inv.tables[o]
        out = ["@%s table" % label(o)]
        for i in range(n):
            p = I.u16(self.rom, o + 2 * i)
            t = self.inv.texts.get(o & 0x3F0000 | p)
            if p < 0x8000 or t is None:
                out.append("$%04X" % p)
                continue
            out.append("%s   ; %s" % (label(t.start), preview(self.writer.lines(t.items, t.kind, {}))))
        return out, o + 2 * n

    def words(self, o):
        out = ["@%s words" % label(o)]
        for i, w in enumerate(self.writer.words[list(I.DICTIONARIES).index(o)]):
            if not w.endswith(b" "):
                raise TextError("%s: word %d has no space at its end" % (site(o), i))
            out.append("%d: %s" % (i, S.plain(w[:-1])))
        return out, I.dictionary_end(self.rom, o)

    def staff(self, o):
        out, cur, end = ["@%s staff" % label(o)], "", I.STAFF_END
        p = o
        while p < end:
            c = self.rom[p]
            p += 1
            if c == 0x2F:
                n = self.rom[p]
                p += 1
                cur += "<pause>" if n == 0x80 else "<colour %d>" % n
            elif c == 0x5C:
                out.append(cur)
                cur = ""
            elif c == 0x3D:
                out.append(cur + "<page>")
                cur = ""
            elif c == 0:
                out.append(cur + "<end>")
                cur = ""
            else:
                cur += STAFF_CHARS.get(c, chr(c))
        return out, end

    def text(self, o, end):
        """One text up to its end, or to the flag byte of the next description."""
        t = self.inv.texts[o]
        inside = {i[0] for i in t.items}
        stop = min([f for f in self.flags if o < f < t.end] + [t.end])
        if stop > end:
            raise TextError("%s: the text goes on behind its range" % site(o))
        if stop < t.end:
            self.unended.add(stop - 1)
        heads = {a: self.head(self.inv.texts[a]) for a in self.inv.texts if o < a < stop and a in inside}
        items = [i for i in t.items if i[0] < stop]
        return [self.head(t)] + self.writer.lines(items, t.kind, heads), stop

    def head(self, t):
        flag = " flag %d" % self.rom[t.start - 1] if t.start - 1 in self.flags else ""
        return "@%s %s%s   ; %s" % (label(t.start), t.kind, flag, shown_by(t))

    def section(self, s):
        out, o = ["[%s]" % s.name], s.start
        while o < s.end:
            if o in self.flags:
                o += 1
            if o in self.inv.tables:
                lines, o = self.table(o)
            elif o in I.DICTIONARIES:
                lines, o = self.words(o)
            elif o == I.STAFF:
                lines, o = self.staff(o)
            elif o in self.inv.texts:
                lines, o = self.text(o, s.end)
            else:
                raise TextError("%s: nothing is known here" % site(o))
            out += lines
            if o - 1 not in self.unended:           # there an empty line would be one of the game
                out.append("")
        return out


def write(rom, folder):
    ss, inv = X.sections(rom)
    ex = Exporter(rom, inv)
    files = {}
    for s in ss:
        files.setdefault(s.file, []).extend(ex.section(s))
    os.makedirs(folder, exist_ok=True)
    for name, lines in files.items():
        with open(os.path.join(folder, name + ".txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("; Text of Terranigma. The format is described in docs/formats/text.md.\n\n" + "\n".join(lines))
    return ss


# ------------------------------------------------------------------------------------------------ files -> bytes
class Book:
    """All sections of an asset tree as bytes. ranges: {name: (start offset, size)} from the manifest."""

    def __init__(self, folder, ranges):
        self.ranges = ranges
        self.blocks, self.home = {}, {}
        self.dictionary = None
        files = sorted(glob.glob(os.path.join(folder, "*.txt")))
        texts = {}
        for p in files:
            with open(p, encoding="utf-8") as f:
                self.split(os.path.basename(p), f.read().split("\n"), texts)
        words = []
        for name in ("Dictionary1", "Dictionary2"):         # everything else is packed with these
            if name not in texts:
                raise TextError("no section [%s] in %s" % (name, folder))
            words.append(self.read(name, texts.pop(name)))
        self.dictionary = S.Dictionary(words)
        for name, lines in texts.items():
            self.read(name, lines)
        gone = [n for n in ranges if n not in self.blocks]
        if gone:
            raise TextError("no section for %s in %s" % (", ".join(gone[:5]), folder))
        for name, b in self.blocks.items():
            for lab in b.labels:
                if lab in self.home:
                    raise TextError("%s stands in [%s] and in [%s]" % (lab, self.home[lab], name))
                self.home[lab] = name
        self.link()
        self.check()

    def split(self, file, lines, texts):
        cur = None
        for n, line in enumerate(lines, 1):
            line = line.rstrip("\r")
            if line.startswith(";"):
                continue
            if line.startswith("["):
                name = line.split(";")[0].strip()[1:-1]
                if name not in self.ranges:
                    raise TextError("%s:%d: db/assets/text.txt has no range %s" % (file, n, name))
                if name in texts:
                    raise TextError("%s:%d: a second section %s" % (file, n, name))
                cur = texts[name] = []
            elif cur is not None:
                cur.append(("%s:%d" % (file, n), line))
            elif line.strip():
                raise TextError("%s:%d: text before the first section" % (file, n))

    def read(self, name, lines):
        block = self.blocks[name] = S.Block(self.ranges[name][0], self.dictionary)
        form, inside, words, where = None, False, [], name
        for where, line in lines:
            if line.startswith("@"):
                m = LABEL.match(line.split(";")[0].strip())
                if m is None:
                    raise TextError("%s: want @ADDRESS window|sprite|table|words|staff" % where)
                if form in ("window", "sprite") and inside and m[2] != form:
                    raise TextError("%s: the text before has no end" % where)
                form, inside = m[2], True
                if m[3] is not None:
                    block.raw(bytes((S.number(m[3], 0xFF, where),)))
                block.label(m[1], where)
            elif form in ("window", "sprite"):
                if inside:
                    inside = not S.read_line(block, line, form, where)
                elif line.strip():
                    raise TextError("%s: text behind the end of a text" % where)
            elif not line.strip():
                continue
            elif form == "table":
                v = line.split(";")[0].strip()
                if v.startswith("$"):
                    block.raw(S.number(v, 0xFFFF, where).to_bytes(2, "little"))
                else:
                    block.word_of(v, where)
            elif form == "words":
                n, _sep, w = line.partition(": ")
                if not n.isdigit() or int(n) != len(words):
                    raise TextError("%s: want '%d: word'" % (where, len(words)))
                bad = [c for c in w if c not in S.CODE_OF]
                if bad:
                    raise TextError("%s: the font has no character %r" % (where, bad[0]))
                words.append(bytes(S.CODE_OF[c] for c in w) + b" ")
            elif form == "staff":
                self.staff(block, line, where)
            else:
                raise TextError("%s: text in front of the first label" % where)
        if form in ("window", "sprite") and inside:
            raise TextError("%s: the last text of [%s] has no end" % (where, name))
        block.flush()
        if form == "words":
            if len(words) != 256:
                raise TextError("[%s] has %d words, not 256" % (name, len(words)))
            at = block.start + 512
            for w in words:
                block.data += (at & 0xFFFF).to_bytes(2, "little")
                at += len(w) + 1
            block.word_places = [(2 * i, int.from_bytes(block.data[2 * i:2 * i + 2], "little") - (block.start & 0xFFFF)) for i in range(256)]
            block.data += b"".join(w + b"\xD4" for w in words)
        return words

    def staff(self, block, line, where):
        last, end = None, 0
        for m in S.TOKEN.finditer(line):
            if m.start() != end:
                break
            end = m.end()
            last = m[1]
            if m[2] is not None:
                c = STAFF_CODES.get(m[2], ord(m[2]))
                if not 0x20 <= c <= 0x5A or c in b"/=":
                    raise TextError("%s: the font of the staff roll has no %r" % (where, m[2]))
                block.raw(bytes((c,)))
            elif last == "page":
                block.raw(b"=")
            elif last == "end":
                block.raw(b"\0")
            elif last == "pause":
                block.raw(b"/\x80")
            elif last.startswith("colour "):
                block.raw(bytes((0x2F, S.number(last[7:], 3, where))))
            else:
                raise TextError("%s: the staff roll has no <%s>" % (where, last))
        if end != len(line):
            raise TextError("%s: a < or > without its partner" % where)
        if last not in ("page", "end"):
            block.raw(b"\\")

    def place(self, lab, where):
        name = self.home.get(lab)
        if name is None:
            raise TextError("%s: no text @%s" % (where, lab))
        return name, self.blocks[name].labels[lab]

    def link(self):
        for b in self.blocks.values():
            for at, lab, where, bank in b.fields:
                name, pos = self.place(lab, where)
                to = self.blocks[name].start + pos
                if not bank and to >> 16 != b.start >> 16:
                    raise TextError("%s: @%s lies in another bank; use <call>" % (where, lab))
                b.data[at:at + 2] = (to & 0xFFFF).to_bytes(2, "little")
                if bank:
                    b.data[at + 2] = 0x80 | to >> 16

    def check(self):
        """Texts whose places the program computes."""
        for base in I.SLOTS:
            name, first = self.place(label(base), "save menu")
            for i in (1, 2):
                at = self.blocks[name].labels.get(label(base + i * I.SLOT_SIZE))
                if at != first + i * I.SLOT_SIZE:
                    raise TextError("[%s]: the texts from @%s on must have %d bytes each (87:CB08 counts in steps)" % (
                        name, label(base), I.SLOT_SIZE))


def book(folder):
    """The text files of `folder` for the ranges of db/assets/text.txt."""
    return Book(folder, {n: r for n, r in X.manifest().items() if n not in X.PICTURES})
