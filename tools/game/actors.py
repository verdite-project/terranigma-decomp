"""The actor lists of the maps: which scripts, graphics and tasks a map starts with.

    python tools/game/actors.py            print what the ROM holds (counts, and every script address with --scripts)
    python tools/game/actors.py --write    write db/actors/trace.txt: the seeds and pointer fields of all of it
    python tools/game/actors.py --check    exit status 1 when that file is not what the ROM gives

The loader is 80:F3F1; docs/actors-spawn.md describes the records. In short: $0480 (number of the map, times 2)
is an index into the tables of words at 82:8000 and 83:8000, both $456 entries long; one of the two is 0. The
word leads to a two-byte header, then records up to $FF, then the name of the map up to $D4. The tables are
followed by the first list without a gap, and the lists fill both blocks without a gap; `parse` stops when they
do not. That is what the lengths rest on.
"""
import argparse
import collections
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(ROOT, "db", "actors", "trace.txt")
MAPS = 0x456
NAME_END = 0xD4


def rom():
    with open(os.path.join(ROOT, "baserom.sfc"), "rb") as f:
        return f.read()


R = rom()


def w16(o):
    return R[o] | R[o + 1] << 8


def w24(o):
    return w16(o) | R[o + 2] << 16


def off(a):
    """File offset of an address in a ROM bank or a mirror of one."""
    return (a & 0x3F0000) | a & 0xFFFF


def name(o):
    """Canonical address of a file offset."""
    return "%02X:%04X" % (0xC0 + (o >> 16), o & 0xFFFF)


class Lists:
    def __init__(self):
        self.fields = {}                    # offset -> (size, bank or None, what)
        self.scripts = {}                   # address of the header -> header size (5 actor, 3 task, 0 no header)
        self.users = collections.defaultdict(list)     # script address -> [record offset]
        self.graphics = {}                  # address of a graphics set -> its first record
        self.units = []                     # (start, end) that must stay in one piece
        self.kinds = collections.Counter()
        self.blocks = []

    def script(self, at, header, record):
        a = w24(at)
        self.fields[at] = (3, None, "script")
        if a == 0:                          # only seen in the field for a second script: none
            del self.fields[at]
            return
        if self.scripts.setdefault(a, header) != header:
            raise SystemExit("actors: %06X is used with two kinds of header" % a)
        self.users[a].append(record)

    def records(self, start, seen, pieces):
        """The list with its header at `start` and those it goes on with, which have none; adds (start, end of the
        name behind the $FF) to pieces."""
        todo = [(start, start + 2)]
        while todo:
            first, o = todo.pop()
            while o not in seen:
                seen.add(o)
                start, k = o, R[o]
                if k == 0xFF:
                    while R[o] != NAME_END:
                        o += 1
                    pieces.append((first, o + 1))
                    break
                if k == 0xFC:               # the next record goes in front of the hero in the chain
                    self.kinds["FC"] += 1
                    o += 1
                    k = R[o]
                if k == 0xFE:               # script without a place
                    self.script(o + 2, 5, start)
                    n = 5
                elif k == 0xFD:             # script with a place, without graphics
                    self.script(o + 4, 5, start)
                    n = 7
                elif k == 0xFB:             # task
                    self.script(o + 2, 3, start)
                    n = 5
                elif k == 0xF0:             # turned background: picture of its own
                    self.fields[o + 4] = (3, None, "background")
                    n = 7
                elif k == 0xFA:             # condition on event flags, then where the list goes on when it holds
                    q = o + 1
                    while True:
                        v = w16(q)
                        q += 2
                        if v & 0x8000 or not v & 0xF800:
                            break
                    self.fields[q] = (2, 0x80 | o >> 16, "list")
                    to = o & 0x3F0000 | w16(q)
                    todo.append((to, to))
                    n = q + 2 - o
                elif k & ~0xC1:
                    raise SystemExit("actors: record %02X at %s is of no known kind" % (k, name(o)))
                else:                       # actor with a place and graphics
                    self.script(o + 4, 5, start)
                    g = w24(o + 7)
                    if g:
                        self.fields[o + 7] = (3, None, "graphics")
                        self.graphics.setdefault(g, start)
                    n = 10
                    if R[o + 3] & 0xC0 == 0xC0:
                        self.script(o + 10, 0, start)       # its script when it is already dealt with
                        n = 16
                    k = 0
                self.kinds["%02X" % k] += 1
                o += n
            else:
                if o != first:
                    pieces.append((first, o))       # runs into records that are known

    def graphics_set(self, a, picked):
        """The parts 80:FA65, FB5A, FBE4 and FCD2 load, in this order; returns the end."""
        def data(at):
            self.fields[at] = (3, None, "packed")

        o = off(a)
        if w16(o) == 0xFFFF:
            o += 2
            pose = None
        else:
            data(o)                         # sprite pieces
            pose = R[o + 3] >> 4 & 7
            o += 5
        if pose != 2:                       # 80:FB5A does nothing for this destination
            if w16(o) == 0xFFFF:
                o += 2
            else:
                data(o)                     # paths
                o += 3
        if w16(o) == 0xFFFF:                # palette
            o += 2
        else:
            if R[o] & 0x80:
                picked["palette"].add(R[o] & 0x3F)
                o += 1
            else:
                data(o + 1)
                o += 4
            o += 3
        if w16(o) == 0xFFFF:                # tiles
            o += 2
        elif R[o + 2] & 0x80:
            picked["tiles"].add(R[o + 3])
            o += 4
        else:
            data(o + 3)
            o += 6
        return o


