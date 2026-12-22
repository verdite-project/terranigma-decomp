#!/usr/bin/env python3
"""plans.py -- the tables by map number in bank D9 that hold addresses: walked to the end, so that their length is proved.

    python tools/formats/plans.py            # counts, and what each table fills
    python tools/formats/plans.py plan N     # one overview plan (1-24): its rooms and names

Overview plan (reader CD:A0BC, `overview` below): a word for each map from $100 on at D9:EA76; its low byte is the
number of the plan or 0. D9:F046 has 25 addresses (number 0 has none). A plan is

    address of the blocks, address of the tilemap (24 bits each, both packed)
    rooms, 10 bytes: x with bit 14, y (pixels), map with a sign in bits 14-15, two flags ($FFFF none)
    names, 11 bytes: x, y, width, height (pixels), address of a text; $FFFF ends them

Chests (reader CD:912B, C7:93B8, C7:C869, `chests`): a word for each map at D9:D859, the address of a list. An entry has
x, y (blocks), a kind, a flag and what is inside; its length follows from the kind: 7 bytes, 9 with bit 7, 11 with bit 6.
$FF ends the list.

Shops (`shops`; its reader is not found, the shape is proved by the lists, which leave no gap): 61 records of 9 bytes at
D9:CE26, sorted by map: map, flag, address of a list, three bytes. A list has entries of an item and its price (24 bits,
decimal digits); $FF ends it. They fill D9:D04D up to the next table.

Map pieces that a flag changes (reader CD:8FB4, `changes`): 8 bytes for each flag at D9:D4E7: map with bit 13 (second
layer) and bit 14 (goes on with the next entry), from x, y, width, height, to x, y. $FFFF ends them.

Changes of the world map (reader CD:855D, `world_changes`): DA:0000 is a piece of $BE0 bytes with offsets from its start: a
word for the blocks, then 256 words, one for each part of the map, each a list or 0. An entry has 10 bytes:
map, flag, address of the blocks to copy, their number less 1, place in the map. $FFFF ends a list.

Fifteen bytes for a map (reader CD:B8A6, `extras`): map and address at D9:E507, $FFFF ends them; the bytes go to $098A.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rom import u16, u24, off, rom, snes     # noqa: E402

BANK = 0x190000
MAPS = 1110
SHOPS, SHOP_COUNT = 0x19CE26, 61
CHANGES, CHESTS, EXTRAS, EXTRA_SIZE = 0x19D4E7, 0x19D859, 0x19E507, 15
PLAN_OF_MAP, PLAN_MAPS, PLANS, PLAN_COUNT = 0x19EA76, 744, 0x19F046, 25
WORLD, WORLD_SIZE = 0x1A0000, 0xBE0
ROUTES, ROUTE_COUNT = 0x19FCFA, 3               # C4:FC5D: $048E - 1 -> list of places a vehicle goes to


def plan(data, number):
    """(start, rooms, [(position of the address, text)], end) of plan 1-24."""
    start = p = BANK | u16(data, PLANS + 2 * number)
    p += 6
    rooms, names = [], []
    while u16(data, p) & 0xC000 == 0x4000:
        rooms.append(tuple(u16(data, p + i) for i in range(0, 10, 2)))
        p += 10
    while u16(data, p) != 0xFFFF:
        names.append((p + 8, u24(data, p + 8)))
        p += 11
    return start, rooms, names, p + 2


def chests(data):
    """({start of a list: [(position, kind)]}, end of the last list)."""
    lists, end = {}, 0
    for m in range(MAPS):
        start = p = BANK | u16(data, CHESTS + 2 * m)
        if start in lists:
            continue
        lists[start] = []
        while data[p] != 0xFF:
            kind = data[p + 2]
            lists[start].append((p, kind))
            p += 9 if kind & 0x80 else 11 if kind & 0x40 else 7
        end = max(end, p + 1)
    return lists, end


def shops(data):
    """({start of a list: number of entries}, end of the last list)."""
    lists, end = {}, 0
    for i in range(SHOP_COUNT):
        start = p = BANK | u16(data, SHOPS + 9 * i + 4)
        while data[p] != 0xFF:
            p += 4
        lists[start] = (p - start) // 4
        end = max(end, p + 1)
    return lists, end


def world_changes(data):
    """([offset of an entry], end of the lists, start of the blocks), all counted from the start of the bank."""
    entries, blocks = [], u16(data, WORLD)
    p = min(filter(None, (u16(data, WORLD + 2 * i) for i in range(1, 257))))
    while p < blocks:
        if u16(data, WORLD + p) == 0xFFFF:
            p += 2
        else:
            entries.append(p)
            p += 10
    return entries, p, blocks


def pairs(data, start, size):
    """Number of entries of a table that a word with bit 15 ends."""
    n = 0
    while not u16(data, start + size * n) & 0x8000:
        n += 1
    return n


def fields(data):
    """[(file offset, size 2 or 3, bank, target)] of every address in these tables."""
    out = [(CHESTS + 2 * m, 2) for m in range(MAPS)]
    out += [(SHOPS + 9 * i + 4, 2) for i in range(SHOP_COUNT)]
    out += [(EXTRAS + 4 * i + 2, 2) for i in range(pairs(data, EXTRAS, 4))]
    out += [(PLANS + 2 * i, 2) for i in range(1, PLAN_COUNT)]
    out += [(ROUTES + 2 * i, 2) for i in range(ROUTE_COUNT)]
    for i in range(1, PLAN_COUNT):
        start, _rooms, names, _end = plan(data, i)
        out += [(start, 3), (start + 3, 3)] + [(p, 3) for p, _t in names]
    world = [(WORLD + p + 4, 2, 0xDA, WORLD | u16(data, WORLD + p + 4)) for p in world_changes(data)[0]]
    return world + [(o, 2, 0x99, BANK | u16(data, o)) if n == 2 else (o, 3, None, to_offset(u24(data, o))) for o, n in out]


def to_offset(address):
    return off(address >> 16, address & 0xFFFF)


def units(data):
    """[(start, length)] of the tables that are read with an index."""
    return [(SHOPS, 9 * SHOP_COUNT), (CHANGES, 8 * pairs(data, CHANGES, 8) + 2), (CHESTS, 2 * MAPS), (EXTRAS, 4 * pairs(data, EXTRAS, 4) + 2),
            (PLAN_OF_MAP, 2 * PLAN_MAPS), (PLANS, 2 * PLAN_COUNT), (ROUTES, 2 * ROUTE_COUNT), (WORLD, WORLD_SIZE)]


def main(argv):
    data = rom()
    if argv[:1] == ["plan"]:
        start, rooms, names, _end = plan(data, int(argv[1]))
        print("%s blocks %06X tilemap %06X" % (snes(start), u24(data, start), u24(data, start + 3)))
        for x, y, m, a, b in rooms:
            print("  map $%03X at %d,%d  exits %d  flags $%04X $%04X" % (m & 0x3FFF, x & 0xFFF, y & 0xFFF, m >> 14, a, b))
        for _p, text in names:
            print("  name %06X" % text)
        return 0
    lists, end = shops(data)
    print("shops         %s  %d records, %d lists, %d entries, up to %s" % (snes(SHOPS), SHOP_COUNT, len(lists), sum(lists.values()), snes(end)))
    n = pairs(data, CHANGES, 8)
    print("map changes   %s  %d entries of 8 bytes" % (snes(CHANGES), n))
    lists, end = chests(data)
    print("chests        %s  %d words, %d lists, %d entries, up to %s" % (snes(CHESTS), MAPS, len(lists), sum(map(len, lists.values())), snes(end)))
    n = pairs(data, EXTRAS, 4)
    places = {u16(data, EXTRAS + 4 * i + 2) for i in range(n)}
    print("extras        %s  %d maps, %d sets of %d bytes, up to %s" % (snes(EXTRAS), n, len(places), EXTRA_SIZE, snes(BANK | max(places) + EXTRA_SIZE)))
    used = {data[PLAN_OF_MAP + 2 * i] for i in range(PLAN_MAPS)}
    print("plan of a map %s  %d words from map $100 on, plans 0-%d" % (snes(PLAN_OF_MAP), PLAN_MAPS, max(used)))
    starts = {BANK | u16(data, PLANS + 2 * i) for i in range(1, PLAN_COUNT)}
    all_plans = [plan(data, i) for i in range(1, PLAN_COUNT)]
    entries, end, blocks = world_changes(data)
    print("world changes %s  %d entries, lists up to %s, %s" % (
        snes(WORLD), len(entries), snes(WORLD | end), "where the blocks start" if end == blocks else "NOT where the blocks start"))
    joined = all(e in starts or e == 0x19F9EE for _s, _r, _n, e in all_plans)
    print("plans         %s  %d, %d rooms, %d names, up to %s, %s" % (
        snes(PLANS), PLAN_COUNT - 1, sum(len(r) for _s, r, _n, _e in all_plans), sum(len(n) for _s, _r, n, _e in all_plans),
        snes(max(e for _s, _r, _n, e in all_plans)), "no gap" if joined else "GAPS"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
