"""What each half bank of the ROM holds, as far as the database knows: the table of docs/survey.md.

    python tools/game/survey.py            markdown rows: half bank, bytes of code, COP calls, scripts of actor lists, packed data
    python tools/game/survey.py --packed   first and last address of the data that the graphics sets of the actors name, for each bank

Code is what db/modules/*/code.txt says; scripts and packed data come from the actor lists (tools/game/actors.py)."""
import argparse
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actors  # noqa: E402
import cops    # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--packed", action="store_true")
    a = ap.parse_args()
    L = actors.parse()
    sets, picked = actors.graphics(L)
    if a.packed:
        lo, hi, n = {}, {}, Counter()
        for at, f in L.fields.items():
            if len(f) > 2 and f[2] == "packed":
                o = actors.off(actors.w24(at))
                b = o >> 16
                lo[b], hi[b] = min(lo.get(b, o), o), max(hi.get(b, o), o)
                n[b] += 1
        for b in sorted(n):
            print("%02X: %4d addresses, %s to %s" % (0xC0 + b, n[b], actors.name(lo[b]), actors.name(hi[b])))
        return 0
    code, calls, scripts = Counter(), Counter(), Counter()
    ranges = cops.code_ranges()
    for o, e, _m, _x in ranges:
        for h in range(o >> 15, (e - 1 >> 15) + 1):
            code[h] += min(e, h + 1 << 15) - max(o, h << 15)
    for o, _n in cops.calls(ranges):
        calls[o >> 15] += 1
    for s in L.scripts:
        scripts[actors.off(s) >> 15] += 1
    print("| Half bank | Code | COP calls | Scripts of the lists |\n|---|---|---|---|")
    for h in sorted(code):
        base = 0xC0 + (h >> 1) << 16 | (h & 1) << 15
        print("| %02X:%04X | %d | %d | %s |" % (base >> 16, base & 0xFFFF, code[h], calls[h], scripts[h] or "-"))
    print("| all | %d | %d | %d |" % (sum(code.values()), sum(calls.values()), sum(scripts.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
