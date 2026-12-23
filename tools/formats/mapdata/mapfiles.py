"""Tables by map number in bank D9 as text: screen settings, camera limits, flag changes, chests, and the places of the vehicles.

    TABLES                      {name of the range: Table}
    Table.decode(rom) -> text of the file
    Table.encode(text) -> (bytes, [(offset, target, form)] of the pointers)

As in tools/formats/menus/menufiles.py, whose helpers are used here: a target is ("here", offset in the new bytes of the
same range). The formats are described in docs/formats/mapdata.md.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(os.path.dirname(HERE), "menus"))

from menufiles import (ROOT, Data, MenuError, Table, asset_dir, bcd, decimal, hexa, item_names, lines, options,     # noqa: E402,F401
                       snes, u16)

MAPS = 1110
SETTINGS, SETTINGS_END, WORDS, RECORD = 0x19C2AE, 0x19C57A, 70, 9
CAMERA, CAMERA_END = SETTINGS_END, 0x19CE26
CHANGES, CHANGES_END, FIRST_FLAG = 0x19D4E7, 0x19D859, 0x280
CHESTS, CHESTS_END, CHEST_FLAGS = 0x19D859, 0x19E507, 0x500
LANDINGS, PORTS, ROUTES, FLIGHTS, FLIGHTS_END = 0x19FADA, 0x19FAF3, 0x19FCFA, 0x19FD2C, 0x19FD98
MAP_BITS, LAYER2, SAME_FLAG, END = 0x1FFF, 0x2000, 0x4000, 0x8000
NEEDS_FLAG, TWO_ITEMS, GREAT, MONEY = 0x80, 0x40, 0x18, 0x8000
PADS = {0x0800: "up", 0x0400: "down", 0x0200: "left", 0x0100: "right"}
TURNS = ("down", "up", "left", "right")
CHANGE = ("map", "kind", "arrival", "x", "y")
WHOLE = 0xFF
SETTING = ("main", "sub", "select", "math", "bits", "maps", "mode", "moveX", "moveY")


def one_of(names, text, where):
    if text not in names:
        raise MenuError("%s: '%s' is none of %s" % (where, text, ", ".join(names)))
    return names.index(text)


def head(*text):
    return ["; " + t for t in text] + [""]


def goal_text(rom, p):
    """A map change: map, kind, arrival, x, y (8 bytes)."""
    return "map %03X kind %d arrival %d x %d y %d" % (u16(rom, p), rom[p + 2], rom[p + 3], u16(rom, p + 4), u16(rom, p + 6))


def goal_data(d, o, where, x="x", y="y"):
    d.word(hexa(o["map"], 3, where))
    d.byte(decimal(o["kind"], 255, where), decimal(o["arrival"], 255, where))
    d.word(decimal(o[x], 0xFFFF, where))
    d.word(decimal(o[y], 0xFFFF, where))


# ----------------------------------------------------------------------------------------------- settings of the screen
def settings_text(rom):
    out = head("Settings of the screen, chosen by a number in the load script of a map (its bits 0-5). Hexadecimal bytes:",
               "main, sub = layers of the main and the sub screen (TM, TS); select, math = colour math (CGWSEL, CGADSUB);",
               "bits, maps, mode, moveX, moveY: see docs/formats/mapdata.md")
    for i in range(1, (SETTINGS_END - SETTINGS - 2 * WORDS) // RECORD + 1):
        p = SETTINGS & 0x3F0000 | u16(rom, SETTINGS + 2 * i)
        out.append("screen %02d " % i + " ".join("%s %02X" % (n, rom[p + k]) for k, n in enumerate(SETTING)))
    return "\n".join(out) + "\n"


def settings_data(text):
    d, records, places = Data(SETTINGS), [], {}
    for where, w in lines(text):
        o = options(w, where, "screen", *SETTING)
        if decimal(o["screen"], 99, where) != len(records) + 1:
            raise MenuError("%s: the screens are numbered from 1 on without a gap" % where)
        records.append([hexa(o[n], 2, where) for n in SETTING])
    if len(records) >= WORDS:
        raise MenuError("more than %d screens" % (WORDS - 1))
    d.word(0)
    for i in range(1, WORDS):
        if i <= len(records):
            d.here("screen%d" % i)
        else:
            d.word(0)
    for i, r in enumerate(records, 1):
        places["screen%d" % i] = len(d.data)
        d.byte(*r)
    return d.link(places, "screens")


# ---------------------------------------------------------------------------------------------------- limits of the camera
def camera_text(rom):
    out = head("Part of a map that the camera can show, in screens of 256 pixels: first column and row, number of columns and rows.",
               "A map without a line is seen as a whole.")
    for m in range(MAPS):
        a, b = rom[CAMERA + 2 * m:CAMERA + 2 * m + 2]
        if (a, b) != (WHOLE, WHOLE):
            out.append("map %03X left %d top %d width %d height %d" % (m, a & 15, b & 15, a >> 4, b >> 4))
    return "\n".join(out) + "\n"


def camera_data(text):
    data = bytearray([WHOLE]) * (2 * MAPS)
    seen = set()
    for where, w in lines(text):
        o = options(w, where, "map", "left", "top", "width", "height")
        m = hexa(o["map"], 3, where)
        if m >= MAPS or m in seen:
            raise MenuError("%s: map %s is out of range or has a line already" % (where, o["map"]))
        seen.add(m)
        n = {k: decimal(o[k], 15, where) for k in ("left", "top", "width", "height")}
        data[2 * m:2 * m + 2] = n["width"] << 4 | n["left"], n["height"] << 4 | n["top"]
        if data[2 * m] == WHOLE:
            raise MenuError("%s: left 15 width 15 means the whole map" % where)
    return bytes(data), []


# ------------------------------------------------------------------------------------------- pieces that a flag changes
def changes_text(rom):
    out = head("Pieces of maps that change when a script flag is set, applied when the map is loaded; places and sizes in blocks.",
               "piece = a rectangle is copied from another place of the same map, block = one block is written.",
               "The flags have no number in the ROM: they are counted from %03X on, without a gap." % FIRST_FLAG)
    p, flag = CHANGES, FIRST_FLAG - 1
    while not u16(rom, p) & END:
        m = u16(rom, p)
        if not m & SAME_FLAG:
            flag += 1
            out.append("flag %03X" % flag)
        layer = 2 if m & LAYER2 else 1
        if u16(rom, p + 2) == 0xFFFF:
            out.append("    block map %03X layer %d number %03X toX %d toY %d" % (m & MAP_BITS, layer, u16(rom, p + 4), rom[p + 6], rom[p + 7]))
        else:
            out.append("    piece map %03X layer %d fromX %d fromY %d width %d height %d toX %d toY %d" % (
                (m & MAP_BITS, layer) + tuple(rom[p + 2:p + 8])))
        p += 8
    return "\n".join(out) + "\n"


def changes_data(text):
    d, flag, first = Data(CHANGES), FIRST_FLAG - 1, True
    for where, w in lines(text):
        if w[0] == "flag" and len(w) == 2:
            if first and flag >= FIRST_FLAG:
                raise MenuError("%s: flag %03X has no change" % (where, flag))
            flag, first = flag + 1, True
            if hexa(w[1], 3, where) != flag:
                raise MenuError("%s: flag %03X comes next" % (where, flag))
            continue
        if flag < FIRST_FLAG or w[0] not in ("piece", "block"):
            raise MenuError("%s: want 'flag', 'piece' or 'block'" % where)
        names = ("number",) if w[0] == "block" else ("fromX", "fromY", "width", "height")
        o = options(w[1:], where, "map", "layer", *names, "toX", "toY")
        m = hexa(o["map"], 3, where)
        d.word(m | (0, LAYER2)[one_of(("1", "2"), o["layer"], where)] | (0 if first else SAME_FLAG))
        first = False
        if w[0] == "block":
            d.word(0xFFFF)
            d.word(hexa(o["number"], 3, where))
        else:
            d.byte(*(decimal(o[k], 255, where) for k in names))
            if d.data[-4:-2] == b"\xff\xff":
                raise MenuError("%s: fromX 255 fromY 255 means one block" % where)
        d.byte(decimal(o["toX"], 255, where), decimal(o["toY"], 255, where))
    if first:
        raise MenuError("the last flag has no change")
    d.word(0xFFFF)
    return bytes(d.data), []


# ------------------------------------------------------------------------------------------------------------------ chests
def inside_text(word):
    return "money %X" % (word & 0x7FFF) if word & MONEY else "item %02X" % word


def inside_data(kind, value, where):
    return MONEY | bcd(value, 4, where) if one_of(("item", "money"), kind, where) else hexa(value, 3, where)


def chests_text(rom):
    names = item_names(rom)
    starts = [CHESTS & 0x3F0000 | u16(rom, CHESTS + 2 * m) for m in range(MAPS)]
    common = max(set(starts), key=starts.count)
    out = head("Chests of each map: place in blocks, what is inside (item 00 = nothing; money in decimal digits), great 1 = the pose for",
               "a great item, own flag (3 digits) that is set when it has been opened. needs = flag without which it does not open;",
               "if, then = flag and what is inside when that flag is set. Every other map has the list 'others'.")
    p = CHESTS + 2 * MAPS
    while p < CHESTS_END:
        here = [m for m, s in enumerate(starts) if s == p]
        out.append("others" if p == common else "map " + " ".join("%03X" % m for m in here))
        while rom[p] != 0xFF:
            x, y, kind = rom[p:p + 3]
            line = "    chest x %d y %d" % (x, y)
            p += 3
            if kind & (NEEDS_FLAG | TWO_ITEMS):
                line += " %s %03X" % ("needs" if kind & NEEDS_FLAG else "if", u16(rom, p))
                p += 2
            item = u16(rom, p)
            line += " " + inside_text(item)
            if kind & TWO_ITEMS and not kind & NEEDS_FLAG:
                p += 2
                line += " then " + inside_text(u16(rom, p))
            if kind & GREAT:
                line += " great %d" % ((kind & GREAT) >> 3)
            line += " flag %03X" % (CHEST_FLAGS + u16(rom, p + 2))
            p += 4
            out.append(line.ljust(52) + ("; " + names[item] if not item & MONEY else "") if item < 0x100 or item & MONEY else line)
            out[-1] = out[-1].rstrip()
        p += 1
    return "\n".join(out) + "\n"


def chest_data(d, words, where):
    """One line behind the word 'chest'."""
    w = list(words)
    branch = None
    if "then" in w:
        i = w.index("then")
        if len(w) < i + 3 or "if" not in w or "needs" in w:
            raise MenuError("%s: 'then' wants what is inside and an 'if'" % where)
        branch = w[i + 1:i + 3]
        del w[i:i + 3]
    o = dict(zip(w[::2], w[1::2]))
    inside = [k for k in ("item", "money") if k in o]
    want = {"x", "y", "flag"} | set(inside) | ({"if"} if branch else set())
    if len(inside) != 1 or len(w) != 2 * len(o) or not want <= set(o) or set(o) - want - {"needs", "great"}:
        raise MenuError("%s: want x, y, item or money, flag; and needs, if .. then, great" % where)
    kind = decimal(o.get("great", "0"), 3, where) << 3 | (NEEDS_FLAG if "needs" in o else TWO_ITEMS if branch else 0)
    x = decimal(o["x"], 254, where)
    d.byte(x, decimal(o["y"], 255, where), kind)
    if kind & (NEEDS_FLAG | TWO_ITEMS):
        d.word(hexa(o["needs" if "needs" in o else "if"], 3, where))
    d.word(inside_data(inside[0], o[inside[0]], where))
    if branch:
        d.word(inside_data(branch[0], branch[1], where))
    own = hexa(o["flag"], 3, where) - CHEST_FLAGS
    if own < 0:
        raise MenuError("%s: the flag of a chest is %03X or higher" % (where, CHEST_FLAGS))
    d.word(own)


def chests_data(text):
    lists, of_map, common = [], {}, None
    for where, w in lines(text):
        if w == ["others"] or w[0] == "map":
            name = "list%d" % len(lists)
            for m in w[1:]:
                if hexa(m, 3, where) >= MAPS or int(m, 16) in of_map:
                    raise MenuError("%s: map %s is out of range or has a list already" % (where, m))
                of_map[int(m, 16)] = name
            if w == ["others"]:
                if common:
                    raise MenuError("%s: a second 'others'" % where)
                common = name
            lists.append((name, []))
        elif w[0] == "chest" and lists:
            lists[-1][1].append((where, w[1:]))
        else:
            raise MenuError("%s: want 'map', 'others' or 'chest'" % where)
    if not common:
        raise MenuError("there is no list 'others'")
    d, places = Data(CHESTS), {}
    for m in range(MAPS):
        d.here(of_map.get(m, common))
    for name, entries in lists:
        places[name] = len(d.data)
        for where, w in entries:
            chest_data(d, w, where)
        d.byte(0xFF)
    return d.link(places, "chests")


# ---------------------------------------------------------------------------------------------------------------- vehicles
def landings_text(rom):
    out = head("Landing places of the plane on the world map, in tiles: the field where it can come down.",
               "outX, outY (pixels) are not read by the game: it computes the start of the landing from x and y.")
    p = LANDINGS
    while rom[p] != 0xFF:
        out.append("landing x %d y %d width %d height %d outX %d outY %d" % (tuple(rom[p:p + 4]) + (u16(rom, p + 4), u16(rom, p + 6))))
        p += 8
    return "\n".join(out) + "\n"


def field_data(d, o, where):
    d.byte(decimal(o["x"], 254, where), *(decimal(o[k], 255, where) for k in ("y", "width", "height")))


def landings_data(text):
    d = Data(LANDINGS)
    for where, w in lines(text):
        if w[0] != "landing":
            raise MenuError("%s: want 'landing'" % where)
        o = options(w[1:], where, "x", "y", "width", "height", "outX", "outY")
        field_data(d, o, where)
        d.word(decimal(o["outX"], 0xFFFF, where))
        d.word(decimal(o["outY"], 0xFFFF, where))
    d.byte(0xFF)
    return bytes(d.data), []


def ports_text(rom):
    out = head("Ports of the world map, in tiles: where the player goes aboard or ashore when the pad and the look have this direction.",
               "With a map (not 000) the port leads there instead: kind, arrival, toX, toY as in every map change.")
    p = PORTS
    while rom[p] != 0xFF:
        pad = u16(rom, p + 4)
        if pad not in PADS:
            raise MenuError("%s: pad %04X" % (snes(p), pad))
        out.append("port x %d y %d width %d height %d pad %s map %03X kind %d arrival %d toX %d toY %d" % (
            tuple(rom[p:p + 4]) + (PADS[pad], u16(rom, p + 6), rom[p + 8], rom[p + 9], u16(rom, p + 10), u16(rom, p + 12))))
        p += 14
    return "\n".join(out) + "\n"


def ports_data(text):
    d, pads = Data(PORTS), {n: v for v, n in PADS.items()}
    for where, w in lines(text):
        if w[0] != "port":
            raise MenuError("%s: want 'port'" % where)
        o = options(w[1:], where, "x", "y", "width", "height", "pad", "map", "kind", "arrival", "toX", "toY")
        field_data(d, o, where)
        d.word(pads[list(pads)[one_of(tuple(pads), o["pad"], where)]])
        goal_data(d, o, where, "toX", "toY")
    d.byte(0xFF)
    return bytes(d.data), []


def routes_text(rom):
    out = head("Sea routes of the ship by number: legs of so many tiles in a direction, then the map change at the end.")
    n = (u16(rom, ROUTES) - (ROUTES & 0xFFFF)) // 2
    for i in range(n):
        p = ROUTES & 0x3F0000 | u16(rom, ROUTES + 2 * i)
        out.append("route %d" % (i + 1))
        while u16(rom, p) != 0xFFFF:
            out.append("    sail %s tiles %d" % (TURNS[rom[p + 1]], rom[p]))
            p += 2
        out.append("    end " + goal_text(rom, p + 2))
    return "\n".join(out) + "\n"


def routes_data(text):
    routes = []
    for where, w in lines(text):
        if w[0] == "route" and len(w) == 2:
            if routes and routes[-1][1] is None or decimal(w[1], 99, where) != len(routes) + 1:
                raise MenuError("%s: the routes are numbered from 1 on, each has an end" % where)
            routes.append([[], None])
        elif not routes or routes[-1][1] is not None:
            raise MenuError("%s: want 'route'" % where)
        elif w[0] == "sail" and len(w) == 4 and w[2] == "tiles":
            routes[-1][0].append((decimal(w[3], 127, where), one_of(TURNS, w[1], where)))
        elif w[0] == "end":
            if not routes[-1][0]:
                raise MenuError("%s: a route has one leg at least" % where)
            routes[-1][1] = where, options(w[1:], where, *CHANGE)
        else:
            raise MenuError("%s: want 'sail DIRECTION tiles N' or 'end'" % where)
    if not routes or routes[-1][1] is None:
        raise MenuError("the last route has no end")
    d, places = Data(ROUTES), {}
    for i in range(len(routes)):
        d.here("route%d" % i)
    for i, (legs, (where, o)) in enumerate(routes):
        places["route%d" % i] = len(d.data)
        for leg in legs:
            d.byte(*leg)
        d.word(0xFFFF)
        goal_data(d, o, where)
    return d.link(places, "routes")


def flights_text(rom):
    out = head("Flights of the bird by number: the place on the world map it flies to (pixels), then the map change there.")
    for i in range((FLIGHTS_END - FLIGHTS) // 12):
        p = FLIGHTS + 12 * i
        out.append("flight %d goalX %d goalY %d %s" % (i, u16(rom, p), u16(rom, p + 2), goal_text(rom, p + 4)))
    return "\n".join(out) + "\n"


def flights_data(text):
    d, n = Data(FLIGHTS), 0
    for where, w in lines(text):
        o = options(w, where, "flight", "goalX", "goalY", *CHANGE)
        if decimal(o["flight"], 255, where) != n:
            raise MenuError("%s: flight %d comes next" % (where, n))
        n += 1
        d.word(decimal(o["goalX"], 0xFFF, where))
        d.word(decimal(o["goalY"], 0xFFF, where))
        goal_data(d, o, where)
    return bytes(d.data), []


TABLES = {
    "Screen_Settings": Table(SETTINGS, SETTINGS_END, "screens.txt", settings_text, settings_data),
    "Camera_Limits": Table(CAMERA, CAMERA_END, "camera.txt", camera_text, camera_data),
    "Map_FlagChanges": Table(CHANGES, CHANGES_END, "flag_changes.txt", changes_text, changes_data),
    "Map_Chests": Table(CHESTS, CHESTS_END, "chests.txt", chests_text, chests_data),
    "World_Landings": Table(LANDINGS, PORTS, "landings.txt", landings_text, landings_data),
    "World_Ports": Table(PORTS, ROUTES, "ports.txt", ports_text, ports_data),
    "World_Routes": Table(ROUTES, FLIGHTS, "routes.txt", routes_text, routes_data),
    "World_Flights": Table(FLIGHTS, FLIGHTS_END, "flights.txt", flights_text, flights_data),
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
