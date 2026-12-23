"""Exits and actor lists of the maps as text, one file for each map.

    book_of_rom(rom) -> {name of the file: text}
    ranges(rom)      -> [Range]: the codec ranges, the table with all exits and one for each piece of an actor list
    Tree(folder)     .data(name of the range) -> (bytes, [(offset, target, form)] of the pointers)

A target is ("here", offset in the new bytes of the same range) or an address of the ROM. In the bytes it stands as if
every range began where it does in the original. The formats are described in docs/formats/maplists.md.
"""
import collections
import functools
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(os.path.dirname(HERE), "menus"))

from menufiles import ROOT, MenuError, asset_dir, decimal, hexa, lines, snes, u16, u24     # noqa: E402,F401

MAPS = 1110
EXITS, EXITS_END = 0x018000, 0x01F3EE
TABLES = (0x028000, 0x038000)
NAME_END, END = 0xD4, 0xFF
BEHIND, UNPLACED, PLACED, TASK, JUMP, TURNED = 0xFC, 0xFE, 0xFD, 0xFB, 0xFA, 0xF0
ATTR, BREAK = 0xC1, 0xC0                    # bits of the first byte of an actor; bits of param that ask for a break script
LAYOUT = "layout.txt"
SAME = "same"                               # graphics of the entry before: address 0
WORDS = {0x4000: "or", 0x2000: "and", 0x1000: "xor"}     # how a flag of a jump goes with the next one
UNLESS = 0x8000

Range = collections.namedtuple("Range", "name start end")


def script_names():
    """({address: name}, {name: address}) from the labels of the database: the first for the comments, the second for what
    an editor writes in place of an address."""
    of, at = {}, {}
    for path in glob.glob(os.path.join(ROOT, "db", "modules", "*", "labels.txt")):
        with open(path, encoding="utf-8") as f:
            for m in re.finditer(r"^([0-9A-F]{2}):([0-9A-F]{4})\s+\w+\s+(\w+)", f.read(), re.M):
                a = int(m[1], 16) << 16 | int(m[2], 16)
                of[a], at[m[3]] = m[3], a
    return of, at


def map_names(rom, places):
    """{place: name of the map there}, for the comments."""
    import textrefs
    import textstream
    writer = textstream.Writer(textrefs.words(rom), {})
    return {o: re.sub(r"<[^>]*>", "", " ".join(writer.lines(textstream.parse(rom, o, "window")[0], "window", {}))).strip("\\ ") for o in places}


def far(value):
    return "%02X:%04X" % (value >> 16, value & 0xFFFF)


