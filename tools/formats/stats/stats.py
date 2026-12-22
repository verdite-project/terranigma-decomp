"""The numbers of the fights as text files, and back. docs/formats/stats.md describes them.

Each file belongs to one or two ranges of the ROM (RANGES). read_* turn bytes into the text of a file, make_* turn a
file into bytes. The text says everything: comments (from # on) are only for the reader.
"""
import os
import re

BASE = 0xC00000

# name of the range: address, bytes in the ROM
RANGES = {"Ailment_Rows": (0xC5DBF7, 0x80), "Bonus_Rows": (0xC5F68A, 0x4C), "Level_Rows": (0xCDB92A, 0x231),
          "Equipment_Rows": (0xCDBB5B, 0x100), "Armor_PreventedAilments": (0xCDBC5B, 0x40), "Spell_Rows": (0xCDBC9B, 0x28),
          "Monster_Records": (0xCDBCC3, 0xA3A)}
FILES = ("levels.txt", "weapons.txt", "armor.txt", "spells.txt", "ailments.txt", "monsters.txt")

PLAYER_RECORD = 0x064E          # what entry 0 of the monsters holds: the player's values in RAM
MONSTERS = 99
LEVEL_END = 0xFFFFFF
ITEM_NAMES = 0x1283A4           # D2:83A4, a word for each item

# bit 15 first; a degree of two bits each belongs to them, lowest first
ELEMENTS = ("fire", "ice", "thunder", "earth", "light")
TYPES = ("rapid", "jump", "dashjump", "dash", "type5")
IS_TYPES = 0x0400
RESIST = ("immune", "half", "quarter", "quarter3")
WEAK = ("normal", "x1.5", "x2", "x2-3")

# bits of playerAilments, highest first
AILMENTS = ("death-curse", "strong-poison", "poison", "confused", "cursed", "weak", "defenseless", "frozen",
            "immobile", "asleep", "burnt", "shield", "spell14", "bit2", "bit1", "bit0")
# rows of the ailment table as an attack names them; row 13 makes the blow a critical one
ROWS = ("none", "death-curse", "strong-poison", "poison", "confused", "cursed", "weak", "defenseless", "frozen",
        "immobile", "asleep", "burnt", "row12", "critical", "shield", "spell14")
CHANCES = {0x0: "always", 0x1: "1/2", 0x3: "1/4", 0x7: "1/8", 0xF: "1/16"}


class StatsError(Exception):
    pass


def u16(d, o):
    return d[o] | d[o + 1] << 8


def w16(v):
    return bytes((v & 0xFF, v >> 8))


def signed(v):
    return v - 256 if v > 127 else v


# --- values ---------------------------------------------------------------------------------

def number(word, low, high, what):
    try:
        v = int(word[1:], 16) if word.startswith("$") else int(word)
    except ValueError:
        raise StatsError("%s: %r is not a number" % (what, word)) from None
    if not low <= v <= high:
        raise StatsError("%s: %s is not between %d and %d" % (what, word, low, high))
    return v


def bcd(v, digits):
    """A BCD value as a decimal number, or with $ when it is none."""
    s = "%0*X" % (digits, v)
    return str(int(s)) if s.isdigit() else "$" + s


def from_bcd(word, digits, what):
    if word.startswith("$"):
        return number(word, 0, 16 ** digits - 1, what)
    return int(str(number(word, 0, 10 ** digits - 1, what)), 16)


def bits_text(v, names):
    return ",".join(n for i, n in enumerate(names) if v & 0x8000 >> i) or "-"


def bits_value(word, names, what):
    v = 0
    for n in [] if word == "-" else word.split(","):
        if n not in names:
            raise StatsError("%s: %r is none of %s" % (what, n, " ".join(names)))
        v |= 0x8000 >> names.index(n)
    return v


def flags_text(v):
    """The element word of an attack: elements, or attack types with IS_TYPES."""
    names = TYPES if v & IS_TYPES else ELEMENTS
    s = bits_text(v & 0xF800, names)
    return "$%04X" % v if v & 0x03FF or (v and s == "-") else s


def flags_value(word, what):
    if word.startswith("$"):
        return number(word, 0, 0xFFFF, what)
    if word != "-" and word.split(",")[0] in TYPES:
        return bits_value(word, TYPES, what) | IS_TYPES
    return bits_value(word, ELEMENTS, what)


