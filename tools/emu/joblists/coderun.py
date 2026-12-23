"""coderun.py -- how much of the code in the database ran in the jobs, from the code/data log that jobcmp.py keeps.

    python tools/emu/joblists/coderun.py OUT... [--missing]

OUT is a folder of `jobcmp.py run`, with or without moved ROMs: the original's log of its jobs lies there. Printed is,
for all folders together, how many bytes of the code map (`code` lines of db/modules/*/code.txt) were executed, in all
and per module, and how many executed bytes the code map does not have. --missing prints the ranges of the latter.
No trace is needed: the original alone plays all jobs in some minutes. Which instruction ran with which register
widths only a trace says (batch.py, coverage.py).
"""
import argparse
import glob
import os
import re
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="+")
    ap.add_argument("--missing", action="store_true")
    a = ap.parse_args()
    ran = None
    for d in a.out:
        files = glob.glob(os.path.join(d, "cdl_base_*.bin"))
        if not files:
            raise SystemExit("no code/data log in %s" % d)
        for f in files:
            x = np.fromfile(f, np.uint8) & 1
            ran = x if ran is None else ran | x
    every = np.zeros(len(ran), bool)
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, "db", "modules", "*", "code.txt"))):
        m = np.zeros(len(ran), bool)
        with open(f, encoding="utf-8") as s:
            for b0, a0, b1, a1 in re.findall(r"^code (\w\w):(\w{4})-(\w\w):(\w{4})", s.read(), re.M):
                m[int(b0 + a0, 16) & 0x3FFFFF:int(b1 + a1, 16) & 0x3FFFFF or len(ran)] = True
        rows.append((os.path.basename(os.path.dirname(f)), m))
        every |= m
    for name, m in rows + [("all", every)]:
        if m.any():
            print("%-12s %7d of %7d bytes  %5.1f %%" % (name, ran[m].sum(), m.sum(), 100.0 * ran[m].sum() / m.sum()))
    other = np.flatnonzero((ran != 0) & ~every)
    print("executed and not in the code map: %d bytes" % len(other))
    if a.missing and len(other):
        cut = np.flatnonzero(np.diff(other) > 1) + 1
        for r in np.split(other, cut):
            print("  %02X:%04X-%02X:%04X" % (r[0] >> 16 | 0xC0, r[0] & 0xFFFF, r[-1] >> 16 | 0xC0, r[-1] & 0xFFFF))
    return 0


if __name__ == "__main__":
    sys.exit(main())
