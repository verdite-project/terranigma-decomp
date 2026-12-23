"""The scripts that the actor lists of the maps start: where they stand, what they say, test, set and give.

    python tools/game/mapscripts.py table C8:8000-C9:0000        one line for each script whose header lies in the range
    python tools/game/mapscripts.py list C8:8000-C8:9000         the code in short form, texts beside the call that shows them
    python tools/game/mapscripts.py list C8:8000-C8:9000 --text 0     without texts (N = most characters of each)
    python tools/game/mapscripts.py list C8:8000-C8:9000 --callers    with the places that name each label
    python tools/game/mapscripts.py maps [10-20]                 the maps with their names and the scripts of their lists
    python tools/game/mapscripts.py who 34B [..]                 the actor list of a map: who stands where, and under which condition
    python tools/game/mapscripts.py flags 21 [22 ..]             every place in the game that sets, clears or tests a story flag; without number all
    python tools/game/mapscripts.py map 21 [22 ..]               every place that goes to a map or tests its number
    python tools/game/mapscripts.py looks C9:B57F [C9:8000-C9:A000]   the graphics of the actors and every other script that wears them

Addresses are those of the database (C8:8000); a range is `start-end`, end not included. Numbers are hexadecimal.

A script is followed from its header through branches, calls, COP parameters and stored script addresses, up to the start of another
script of a list or code of an engine module. What two or three scripts share is counted for each of them; what more share is named
behind `via` and not counted.
Columns of `table`: address, bytes, name; maps with their names, place and param; t texts; ? flags tested; + flags set; - flags cleared;
give / take items; go = map changes; new = actors and tasks it starts that lie outside of it.

The code comes from the code map of the database, the services from docs/cop-services.md, the texts from the ROM. The output holds
dialogue: keep it under build/.
"""
import argparse
import bisect
import collections
import glob
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "formats", "text"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actors                                       # noqa: E402
import textstream                                   # noqa: E402
from actors import MAPS, NAME_END, R, off, w16, w24  # noqa: E402
from snesdis.c816 import OPS as C816, oplen         # noqa: E402

DB = os.path.join(ROOT, "db")
OPS = {n: (v[0].lower(),) + tuple(v[1:]) for n, v in (C816.items() if isinstance(C816, dict) else enumerate(C816))}
MENUS = 0x12C407
SPEAKERS = 0x12C5CD
BRANCH = {"bpl", "bmi", "bvc", "bvs", "bcc", "bcs", "bne", "beq"}
END = {"rts", "rtl", "rti", "jmp", "jml", "bra", "brl", "brk", "stp"}
ENGINE = {"system", "scene", "screen", "sound", "text", "menu", "battle", "world", "player"}


def place(text):
    b, a = text.replace("$", "").split(":")
    return (int(b, 16) & 0x3F) << 16 | int(a, 16)


def span(text):
    a, b = text.split("-")
    return place(a), place(b)


def name(o):
    return "%02X:%04X" % (0xC0 + (o >> 16), o & 0xFFFF)


def lines(pattern):
    for path in sorted(glob.glob(os.path.join(DB, pattern), recursive=True)):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.split("#")[0].split() if not path.endswith("consts.txt") else line.split()
                if line and not line[0].startswith("#"):
                    yield path, line


# ---------------------------------------------------------------- what the database knows