def degrees_text(v, types, words):
    """A resistance or weakness: name=degree for each flag."""
    names = TYPES if types else ELEMENTS
    out = ["%s=%s" % (names[i], words[v >> 2 * i & 3]) for i in range(5) if v & 0x8000 >> i]
    text = ",".join(out) or "-"
    return text if degrees_value(text, types, words, "") == v else "$%04X" % v


def degrees_value(word, types, words, what):
    if word.startswith("$"):
        return number(word, 0, 0xFFFF, what)
    if word == "-":
        return 0
    names = TYPES if types else ELEMENTS
    v = IS_TYPES if types else 0
    for part in word.split(","):
        n, _eq, degree = part.partition("=")
        if n not in names or degree not in words:
            raise StatsError("%s: %r is not NAME=DEGREE with a name of %s and a degree of %s" % (what, part, " ".join(names), " ".join(words)))
        i = names.index(n)
        if v & 0x8000 >> i:
            raise StatsError("%s: %s stands there twice" % (what, n))
        v |= 0x8000 >> i | words.index(degree) << 2 * i
    return v


# --- files ----------------------------------------------------------------------------------

def lines(text):
    """[(number of the line, words)] without comments and empty lines."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        words = line.split("#")[0].split()
        if words:
            out.append((n, words))
    return out


def table(head, rows):
    """Lines of columns below a comment with their names; the last column of `head` is a comment behind the row."""
    rows = [[str(x) for x in r] for r in rows]
    n = len(head)
    wide = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(head)]
    fmt = lambda r: "  ".join(x.ljust(w) for x, w in zip(r, wide)).rstrip()      # noqa: E731
    out = ["# " + fmt(head)]
    for r in rows:
        line = "  " + "  ".join(x.ljust(w) for x, w in zip(r, wide))
        out.append(line + "  # " + r[n] if len(r) > n and r[n] else line.rstrip())
    return "\n".join(out) + "\n"


def rows_of(text, columns, file):
    out = []
    for n, words in lines(text):
        where = "%s, line %d" % (file, n)
        if len(words) != columns:
            raise StatsError("%s: %d columns, not %d" % (where, len(words), columns))
        out.append((where, words))
    return out


def in_order(rows, first, count, file, digits=2):
    want = ["%0*X" % (digits, first + i) for i in range(count)]
    got = [w[0].upper() for _where, w in rows]
    if got != want:
        raise StatsError("%s: the first column must be %s to %s, each once and in order" % (file, want[0], want[-1]))


# --- levels ---------------------------------------------------------------------------------

def read_levels(d):
    out, o = [], 0
    while (d[o] | u16(d, o + 1) << 8) != LEVEL_END:
        out.append([o // 11 + 1, bcd(d[o] | u16(d, o + 1) << 8, 6)] + [u16(d, o + i) for i in (3, 5, 7, 9)])
        o += 11
    if d[o + 3:] != bytes(8):
        raise StatsError("Level_Rows: the last row is not empty")
    return ("# What each level needs, and the values of a player of that level without equipment and potions.\n"
            "# experience up to 999999, life up to 999. A level gives the difference to the row before.\n"
            + table(["level", "experience", "life", "strength", "defense", "luck"], out))


def make_levels(text, file):
    out, rows = b"", rows_of(text, 6, file)
    for i, (where, w) in enumerate(rows):
        if number(w[0], 1, 98, where) != i + 1:
            raise StatsError("%s: level %d is expected here" % (where, i + 1))
        e = from_bcd(w[1], 6, where)
        out += bytes((e & 0xFF, e >> 8 & 0xFF, e >> 16)) + b"".join(w16(number(x, 0, 999, where)) for x in w[2:])
    if not rows:
        raise StatsError("%s: no level" % file)
    return out + b"\xFF\xFF\xFF" + bytes(8)


# --- equipment -----------------------------------------------------------------------------

def bonus_text(v, bonuses):
    if not v & 0x8000:
        if v & 0x7C00:
            raise StatsError("equipment: a number of a bonus without its flag")
        return ["-"] * 4
    r = (v >> 10 & 31) * 4
    return [signed(x) for x in bonuses[r:r + 4]]


BONUS = ["life", "strength", "defense", "luck"]


def read_weapons(d, bonuses, names):
    rows = [["%02X" % (0x80 + i), u16(d, 4 * i) & 0x3FF, flags_text(u16(d, 4 * i + 2))] + bonus_text(u16(d, 4 * i), bonuses) + [names(0x80 + i)]
            for i in range(32)]
    return ("# Weapons, items 80 to 9F. attack: up to 1023, added to what strength gives. elements: %s.\n"
            "# The last four columns are added to the player's values, -128 to 127; four times - is none.\n" % " ".join(ELEMENTS)
            + table(["item", "attack", "elements"] + BONUS, rows))


def read_armor(d, prevented, bonuses, names):
    rows = []
    for i in range(32):
        v, e = u16(d, 0x80 + 4 * i), u16(d, 0x82 + 4 * i)
        rows.append(["%02X" % (0xA0 + i), v & 0x3FF, degrees_text(e, bool(e & IS_TYPES), RESIST), bits_text(u16(prevented, 2 * i), AILMENTS)]
                    + bonus_text(v, bonuses) + [names(0xA0 + i)])
    return ("# Armour, items A0 to BF. defense: up to 1023, added to what the player's defence gives.\n"
            "# resists: %s, each with =%s.\n"
            "# prevents: %s.\n"
            "# The last four columns are added to the player's values, -128 to 127; four times - is none.\n"
            % (" ".join(ELEMENTS), " =".join(RESIST[:3]), " ".join(AILMENTS[:11]))
            + table(["item", "defense", "resists", "prevents"] + BONUS, rows))


def make_equipment(weapons, armor):
    """-> bytes of Equipment_Rows, Armor_PreventedAilments, Bonus_Rows."""
    out, prevented, given = b"", b"", []
    rows = [(where, w[:3] + w[3:]) for where, w in rows_of(weapons, 7, "weapons.txt")]
    in_order(rows, 0x80, 32, "weapons.txt")
    plates = rows_of(armor, 8, "armor.txt")
    in_order(plates, 0xA0, 32, "armor.txt")
    for where, w in rows + plates:
        value, bonus = number(w[1], 0, 0x3FF, where), w[-4:]
        if len(w) == 7:
            element = flags_value(w[2], where)
        else:
            types = w[2].split("=")[0] in TYPES
            element = degrees_value(w[2], types, RESIST, where)
            prevented += w16(bits_value(w[3], AILMENTS, where))
        if bonus != ["-"] * 4:
            given.append((len(out), bytes(number(x, -128, 127, where) & 0xFF for x in bonus)))
        out += w16(value) + w16(element)
    table_ = [b for _o, b in given]
    if len(table_) > RANGES["Bonus_Rows"][1] // 4:       # more than the ROM has: equal ones share a row
        table_ = list(dict.fromkeys(table_))
        if len(table_) > 32:
            raise StatsError("weapons.txt, armor.txt: %d different bonuses, only 32 are possible" % len(table_))
        index = [table_.index(b) for _o, b in given]
    else:
        index = range(len(given))
    out = bytearray(out)
    for (o, _b), i in zip(given, index):
        v = u16(out, o) | 0x8000 | i << 10
        out[o:o + 2] = w16(v)
    return bytes(out), prevented, b"".join(table_).ljust(RANGES["Bonus_Rows"][1], b"\0")


# --- spells and ailments -------------------------------------------------------------------

def read_spells(d, names):
    rows = [[i + 1, u16(d, 4 * i), flags_text(u16(d, 4 * i + 2)), names(i + 1)] for i in range(10)]
    return ("# Spells 1 to 10, those that can do harm. power: added to what luck gives. elements: %s.\n" % " ".join(ELEMENTS)
            + table(["spell", "power", "elements"], rows))


def make_spells(text):
    rows = rows_of(text, 3, "spells.txt")
    if [w[0] for _where, w in rows] != [str(i + 1) for i in range(10)]:
        raise StatsError("spells.txt: the first column must be 1 to 10")
    return b"".join(w16(number(w[1], 0, 9999, where)) + w16(flags_value(w[2], where)) for where, w in rows)


def read_ailments(d):
    rows = []
    for i in range(16):
        blocked, keeps, sets, time = (u16(d, 8 * i + 2 * k) for k in range(4))
        rows.append([ROWS[i], bits_text(sets, AILMENTS), time, bits_text(blocked, AILMENTS), bits_text(keeps ^ 0xFFFF, AILMENTS)])
    return ("# What the attack of a monster can bring besides the damage.\n"
            "# sets: the ailment. frames: how long, 0 = until it is healed (the screen shows 60 frames as a second).\n"
            "# not-with: does not happen while one of these is there. ends: these stop when it begins.\n"
            + table(["row", "sets", "frames", "not-with", "ends"], rows))


def make_ailments(text):
    rows, out = rows_of(text, 5, "ailments.txt"), b""
    if [w[0] for _where, w in rows] != list(ROWS):
        raise StatsError("ailments.txt: the rows must be %s" % " ".join(ROWS))
    for where, w in rows:
        out += w16(bits_value(w[3], AILMENTS, where)) + w16(bits_value(w[4], AILMENTS, where) ^ 0xFFFF)
        out += w16(bits_value(w[1], AILMENTS, where)) + w16(number(w[2], 0, 0xFFFF, where))
    return out


# --- monsters ------------------------------------------------------------------------------

def power_text(v):
    if v & 0x8400:
        return "$%04X" % v, "none"
    return str(v & 0x3FF), ROWS[v >> 11 & 15]


def record_text(d):
    """The lines of a record of 20 + 5 n bytes."""
    money = u16(d, 0x0D)
    life = [("level", d[8]), ("life", u16(d, 9)), ("experience", bcd(u16(d, 0x0B), 4)), ("money", bcd(money & 0xFFF, 3)),
            ("money-chance", CHANCES.get(money >> 12, "$%X" % (money >> 12)))]
    out = ["  " + "  ".join("%s %s" % p for p in life),
           "  defense %d  luck %d" % (u16(d, 0x11), d[0x13])]
    words = [("resists", 0, 0, RESIST), ("resists-types", 2, 1, RESIST), ("weak", 4, 0, WEAK), ("weak-types", 6, 1, WEAK)]
    out += ["  %s %s" % (name, degrees_text(u16(d, o), types, w)) for name, o, types, w in words if u16(d, o)]
    power, row = power_text(u16(d, 0x0F))
    out.append("  touch %s  %s" % (power, row))
    for o in range(0x14, len(d), 5):
        power, row = power_text(u16(d, o))
        out.append("  attack %s  %s  %s  chance %d" % (power, row, flags_text(u16(d, o + 2)), d[o + 4]))
    return out


def read_monsters(d, homes):
    """homes(n): what the comment says about monster n."""
    pointers = [u16(d, 2 * i) for i in range(MONSTERS)]
    base = RANGES["Monster_Records"][0] & 0xFFFF
    starts = sorted({p for p in pointers if p not in (0, PLAYER_RECORD)})
    if starts[0] != base + 2 * MONSTERS or pointers[0] != PLAYER_RECORD:
        raise StatsError("Monster_Records: the records do not begin behind the table")
    out = [MONSTER_HEAD]
    for p, end in zip(starts, starts[1:] + [base + len(d)]):
        users = [i for i, q in enumerate(pointers) if q == p]
        out += ["", "monster %s" % " ".join(map(str, users))]
        out += ["  # %s%s" % ("%d: " % n if len(users) > 1 else "", homes(n)) for n in users]
        out += record_text(d[p - base:end - base])
    empty = [i for i, q in enumerate(pointers) if q == 0]
    if empty:
        out += ["", "empty %s" % " ".join(map(str, empty))]
    return "\n".join(out) + "\n"


MONSTER_HEAD = """\
# The monsters. Several numbers behind `monster` share one record. The order here is the order in the ROM.
#   level, life (up to 65535), experience (up to 9999), money (up to 999) and its chance: always 1/2 1/4 1/8 1/16
#   defense   against weapons and helpers          luck   against spells, critical hits
#   resists, resists-types   NAME=immune, =half, =quarter       weak, weak-types   NAME=normal, =x1.5, =x2
#       elements: fire ice thunder earth light     attack types: rapid jump dashjump dash
#       A monster whose weaknesses are all =normal takes no harm from anything else.
#   touch     power when the player touches it
#   attack    power, what it can bring (a row of ailments.txt, or critical, or none), elements, chance of that:
#             (chance + 8 - luck of the player) in 32, critical in 128, at least 4. Attack n is the nth of these lines."""


