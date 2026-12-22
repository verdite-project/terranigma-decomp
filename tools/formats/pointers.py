"""Every address of a graphics, map or sprite asset outside the asset itself, as lines for the database.

    python tools/formats/pointers.py            write db/modules/data/trace.txt
    python tools/formats/pointers.py --check    exit 1 when that file is out of date

The places come from the tables the assets were found with (inventory.py) and from code_refs.txt. A constant in
traced code becomes `ptrimm`, one in code that no trace has reached yet becomes `ptrfield`: run this again
after the code map has grown. The pointers in the load scripts come from plugin.py.
"""
import argparse
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.dirname(HERE), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import anims                        # noqa: E402
import inventory                    # noqa: E402
import plans                        # noqa: E402
import scene                        # noqa: E402
import sprites                      # noqa: E402
from rom import ROOT, off, rom, snes, u16, u24, write_file       # noqa: E402

PATH = os.path.join(ROOT, "db", "modules", "data", "trace.txt")
HERO_TABLE, HERO_ENTRIES = 0x00A24F, 20         # frames and tiles in turn, 3 bytes each
HEADER_TABLES = {0x028000: 0x82, 0x038000: 0x83}        # a word for each map: its header in that bank, or 0
MAPS = 1110
SCREEN_SETTINGS, SETTINGS = 0x19C2AE, 70        # words: where each set of 9 bytes is
SWAY, SWAY_SIZE = 0x32E26C, 0x288            # two paths for each of 13 kinds, offsets from the start (C5:8DB2)
# code that takes the start of a table off an address, or adds it: (the instruction, bank of the table, place in it)
BASES = ((0x068C83, 0x99, SCREEN_SETTINGS), (0x0D9136, 0x99, plans.CHESTS), (0x07C863, 0x99, plans.CHESTS),
         (0x0DB8C0, 0x99, plans.EXTRAS), (0x0DA0DA, 0x99, plans.PLANS), (0x0D8FF4, 0x99, plans.CHANGES + 4),
         (0x04FC62, 0x99, plans.ROUTES), (0x058DB9, 0xB2, SWAY), (0x058DC7, 0xB2, SWAY), (0x058E56, 0xB2, SWAY),
         (0x058EAB, 0xB2, SWAY))
# tables that are read with an index or with offsets from their start: each moves only as one piece
UNITS = ((0x028000, 2 * MAPS), (0x038000, 2 * MAPS), (scene.MAP_TABLE, 3 * scene.MAPS),
         (scene.SCRIPT_TABLE, 3 * scene.SCRIPTS), (HERO_TABLE, 3 * HERO_ENTRIES),
         (sprites.PALETTE_TABLE, 3 * sprites.PALETTES), (sprites.TILE_TABLE, 3 * sprites.TILE_SETS),
         (inventory.OVERLAY_TABLES, 24 * inventory.OVERLAYS), (0x0D9407, 6), (0x068E5B, 64),
         (SCREEN_SETTINGS, 2 * SETTINGS), (0x19C57A, 2 * MAPS), (SWAY, SWAY_SIZE))
LOADS = (0xA9, 0xA2, 0xA0)
ADC = 0x69