class Book:
    def __init__(self):
        self.labels, self.kind, self.ram, self.code = {}, {}, {}, []
        self.args, self.tables, self.stored = {}, {}, {}
        for _p, f in lines("modules/*/labels.txt"):
            if len(f) > 2:
                self.labels[place(f[0])] = f[2]
                self.kind[place(f[0])] = f[1]
        for _p, f in lines("**/ram.txt"):
            if re.match(r"(7E|7F|00):", f[0]) and "scope=" not in " ".join(f) and " in=" not in " ".join(f):
                a = int(f[0][:2], 16) << 16 | int(f[0][3:], 16)
                self.ram.setdefault(a if a >= 0x7E0000 else a | 0x7E0000, f[2])
        self.fields = {}
        with open(os.path.join(DB, "global", "structs.txt"), encoding="utf-8") as f:
            struct = None
            for line in f:
                m = re.match(r"struct (\w+)", line)
                if m:
                    struct = m.group(1)
                m = re.match(r"\s+\$([0-9A-F]+) \d \s*(\w+)(.*)", line)
                if m and struct and "view=" not in m.group(3).split("#")[0]:
                    self.fields.setdefault(struct, {})[int(m.group(1), 16)] = m.group(2)
        self.module = []
        for _p, f in lines("modules.txt"):
            if len(f) > 2 and "-" in f[0]:
                a, b = f[0].split("-")
                self.module.append((place(a), f[1]))
        self.module.sort()
        self.read_code()
        self.read_cops()

    def module_of(self, o):
        return self.module[bisect.bisect_right(self.module, (o, "~")) - 1][1]

    def read_code(self):
        for _p, f in lines("modules/*/code.txt"):
            if f[0] == "code":
                a, b = f[1].split("-")
                b = place(b)
                self.code.append((place(a), b if b & 0xFFFF or not b else b, f[2] == "m8", f[3] == "x8"))
            elif f[0] == "copargs":
                rest = " ".join(f[3:])
                refs = []
                for m in re.finditer(r"(code|ptr)(16|24)=([\d,]+)", rest):
                    refs += [(int(n), m.group(1), int(m.group(2))) for n in m.group(3).split(",")]
                self.args[place(f[1])] = (int(f[2][1:]), refs, "end" in f[3:])
            elif f[0] == "immptr":
                self.stored[place(f[1])] = place(f[2])
        for _p, f in lines("**/trace.txt"):
            if f[0] == "codetable" and "ptr24" not in f:
                a = place(re.split("[ -]", f[1])[0])
                n = int(f[2][1:]) if f[2][0] == "+" else place(f[1].split("-")[1]) - a
                self.tables[a] = [a & 0x3F0000 | w16(a + i) for i in range(0, n, 2)]
        self.op = {}
        for a, b, m, x in self.code:
            o = a
            end = b if b > a else (a | 0xFFFF) + 1
            while o < end:
                n = oplen(R[o], m, x)
                self.op[o] = (n, m, x)
                if R[o] in (0xC2, 0xE2):                # REP, SEP: the map gives the widths at the start of a range
                    m = R[o] == 0xE2 if R[o + 1] & 0x20 else m
                    x = R[o] == 0xE2 if R[o + 1] & 0x10 else x
                o += n
        for _p, f in lines("**/trace.txt"):
            if f[0] == "ptrimm" and re.match(r"bank=\w\w$", f[2]):
                a = place(f[1])
                to = (int(f[2][5:], 16) & 0x3F) << 16 | (w16(a + 1) + (f[-1] == "minus1")) & 0xFFFF
                if a in self.op and self.op[a][0] == 3 and to in self.op:
                    self.stored.setdefault(a, to)
        self.order = sorted(self.op)

    def read_cops(self):
        self.cop = {}
        with open(os.path.join(ROOT, "docs", "cop-services.md"), encoding="utf-8") as f:
            for line in f:
                m = re.match(r"\| \$(\w\w) \| `COP_(\w+)` \| ([^|]*)\|", line)
                if m:
                    par = re.findall(r"([bwl]) ([\w ]*\w)(\.\.)?", m.group(3).split("[")[0])
                    self.cop[int(m.group(1), 16)] = (m.group(2), par, "[" in m.group(3))

    def label(self, o):
        return self.labels.get(o) or name(o)


# ---------------------------------------------------------------- the lists of the maps

Entry = collections.namedtuple("Entry", "map kind x y param script cond gfx breaks", defaults=(0, 0))