def make_monsters(text):
    """-> bytes, [(offset of a pointer, offset of its record)]."""
    file, records, now = "monsters.txt", [], None
    empty = set()
    for n, words in lines(text):
        where = "%s, line %d" % (file, n)
        if words[0] in ("monster", "empty"):
            who = [number(x, 1, MONSTERS - 1, where) for x in words[1:]]
            if words[0] == "empty":
                empty |= set(who)
            else:
                now = (where, who, [])
                records.append(now)
        elif now is None:
            raise StatsError("%s: `monster` is expected first" % where)
        else:
            now[2].append((where, words))
    out, home = b"", {}
    for where, who, body in records:
        if not who:
            raise StatsError("%s: no number" % where)
        for n in who:
            if n in home or n in empty:
                raise StatsError("%s: monster %d is there twice" % (where, n))
            home[n] = 2 * MONSTERS + len(out)
        out += record_bytes(where, body)
    missing = [str(i) for i in range(1, MONSTERS) if i not in home and i not in empty]
    if missing:
        raise StatsError("%s: nothing for monster %s" % (file, " ".join(missing)))
    base = RANGES["Monster_Records"][0] & 0xFFFF
    head = [PLAYER_RECORD] + [base + home[i] if i in home else 0 for i in range(1, MONSTERS)]
    if base + 2 * MONSTERS + len(out) > 0xFFFF:
        raise StatsError("%s: too long for the bank" % file)
    return b"".join(map(w16, head)) + out, [(2 * i, home[i]) for i in sorted(home)]


