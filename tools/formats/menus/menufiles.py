"""Tables of the menus as text: shops, prices of the spells, places of the menu cursor, plans of the dungeons.

    TABLES                      {name of the range: Table}
    Table.decode(rom) -> text of the file
    Table.encode(text) -> (bytes, [(offset, target)] of the pointers)

A target is an address of the ROM ($C0-$FF), or ("here", offset in the new bytes of the same range). In the bytes it
stands as if the range began where it does in the original. The formats are described in docs/formats/menus.md.
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FORMATS = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(FORMATS))
for p in (FORMATS, os.path.join(FORMATS, "text")):
    if p not in sys.path:
        sys.path.append(p)

from rom import asset_dir, off, snes, u16, u24           # noqa: E402

ITEM_NAMES, ITEMS = 0x1283A4, 256
SHOPS, SHOPS_END = 0x19CE26, 0x19D4E7
SPELL_COSTS, SPELLS = 0x12EBEF, 16
PLACES, SCREENS = 0x12BE51, 11
SCREEN_NAMES = ("main", "plan", "items", "armor", "weapons", "spells", "free6", "free7", "attacks", "actions", "buttons")
PLACES_END = 0x12C407
PLAN_OF_MAP, PLAN_MAPS, FIRST_MAP = 0x19EA76, 744, 0x100
PLANS, PLAN_NUMBERS = 0x19F046, 30
NONE = 0xFFFF
NO_FLAG, NO_PLAN = 0xA8, 0xA800      # a flag from $28 on is not asked for
MAP_BITS, ROOM = 0x3FFF, 0x4000


class MenuError(Exception):
    pass


def hexa(text, digits, where):
    if not re.fullmatch(r"[0-9A-Fa-f]{1,%d}" % digits, text):
        raise MenuError("%s: '%s' is no hexadecimal number of up to %d digits" % (where, text, digits))
    return int(text, 16)


def decimal(text, top, where):
    if not text.isdigit() or int(text) > top:
        raise MenuError("%s: '%s' is no number from 0 to %d" % (where, text, top))
    return int(text)


def bcd(text, digits, where):
    if not re.fullmatch(r"[0-9]{1,%d}" % digits, text):
        raise MenuError("%s: '%s' is no number of up to %d digits" % (where, text, digits))
    return int(text, 16)


def flag_text(value):
    return "-" if value == NONE else "%03X" % value


def flag_value(text, where):
    return NONE if text == "-" else hexa(text, 4, where)


def lines(text):
    """(where, words) of the lines that say something."""
    for n, line in enumerate(text.split("\n"), 1):
        words = line.split(";")[0].split()
        if words:
            yield "line %d" % n, words


def options(words, where, *names):
    """{name: value} of 'name value' pairs, all of them wanted."""
    out = dict(zip(words[::2], words[1::2]))
    if len(words) != 2 * len(names) or set(out) != set(names):
        raise MenuError("%s: want %s" % (where, " ".join(n + " ..." for n in names)))
    return out


def item_names(rom):
    """Names of the items by number, for the comments."""
    import textrefs
    import textstream
    writer = textstream.Writer(textrefs.words(rom), {})
    out = []
    for n in range(ITEMS):
        o = ITEM_NAMES & 0x3F0000 | u16(rom, ITEM_NAMES + 2 * n)
        got = writer.lines(textstream.parse(rom, o, "window")[0], "window", {})
        out.append(re.sub(r"<[^>]*>", "", " ".join(got)).strip("\\ "))
    return out


def range_names():
    """({file offset: label}, {label: file offset}) of the ranges of all codecs."""
    by_place = {}
    for path in glob.glob(os.path.join(ROOT, "db", "assets", "*.txt")):
        with open(path, encoding="utf-8") as f:
            for m in re.finditer(r"^([0-9A-F]{2}):([0-9A-F]{4})\s.*\blabel=(\w+)", f.read(), re.M):
                by_place[off(int(m[1], 16), int(m[2], 16))] = m[3]
    return by_place, {name: o for o, name in by_place.items()}


class Data:
    """The bytes of a range while they are made, with its pointers."""

    def __init__(self, start):
        self.start, self.data, self.fields = start, bytearray(), []

    def byte(self, *values):
        self.data += bytes(values)

    def word(self, value):
        self.data += value.to_bytes(2, "little")

    def here(self, name):
        """A word that is the address of the place `name` in this range."""
        self.fields.append([len(self.data), 2, name])
        self.word(0)

    def far(self, target):
        """Three bytes: an address."""
        self.fields.append([len(self.data), 3, target])
        self.data += target.to_bytes(3, "little")

    def link(self, places, where):
        out = []
        for at, size, target in self.fields:
            if size == 2:
                if target not in places:
                    raise MenuError("%s: nothing is named %s" % (where, target))
                pos = places[target]
                self.data[at:at + 2] = ((self.start + pos) & 0xFFFF).to_bytes(2, "little")
                out.append((at, ("here", pos), "ptr16"))
            else:
                out.append((at, 0xC00000 | target & 0x3FFFFF, "ptr24"))
        return bytes(self.data), out


# ------------------------------------------------------------------------------------------------------------ shops
def shops_text(rom):
    names = item_names(rom)
    out = ["; Shops: map, script flag that must be set (0 = none), place of the talking spot in tiles, keeper (texts;",
           "; 3 = the goods cost Magirock too), name of the list of goods. Of the records of a map with a flag that is set",
           "; or none, each opens a shop.", ""]
    p, heads = SHOPS, []
    while u16(rom, p) != NONE:
        heads.append((u16(rom, p), u16(rom, p + 2), SHOPS & 0x3F0000 | u16(rom, p + 4), rom[p + 6], rom[p + 7], rom[p + 8]))
        p += 9
    p += 2
    lists = {}
    body = []
    while p < SHOPS_END:
        lists[p] = "goods%02d" % len(lists)
        body += ["", lists[p] + ":"]
        while rom[p] != 0xFF:
            once = {0: "", 1: " once"}[rom[p + 3]]
            body.append(("    item %02X price %X%s" % (rom[p], u16(rom, p + 1), once)).ljust(32) + "; " + names[rom[p]])
            p += 4
        p += 1
    for m, flag, goods, x, y, keeper in heads:
        out.append("shop map %03X flag %03X x %d y %d keeper %d goods %s" % (m, flag, x, y, keeper, lists[goods]))
    out += ["", "; Goods: item, price (the decimal digits), once = only one, and only while the player has none"]
    return "\n".join(out + body) + "\n"


def shops_data(text):
    d, places, open_list = Data(SHOPS), {}, False
    for where, w in lines(text):
        if w[0] == "shop":
            if places:
                raise MenuError("%s: the shops stand in front of the lists of goods" % where)
            o = options(w[1:], where, "map", "flag", "x", "y", "keeper", "goods")
            number = hexa(o["map"], 4, where)
            if number > 0x7FFF:
                raise MenuError("%s: map %s ends the list" % (where, o["map"]))
            d.word(number)
            d.word(hexa(o["flag"], 4, where))
            d.here(o["goods"])
            d.byte(*(decimal(o[k], 255, where) for k in ("x", "y", "keeper")))
        elif w[0].endswith(":") and len(w) == 1:
            if open_list:
                d.byte(0xFF)
            elif not places:
                d.word(NONE)
            if w[0][:-1] in places:
                raise MenuError("%s: a second list %s" % (where, w[0]))
            places[w[0][:-1]], open_list = len(d.data), True
        elif w[0] == "item" and open_list:
            once = w[-1] == "once"
            o = options(w[:-1] if once else w, where, "item", "price")
            item = hexa(o["item"], 2, where)
            if item == 0xFF:
                raise MenuError("%s: item FF ends the list" % where)
            d.byte(item)
            d.word(bcd(o["price"], 4, where))
            d.byte(once)
        else:
            raise MenuError("%s: want 'shop ...', 'NAME:' or 'item ...'" % where)
    if not open_list:
        raise MenuError("no list of goods")
    d.byte(0xFF)
    return d.link(places, "shops")


# --------------------------------------------------------------------------------------------------- prices of spells
def costs_text(rom):
    names = item_names(rom)
    out = ["; Magirock that a spell costs in a shop, and that it counts for in the total of the status page. Spell 0 is not read.", ""]
    for n in range(SPELLS):
        v = u16(rom, SPELL_COSTS + 2 * n)
        out.append(("spell %X cost %X" % (n, v)).ljust(24) + ("; " + names[n] if n else ""))
    return "\n".join(line.rstrip() for line in out) + "\n"


def costs_data(text):
    d = Data(SPELL_COSTS)
    for where, w in lines(text):
        o = options(w, where, "spell", "cost")
        if hexa(o["spell"], 1, where) != len(d.data) // 2:
            raise MenuError("%s: want spell %X" % (where, len(d.data) // 2))
        d.word(hexa(o["cost"], 4, where))       # spell 0 of the original has a digit that is none
    if len(d.data) != 2 * SPELLS:
        raise MenuError("want %d spells" % SPELLS)
    return d.link({}, "costs")


# ------------------------------------------------------------------------------------------------ places of the cursor
WAYS = ("up", "down", "left", "right")


def places_text(rom):
    heads = [u16(rom, PLACES + 2 * n) for n in range(SCREENS)]
    base = PLACES & 0x3F0000
    starts = sorted(base | h for h in heads if h)
    end_of = dict(zip(starts, starts[1:] + [PLACES_END]))
    out = ["; Places of the cursor on each screen of the menu: pixels, and the place that each direction leads to (- = none)."]
    for n, h in enumerate(heads):
        out += ["", "screen %d    ; %s" % (n, SCREEN_NAMES[n])]
        if not h:
            continue
        start = base | h
        for i, o in enumerate(range(start, end_of[start], 12)):
            to = []
            for way in range(4):
                v = u16(rom, o + 4 + 2 * way)
                to.append("%s %s" % (WAYS[way], (v - h) // 12 if v else "-"))
            out.append("    %-3d x %-4d y %-4d %s" % (i, u16(rom, o), u16(rom, o + 2), "  ".join(to)))
    return "\n".join(out) + "\n"


def places_data(text):
    screens = []
    for where, w in lines(text):
        if w[0] == "screen":
            if w[1:] != [str(len(screens))]:
                raise MenuError("%s: want screen %d" % (where, len(screens)))
            screens.append([])
        elif screens:
            if w[0] != str(len(screens[-1])):
                raise MenuError("%s: want place %d" % (where, len(screens[-1])))
            screens[-1].append((where, options(w[1:], where, "x", "y", *WAYS)))
        else:
            raise MenuError("%s: a place in front of the first screen" % where)
    if len(screens) != SCREENS:
        raise MenuError("want %d screens" % SCREENS)
    d, places = Data(PLACES), {}
    for n, rows in enumerate(screens):
        if rows:
            d.here((n, 0))
        else:
            d.word(0)
    for n, rows in enumerate(screens):
        for i, (where, o) in enumerate(rows):
            places[n, i] = len(d.data)
            d.word(decimal(o["x"], NONE, where))
            d.word(decimal(o["y"], NONE, where))
            for way in WAYS:
                if o[way] == "-":
                    d.word(0)
                elif decimal(o[way], NONE, where) < len(rows):
                    d.here((n, int(o[way])))
                else:
                    raise MenuError("%s: screen %d has no place %s" % (where, n, o[way]))
    return d.link(places, "places")


# --------------------------------------------------------------------------------------------------------------- plans
def plans_end(rom):
    return max(plan(rom, n)[-1] for n in range(PLAN_NUMBERS) if u16(rom, PLANS + 2 * n))


def plan(rom, n):
    """(start, rooms, areas, end), rooms and areas as offsets."""
    start = p = PLANS & 0x3F0000 | u16(rom, PLANS + 2 * n)
    p += 6
    rooms, areas = [], []
    while u16(rom, p) & 0xC000 == ROOM:
        rooms.append(p)
        p += 10
    while u16(rom, p) != NONE:
        areas.append(p)
        p += 11
    return start, rooms, areas, p + 2


def plan_maps_text(rom):
    out = ["; Maps from 100 on that have a plan: number of the plan, and a script flag that must be set, counted from 258",
           "; (- = none; the original uses none).", ""]
    for i in range(PLAN_MAPS):
        v = u16(rom, PLAN_OF_MAP + 2 * i)
        if v != NO_PLAN:
            out.append("map %03X plan %d flag %s" % (FIRST_MAP + i, v & 0xFF, "-" if v >> 8 == NO_FLAG else "%02X" % (v >> 8)))
    return "\n".join(out) + "\n"


def plan_maps_data(text):
    maps = [NO_PLAN] * PLAN_MAPS
    for where, w in lines(text):
        o = options(w, where, "map", "plan", "flag")
        i = hexa(o["map"], 3, where) - FIRST_MAP
        if not 0 <= i < PLAN_MAPS:
            raise MenuError("%s: the maps with a plan are %03X to %03X" % (where, FIRST_MAP, FIRST_MAP + PLAN_MAPS - 1))
        flag = NO_FLAG if o["flag"] == "-" else hexa(o["flag"], 2, where)
        if o["flag"] != "-" and flag > 0x27:
            raise MenuError("%s: the flag is 00 to 27, or -" % where)
        maps[i] = decimal(o["plan"], PLAN_NUMBERS - 1, where) | flag << 8
    d = Data(PLAN_OF_MAP)
    for v in maps:
        d.word(v)
    return d.link({}, "maps")


def plans_text(rom):
    import textrefs
    import textstream
    writer = textstream.Writer(textrefs.words(rom), {})
    by_place, _ = range_names()

    def far(o):
        place = u24(rom, o) & 0x3FFFFF
        return by_place.get(place, "%06X" % (0xC00000 | place))

    def says(o):
        got = writer.lines(textstream.parse(rom, u24(rom, o) & 0x3FFFFF, "window")[0], "window", {})
        return re.sub(r" +", " ", re.sub(r"<[^>]*>", "", " ".join(got)).replace("\\", "")).strip()
    out = ["; Plans of the dungeons. room: place in pixels, map, shape (0-3), two flags that change its picture (- = always set).",
           "; area: rectangle in pixels and the text that button A shows in it; the first that holds the cursor counts."]
    for n in range(PLAN_NUMBERS):
        if not u16(rom, PLANS + 2 * n):
            continue
        start, rooms, areas, _end = plan(rom, n)
        out += ["", "plan %d" % n, "    blocks %s tilemap %s" % (far(start), far(start + 3))]
        for o in rooms:
            x, y, m, f, g = (u16(rom, o + k) for k in range(0, 10, 2))
            out.append("    room x %-4d y %-4d map %03X shape %d flag %-3s flag2 %s" % (x & MAP_BITS, y, m & MAP_BITS, m >> 14, flag_text(f), flag_text(g)))
        for o in areas:
            x, y, w, h = (u16(rom, o + k) for k in range(0, 8, 2))
            out.append(("    area x %-4d y %-4d width %-4d height %-4d text %s" % (x, y, w, h, far(o + 8))).ljust(70) + " ; " + says(o + 8))
    return "\n".join(out) + "\n"


def plans_data(text):
    _by_place, by_name = range_names()

    def far(name, where):
        return by_name[name] if name in by_name else hexa(name, 6, where) & 0x3FFFFF
    plans, cur = {}, None
    for where, w in lines(text):
        if w[0] == "plan" and len(w) == 2:
            n = decimal(w[1], PLAN_NUMBERS - 1, where)
            if n == 0 or n in plans:
                raise MenuError("%s: plan %d cannot be given here" % (where, n))
            cur = plans[n] = [None, [], []]
        elif cur is None:
            raise MenuError("%s: want 'plan N'" % where)
        elif w[0] == "blocks":
            o = options(w, where, "blocks", "tilemap")
            cur[0] = far(o["blocks"], where), far(o["tilemap"], where)
        elif w[0] == "room":
            o = options(w[1:], where, "x", "y", "map", "shape", "flag", "flag2")
            cur[1].append((decimal(o["x"], MAP_BITS, where), decimal(o["y"], NONE, where),
                           hexa(o["map"], 4, where) & MAP_BITS | decimal(o["shape"], 3, where) << 14,
                           flag_value(o["flag"], where), flag_value(o["flag2"], where)))
        elif w[0] == "area":
            o = options(w[1:], where, "x", "y", "width", "height", "text")
            cur[2].append([decimal(o[k], MAP_BITS, where) for k in ("x", "y", "width", "height")] + [far(o["text"], where)])
        else:
            raise MenuError("%s: want 'blocks ...', 'room ...' or 'area ...'" % where)
    d, places = Data(PLANS), {}
    for n in range(PLAN_NUMBERS):
        if n in plans:
            d.here(n)
        else:
            d.word(0)
    for n in sorted(plans):
        head, rooms, areas = plans[n]
        if head is None or not rooms:
            raise MenuError("plan %d: want blocks, tilemap and a room" % n)
        places[n] = len(d.data)
        for o in head:
            d.far(as_written(o))
        for x, *more in rooms:
            d.word(x | ROOM)
            for v in more:
                d.word(v)
        for a in areas:
            for v in a[:4]:
                d.word(v)
            d.far(as_written(a[4]))
        d.word(NONE)
    return d.link(places, "plans")


def as_written(o):
    """An address as the original writes it: the upper half of a bank in $80-$BF, the lower half in $C0-$FF."""
    return o | (0x800000 if o & 0x8000 else 0xC00000)


class Table:
    def __init__(self, start, end, file, decode, encode):
        self.start, self.end, self.file, self.decode, self.encode = start, end, file, decode, encode

    def size(self, rom):
        return (self.end(rom) if callable(self.end) else self.end) - self.start


TABLES = {
    "Menu_PlaceLists": Table(PLACES, PLACES_END, "cursor_places.txt", places_text, places_data),
    "Shop_SpellCosts": Table(SPELL_COSTS, SPELL_COSTS + 2 * SPELLS, "spell_costs.txt", costs_text, costs_data),
    "Shop_Records": Table(SHOPS, SHOPS_END, "shops.txt", shops_text, shops_data),
    "Plan_OfMap": Table(PLAN_OF_MAP, PLAN_OF_MAP + 2 * PLAN_MAPS, "plan_maps.txt", plan_maps_text, plan_maps_data),
    "Plan_Records": Table(PLANS, plans_end, "plans.txt", plans_text, plans_data),
}


def encoded(assets, name):
    """(bytes, pointers) of a range from the file in the asset tree."""
    t = TABLES[name]
    path = os.path.join(assets, t.file)
    with open(path, encoding="utf-8") as f:
        try:
            return t.encode(f.read())
        except MenuError as e:
            raise MenuError("%s: %s" % (path, e))