class Rom:
    """The lists of the ROM, read once."""

    def __init__(self, rom):
        self.rom = rom
        self.of = script_names()[0]
        self.pieces = {}                    # start -> (map, number of the piece, end)
        self.named = self.named_pieces()
        for table in TABLES:
            starts = [(u16(rom, table + 2 * m), m) for m in range(MAPS)]
            main = {table & 0x3F0000 | v for v, _m in starts if v}
            for v, m in starts:
                if v:
                    self.walk(table & 0x3F0000 | v, m, main)

    @staticmethod
    @functools.lru_cache(None)
    def named_pieces():
        """Places of the names of maps that the codec `text` has as ranges of its own."""
        with open(os.path.join(ROOT, "db", "assets", "text.txt"), encoding="utf-8") as f:
            return {int(m[1]) << 16 | int(m[2], 16) for m in re.finditer(r"^C([23]):([0-9A-F]{4})\s", f.read(), re.M)}

    def walk(self, start, m, main):
        """The piece at `start` and those that its jumps lead to."""
        todo, number = [start], 0
        while todo:
            first = todo.pop(0)
            if first in self.pieces or first in main and first != start:
                continue
            number += 1
            o, goals = first + (2 if first == start else 0), []
            while self.rom[o] != END:
                n, goal = self.entry(o)
                if goal is not None:
                    goals.append(goal)
                o += n
            o += 1
            if o not in self.named:
                if self.rom[o] != NAME_END:
                    raise MenuError("%s: neither a name nor an empty one" % snes(o))
                o += 1
            self.pieces[first] = m, number, o
            todo += [g for g in goals if not first <= g < o]

    def entry(self, o):
        """(length, place a jump leads to or None) of the entry at o"""
        k = self.rom[o]
        if k == BEHIND:
            return 1, None
        if k in (UNPLACED, TASK):
            return 5, None
        if k in (PLACED, TURNED):
            return 7, None
        if k == JUMP:
            q = o + 1
            while u16(self.rom, q) & 0xF800 and not u16(self.rom, q) & UNLESS:
                q += 2
            return q + 4 - o, o & 0x3F0000 | u16(self.rom, q + 2)
        if k & ~ATTR:
            raise MenuError("%s: an entry $%02X is not known" % (snes(o), k))
        return 16 if self.rom[o + 3] & BREAK == BREAK else 10, None

    # ------------------------------------------------------------------------------------------------ actor lists
    def script(self, o):
        return "script " + far(u24(self.rom, o)), self.of.get(0xC00000 | u24(self.rom, o) & 0x3FFFFF, "")

    def actors(self, start):
        """The lines of one piece."""
        rom, (m, number, end) = self.rom, self.pieces[start]
        if number == 1:
            out = ["actors flags %02X screen %d layout %d" % (rom[start], rom[start + 1] & 63, rom[start + 1] >> 6)]
        else:
            out = ["part %d" % number]
        o, places = start + (2 if number == 1 else 0), {}
        body = []
        while rom[o] != END:
            k, note = rom[o], ""
            body.append((o, None))
            if k == BEHIND:
                text = "behind"
            elif k == UNPLACED:
                text, note = self.script(o + 2)
                text = "unplaced param %02X %s" % (rom[o + 1], text)
            elif k == TASK:
                text, note = self.script(o + 2)
                text = "task param %02X %s" % (rom[o + 1], text)
            elif k == PLACED:
                text, note = self.script(o + 4)
                text = "helper x %d y %d param %02X %s" % (*rom[o + 1:o + 4], text)
            elif k == TURNED:
                text = "turned width %d height %d bits %02X data %s" % (*rom[o + 1:o + 4], far(u24(rom, o + 4)))
            elif k == JUMP:
                text = self.jump(o, start, end, places)
            else:
                text, note = self.script(o + 4)
                text = "actor x %d y %d param %02X %s graphics %s" % (*rom[o + 1:o + 4], text, far(u24(rom, o + 7)) if u24(rom, o + 7) else SAME)
                if k:
                    text += " attr %02X" % k
                if rom[o + 3] & BREAK == BREAK:
                    text += " break %s flag %03X change %d" % (far(u24(rom, o + 10)), u16(rom, o + 13), rom[o + 15])
            body[-1] = o, text.ljust(76) + "  ; " + note if note else text
            o += self.entry(o)[0]
        body.append((o, None))
        for at, text in body:
            if at in places:
                out.append("  " + places.pop(at) + ":")
            if text:
                out.append("    " + text)
        if places:
            raise MenuError("%s: a jump leads into an entry" % snes(start))
        return out

    def jump(self, o, start, end, places):
        q, text = o + 1, ""
        while True:
            w = u16(self.rom, q)
            q += 2
            last = w & UNLESS or not w & 0xF800
            text += "%03X" % (w & (0x7FFF if last else 0x7FF))
            if last:
                break
            text += " %s " % WORDS[w & 0x7800]
        goal = o & 0x3F0000 | u16(self.rom, q)
        if start <= goal < end:
            name = places.setdefault(goal, "skip%d" % (len(places) + 1) if goal not in places else "")
        else:
            m, number, _end = self.pieces[goal]
            if m != self.pieces[start][0]:
                raise MenuError("%s: a jump leads to the list of another map" % snes(o))
            name = "part%d" % number
        return "jump %s %s %s" % (name, "unless" if w & UNLESS else "if", text)

    # ------------------------------------------------------------------------------------------------------ exits
    def goal(self, o):
        """(line, length) of a map change with a flag; None for the length: it is the last."""
        rom, flag = self.rom, u16(self.rom, o)
        if flag == 0xFFFF:
            return "nowhere", None
        return "goal %s map %03X %s" % ("flag %03X" % flag if flag else "always", u16(rom, o + 2), self.change(o + 4)), 10 if flag else None

    def change(self, o):
        rom = self.rom
        return "kind %02X leave %d shift %d toX %d toY %d" % (rom[o], rom[o + 1] & 15, rom[o + 1] >> 4, u16(rom, o + 2), u16(rom, o + 4))

    def goals(self, o):
        """(lines, end) of a list that flags choose from"""
        out = []
        while True:
            text, n = self.goal(o)
            out.append(text)
            if n is None:
                return out, o + (2 if text == "nowhere" else 10)
            o += n

    def exits(self):
        """({map: lines}, lines of the layout)"""
        rom, bank = self.rom, EXITS & 0x3F0000
        start = {}
        for m in range(MAPS):
            v = u16(rom, EXITS + 2 * m)
            if v and start.setdefault(bank | v, m) != m:
                raise MenuError("maps %03X and %03X share their exits" % (start[bank | v], m))
        lists, chosen, shared = {}, {}, {}      # start -> (lines, end); start -> (map, number)
        begin, inside = {}, {}
        for s, m in sorted(start.items()):
            o, out, n = s, [], 0
            while rom[o] != END:
                inside.setdefault(o, (m, len(out)))
                w = u16(rom, o + 4)
                text = "exit x %d y %d width %d height %d " % tuple(rom[o:o + 4])
                if w & 0x8000:
                    n += 1
                    chosen[bank | w] = m, n
                    text += "choose" + (" " + self.change(o + 6) if any(rom[o + 6:o + 12]) else "")
                else:
                    text += "map %03X %s" % (w, self.change(o + 6))
                out.append((text, bank | w if w & 0x8000 else None))
                o += 12
            lists[s] = out, o + 1
        for s in list(lists):                   # one list that begins inside of another
            if s in inside and inside[s][0] != start[s]:
                shared[start[s]] = inside[s]
                del lists[s]
        text = {m: ["exits from %03X %d" % (of, n)] for m, (of, n) in shared.items()}
        order, at = [], EXITS + 2 * MAPS
        while at < EXITS_END:
            before = at
            if at in lists:
                m = start[at]
                order.append(("exits", "%03X" % m))
                begin[at] = m
                text[m] = ["exits"]
                for line, goals in lists[at][0]:
                    text[m].append("    " + line)
                    if goals:
                        text[m].append((goals,))
                at = lists[at][1]
                n = self.fill(at, lists, chosen)
                if n:
                    text[m].append("    spare %d" % n)
                at += n
            elif at in chosen:
                m, n = chosen[at]
                order.append(("goals", "%03X.%d" % (m, n)))
                out, end = self.goals(at)
                n = self.fill(end, lists, chosen)
                place = text[m].index((at,))
                text[m][place:place + 1] = ["        " + x for x in out + (["spare %d" % n] if n else [])]
                at = end + n
            else:
                out, at = self.goals(at)
                order.append(("unused", out))
            if at <= before:
                raise MenuError("%s: the exits do not end" % snes(at))
        return text, self.layout(order)

    def fill(self, at, lists, chosen):
        n = 0
        while at + n < EXITS_END and self.rom[at + n] == END and at + n not in lists and at + n not in chosen:
            n += 1
        return n

    @staticmethod
    def layout(order):
        out = ["; Order of the lists in the ROM, which matters only for a build that is equal to the original.",
               "; Lists that are not named here come behind the others. unused = a list that no exit names; it can be deleted.", ""]
        kind = None
        for what, value in order:
            if what == "unused":
                out += ["unused"] + ["    " + x for x in value]
            elif what != kind or len(out[-1]) > 120:
                out.append(what + " " + value)
            else:
                out[-1] += " " + value
            kind = what
        return out