def power_value(power, row, where):
    if row not in ROWS:
        raise StatsError("%s: %r is none of %s" % (where, row, " ".join(ROWS)))
    if power.startswith("$"):
        return number(power, 0, 0xFFFF, where)
    return number(power, 0, 0x3FF, where) | ROWS.index(row) << 11


def record_bytes(where, body):
    values, attacks, touch = {}, [], None
    for where, words in body:
        if words[0] == "touch":
            if len(words) != 3 or touch is not None:
                raise StatsError("%s: one line `touch POWER ROW`" % where)
            touch = power_value(words[1], words[2], where)
        elif words[0] == "attack":
            if len(words) != 6 or words[4] != "chance":
                raise StatsError("%s: `attack POWER ROW ELEMENTS chance N`" % where)
            attacks.append(w16(power_value(words[1], words[2], where)) + w16(flags_value(words[3], where)) + bytes((number(words[5], 0, 255, where),)))
        else:
            if len(words) % 2:
                raise StatsError("%s: names and values must be pairs" % where)
            for name, value in zip(words[::2], words[1::2]):
                if name in values:
                    raise StatsError("%s: %s is there twice" % (where, name))
                values[name] = (where, value)
    known = {"level": None, "life": None, "experience": None, "money": None, "money-chance": None, "defense": None, "luck": None,
             "resists": "-", "resists-types": "-", "weak": "-", "weak-types": "-"}
    for name in values:
        if name not in known:
            raise StatsError("%s: %r is none of %s" % (values[name][0], name, " ".join(known)))
    missing = [k for k, v in known.items() if v is None and k not in values] + (["touch"] if touch is None else [])
    if missing:
        raise StatsError("%s: missing: %s" % (where, " ".join(missing)))
    get = lambda name: values.get(name, (where, known[name]))       # noqa: E731
    out = b""
    for name, types, words in (("resists", 0, RESIST), ("resists-types", 1, RESIST), ("weak", 0, WEAK), ("weak-types", 1, WEAK)):
        at, v = get(name)
        out += w16(degrees_value(v, types, words, at))
    at, chance = get("money-chance")
    mask = next((k for k, v in CHANCES.items() if v == chance), None)
    if mask is None:
        mask = number(chance if chance.startswith("$") else "?", 0, 15, at)
    out += bytes((number(get("level")[1], 0, 255, get("level")[0]),)) + w16(number(get("life")[1], 0, 0xFFFF, get("life")[0]))
    out += w16(from_bcd(get("experience")[1], 4, get("experience")[0])) + w16(from_bcd(get("money")[1], 3, get("money")[0]) | mask << 12)
    out += w16(touch) + w16(number(get("defense")[1], 0, 0xFFFF, get("defense")[0])) + bytes((number(get("luck")[1], 0, 255, get("luck")[0]),))
    return out + b"".join(attacks)