def references(data):
    """[(file offset of the bytes, size, bank or None, target)]; size 2 goes with a bank. A negative size:
    the 16-bit constant of the instruction at that offset."""
    out = []

    def table(o, count, step=3):
        for i in range(count):
            v = u24(data, o + i * step)
            if v >> 16 >= 0x80:
                out.append((o + i * step, 3, None, off(v >> 16, v & 0xFFFF)))
    table(scene.MAP_TABLE, scene.MAPS)
    table(scene.SCRIPT_TABLE, scene.SCRIPTS)
    table(HERO_TABLE, HERO_ENTRIES)
    table(sprites.PALETTE_TABLE, sprites.PALETTES)
    table(sprites.TILE_TABLE, sprites.TILE_SETS)
    table(inventory.OVERLAY_TABLES, 6 * inventory.OVERLAYS, 4)
    table(0x0D9407, 2)                                      # the two banks of tile animations
    for start, bank in HEADER_TABLES.items():
        for i in range(MAPS):
            if u16(data, start + 2 * i):
                out.append((start + 2 * i, 2, bank, off(bank, u16(data, start + 2 * i))))
    for i in range(SETTINGS):
        if u16(data, SCREEN_SETTINGS + 2 * i):
            out.append((SCREEN_SETTINGS + 2 * i, 2, 0x99, off(0x99, u16(data, SCREEN_SETTINGS + 2 * i))))
    out += [(code, -2, bank, target) for code, bank, target in BASES]
    for r in sprites.records(data).values():
        out += [(p, 3, None, t) for p, t in r.fields if p >= 0x020000]
    out += plans.fields(data)
    for o, _kind, args in inventory.code_refs():
        for by in args.get("by", "").split(","):
            if by and by != "-":
                out.append(code_reference(data, inventory.parse_address(by), o))
    found = {}
    for ref in out:
        found[ref[0]] = ref
    return [found[o] for o in sorted(found)]


def code_reference(data, at, target):
    """The reference to `target` in the instruction or the service call at `at`."""
    if data[at] in LOADS + (ADC,) and u16(data, at + 1) == target & 0xFFFF:
        for q in range(at + 3, at + 40):                    # the bank follows as a constant of its own
            if data[q] in LOADS and data[q + 1] in (0xC0 | target >> 16, 0x80 | target >> 16):
                return at, -2, data[q + 1], target
        return at, -2, scene.view_bank(target), target
    for p in range(at, at + 14):
        if u16(data, p) == target & 0xFFFF:
            if data[p + 2] & 0x3F == target >> 16 and data[p + 2] >= 0x80:
                return p, 3, None, target
            if p > at and data[p - 1] & 0x3F == target >> 16 and data[p - 1] >= 0x80:
                return p, 2, data[p - 1], target
    raise ValueError("%s: nothing there names %s" % (snes(at), snes(target)))


def lines(refs, traced):
    """traced(file offset): an instruction starts there."""
    out, i = [], 0
    while i < len(refs):
        o, size, bank, target = refs[i]
        if size < 0:
            out.append("ptrimm %s bank=%02X" % (snes(o), bank) if traced(o) else
                       "ptrfield %s ptr16 bank=%02X" % (snes(o + 1), bank))
            i += 1
            continue
        n = 1
        if i + 1 < len(refs):                 # rows at an even distance become one line
            step = refs[i + 1][0] - o
            while step <= 8 and i + n < len(refs) and refs[i + n][:3] == (o + n * step, size, bank):
                n += 1
        more = " stride=%d count=%d" % (step, n) if n > 1 else ""
        out.append("ptrfield %s ptr%d%s%s" % (snes(o), 8 * size, "" if bank is None else " bank=%02X" % bank, more))
        i += n
    return out


def text():
    from snesdis import db
    from snesdis.model import analysis
    from snesdis.trace import run as trace
    database = db.DB()
    prog = analysis.Program(trace.load_image(database), database)
    refs = references(rom())
    found = lines(refs, lambda o: o in prog.insn)
    found += ["unit %s-%s" % (snes(o), snes(o + n)) for o, n in UNITS + tuple(plans.units(rom()))]
    for o, end in anims.TILE_BANKS.items():
        found.append("unit %s-%s" % (snes(o), snes(end)))
    found += ["filler %s-%s" % (snes(o), snes(end)) for o, end in inventory.UNUSED]
    kinds = collections.Counter(line.split()[0] for line in found)
    head = ["# Addresses of assets in tables, records and code. Written by `python tools/formats/pointers.py`;",
            "# run it again when code that was not traced before is now in the code map."]
    return "\n".join(head + found) + "\n", "%d addresses in %d lines (%s)" % (
        len(refs), len(found), ", ".join("%s %d" % t for t in kinds.items()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    new, note = text()
    print(note)
    if a.check:
        with open(PATH, encoding="utf-8") as f:
            return 0 if f.read() == new else 1
    write_file(PATH, new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
