"""Where the texts of the ROM are and what refers to each of them.

Everything starts at a reference:

    COP      the services that show text ($1B $1D $6B: word; $1C $1E $6C: bank and word) in the script banks
    table    the pointer tables of the text engine and of the menus
    text     jumps, calls and tables named inside a text that was found
    code     addresses loaded by a routine (LOADED below)
    list     the name of a place stands behind the actor list of its map (Map_AddStartActor)
    area     the 24-bit pointers in the records of the area maps (table D9:F046)

Texts that nothing names are added from the bytes between them (UNUSED and `leftovers`).

    collect(rom) -> Inventory
"""
import bisect
import collections
import glob
import os
import re

import textstream as S

SCRIPT_BANKS = range(0x04, 0x1A)
NEAR = {0x1B: "window", 0x1D: "window", 0x6B: "sprite"}
FAR = {0x1C: "window", 0x1E: "window", 0x6C: "sprite"}

SPEAKERS, WORDS1, WORDS2 = 0x12C5CD, 0x12C793, 0x12D2BB
# tables read by the engine or by a menu routine: start, entries
TABLES = {
    0x05975D: 6,            # button names, E3 (85:970E)
    0x1281A4: 256,          # item names
    0x1283A4: 256,          # the same without indent
    0x128EA4: 200,          # item descriptions; the byte in front of each is read by 85:CEEC
    SPEAKERS: 25,
}
DICTIONARIES = {WORDS1: 256, WORDS2: 256}
DESCRIPTIONS = 0x128EA4
DEFAULT_NAME = 0x12C5FF
# texts whose address a routine loads: site of the instruction, text, kind
LOADED = [
    (0x0780AB, 0x12E1BE, "window"), (0x078239, 0x12E241, "window"), (0x078242, 0x12E23F, "window"), (0x078249, 0x12E1BE, "window"),
    (0x078728, 0x12E1F3, "window"), (0x078735, 0x12E28C, "window"), (0x07873B, 0x12E2BE, "sprite"), (0x0787F6, 0x12E23F, "window"),
    (0x0787FD, 0x12E21E, "window"), (0x0788C9, 0x12E2D2, "sprite"), (0x0788D0, 0x12E241, "window"),
    (0x07CB0D, 0x12E244, "window"), (0x07CB5E, 0x12E268, "window"), (0x0580B9, 0x058004, "sprite"),
]
SLOTS = (0x12E244, 0x12E268)            # three texts of SLOT_SIZE bytes each: 87:CB08 adds the size
SLOT_SIZE = 12
STAFF, STAFF_END = 0x07ED24, 0x07F357   # loaded at C7:CF0E, own reader at 87:EBFD
PLACES = 0x12BC4B                       # 14-byte records: text, corners, flag, next record
AREA_MAPS, AREA_MAPS_END = 0x19F046, 0x19F9C0
MAP_LISTS = (0x028000, 0x038000)
MAPS = 1110
# texts without a reference that do not lie directly behind another text
UNUSED = (0x089BF2, 0x08DE5B, 0x08DE8C, 0x08DEAD, 0x0CFDC2, 0x0CFDDA, 0x0DC90E, 0x0DC9A0, 0x0DCA35, 0x11FE2B, 0x13CA06, 0x169065, 0x16F95E)


def u16(d, o):
    return d[o] | d[o + 1] << 8


class Text:
    __slots__ = ("start", "end", "kind", "items", "refs", "form")

    def __init__(self, start, end, kind, items, form="text"):
        self.start, self.end, self.kind, self.items, self.form = start, end, kind, items, form
        self.refs = []                  # (why, offset of the 16-bit field or None)