def parse():
    L = Lists()
    for b in (0x82, 0x83):
        base = off(b << 16 | 0x8000)
        starts = set()
        for i in range(MAPS):
            v = w16(base + 2 * i)
            if v:
                starts.add(base & 0x3F0000 | v)
                L.fields[base + 2 * i] = (2, b, "map")
            if bool(v) and bool(w16(off((b ^ 1) << 16 | 0x8000) + 2 * i)):
                raise SystemExit("actors: map %X has two lists" % i)
        starts = sorted(starts)
        if starts[0] != base + 2 * MAPS:
            raise SystemExit("actors: table %02X:8000 does not end at its first list" % b)
        seen, pieces = set(), []
        for s in starts:
            L.records(s, seen, pieces)
        e = starts[0]
        for s, end in sorted(pieces):
            while e < s and R[e] == NAME_END:           # four names end twice
                e += 1
            if s > e:
                raise SystemExit("actors: nothing is known of %s-%s" % (name(e), name(s)))
            if s < e:
                L.units[-1] = (L.units[-1][0], max(end, e))
            else:
                L.units.append((s, end))
            e = max(e, end)
        L.blocks.append((base, e))
    return L


def graphics(L):
    picked = {"palette": set(), "tiles": set()}
    ends = {}
    for a in sorted(L.graphics):
        if a >> 16 and a >> 16 < 0x90:      # 80:F5CB: from bank $90 on it is a finished picture, not a set
            ends[a] = L.graphics_set(a, picked)
    # The sets lie one behind the other from the end of the lists on. Between two that a list names there are
    # others; they have the same form, and the last of them ends where the next known one starts.
    known = sorted(ends.items())
    for (_a, e), (b, _e) in zip(known, known[1:]):
        o = e
        while o < off(b) and off(b) >> 16 == o >> 16:
            if off(b) - o == 2 and w16(o) == 0xFFFF:
                break
            at = 0x800000 | o
            ends[at] = o = L.graphics_set(at, picked)
        else:
            if o >> 16 == off(b) >> 16 and o != off(b):
                raise SystemExit("actors: graphics sets do not fill %s-%s" % (name(e), name(off(b))))
    return picked, ends


def runs(fields):
    """[(offset, size, bank, what)] -> lines, with stride= where fields repeat at one distance."""
    todo = sorted((k,) + v for k, v in fields.items())
    out, i = [], 0
    while i < len(todo):
        o, size, bank, what = todo[i]
        n = 1
        if i + 1 < len(todo):
            step = todo[i + 1][0] - o
            while i + n < len(todo) and todo[i + n] == (o + n * step, size, bank, what):
                n += 1
        if n < 3:
            n, tail = 1, ""
        else:
            tail = " stride=%d count=%d" % (step, n)
        out.append("ptrfield %s ptr%d%s%s   # %s" % (
            name(o), size * 8, " bank=%02X" % bank if bank is not None else "", tail, what))
        i += n
    return out


def text(L, sets):
    out = ["# Written by `python tools/game/actors.py --write` from the lists of actors at 82:8000 and 83:8000.",
           "# Do not edit; docs/actors-spawn.md says what the records are.",
           "# A list is read from its start to the end of the map's name: one piece each."]
    out += ["unit %s-%s" % (name(s), name(e)) for s, e in L.units]
    out += ["", "# The scripts: a header of 5 bytes (task: 3) that the loader takes, then the code."]
    for a, h in sorted(L.scripts.items()):
        out.append("seed %02X:%04X m16 x16 t1   # by %s" % (a >> 16, (a & 0xFFFF) + h, name(L.users[a][0])))
        if h:
            out.append("unit %s-%s" % (name(off(a)), name(off(a) + h + 1)))
    out += ["", "# Addresses in the tables, the lists and the graphics sets."]
    out += runs(L.fields)
    out += ["", "# A graphics set is read from start to end."]
    out += ["unit %s-%s" % (name(off(a)), name(e)) for a, e in sorted(sets.items())]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--scripts", action="store_true")
    a = ap.parse_args()
    L = parse()
    picked, sets = graphics(L)
    t = text(L, sets)
    if a.write:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8", newline="\n") as f:
            f.write(t)
    if a.check:
        old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        print("actors: db/actors/trace.txt %s" % ("is current" if old == t else "is NOT what the ROM gives"))
        return old != t
    if a.scripts:
        for s, h in sorted(L.scripts.items()):
            print("%06X  header %d  %d record(s)" % (s, h, len(L.users[s])))
    print("actors: %d lists for %d maps, %s; %s" % (len(L.units), MAPS, ", ".join(
        "%s-%s" % (name(s), name(e)) for s, e in L.blocks), ", ".join("%s: %d" % kv for kv in sorted(L.kinds.items()))))
    print("actors: %d scripts, %d graphics sets; palettes by number: %d (highest %d), tiles by number: highest %d" % (
        len(L.scripts), len(sets), len(picked["palette"]), max(picked["palette"]), max(picked["tiles"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