# --- everything ----------------------------------------------------------------------------

def item_names(rom):
    """item number -> its name from the ROM, for comments."""
    letters = {0x20: " ", 0x7C: "-", 0x76: "'", 0x7F: "."}
    letters.update({0x21 + i: chr(65 + i) for i in range(26)})
    letters.update({0x41 + i: chr(97 + i) for i in range(26)})
    letters.update({0x63 + i: str(i) for i in range(10)})

    def name(n):
        o, s = ITEM_NAMES & 0xFF0000 | u16(rom, ITEM_NAMES + 2 * n), ""
        while rom[o] < 0x80:
            s += letters.get(rom[o], "?")
            o += 1
        return s.strip()
    return name


def monster_homes(rom):
    """monster -> text: the maps whose actor list has it. The number stands in the graphics set of a list entry
    (Gfx_LoadFrames reads it); an entry without a set of its own has the monster of the one before."""
    maps = {}
    for number_ in range(0x456):
        for table_ in (0x028000, 0x038000):
            v = u16(rom, table_ + 2 * number_)
            if v:
                for n in monsters_of(rom, table_ & 0xFF0000 | v):
                    if number_ not in maps.setdefault(n, []):
                        maps[n].append(number_)

    def text(n):
        if n not in maps:
            return "in no list of a map: set by a script (COP_SET_STATS), or not used"
        got = maps[n]
        return "maps %s%s" % (" ".join("%03X" % m for m in got[:12]), " and %d more" % (len(got) - 12) if len(got) > 12 else "")
    return text


