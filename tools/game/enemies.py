"""Which script belongs to which enemy: the actor lists of the maps, the graphics sets and the calls of COP_SET_STATS.

    python tools/game/enemies.py                 a line for each script of the module that a list starts: address, name, monster
                                                 numbers, graphics sets, parameters, maps
    python tools/game/enemies.py --bank D9       the same for the scripts of another bank (hex, canonical)
    python tools/game/enemies.py --maps          with the name of each map (read from the ROM)
    python tools/game/enemies.py --stats         every COP_SET_STATS in the code map: place, routine, monster
    python tools/game/enemies.py --files         monsters and maps of each source file of the module (the table of docs/enemies.md)

The monster number of an actor is the byte behind the address of the frames in its graphics set (docs/formats/stats.md); an entry
without a set has that of the entry before. A script can take another with COP_SET_STATS (its bit 7 keeps the life)."""
import argparse
import bisect
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)
import actors  # noqa: E402
import cops    # noqa: E402
from actors import R, name, off, w16, w24  # noqa: E402


class Use:
    def __init__(self):
        self.maps, self.monsters, self.sets, self.params = [], [], [], []
        self.helper = False                 # started without a picture of its own


def add(what, value):
    if value not in what:
        what.append(value)


def monster_of(g, last):
    if not g:
        return last
    if g >> 16 >= 0x90:
        return 0
    o = off(g)
    return R[o + 4] if w16(o) != 0xFFFF else last


def uses():
    """{script header: Use}, {map: name of the map as bytes}"""
    out, names = collections.defaultdict(Use), {}
    for m in range(actors.MAPS):
        for b in (0x82, 0x83):
            v = w16(off(b << 16 | 0x8000) + 2 * m)
            if not v:
                continue
            todo, seen = [(off(b << 16 | v) + 2, 0, 0)], set()
            while todo:
                o, last, picture = todo.pop()
                while o not in seen:
                    seen.add(o)
                    k = R[o]
                    if k == 0xFC:
                        o += 1
                        k = R[o]
                    if k == 0xFF:
                        names.setdefault(m, bytes(R[o + 1:R.index(actors.NAME_END, o)]))
                        break
                    if k == 0xFA:
                        o += 1
                        while True:
                            v = w16(o)
                            o += 2
                            if v & 0x8000 or not v & 0xF800:
                                break
                        todo.append((o & 0x3F0000 | w16(o), last, picture))
                        o += 2
                        continue
                    if k == 0xF0:
                        o += 7
                        continue
                    at, param, n = {0xFE: (o + 2, o + 1, 5), 0xFB: (o + 2, o + 1, 5), 0xFD: (o + 4, o + 3, 7)}.get(k, (o + 4, o + 3, 10))
                    u = out[off(w24(at)) + 0xC00000]
                    add(u.maps, m)
                    add(u.params, R[param])
                    if n == 10:
                        g = w24(o + 7)
                        last = monster_of(g, last)
                        picture = g or picture
                        if last:
                            add(u.monsters, last)
                        add(u.sets, picture)
                        if R[o + 3] & 0xC0 == 0xC0:
                            n = 16
                    else:
                        u.helper = True
                    o += n
    return out, names


def labels():
    """[(address, name)] of the routines and entries that have a name."""
    out = []
    folder = os.path.join(ROOT, "db", "modules")
    for mod in sorted(os.listdir(folder)):
        path = os.path.join(folder, mod, "labels.txt")
        if os.path.exists(path):
            for line in open(path, encoding="utf-8"):
                t = line.split("#")[0].split()
                if len(t) == 3 and t[1] != "local":
                    out.append((int(t[0].replace(":", ""), 16), t[2]))
    return sorted(out)


def files(module):
    """[(start, end, source file)]"""
    out = []
    for line in open(os.path.join(ROOT, "db", "modules.txt"), encoding="utf-8"):
        t = line.split("#")[0].split()
        if len(t) > 2 and t[1] == module:
            a, b = (int(x.replace(":", ""), 16) for x in t[0].split("-"))
            out.append((a, b, t[2]))
    return sorted(out)


def set_stats():
    """[(address, operand)] of every COP_SET_STATS in the code map."""
    return sorted((o + 0xC00000, R[o + 2]) for o, n in cops.calls(cops.code_ranges()) if n == 0xD9)


def short(maps, n=14):
    return " ".join("%03X" % m for m in maps[:n]) + (" and %d more" % (len(maps) - n) if len(maps) > n else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bank", action="append", type=lambda s: int(s, 16))
    for x in ("maps", "stats", "files"):
        ap.add_argument("--" + x, action="store_true")
    a = ap.parse_args()
    U, names = uses()
    lab = labels()
    at = [x[0] for x in lab]
    called = dict(lab)

    def around(o):
        i = bisect.bisect_right(at, o) - 1
        return lab[i][1] if i >= 0 and at[i] >> 16 == o >> 16 else "-"

    if a.stats:
        for o, v in set_stats():
            print("%s  %-34s monster %d%s" % (name(o - 0xC00000), around(o), v & 0x7F, ", keeps its life" if v & 0x80 else ""))
        return 0
    if a.files:
        by = collections.OrderedDict()
        S = set_stats()
        for lo, hi, f in files("enemy"):
            ms, maps = by.setdefault(f, (set(), set()))
            for s, u in U.items():
                if lo <= s < hi:
                    ms.update(u.monsters)
                    maps.update(u.maps)
            ms.update(v & 0x7F for o, v in S if lo <= o < hi)
        for f, (ms, maps) in by.items():
            print("%-36s monsters %-28s maps %s" % (f, " ".join(map(str, sorted(ms))) or "-", short(sorted(maps)) or "-"))
        return 0
    banks = a.bank or [0xCE, 0xCF]
    n = 0
    for s in sorted(U):
        if s >> 16 not in banks:
            continue
        u = U[s]
        n += 1
        print("%s  %-34s monster %-8s set %s  param %s  maps %s" % (
            name(s - 0xC00000), called.get(s + 5, "-"), " ".join(map(str, u.monsters)) or "-", " ".join("%06X" % g for g in u.sets) or "none",
            " ".join("%02X" % p for p in u.params), short(u.maps)))
        if a.maps:
            sys.path.insert(0, os.path.join(ROOT, "tools", "formats", "text"))
            import textrefs
            import textstream
            words = textrefs.words(R)
            W = textstream.Writer(words, {})
            for m in u.maps[:14]:
                print("            %03X %s" % (m, "".join(textstream.CHARS.get(c, "~") for c in names.get(m, b""))))
    print("enemies: %d scripts, %d monsters" % (n, len({m for s in U if s >> 16 in banks for m in U[s].monsters})))
    return 0


if __name__ == "__main__":
    sys.exit(main())
