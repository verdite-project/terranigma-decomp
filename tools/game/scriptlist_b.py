"""The scripts that the actor lists of the maps start: place, texts, story flags, items, ways out.

    python tools/game/scriptlist_b.py list D0:8000-D0:C13D      one entry for each script with its header in the range
    python tools/game/scriptlist_b.py read D0:8000-D0:80A4      the code of the range in short form, services by name
    python tools/game/scriptlist_b.py flags [FLAG..]            who sets, clears and tests each story flag (whole ROM)
    python tools/game/scriptlist_b.py map 127 ..                the entries of the actor list of a map
    options: --text N   letters of a text that are printed (list 40, read 90)

`list` counts for a script what stands between its header and the next header, table or data that something else starts, so code that two
scripts share is counted with the first. Texts come from assets/text (made by `make setup`), parameters of the
services from the table in docs/cop-services.md.
"""
import argparse
import collections
import glob
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import actors                                       # noqa: E402
from actors import R, w16, w24, off, name           # noqa: E402
from snesdis import show                            # noqa: E402
from snesdis.c816 import canon                      # noqa: E402


def read_texts():
    out = {}
    for path in glob.glob(os.path.join(ROOT, "assets", "text", "*.txt")):
        at, lines = None, []
        for line in open(path, encoding="utf-8"):
            m = re.match(r"@([0-9A-F]{6}) ", line)
            if m or line.startswith("["):
                if at:
                    out[at] = lines
                at, lines = (int(m.group(1), 16) if m else None), []
            elif at and line.strip():
                lines.append(line.strip())
        if at:
            out[at] = lines
    return out


def short(lines, n):
    s = " ".join(lines)
    s = re.sub(r"<speaker ([0-9A-Fa-f$]+)>", r"{\1}", s)
    s = re.sub(r"<(jump|call|pick)[^>]*?([^ >]+)>", r"{\1 \2}", s)
    s = re.sub(r"<page>", " / ", s)
    s = re.sub(r"<[^>]*>", "", s)
    return re.sub(r"\s+", " ", s).strip()[:n]


def services():
    """{number: (name, [(size, what)], list first?)} from the documentation."""
    out = {}
    for line in open(os.path.join(ROOT, "docs", "cop-services.md"), encoding="utf-8"):
        m = re.match(r"\| \$([0-9A-F]{2}) \| `COP_(\w+)` \| (.*?) \| (.*?) \|", line)
        if m:
            args = [] if m.group(3) == "-" else [a.strip().split(" ", 1) for a in m.group(3).split(",")]
            out[int(m.group(1), 16)] = (m.group(2), args)
    return out


Entry = collections.namedtuple("Entry", "map name kind x y param script gfx attr cond breaks")


def entries(texts):
    """Every entry of every list, with the conditions ($FA) that skip it."""
    out = []
    for i in range(actors.MAPS):
        for bank in (2, 3):
            v = w16(bank << 16 | 0x8000 + 2 * i)
            if v:
                break
        else:
            continue
        found, title, seen = {}, "", set()
        todo = [((bank << 16 | v) + 2, ())]
        while todo:
            o, cond = todo.pop()
            while (o, cond) not in seen:
                seen.add((o, cond))
                k, entry, size = R[o], None, 0
                if k == 0xFF:
                    title = title or short(texts.get(0xC00000 + o + 1, []), 40)
                    break
                if k == 0xFC:
                    size = 1
                elif k in (0xFE, 0xFB):
                    size, entry = 5, ("helper" if k == 0xFE else "task", None, None, R[o + 1], w24(o + 2), 0, 0)
                elif k == 0xFD:
                    size, entry = 7, ("helper", R[o + 1], R[o + 2], R[o + 3], w24(o + 4), 0, 0)
                elif k == 0xF0:
                    size = 7
                elif k == 0xFA:
                    words, q = flag_list(o + 1)
                    todo.append((o & 0x3F0000 | w16(q), cond + ((words, "+"),)))
                    cond += ((words, "-"),)
                    size = q + 2 - o
                else:
                    more = R[o + 3] & 0xC0 == 0xC0
                    size = 16 if more else 10
                    entry = ("actor", R[o + 1], R[o + 2], R[o + 3], w24(o + 4), w24(o + 7), k)
                if entry:
                    found.setdefault(o, (entry, w24(o + 10) if k < 0xF0 and more else 0, set()))[2].add(cond)
                o += size
        for entry, breaks, conds in found.values():
            out.append(Entry(i, title, *entry, joined(conds), breaks))
    return out