def map_entries():
    """All entries of all maps, with the conditions that lead to them, and the name of each map."""
    out, names = [], {}
    for bank in (0x82, 0x83):
        base = off(bank << 16 | 0x8000)
        for m in range(MAPS):
            v = w16(base + 2 * m)
            if not v:
                continue
            todo, seen, found, gfx = [((base & 0x3F0000 | v) + 2, ())], set(), {}, 0
            while todo:
                o, cond = todo.pop()
                while (o, cond) not in seen:
                    seen.add((o, cond))
                    k, entry, size = R[o], None, 0
                    if k == 0xFF:
                        if m not in names or not names[m]:
                            names[m] = text_of(o + 1, "sprite", 60).strip() if R[o + 1] != NAME_END else ""
                        break
                    if k == 0xFC:
                        size = 1
                    elif k in (0xFE, 0xFB):
                        size, entry = 5, ("helper" if k == 0xFE else "task", None, None, R[o + 1], w24(o + 2))
                    elif k == 0xFD:
                        size, entry = 7, ("helper", R[o + 1], R[o + 2], R[o + 3], w24(o + 4))
                    elif k == 0xF0:
                        size = 7
                    elif k == 0xFA:
                        q, words = o + 1, []
                        while True:
                            w = w16(q)
                            words.append(w)
                            q += 2
                            if w & 0x8000 or not w & 0xF800:
                                break
                        way = expression(words)
                        todo.append((o & 0x3F0000 | w16(q), cond + ((way, True),)))
                        cond += ((way, False),)
                        size = q + 2 - o
                    else:
                        size, entry = 16 if R[o + 3] & 0xC0 == 0xC0 else 10, ("actor", R[o + 1], R[o + 2], R[o + 3], w24(o + 4))
                        gfx = w24(o + 7) or gfx                           # 0: those of the entry before
                    if entry:
                        found.setdefault(o, (entry, gfx if entry[0] == "actor" else 0, w24(o + 10) if size == 16 else 0, set()))[3].add(cond)
                    o += size
            for o, (entry, g, breaks, conds) in sorted(found.items()):
                out.append(Entry(m, *entry, joined(conds), g, breaks))
    return out, names


def joined(conds):
    """The ways to an entry as text; a condition both of whose sides lead to the entry is none."""
    again = True
    while again:
        again = False
        for c in sorted(conds):
            for n, (words, yes) in enumerate(c):
                other = c[:n] + ((words, not yes),) + c[n + 1:]
                if other in conds:
                    conds = conds - {c, other} | {c[:n] + c[n + 1:]}
                    again = True
                    break
            if again:
                break
    return " or ".join(" and ".join(w if yes else opposite(w) for w, yes in c) for c in sorted(conds))


def opposite(words):
    return words[1:].removeprefix("(").removesuffix(")") if words[0] == "!" else "!" + (words if words.isalnum() else "(" + words + ")")


def expression(words):
    out = ""
    for w in words:
        out += "%03X" % (w & 0xFFF)
        if w & 0x4000:
            out += "|"
        elif w & 0x2000:
            out += "&"
        elif w & 0x1000:
            out += "^"
        else:
            return ("!(" + out + ")" if len(words) > 1 else "!" + out) if w & 0x8000 else out
    return out


# ---------------------------------------------------------------- texts

def speaker(n):
    """The name that entry n of SpeakerNames shows; an address in RAM is a name that the player gave."""
    at = w16(SPEAKERS + 2 * n)
    if at < 0x8000:
        return {0x610: "ARK"}.get(at, "NAME_%04X" % at)
    return text_of(0x120000 | at, "window", 30)


def text_of(o, kind, limit, depth=0):
    """Readable text: control codes that change nothing in the meaning are left out."""
    try:
        items, _end = textstream.parse(R, o, kind)
    except Exception as e:
        return "<unreadable: %s>" % e
    codes, out = textstream.CODES[kind], []
    for _o, c, par in items:
        if len("".join(out)) > limit:
            out.append("..")
            break
        if c < 0x80:
            out.append(textstream.CHARS.get(c, chr(c)))
            continue
        what = codes.get(c, ("%02X" % c, ""))[0]
        if what in ("line", "clear"):
            out.append(" ")
        elif what == "page":
            out.append(" / ")
        elif what in ("word1", "word2"):
            table = 0x12C793 if what == "word1" else 0x12D2BB
            out.append(text_of(0x120000 | w16(table + 2 * par[0]), "window", 40, depth))
        elif what == "speaker":
            out.append(speaker(par[0]))
        elif what in ("jump", "call") and depth < 4:
            to = par[0] | par[1] << 8 | ((par[2] & 0x3F) << 16 if what == "call" else o & 0x3F0000)
            if not to & 0x8000:
                out.append("NAME")          # a name in RAM
                continue
            out.append(text_of(to, kind, limit, depth + 1))
        elif what in ("number", "bcd", "pick", "add", "count"):
            out.append("<%s %s>" % (what, " ".join("%X" % p for p in par)))
        elif what == "close":
            out.append("<close>")
    return re.sub(r"  +", " ", "".join(out))


# ---------------------------------------------------------------- one instruction in short form

