"""Tables of addresses of data whose length is in the ROM itself: lines for db/tables/trace.txt.

    python tools/game/tables.py            what it finds, a line for each table
    python tools/game/tables.py --write    write db/tables/trace.txt
    python tools/game/tables.py --check    exit status 1 when the file is not what the ROM gives

A table of words ends where the first thing it points at starts: nothing in the ROM says how long it is, but the
data always follows its table. The tool stops when an entry points into the table or below it. Entries that are not
addresses (0, or a small number in place of an address) are left out: a pointer line is for addresses only. A table
of 24-bit addresses has a count, with the reason next to it. The lists of exits behind 81:8000 are read record by
record (exits)."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actors  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "db", "tables", "trace.txt")
R = actors.R

# run address, what reads it
WORDS = [
    (0x818000, "exits of each map, read at 8D:87B2"),
    (0x9281A4, "texts by number, read at 92:E845"),
    (0x928EA4, "texts by number, read at 85:CEEB"),
    (0x92BE51, "lists of a menu, read at 85:D18E"),
    (0x92C5CD, "texts that a text code names by number, read at 85:89B6 and 85:9D23"),
    (0x92C793, "texts by number"),
    (0x92D2BB, "names by number, read at 85:8D5A and 85:97CE"),
    (0x99C2AE, "records of five words, read at 86:8C7E"),
    (0x99F046, "records of words, read at 8D:A0D5"),
    (0x8DBCC3, "values of an enemy by its kind, read at 80:B511, 80:FAD9 and 84:C2D3"),
]
# run address, number of entries, what it is
LONGS = [
    (0x86959C, 1104, "scene data of each map, by $047E + $0480 (86:9010); the next table starts behind it"),
    (0x86A28C, 211, "scene data by number (86:902C); code starts behind it"),
]


def runs(at, size, good):
    """[(offset, count)] of the entries for which good is true, neighbours in one run"""
    out = []
    for i, g in enumerate(good):
        if g and i and good[i - 1]:
            out[-1][1] += 1
        elif g:
            out.append([at + size * i, 1])
    return out


def exits():
    """The lists behind 81:8000. A map's list: 12 bytes for each exit up to a first byte $FF (8D:87BA); the word at +4
    is a map or, with bit 15, the address of a list in the same bank from which event flags choose (8D:8911): 10 bytes
    each, up to a flag word 0 (always) or $FFFF (no exit). -> ([(start, end)], [places of the addresses])"""
    base, pieces, at = actors.off(0x810000), {}, []
    word = lambda o: R[o] | R[o + 1] << 8                   # noqa: E731
    for i in range(1110):
        p = word(base + 0x8000 + 2 * i)
        if p < 0x8000 or base + p in pieces:
            continue
        o = base + p
        while R[o] != 0xFF:
            q = word(o + 4)
            if q & 0x8000:
                at.append(o + 4)
                c = base + q
                while word(c) not in (0, 0xFFFF):
                    c += 10
                pieces[base + q] = c + (10 if word(c) == 0 else 2)
            o += 12
        pieces[base + p] = o + 1
    done = []
    for s, e in sorted(pieces.items()):
        if done and s < done[-1][1]:
            done[-1][1] = max(e, done[-1][1])
        else:
            done.append([s, e])
    return done, sorted(set(at))


def pieces_of_rows():
    """The words from DA:0002 on, one for each of the 256 rows of the world map: 0, or the address of a list (8D:855D).
    -> (start, number, [good])"""
    base = actors.off(0xDA0000)
    v = [R[base + 2 + 2 * i] | R[base + 3 + 2 * i] << 8 for i in range(256)]
    if min(x for x in v if x) != 2 + 2 * len(v):
        raise SystemExit("tables: the lists behind DA:0002 do not start where the table ends")
    return base + 2, len(v), [x != 0 for x in v]


def places():
    """The places of the box's menus behind the lists at 92:BE51: 12 bytes each up to the choice menus at 92:C407: x, y and
    the addresses of the four neighbours in the same bank, 0 for none (85:D22E, 85:D239). -> [places of the addresses]"""
    start, end = actors.off(0x92BE67), actors.off(0x92C407)
    at = []
    for o in range(start, end, 12):
        for p in range(o + 4, o + 12, 2):
            v = R[p] | R[p + 1] << 8
            if v and ((start & 0xFFFF) > v or v >= (end & 0xFFFF) or (v - (start & 0xFFFF)) % 12):
                raise SystemExit("tables: %s is not the address of a place" % name(p))
            if v:
                at.append(p)
    return at


def lines():
    out = ["# Written by `python tools/game/tables.py --write`. Do not edit; the docstring of the tool says how long a table is."]
    seen = []
    for a, what in WORDS:
        o, bank = actors.off(a), a >> 16
        end, v = 0x10000, []
        while (a & 0xFFFF) + 2 * len(v) + 1 < end:
            v.append(R[o + 2 * len(v)] | R[o + 2 * len(v) + 1] << 8)
            if v[-1] >= 0x8000:
                end = min(end, v[-1])
        if any(0x8000 <= x < (a & 0xFFFF) + 2 * len(v) for x in v):
            raise SystemExit("tables: %06X has an entry that points into it or below" % a)
        seen.append((a, len(v), sum(x >= 0x8000 for x in v), what))
        out.append("# %02X:%04X: %d words, %s" % (bank, a & 0xFFFF, len(v), what))
        out.append("unit %s-%s" % (name(o), name(o + 2 * len(v))))
        for at, n in runs(o, 2, [x >= 0x8000 for x in v]):
            out.append("ptrfield %s ptr16 bank=%02X stride=2 count=%d" % (name(at), bank, n))
    for a, n, what in LONGS:
        o = actors.off(a)
        good = [R[o + 3 * i + 2] >= 0x80 for i in range(n)]
        seen.append((a, n, sum(good), what))
        out.append("# %02X:%04X: %d addresses, %s" % (a >> 16, a & 0xFFFF, n, what))
        out.append("unit %s-%s" % (name(o), name(o + 3 * n)))
        for at, k in runs(o, 3, good):
            out.append("ptrfield %s ptr24 stride=3 count=%d" % (name(at), k))
    o, n, good = pieces_of_rows()
    seen.append((0xDA0002, n, sum(good), "lists of pieces for each row of the world map"))
    out.append("# DA:0002: %d words, a row of the world map each: list of pieces, read at 8D:8565" % n)
    out.append("unit DA:0000-%s" % name(o + 2 * n))
    for at, k in runs(o, 2, good):
        out.append("ptrfield %s ptr16 bank=DA stride=2 count=%d" % (name(at), k))
    at = places()
    seen.append((0x92BE67, 120, len(at), "places of the box's menus and their neighbours"))
    out.append("# 92:BE67: places of the box's menus, 12 bytes each: x, y, addresses of the four neighbours")
    out += ["ptrfield %s ptr16 bank=92" % name(o) for o in at]
    pieces, at = exits()
    seen.append((0x810000 | pieces[0][0] & 0xFFFF, len(pieces), len(at), "lists of exits and choices by flags"))
    out.append("# lists of exits, and lists from which event flags choose one (8D:8911)")
    out += ["unit %s-%s" % (name(s), name(e)) for s, e in pieces]
    out += ["ptrfield %s ptr16 bank=81" % name(o) for o in at]
    return seen, "\n".join(out) + "\n"


def name(o):
    return "%02X:%04X" % (0xC0 + (o >> 16), o & 0xFFFF)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    seen, new = lines()
    for at, n, k, what in seen:
        print("%02X:%04X  %4d entries, %4d addresses  %s" % (at >> 16, at & 0xFFFF, n, k, what))
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    if a.write and new != old:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
    print("tables: %d lines for db/tables/trace.txt, %s" % (new.count("\n"), "no change" if new == old else "CHANGED"))
    return int(a.check and new != old)


if __name__ == "__main__":
    sys.exit(main())