def book_of_rom(rom):
    r = Rom(rom)
    exits, layout = r.exits()
    names = map_names(rom, [end for _m, _n, end in r.pieces.values() if end in r.named])
    pieces = collections.defaultdict(list)
    for s, (m, number, _end) in r.pieces.items():
        pieces[m].append((number, s))
    out = {LAYOUT: "\n".join(layout) + "\n"}
    for m in range(MAPS):
        if m in exits or m in pieces:
            title = [names[r.pieces[s][2]] for _n, s in sorted(pieces[m]) if r.pieces[s][2] in names]
            text = ["; Map %03X%s. The fields are described in docs/formats/maplists.md." % (m, " (%s)" % title[0] if title else ""), ""] + exits.get(m, [])
            for _number, s in sorted(pieces[m]):
                text += [""] + r.actors(s)
            out["%03X.txt" % m] = "\n".join(text) + "\n"
    return out


def range_name(m, number):
    return "MapActors_%03X" % m + ("_%d" % number if number > 1 else "")


def ranges(rom):
    r = Rom(rom)
    return [Range("Map_Exits", EXITS, EXITS_END)] + [Range(range_name(m, n), s, end) for s, (m, n, end) in sorted(r.pieces.items())]


# ------------------------------------------------------------------------------------------------------------ text -> bytes
def pairs(words, where, want, may=()):
    out = dict(zip(words[::2], words[1::2]))
    if len(words) != 2 * len(out) or not set(want) <= set(out) or set(out) - set(want) - set(may):
        raise MenuError("%s: want %s%s" % (where, " ".join(n + " ..." for n in want), "; and may have " + ", ".join(may) if may else ""))
    return out