def monsters_of(rom, o):
    """Numbers in the list at offset o, also behind its conditions."""
    out, todo, seen = [], [(o + 2, 0)], set()
    while todo:
        o, last = todo.pop()
        while o not in seen:
            seen.add(o)
            k = rom[o]
            if k == 0xFC:
                o += 1
                k = rom[o]
            if k == 0xFF:
                break
            if k in (0xFE, 0xFB):
                o += 5
            elif k in (0xFD, 0xF0):
                o += 7
            elif k == 0xFA:
                o += 1
                while True:
                    v = u16(rom, o)
                    o += 2
                    if v & 0x8000 or not v & 0xF800:
                        break
                todo.append((o & 0xFF0000 | u16(rom, o), last))
                o += 2
            else:
                g = u16(rom, o + 7) | (rom[o + 9] & 0x7F) << 16
                if g:
                    if g >> 16 < 0x10:
                        at = (g & 0x3FFFFF)
                        last = rom[at + 4] if u16(rom, at) != 0xFFFF else last
                    else:
                        last = 0
                if last:
                    out.append(last)
                o += 16 if rom[o + 3] & 0xC0 == 0xC0 else 10
    return out


def extract(rom):
    """-> {file: text}."""
    part = {name: rom[a - BASE:a - BASE + n] for name, (a, n) in RANGES.items()}
    names = item_names(rom)
    e, b = part["Equipment_Rows"], part["Bonus_Rows"]
    return {"levels.txt": read_levels(part["Level_Rows"]), "weapons.txt": read_weapons(e, b, names),
            "armor.txt": read_armor(e, part["Armor_PreventedAilments"], b, names), "spells.txt": read_spells(part["Spell_Rows"], names),
            "ailments.txt": read_ailments(part["Ailment_Rows"]), "monsters.txt": read_monsters(part["Monster_Records"], monster_homes(rom))}


def build(folder):
    """-> {name of the range: bytes}, pointers of the monster table [(offset, offset of the record)]."""
    text = {}
    for file in FILES:
        with open(os.path.join(folder, file), encoding="utf-8") as f:
            text[file] = f.read()
    equipment, prevented, bonuses = make_equipment(text["weapons.txt"], text["armor.txt"])
    monsters, pointers = make_monsters(text["monsters.txt"])
    return {"Ailment_Rows": make_ailments(text["ailments.txt"]), "Bonus_Rows": bonuses, "Level_Rows": make_levels(text["levels.txt"], "levels.txt"),
            "Equipment_Rows": equipment, "Armor_PreventedAilments": prevented, "Spell_Rows": make_spells(text["spells.txt"]),
            "Monster_Records": monsters}, pointers


def counts(rom):
    """Numbers for the page of the format."""
    d = rom[RANGES["Monster_Records"][0] - BASE:][:RANGES["Monster_Records"][1]]
    text = read_monsters(d, lambda n: "")
    records = len(re.findall(r"^monster ", text, re.M))
    attacks = [len(re.findall(r"^  attack ", r, re.M)) for r in re.split(r"^monster ", text, flags=re.M)[1:]]
    return {"levels": len(lines(read_levels(rom[RANGES["Level_Rows"][0] - BASE:][:RANGES["Level_Rows"][1]]))), "monsters": MONSTERS,
            "records": records, "attacks": {n: attacks.count(n) for n in sorted(set(attacks))}}