def code_map():
    """(sorted ranges of traced code, places of the COP instructions with parameters), from the code maps in db/modules."""
    code, known = [], set()
    for path in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../db/modules/*/code.txt")):
        with open(path, encoding="utf-8") as f:
            for line in f:
                m = re.match(r"(code|copargs) (\w\w):(\w{4})(?:-\w\w:(\w{4}))?", line)
                if m:
                    bank, a = (int(m[2], 16) & 0x3F) << 16, int(m[3], 16)
                    if m[1] == "copargs":
                        known.add(bank | a)
                    else:
                        code.append((bank | a, bank + (int(m[4], 16) or 0x10000)))
    return sorted(code), known


class Inventory:
    def __init__(self, rom):
        self.rom = rom
        self.texts = {}                 # start -> Text
        self.tables = {}                # start -> (entries, kind of the texts)
        self.table_refs = collections.defaultdict(list)
        self.rejected = []
        self.maps = {}                  # script start -> maps that use it
        self.names = {}                 # text behind an actor list -> maps
        self.fields = {}                # offset of a 16-bit field -> (offset it names, why)

    # -- one text and what it names
    def add(self, start, kind, why, field=None, strict=True):
        t = self.texts.get(start)
        if t is None:
            try:
                items, end = S.parse(self.rom, start, kind)
            except S.TextError as e:
                if strict:
                    raise
                self.rejected.append((start, why, field, str(e)))
                return None
            t = self.texts[start] = Text(start, end, kind, items)
            for f, to, code in S.targets(items, kind):
                self.fields[f] = (to, "text")
                if code == 0xCE:
                    self.table_refs[to].append((f, kind))
                else:
                    self.add(to, kind, "text", f)
        t.refs.append((why, field))
        if field is not None:
            self.fields[field] = (start, why)
        return t

    def table(self, start, count, kind):
        if start in self.tables:
            return
        self.tables[start] = (count, kind)
        for i in range(count):
            o = start + 2 * i
            p = u16(self.rom, o)
            if p >= 0x8000:
                self.add(start & 0x3F0000 | p, kind, "table", o)

    # -- the kinds of reference
    def cops(self):
        """Pairs of bytes $02 n. Inside the code that the code map knows, only the starts of COP instructions count."""
        rom = self.rom
        code, known = code_map()
        for bank in SCRIPT_BANKS:
            for m in re.finditer(rb"(?=\x02([\x1b\x1d\x6b\x1c\x1e\x6c]))", rom[bank << 16 | 0x8000:(bank + 1) << 16]):
                o = (bank << 16 | 0x8000) + m.start()
                n = rom[o + 1]
                k = bisect.bisect_right(code, (o, 1 << 24)) - 1
                if k >= 0 and o < code[k][1] and o not in known:
                    continue
                if n in NEAR:
                    field, to, kind = o + 2, bank << 16 | u16(rom, o + 2), NEAR[n]
                elif rom[o + 2] & 0xC0 == 0x80:
                    field, to, kind = o + 3, (rom[o + 2] & 0x3F) << 16 | u16(rom, o + 3), FAR[n]
                else:
                    continue
                if to & 0xFFFF < 0x8000 or not self.is_text(to, kind):
                    self.rejected.append((to, "COP $%02X" % n, field, "no text there"))
                    continue
                self.add(to, kind, "COP $%02X" % n, field)

    def is_text(self, o, kind):
        """True when the bytes read as text from the first to the end code and every character has a picture."""
        try:
            items, end = S.parse(self.rom, o, kind)
        except S.TextError:
            return False
        return all(c >= 0xC0 or c in S.CHARS for _o, c, _a in items) and (end - o > 1 or items[0][1] in (0xD3, 0xD4, 0xD7))

    def open_tables(self):
        """Tables that a text names: they end where the first text they name begins, or at the next table."""
        while True:
            new = [t for t in sorted(self.table_refs) if t not in self.tables]
            if not new:
                return
            t = new[0]
            if t in TABLES:
                self.table(t, TABLES[t], "window")
                continue
            n, low = 0, 0x10000
            while t + 2 * n < (t & 0x3F0000) + low and (n == 0 or t + 2 * n not in self.texts and t + 2 * n not in self.table_refs):
                p = u16(self.rom, t + 2 * n)
                if p > t & 0xFFFF:
                    low = min(low, p)
                n += 1
            self.table(t, n, "window")

    def places(self):
        o = PLACES
        while u16(self.rom, o):
            self.add(PLACES & 0x3F0000 | u16(self.rom, o), "sprite", "place", o)
            o += 14

    def area_maps(self):
        """Second part of each area: records of 11 bytes that end with the address of a text."""
        rom = self.rom
        for o in range(AREA_MAPS, AREA_MAPS_END - 2):
            to = 0x120000 | u16(rom, o)
            if rom[o + 2] == 0x92 and to >= 0x128000 and rom[to:to + 3] == b"\xC4\x00\xDB":
                self.add(to, "window", "area", o)

    def lists(self):
        """The actor lists of all maps: their scripts say which map a bank's texts belong to, and the bytes
        behind a list are the name of the place."""
        rom = self.rom

        def script(o, m):
            self.maps.setdefault((rom[o + 2] & 0x3F) << 16 | u16(rom, o), set()).add(m)

        def walk(o, m, seen):
            while o not in seen:
                seen.add(o)
                b = rom[o]
                if b == 0xFF:
                    self.names.setdefault(o + 1, set()).add(m)
                    return
                if b == 0xFC:
                    o += 1
                elif b in (0xFE, 0xFB):
                    script(o + 2, m)
                    o += 5
                elif b == 0xFD:
                    script(o + 4, m)
                    o += 7
                elif b == 0xF0:
                    o += 7
                elif b == 0xFA:
                    o += 1
                    while u16(rom, o) & 0x7000:
                        o += 2
                    walk(o & 0x3F0000 | u16(rom, o + 2), m, seen)
                    o += 4
                else:
                    script(o + 4, m)
                    o += 16 if rom[o + 3] & 0xC0 == 0xC0 else 10
        for table in MAP_LISTS:
            for m in range(MAPS):
                p = u16(rom, table + 2 * m)
                if p:
                    walk((table & 0x3F0000 | p) + 2, m, set())

    def leftovers(self):
        """Texts that nothing names: they lie behind another text, one directly after the other."""
        for o in UNUSED:
            self.add(o, "window", "")
        for t in sorted(self.texts.values(), key=lambda t: t.start):
            if t.start >> 16 not in SCRIPT_BANKS or t.form != "text":
                continue
            o = t.end
            while o not in self.texts and o not in self.tables and o & 0xFFFF:
                items = None
                for kind in ("window", "sprite"):
                    if self.is_text(o, kind):
                        items, end = S.parse(self.rom, o, kind)
                        break
                if items is None:
                    break
                letters = sum(0x21 <= c <= 0x5A for _o, c, _a in items)
                nxt = end in self.texts or end in self.tables
                inside = {i[0] for i in items}
                if letters < 3 and not nxt or any(s in self.texts and s not in inside for s in range(o + 1, end)):
                    break
                self.add(o, kind, "", strict=False)
                o = end
        # a text that is not used can name a table that is gone
        for to in [t for t in self.table_refs if t not in self.tables]:
            for f, _kind in self.table_refs.pop(to):
                del self.fields[f]

    def flags(self):
        """The byte in front of each item description."""
        return {(DESCRIPTIONS & 0x3F0000 | u16(self.rom, DESCRIPTIONS + 2 * i)) - 1 for i in range(TABLES[DESCRIPTIONS])}

    def ranges(self):
        """[(start, end)]: texts and tables that touch, as one range each; not across the start of a table."""
        spans = [(t.start, t.end) for t in self.texts.values()] + [(a, a + 2 * n) for a, (n, _k) in self.tables.items()]
        spans += [(a, dictionary_end(self.rom, a)) for a in DICTIONARIES] + [(STAFF, STAFF_END)]
        spans += [(o, o + 1) for o in self.flags()]
        out = []
        for s, e in sorted(spans):
            if out and s <= out[-1][1] and s >> 16 == out[-1][0] >> 16:
                out[-1][1] = max(out[-1][1], e)
            else:
                out.append([s, e])
        return [tuple(x) for x in out]


def dictionary_end(rom, table):
    """The offset behind the last word of the dictionary."""
    last = max(u16(rom, table + 2 * i) for i in range(DICTIONARIES[table]))
    return rom.index(0xD4, table & 0x3F0000 | last) + 1


def words(rom):
    """The two dictionaries as the engine prints them, each word without its end code."""
    out = []
    for table, n in DICTIONARIES.items():
        got = []
        for i in range(n):
            o = table & 0x3F0000 | u16(rom, table + 2 * i)
            got.append(bytes(rom[o:rom.index(0xD4, o)]))
        out.append(got)
    return out


def collect(rom):
    inv = Inventory(rom)
    inv.lists()
    inv.scripts = sorted(inv.maps)
    for o, maps in sorted(inv.names.items()):
        if rom[o] != 0xD4:
            inv.add(o, "sprite", "list")
    inv.cops()
    for site, to, kind in LOADED:
        inv.add(to, kind, "code", site + 1)
    for base in SLOTS:
        for i in (1, 2):
            inv.add(base + i * SLOT_SIZE, "window", "code")
    inv.places()
    inv.area_maps()
    for t in (0x05975D, SPEAKERS):
        inv.table(t, TABLES[t], "window")
    for t in (0x1281A4, 0x1283A4, DESCRIPTIONS):
        inv.table(t, TABLES[t], "window")
    inv.open_tables()
    inv.add(DEFAULT_NAME, "window", "")
    return inv