class Reader:
    def __init__(self, limit=240, callers=False):
        self.b = Book()
        self.limit = limit
        self.entries, self.names = map_entries()
        self.by_script = collections.defaultdict(list)
        for e in self.entries:
            self.by_script[off(e.script)].append(e)
        self.head = {off(a): h for a, h in actors.parse().scripts.items()}
        self.starts = {o + h: o for o, h in self.head.items()}
        self.items = self.item_names()
        self._shared = self._callers = None
        self.with_callers = callers

    def item_names(self):
        out = {}
        try:
            for n in range(1, 0xC0):
                out[n] = text_of(0x120000 | w16(0x1281A4 + 2 * n), "window", 30).strip()
        except Exception:
            pass
        return out

    def ref(self, o):
        o = self.starts.get(o, o)
        return self.b.labels.get(o) or ("%s" % name(o))

    def cop(self, o):
        """(text, [code targets], ends, facts) of the COP at o; facts: (kind, value)"""
        n = R[o + 1]
        size, refs, ends = self.b.args.get(o, (0, [], False))
        what, par, _more = self.b.cop.get(n, ("COP_%02X" % n, [], False))
        q, end = o + 2, o + 2 + size
        here = o & 0x3F0000
        code = [here | w16(q + p) if s == 16 else off(w24(q + p)) for p, k, s in refs if k == "code"]
        facts, out = [], []
        if n in (0x39, 0x3A):                       # there: goes on behind COP_ANIM_WAIT, COP_OCCUPY_CELLS and the way back
            code.append(q + 3 + (10 if R[q] & 0x80 else 6))
        if n in (0x09, 0x47):
            words = []
            while True:
                w = w16(q)
                words.append(w)
                facts.append(("test", w & 0xFFF))
                q += 2
                if not w & 0x7000:
                    break
            out.append(expression(words))
            if q < end:
                out.append(self.ref(here | w16(q)))
            return "%s(%s)" % (what, ", ".join(out)), code, ends, facts
        if n == 0x1A:
            table = here | w16(q + 1)
            to = self.b.tables.get(table, [])
            return "CHOICE(%02X: %s)" % (R[q], ", ".join(name(t)[3:] for t in to)), to, True, facts
        if n == 0x22:
            first, last = R[q], R[q + 1]
            to = [here | w16(q + 2 + 2 * i) for i in range(last - first + 1)]
            return "SWITCH_PARAM(%X..%X: %s)" % (first, last, ", ".join(name(t)[3:] for t in to)), to + [q + 2 + 2 * len(to)], ends, facts
        for kind, field, _dots in par:
            if q >= end:
                break
            s = {"b": 1, "w": 2, "l": 3}[kind]
            v = int.from_bytes(R[q:q + s], "little")
            hit = [k for p, k, _s in refs if o + 2 + p == q]
            if field == "flag":
                if n == 0x07:
                    facts.append(("set" if v & 0x8000 else "clear", v & 0xFFF))
                    out.append(("+" if v & 0x8000 else "-") + "%03X" % (v & 0xFFF))
                elif n == 0x05:
                    facts.append(("test", v & 0xFFF))
                    out.append(("!" if v & 0x8000 else "") + "%03X" % (v & 0xFFF))
                else:
                    if v != 0xFFFF:                                       # none
                        facts.append(("test", v & 0xFFF))
                    out.append(("" if v & 0x8000 else "!") + "%03X" % (v & 0xFFF))
            elif n == 0x74 and field == "action" and v < 0x8000:
                facts.append(("set", v & 0xFFF))
                out.append("+%03X" % v)
            elif field == "item":
                facts.append(({0x54: "give", 0x60: "give", 0x55: "take"}.get(n, "has"), v))
                out.append("%02X %s" % (v, self.items.get(v, "")))
            elif field in ("map", "map2"):
                facts.append(({0x14: "go"}.get(n, "map"), v & 0x7FFF))
                out.append("%s%03X" % ("not " if v & 0x8000 else "", v & 0x7FFF))
            elif field == "mask":
                out.append("$%04X" % v)
            elif hit and hit[0] == "code":
                to = here | v if s == 2 else off(v)
                out.append(self.ref(to) if s == 3 or to in self.starts else name(to)[3:])
            elif field in ("text",):
                bank = (R[o + 2] & 0x3F) << 16 if n in (0x1C, 0x1E, 0x6C) else here
                facts.append(("text", (bank | v, "window" if n < 0x60 else "sprite")))
                out.append(name(bank | v))
            elif field in ("bcd",) or n in (0x5C, 0x5D, 0x5E) and s == 3:
                out.append("%X" % v)
            else:
                top = 1 << (8 * s - 1)
                signed = field[0] == "d" or field == "straight" or s == 2 and v > 0xFC00
                out.append(str(v - 2 * top if signed and v >= top else v) if v < 1000 or signed else "$%X" % v)
            q += s
        if q < end:
            out.append("raw " + R[q:end].hex())
        return "%s(%s)" % (what, ", ".join(out)) if out else what, code, ends, facts

    def operand(self, o):
        n, m, x = self.b.op[o]
        op, mode = OPS[R[o]][0], OPS[R[o]][1]
        v = int.from_bytes(R[o + 1:o + n], "little")
        text = str(mode)
        bank = o & 0x3F0000
        if n == 1:
            return ""
        if R[o] in (0x10, 0x30, 0x50, 0x70, 0x80, 0x90, 0xB0, 0xD0, 0xF0):
            return name(bank | (o + 2 + (v ^ 0x80) - 0x80) & 0xFFFF)[3:]
        if R[o] == 0x82:
            return name(bank | (o + 3 + (v ^ 0x8000) - 0x8000) & 0xFFFF)[3:]
        if R[o] in (0x20, 0x4C):
            return self.ref(bank | v) if R[o] == 0x20 else name(bank | v)[3:]
        if R[o] in (0x22, 0x5C):
            return self.ref(off(v))
        if op in ("sep", "rep"):
            return "#$%02X" % v
        if o in self.b.stored:
            return "#=" + self.ref(self.b.stored[o])
        if R[o] & 0x1F == 0x09 or R[o] in (0xA0, 0xA2, 0xC0, 0xE0):
            return "#$%X" % v
        ix = ",x" if R[o] in (0xBC, 0x3C) or R[o] & 0x1F in (0x1D, 0x1E, 0x1F, 0x15, 0x16) and R[o] not in (0xBE, 0xB6, 0x96) else \
             ",y" if R[o] & 0x1F == 0x19 or R[o] in (0xBE, 0xB6, 0x96) else ""
        f = self.b.fields
        if n == 4:
            if ix and v & 0xFFFFC0 in (0x7F0000, 0x7F1000, 0x7F2000):
                s = {0: "ActorMotion", 1: "ActorHooks", 2: "ActorWork"}[v >> 12 & 3]
                return ["m.", "h.", "w."][v >> 12 & 3] + f[s].get(v & 0x3F, "%02X" % (v & 0x3F)) + ("" if ix == ",x" else ix)
            return (self.b.ram.get(v, self.b.labels.get(off(v)) if v & 0x7FFFFF >= 0x408000 or v >> 16 not in (0x7E, 0x7F) else None) or "$%06X" % v) + ix
        if n == 3:
            if ix and v < 0x40:
                return "." + f["Actor"].get(v, "%02X" % v) + ("" if ix == ",x" else ix)
            return (self.b.ram.get(0x7E0000 | v) or "$%04X" % v) + ix
        return (self.b.ram.get(0x7E0000 | v) or "$%02X" % v) + ix if "[" not in text else "[$%02X]" % v

    def one(self, o):
        """(text, next offsets, facts, falls through, length)"""
        n, m, x = self.b.op[o]
        op = OPS[R[o]][0]
        if op == "cop":
            text, code, ends, facts = self.cop(o)
            size = self.b.args.get(o, (0,))[0]
            return text, code, facts, not ends, 2 + size
        arg = self.operand(o)
        to, facts = [], []
        v = int.from_bytes(R[o + 1:o + n], "little")
        bank = o & 0x3F0000
        if op in BRANCH or op == "bra":
            to = [bank | (o + 2 + (v ^ 0x80) - 0x80) & 0xFFFF]
        elif op == "brl":
            to = [bank | (o + 3 + (v ^ 0x8000) - 0x8000) & 0xFFFF]
        elif R[o] in (0x20, 0x4C):
            to = [bank | v]
        elif R[o] in (0x22, 0x5C):
            to = [off(v)]
        elif o in self.b.stored:
            to = [self.b.stored[o]]
        elif R[o] in (0x7C, 0xFC):
            to = self.b.tables.get(bank | v, [])
        return (op + (" " + arg if arg else "")), to, facts, op not in END, n

    # ------------------------------------------------------------ whole scripts

    def shared(self):
        """Parts that more than three scripts of the lists reach: the table names them but does not count what they do."""
        if self._shared is None:
            n = collections.Counter()
            for start in self.starts:
                n.update(self.follow(start)[0])
            self._shared = {o for o, k in n.items() if k > 3}
        return self._shared

    def follow(self, start):
        """All instructions of the script whose code starts at `start`, and the starts of other code that it names."""
        seen, out, todo = set(), set(), [start]
        while todo:
            o = todo.pop()
            while o in self.b.op and o not in seen:
                if o != start and (o in self.starts or self.b.module_of(o) in ENGINE):
                    out.add(o)
                    break
                seen.add(o)
                _t, to, _f, falls, n = self.one(o)
                todo += to
                if not falls:
                    break
                o += n
        return seen, out

    def row(self, head):
        seen, out = self.follow(head + self.head[head])
        facts = collections.defaultdict(list)
        size, via = 0, set()
        common = self.shared()
        for o in sorted(seen):
            if o in common:
                continue
            _t, to, f, _falls, n = self.one(o)
            via.update(t for t in to if t in common)
            size += n
            for kind, v in f:
                if v not in facts[kind]:
                    facts[kind].append(v)
        where = collections.OrderedDict()
        for e in self.by_script[head]:
            p = "%s%s" % ("" if e.x is None else "%d,%d" % (e.x, e.y), " p%X" % e.param if e.param else "")
            where.setdefault((e.map, self.names.get(e.map, "")), []).append(p + (" if " + e.cond if e.cond else ""))
        text = "%s %4d %-28s" % (name(head), size, self.b.labels.get(head, "") or self.b.labels.get(head + self.head[head], "-"))
        maps = list(where.items())
        text += " | " + "; ".join("%03X %s (%s)" % (m, n, " / ".join(p[:4])) for (m, n), p in maps[:5]) + (" +%d maps" % (len(maps) - 5) if len(maps) > 5 else "")
        for kind, sign in (("test", "?"), ("set", "+"), ("clear", "-")):
            if facts[kind]:
                text += " | " + " ".join(sign + "%03X" % v for v in sorted(facts[kind]))
        for kind in ("give", "take", "has"):
            if facts[kind]:
                text += " | %s %s" % (kind, ", ".join("%02X %s" % (v, self.items.get(v, "")) for v in facts[kind]))
        if facts["go"]:
            text += " | go " + " ".join("%03X" % v for v in facts["go"])
        if facts["text"]:
            text += " | t%d" % len(facts["text"])
        if via:
            text += " | via " + " ".join(self.ref(o) for o in sorted(via)[:4])
        new = [self.ref(o) for o in sorted(out) if o in self.starts]
        if new:
            text += " | new " + " ".join(new[:6])
        return text

    def callers(self, o):
        """Where the code names the address `o`: branches, calls, COP parameters, stored script addresses, tables."""
        if self._callers is None:
            self._callers = collections.defaultdict(list)
            for p in self.b.order:
                for t in self.one(p)[1]:
                    self._callers[t].append(p)
            for table, to in self.b.tables.items():
                for t in to:
                    self._callers[t].append(table)
        return self._callers.get(o, [])

    def listing(self, a, b, out):
        ops = self.b.order[bisect.bisect_left(self.b.order, a):bisect.bisect_left(self.b.order, b)]
        aims = set()
        self.said = set()
        for o in ops:
            _t, to, facts, _falls, _n = self.one(o)
            aims.update(to)
            self.said.update(v[0] for k, v in facts if k == "text")
        line, end = "", None

        def flush():
            nonlocal line
            if line:
                out.write(line + "\n")
            line = ""
        for o in ops:
            if o in self.starts:
                flush()
                h = self.starts[o]
                out.write("\n=== %s\n" % self.row(h))
                if self.head[h] == 5:
                    out.write("    anim %d flags %04X flags2 %04X\n" % (R[h], w16(h + 1), w16(h + 3)))
                else:
                    out.write("    header %s\n" % R[h:h + self.head[h]].hex())
            elif end is not None and o != end:
                flush()
                if o > end and end not in self.said:
                    out.write("    [%s..%s: %d bytes]\n" % (name(end), name(o), o - end))
            text, _to, facts, falls, n = self.one(o)
            if o in aims or o in self.b.labels or not line:
                flush()
                who = [name(p) for p in self.callers(o)] if self.with_callers and o in self.b.labels else []
                if who:
                    out.write("    <- %s%s\n" % (" ".join(who[:8]), " .. %d" % len(who) if len(who) > 8 else ""))
                line = "%s%s %s" % (name(o)[3:], ":" if o in aims else " ", ("<%s> " % self.b.labels[o]) if o in self.b.labels else "")
            line += text + "; "
            shown = [v for k, v in facts if k == "text"]
            if shown and self.limit:
                flush()
                for t, kind in shown:
                    out.write('         "%s"\n' % text_of(t, kind, self.limit).strip())
            elif len(line) > 150 or not falls:
                flush()
            end = o + n
        flush()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("table", "list", "maps", "who", "flags", "map", "looks"))
    ap.add_argument("where", nargs="*")
    ap.add_argument("--text", type=int, default=240, help="most characters of a text in `list`; 0 = none")
    ap.add_argument("--callers", action="store_true", help="`list`: the places that name each label")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    r = Reader(args.text, args.callers)
    if args.what == "table":
        for w in args.where:
            a, b = span(w)
            for h in sorted(r.head):
                if a <= h < b:
                    print(r.row(h))
    elif args.what == "list":
        for w in args.where:
            r.listing(*span(w), out=sys.stdout)
    elif args.what == "looks":
        wear = collections.defaultdict(lambda: collections.defaultdict(set))
        for e in r.entries:
            if e.gfx:
                wear[e.gfx][off(e.script)].add(e.map)
        for w in args.where:
            a, b = span(w) if "-" in w else (off(int(w.replace(":", ""), 16)), None)
            for g, scripts in sorted(wear.items()):
                if any(a <= h < b if b else h == a for h in scripts):
                    print("graphics %06X: %s" % (g, "; ".join("%s on %s" % (r.ref(h), ",".join("%03X" % m for m in sorted(ms)))
                                                               for h, ms in sorted(scripts.items()))))
    elif args.what == "maps":
        a, b = (int(x, 16) for x in args.where[0].split("-")) if args.where else (0, MAPS)
        lists = collections.defaultdict(list)
        for e in r.entries:
            lists[e.map].append(r.ref(off(e.script)))
        for m in sorted(lists):
            if a <= m <= b:
                print("%03X %-24s %s" % (m, r.names.get(m, ""), " ".join(collections.OrderedDict.fromkeys(lists[m]))))
    elif args.what == "who":
        for w in args.where:
            m = int(w, 16)
            print("map %03X %s" % (m, r.names.get(m, "")))
            for e in r.entries:
                if e.map == m:
                    at = "" if e.x is None else "%d,%d" % (e.x, e.y)
                    print("  %-6s %-7s p%02X %s %s%s%s" % (e.kind, at, e.param, name(off(e.script)),
                                                        r.b.label(off(e.script) + r.head[off(e.script)]),
                                                        ", breaks: " + r.ref(off(e.breaks)) if e.breaks else "",
                                                        "  if " + e.cond if e.cond else ""))
    else:
        kinds = ("set", "clear", "test") if args.what == "flags" else ("go", "map")
        starts = sorted(list(r.starts) + [o for o, k in r.b.kind.items() if k == "routine"])
        uses = collections.defaultdict(list)
        for o in r.b.order:
            if OPS[R[o]][0] == "cop":
                text, _to, facts, _falls, _n = r.one(o)
                for v in sorted({v for k, v in facts if k in kinds}):
                    s = starts[max(0, bisect.bisect_right(starts, o) - 1)]
                    maps = sorted({e.map for e in r.by_script.get(r.starts.get(s, s), [])})
                    uses[v].append("%s in %-32s %-14s %s" % (name(o), r.ref(s), ",".join("%03X" % m for m in maps[:3]), text))
        if args.what == "flags":
            for e in r.entries:
                for v in sorted({int(x, 16) for x in re.findall(r"\b[0-9A-F]{3}\b", e.cond)}):
                    uses[v].append("list of map %03X %s: %s if %s" % (e.map, r.names.get(e.map, ""), r.ref(off(e.script)), e.cond))
        for n in [int(w, 16) for w in args.where] or sorted(uses):
            print("%s %03X" % ("flag" if args.what == "flags" else "map", n))
            for u in uses[n]:
                print("  " + u)


if __name__ == "__main__":
    main()