def joined(conds):
    """The ways to an entry as text; a condition that both its sides lead to the entry is none."""
    again = True
    while again:
        again = False
        for c in sorted(conds):
            for n, (words, sign) in enumerate(c):
                other = c[:n] + ((words, "-" if sign == "+" else "+"),) + c[n + 1:]
                if other in conds:
                    conds = conds - {c, other} | {c[:n] + c[n + 1:]}
                    again = True
                    break
            if again:
                break
    return " or ".join("".join("%s(%s)" % (sign, words) for words, sign in c) for c in sorted(conds))


def flag_list(o):
    words = []
    while True:
        v = w16(o)
        o += 2
        join = {0x4000: " or ", 0x2000: " and ", 0x1000: " xor "}
        words.append("%03X" % (v & 0xFFF))
        for bit, t in join.items():
            if v & bit:
                words.append(t)
        if not v & 0x7000:
            return ("not(%s)" if v & 0x8000 else "%s") % "".join(words), o


class Reader:
    def __init__(self):
        self.db, self.prog, self.gen = show.load()
        self.texts = read_texts()
        self.cops = services()
        self.entries = entries(self.texts)
        self.by_script = collections.defaultdict(list)
        for e in self.entries:
            self.by_script[off(e.script)].append(e)
            if e.breaks:
                self.by_script[off(e.breaks)].append(e._replace(kind="break"))

    def label(self, o):
        lab = self.prog.labels.get(o)
        if lab:
            return re.sub(r"^(sub|loc|data)_..(....)$", r"\2", lab.name)
        return name(o) if o < 0x400000 else "%06X" % o

    def cop(self, o, n):
        """-> (text, end). What the parameters mean comes from the documentation; tables are read by the services that have them."""
        num, q, bank = R[o + 1], o + 2, o & 0x3F0000
        title, args = self.cops.get(num, ("%02X" % num, []))
        out = []
        for size, what in ((a[0], a[1] if len(a) > 1 else "") for a in args):
            if what.startswith("flag.."):
                t, q = flag_list(q)
                out.append(t)
            elif size == "b":
                out.append("%02X" % R[q])
                q += 1
            elif size == "l":
                v = w24(q)
                q += 3
                if what.split()[0] in ("bcd",):
                    out.append("$%06X" % v)
                else:
                    out.append(self.label(off(v)))
            elif size == "w" and what == "text":
                v = w16(q)
                q += 2
                b = R[q - 3] & 0x3F if "FAR" in title else bank >> 16
                out.append('"%s"' % short(self.texts.get(0xC00000 | b << 16 | v, ["?"]), n))
            elif size == "w" and what.startswith("table..."):
                k = R[o + 3] - R[o + 2] + 1
                out.append(" ".join(self.label(bank | w16(q + 2 * i)) for i in range(k)))
                q += 2 * k
            elif size == "w":
                v = w16(q)
                q += 2
                if "flag" in what:
                    out.append(("!%03X" if not v & 0x8000 else "%03X") % (v & 0xFFF) if v & 0x7000 == 0 else "%04X" % v)
                elif what in ("target", "code", "return", "down", "up", "left", "right") and v >= 0x8000:
                    out.append(self.label(bank | v))
                elif what == "table" and title == "CHOICE":
                    out.append("table " + self.label(bank | v))
                else:
                    out.append("%X" % v)
        return (title + "(%s)" % ",".join(out) if out else title), q

    def ranges(self, text):
        a, _, b = text.partition("-")
        s = off(int(a.replace(":", ""), 16))
        return s, (off(int(b.replace(":", ""), 16) - 1) + 1 if b else s + 0x100)

    def items(self, s, e, n):
        """(offset, text, COP number or None) of the instructions in the range."""
        o = s
        while o < e:
            if self.prog.kind[o] != 1:
                o += 1
                continue
            ins = self.prog.insn[o]
            if ins.op == 0x02:
                t, _q = self.cop(o, n)
                yield o, t, R[o + 1]
            else:
                yield o, re.sub(r"\b(sub|loc|data)_..(....)", r"\2", self.gen.insn_text(ins)), None
            o += ins.ln

    def read(self, s, e, n):
        line, last = [], None

        def flush():
            if line:
                print("  " + " ; ".join(line))
                line.clear()

        for o, t, _cop in self.items(s, e, n):
            for h in (3, 5):                    # header in front of the code
                if o - h in self.by_script and self.prog.kind[o - h] == 0:
                    flush()
                    self.head(o - h, h)
            lab = self.prog.labels.get(o)
            if lab or o in self.by_script:
                flush()
                callers = []
                if lab and lab.kind != "local":
                    callers = sorted({name(r) if r >> 16 != o >> 16 else "%04X" % (r & 0xFFFF) for r, _k in self.prog.refs.get(o, [])})
                if o in self.by_script:
                    self.head(o, 0)
                print("%04X%s:%s" % (o & 0xFFFF, "" if not lab or lab.auto else " " + lab.name,
                                     "  <- " + " ".join(callers[:6]) if callers else ""))
            line.append(t)
            if len(" ; ".join(line)) > 170:
                flush()
            last = o
        flush()

    def head(self, o, size):
        es = self.by_script[o]
        if size == 5:
            h = "anim %02X flags %04X %04X" % (R[o], w16(o + 1), w16(o + 3))
        elif size == 3:
            h = "task %04X" % w16(o + 1)
        else:
            h = "break script"
        print("\n== %s %s  %s" % (name(o), h, "; ".join(self.place(e) for e in es[:8]) + (" .. %d" % len(es) if len(es) > 8 else "")))

    @staticmethod
    def place(e):
        at = "" if e.x is None else " %02X,%02X" % (e.x, e.y)
        return "%03X '%s' %s%s p%02X%s%s" % (e.map, e.name, e.kind, at, e.param, " g%06X" % e.gfx if e.gfx else "",
                                             " " + e.cond if e.cond else "")

    def heads(self, s, e):
        return [o for o in sorted(self.by_script) if s <= o < e]

    def list(self, s, e, n):
        hs = self.heads(s, e)
        count = collections.Counter()
        for i, h in enumerate(hs):
            end = hs[i + 1] if i + 1 < len(hs) else e
            print("%s  %s" % (name(h), "; ".join(self.place(x) for x in self.by_script[h][:6])))
            sets, tests, gives, texts, goes = [], [], [], [], []
            for o, t, c in self.items(h, end, n):
                v = w16(o + 2)
                if c == 0x07:
                    sets.append("%s%03X" % ("" if v & 0x8000 else "-", v & 0xFFF))
                elif c in (0x05, 0x08, 0x48):
                    tests.append("%03X" % (v & 0xFFF))
                elif c in (0x09, 0x47):
                    tests.append(flag_list(o + 2)[0])
                elif c in (0x54, 0x55, 0x57, 0x58, 0x60):
                    gives.append(t)
                elif c == 0x14:
                    goes.append("%03X" % v)
                elif c in (0x1B, 0x1C, 0x1D, 0x1E, 0x6B, 0x6C):
                    texts.append(t.split("(", 1)[1][:-1])
            for what, vals in (("sets", sets), ("tests", tests), ("items", gives), ("to map", goes), ("text", texts)):
                if vals:
                    count[what] += len(vals)
                    print("    %-7s %s" % (what, ", ".join(dict.fromkeys(vals))))
        print("%d scripts; %s" % (len(hs), ", ".join("%d %s" % (v, k) for k, v in count.items())))

    def flags(self, wanted):
        uses = collections.defaultdict(list)
        for o in self.prog.insn_offs:
            if self.prog.insn[o].op != 2 or o >= 0x400000:
                continue
            c, v = R[o + 1], w16(o + 2)
            if c == 0x07:
                uses[v & 0xFFF].append((o, "sets" if v & 0x8000 else "clears"))
            elif c in (0x05, 0x08, 0x48, 0x75):
                uses[v & 0xFFF].append((o, "tests"))
            elif c in (0x09, 0x47):
                for f in re.findall(r"[0-9A-F]{3}", flag_list(o + 2)[0]):
                    uses[int(f, 16)].append((o, "tests"))
            elif c == 0x74 and w16(o + 3) < 0x8000:
                uses[w16(o + 3) & 0xFFF].append((o, "sets by spell"))
        for e in self.entries:
            for f in re.findall(r"[0-9A-F]{3}", e.cond):
                uses[int(f, 16)].append((e.map, "map list"))
        for f in wanted or sorted(uses):
            kinds = collections.defaultdict(list)
            for o, k in uses[f]:
                t = "%03X" % o if k == "map list" else name(o)
                if t not in kinds[k]:
                    kinds[k].append(t)
            print("%03X  %s" % (f, "; ".join("%s %s" % (k, " ".join(v)) for k, v in sorted(kinds.items()))))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("list", "read", "flags", "map"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--text", type=int)
    a = ap.parse_args()
    r = Reader()
    if a.what == "flags":
        r.flags([int(x, 16) for x in a.args])
    elif a.what == "map":
        for m in a.args:
            for e in r.entries:
                if e.map == int(m, 16):
                    print("%s  script %s" % (r.place(e), r.label(off(e.script) + (3 if e.kind == "task" else 5))))
    else:
        for x in a.args:
            getattr(r, a.what)(*r.ranges(x), a.text or (40 if a.what == "list" else 90))
    return 0


if __name__ == "__main__":
    sys.exit(main())