class Piece:
    """The bytes of a range while they are made."""

    def __init__(self):
        self.data, self.fields, self.places = bytearray(), [], {}

    def word(self, v):
        self.data += v.to_bytes(2, "little")

    def far(self, value):
        """An address; 0 is none."""
        if value:
            self.fields.append((len(self.data), value, "ptr24"))
        self.data += value.to_bytes(3, "little")


CHANGE = ("kind", "leave", "shift", "toX", "toY")


class Tree:
    """The text files of an asset tree (a directory, or {name of the file: text}). home: {name of a range: Range} of the original, for the places of the ranges."""

    def __init__(self, folder, home):
        self.home = home
        self.names = None
        self.lists, self.goal_lists, self.actor_lists, self.layout = {}, {}, {}, []
        for file, text in sorted(self.files(folder)):
            try:
                if file == LAYOUT:
                    self.read_layout(text)
                elif re.fullmatch(r"[0-9A-F]{3}\.txt", file) and int(file[:3], 16) < MAPS:
                    self.read_map(int(file[:3], 16), text)
                else:
                    raise MenuError("a file is named after its map, 000.txt to %03X.txt" % (MAPS - 1))
            except MenuError as e:
                raise MenuError("%s: %s" % (file, e))

    @staticmethod
    def files(folder):
        """(name, text) of each file; folder is a directory, or the files themselves as a dictionary."""
        if isinstance(folder, dict):
            yield from folder.items()
            return
        for path in glob.glob(os.path.join(folder, "*.txt")):
            with open(path, encoding="utf-8") as f:
                yield os.path.basename(path), f.read()

    def address(self, text, where):
        if text == SAME:
            return 0
        m = re.fullmatch(r"([0-9A-F]{2}):([0-9A-F]{4})", text)
        if m:
            v = int(m[1], 16) << 16 | int(m[2], 16)
            if v and v >> 16 < 0x80:
                raise MenuError("%s: %s is no address in the ROM" % (where, text))
            return v
        if self.names is None:
            self.names = script_names()[1]
        if text not in self.names:
            raise MenuError("%s: '%s' is neither an address like 88:9234 nor a label of db/modules" % (where, text))
        return self.names[text] & 0xBFFFFF if self.names[text] & 0x8000 else self.names[text]

    # ----------------------------------------------------------------------------------------------------- reading
    def read_layout(self, text):
        for where, w in lines(text):
            if w[0] in ("exits", "goals"):
                self.layout += [(w[0], x) for x in w[1:]]
            elif w == ["unused"]:
                self.layout.append(("unused", []))
            elif w[0] in ("goal", "nowhere") and self.layout and self.layout[-1][0] == "unused":
                self.layout[-1][1].append((where, w))
            else:
                raise MenuError("%s: want 'exits', 'goals', 'unused' or 'goal'" % where)

    def read_map(self, m, text):
        part, own = None, "%03X" % m
        for where, w in lines(text):
            if w[0] == "exits" and own not in self.lists:
                part, self.lists[own] = "exits", (w[1:], [], where)
            elif w[0] == "actors" and own not in self.actor_lists:
                part, self.actor_lists[own] = "actors", [[(where, w)]]
            elif w[0] == "part" and own in self.actor_lists:
                part = "actors"
                if w[1:] != [str(len(self.actor_lists[own]) + 1)]:
                    raise MenuError("%s: part %d comes next" % (where, len(self.actor_lists[own]) + 1))
                self.actor_lists[own].append([(where, w)])
            elif part == "exits" and w[0] == "exit":
                self.lists[own][1].append((where, w))
                if "choose" in w:
                    self.goal_lists["%s.%d" % (own, sum("choose" in x for _w, x in self.lists[own][1]))] = []
            elif part == "exits" and w[0] in ("goal", "nowhere", "spare"):
                n = sum("choose" in x for _w, x in self.lists[own][1])
                if self.lists[own][1] and "choose" in self.lists[own][1][-1][1] and not (
                        w[0] == "spare" and self.done(self.goal_lists["%s.%d" % (own, n)])):
                    self.goal_lists["%s.%d" % (own, n)].append((where, w))
                elif w[0] == "spare":
                    self.lists[own][1].append((where, w))
                else:
                    raise MenuError("%s: '%s' stands behind an exit with 'choose'" % (where, w[0]))
            elif part == "actors":
                self.actor_lists[own][-1].append((where, w))
            else:
                raise MenuError("%s: '%s' is out of place" % (where, w[0]))

    @staticmethod
    def done(goals):
        return any(w[0] == "spare" for _where, w in goals)

    # ----------------------------------------------------------------------------------------------------- writing
    def data(self, name):
        if name == "Map_Exits":
            return self.exits()
        m = re.fullmatch(r"MapActors_([0-9A-F]{3})(?:_(\d+))?", name)
        lists = self.actor_lists.get(m[1], [])
        n = int(m[2] or 1)
        path = m[1] + ".txt"
        if n > len(lists):
            raise MenuError("%s: the list of actors%s is missing" % (path, "" if n == 1 else ", part %d," % n))
        if range_name(int(m[1], 16), len(lists)) not in self.home:
            raise MenuError("%s: a list cannot have more parts than in the original; use a jump inside of the list" % path)
        try:
            return self.actors(name, lists[n - 1])
        except MenuError as e:
            raise MenuError("%s: %s" % (path, e))

    def change(self, d, o, where):
        leave, shift = decimal(o["leave"], 15, where), decimal(o["shift"], 15, where)
        d.data += bytes((hexa(o["kind"], 2, where), shift << 4 | leave))
        d.word(decimal(o["toX"], 0xFFFF, where))
        d.word(decimal(o["toY"], 0xFFFF, where))

    def goals(self, d, entries, title):
        """A list that flags choose from."""
        ended = False
        for where, w in entries:
            if w[0] == "spare" and len(w) == 2 and ended:
                d.data += bytes((END,)) * decimal(w[1], 0xFFFF, where)
                continue
            if ended:
                raise MenuError("%s: nothing is read behind 'always' and 'nowhere'" % where)
            if w == ["nowhere"]:
                d.word(0xFFFF)
                ended = True
                continue
            if w[0] != "goal":
                raise MenuError("%s: want 'goal' or 'nowhere'" % where)
            if w[1:2] == ["always"]:
                o, flag, ended = pairs(w[2:], where, ("map",) + CHANGE), 0, True
            else:
                o = pairs(w[1:], where, ("flag", "map") + CHANGE)
                flag = hexa(o["flag"], 4, where)
                if flag in (0, 0xFFFF):
                    raise MenuError("%s: write 'always' or 'nowhere'" % where)
            d.word(flag)
            d.word(self.map(o["map"], where))
            self.change(d, o, where)
        if not ended:
            raise MenuError("%s: the last goal is 'goal always ...' or 'nowhere'" % title)

    @staticmethod
    def map(text, where):
        m = hexa(text, 4, where)
        if m >= 0x8000:
            raise MenuError("%s: map %s is too high" % (where, text))
        return m

    def exits(self):
        d = Piece()
        d.data += bytes(2 * MAPS)
        order = [x for x in self.layout if x[0] == "unused" or x[1] in (self.lists if x[0] == "exits" else self.goal_lists)]
        told = {x[1] for x in order if x[0] != "unused"}
        order += [("exits", m) for m in sorted(self.lists) if m not in told and not self.lists[m][0]]
        order += [("goals", m) for m in sorted(self.goal_lists) if m not in told]
        starts, choices, rows = {}, [], {}
        for what, m in order:
            if what == "unused":
                self.goals(d, m, LAYOUT)
            elif what == "goals":
                starts[m] = len(d.data)
                self.goals(d, self.goal_lists[m], "map " + m)
            elif not self.lists[m][0]:
                starts[m], n, ended = len(d.data), 0, False
                rows[m] = []
                for where, w in self.lists[m][1]:
                    where = "%s.txt, %s" % (m, where)
                    if w[0] == "spare" and len(w) == 2 and not ended:
                        d.data += bytes((END,)) * (1 + decimal(w[1], 0xFFFF, where))
                        ended = True
                        continue
                    if ended:
                        raise MenuError("%s: 'spare' is the last line of the exits" % where)
                    rows[m].append(len(d.data))
                    area = ("x", "y", "width", "height")
                    if "choose" in w:
                        w = [x for x in w[1:] if x != "choose"]
                        o = pairs(w, where, area + (CHANGE if len(w) > 8 else ()))
                    else:
                        o = pairs(w[1:], where, area + ("map",) + CHANGE)
                    x = decimal(o["x"], 254, where)
                    d.data += bytes([x] + [decimal(o[k], 255, where) for k in area[1:]])
                    if "map" in o:
                        d.word(self.map(o["map"], where))
                    else:
                        n += 1
                        choices.append((len(d.data), "%s.%d" % (m, n)))
                        d.word(0)
                    self.change(d, dict({k: "0" for k in CHANGE}, **o), where)
                if not ended:
                    d.data.append(END)
        for m, (words, entries, where) in self.lists.items():
            if words:
                if len(words) != 3 or words[0] != "from" or words[1] not in rows or decimal(words[2], 99, where) >= len(rows[words[1]]) or entries:
                    raise MenuError("%s.txt, %s: want 'exits', or 'exits from MAP NUMBER' and no exits of its own" % (m, where))
                starts[m] = rows[words[1]][int(words[2])]
        places = [(2 * int(m, 16), starts[m]) for m in sorted(self.lists)] + [(at, starts[m]) for at, m in choices]
        for at, to in places:
            if EXITS + to > EXITS | 0x7FFF:
                raise MenuError("the exits do not fit into their bank")
            d.data[at:at + 2] = ((EXITS + to) & 0xFFFF).to_bytes(2, "little")
            d.fields.append((at, ("here", to), "ptr16"))
        return bytes(d.data), sorted(d.fields)

    def script(self, d, o, where, key="script"):
        v = self.address(o[key], where)
        if not v and key != "graphics" and not (key == "break" and o[key] != SAME):
            raise MenuError("%s: '%s' wants an address" % (where, key))
        d.far(v)

    def actors(self, name, entries):
        home, d, jumps = self.home[name], Piece(), []
        where, w = entries[0]
        if w[0] == "actors":
            o = pairs(w[1:], where, ("flags", "screen", "layout"))
            d.data += bytes((hexa(o["flags"], 2, where), decimal(o["layout"], 3, where) << 6 | decimal(o["screen"], 63, where)))
        for where, w in entries[1:]:
            kind, rest = w[0], w[1:]
            if kind.endswith(":") and not rest:
                if kind[:-1] in d.places or re.fullmatch(r"part\d+", kind[:-1]):
                    raise MenuError("%s: the name %s is taken" % (where, kind[:-1]))
                d.places[kind[:-1]] = len(d.data)
            elif w == ["behind"]:
                d.data.append(BEHIND)
            elif kind in ("unplaced", "task"):
                o = pairs(rest, where, ("param", "script"))
                d.data += bytes((UNPLACED if kind == "unplaced" else TASK, hexa(o["param"], 2, where)))
                self.script(d, o, where)
            elif kind == "helper":
                o = pairs(rest, where, ("x", "y", "param", "script"))
                d.data += bytes((PLACED, decimal(o["x"], 255, where), decimal(o["y"], 255, where), hexa(o["param"], 2, where)))
                self.script(d, o, where)
            elif kind == "turned":
                o = pairs(rest, where, ("width", "height", "bits", "data"))
                d.data += bytes((TURNED, decimal(o["width"], 255, where), decimal(o["height"], 255, where), hexa(o["bits"], 2, where)))
                self.script(d, o, where, "data")
            elif kind == "actor":
                self.actor(d, rest, where)
            elif kind == "jump":
                self.jump(d, rest, where, jumps)
            else:
                raise MenuError("%s: '%s' is no entry of a list" % (where, kind))
        for at, goal, where in jumps:
            m = re.fullmatch(r"part(\d+)", goal)
            if m:
                other = name[:13] + ("_" + m[1] if int(m[1]) > 1 else "")
                if other not in self.home or m[1] == "1":
                    raise MenuError("%s: there is no %s" % (where, goal))
                to, target = self.home[other].start, 0xC00000 | self.home[other].start
            elif goal in d.places:
                to, target = home.start + d.places[goal], ("here", d.places[goal])
            else:
                raise MenuError("%s: nothing is named %s" % (where, goal))
            d.data[at:at + 2] = (to & 0xFFFF).to_bytes(2, "little")
            d.fields.append((at, target, "ptr16"))
        d.data.append(END)
        if home.end not in Rom.named_pieces():
            d.data.append(NAME_END)
        return bytes(d.data), sorted(d.fields)

    def actor(self, d, rest, where):
        o = pairs(rest, where, ("x", "y", "param", "script", "graphics"), ("attr", "break", "flag", "change"))
        attr, param = hexa(o.get("attr", "0"), 2, where), hexa(o["param"], 2, where)
        if attr & ~ATTR:
            raise MenuError("%s: attr has only the bits %02X" % (where, ATTR))
        more = [k for k in ("break", "flag", "change") if k in o]
        if len(more) != (3 if param & BREAK == BREAK else 0):
            raise MenuError("%s: 'break', 'flag' and 'change' stand there when param has both bits %02X, else none of them" % (where, BREAK))
        d.data += bytes((attr, decimal(o["x"], 255, where), decimal(o["y"], 255, where), param))
        self.script(d, o, where)
        self.script(d, o, where, "graphics")
        if more:
            self.script(d, o, where, "break")
            d.word(hexa(o["flag"], 4, where))
            d.data.append(decimal(o["change"], 255, where))

    @staticmethod
    def jump(d, rest, where, jumps):
        if len(rest) < 3 or len(rest) % 2 == 0 or rest[1] not in ("if", "unless"):
            raise MenuError("%s: want 'jump NAME if FLAG' or 'unless', and further flags with %s" % (where, ", ".join(WORDS.values())))
        d.data.append(JUMP)
        flags, links = rest[2::2], rest[3::2]
        for flag, link in zip(flags, links):
            bit = [b for b, n in WORDS.items() if n == link]
            if not bit:
                raise MenuError("%s: '%s' is none of %s" % (where, link, ", ".join(WORDS.values())))
            v = hexa(flag, 3, where)
            if v > 0x7FF:
                raise MenuError("%s: flag %s is too high" % (where, flag))
            d.word(v | bit[0])
        v = hexa(flags[-1], 4, where)
        if v > (0x7FFF if rest[1] == "unless" else 0x7FF):
            raise MenuError("%s: flag %s is too high" % (where, flags[-1]))
        d.word(v | (UNLESS if rest[1] == "unless" else 0))
        jumps.append((len(d.data), rest[0], where))
        d.word(0)
