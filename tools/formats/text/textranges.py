"""The ranges of the text data, their names, and the file of the asset tree each is written to.

    sections(rom) -> ([Section], Inventory)

A section is one range of db/assets/text.txt and one [Name] in a file. A script's texts are called after the
lowest map that uses the script and stand in map_XXX.txt.
"""
import bisect
import collections
import os
import re

import textrefs as I

# ranges with a name of their own; a section also ends where the next one begins
NAMED = {
    0x058000: ("BannerTexts", "system"),
    0x05975D: ("ButtonNames", "system"),
    0x07ED24: ("StaffRoll", "staff"),
    0x128000: ("NoticeTexts", "system"),
    0x1281A4: ("ItemNamesCentered", "items"),
    0x1283A4: ("ItemNames", "items"),
    0x1285A4: ("ItemNameTexts", "items"),
    0x128EA4: ("ItemDescriptions", "items"),
    0x12A438: ("ShopTexts", "menus"),
    0x12AD24: ("ItemMenuTexts", "menus"),
    0x12AF34: ("SettingsTexts", "menus"),
    0x12B49C: ("MenuTexts", "menus"),
    0x12B8CF: ("AreaMapTexts", "places"),
    0x12BD9D: ("PlaceNames", "places"),
    0x12C5CD: ("SpeakerNames", "speakers"),
    0x12C5FF: ("DefaultName", "speakers"),
    0x12C603: ("SpeakerNameTexts", "speakers"),
    0x12C793: ("Dictionary1", "dictionary"),
    0x12D2BB: ("Dictionary2", "dictionary"),
    0x12DE10: ("OpeningTexts", "opening"),
    0x12E1BE: ("SaveMenuTexts", "system"),
    0x12E2D6: ("SilentTexts", "system"),
}
COMMON = 20         # a script of more maps than this is no map's own

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MANIFEST = os.path.join(ROOT, "db", "assets", "text.txt")
PICTURES = {"Font": (0x368000, 0x2000, "font.png"), "TextCursor": (0x0D7A98, 0x100, "cursor.png")}
LINE = re.compile(r"([0-9A-F]{2}):([0-9A-F]{4})\s+\+\$([0-9A-F]+)\s+\S*/(\w+)\.bin\s+label=(\w+)$")

Section = collections.namedtuple("Section", "name file start end")


def family(inv, o):
    """(prefix of the name, file) of a range that NAMED does not hold."""
    if o >> 16 in (0x02, 0x03):
        m = min(next(maps for name, maps in inv.names.items() if name == o))
        return "MapName_%03X" % m, "places"
    if o >> 16 == 0x0D:
        return "ItemUse_Text", "item_use"
    i = bisect.bisect_right(inv.scripts, o) - 1
    s = inv.scripts[i] if i >= 0 else None
    if s is None or s >> 16 != o >> 16:
        return "Bank%02X_Text" % (0xC0 | o >> 16), "other"
    if len(inv.maps[s]) > COMMON:
        return "Status_Text", "status"
    return "Map%03X_Text" % min(inv.maps[s]), "map_%03X" % min(inv.maps[s])


def sections(rom):
    inv = I.collect(rom)
    inv.leftovers()
    cuts = sorted(NAMED)
    out, count = [], collections.Counter()
    for s, e in inv.ranges():
        inner = [s] + [c for c in cuts if s < c < e] + [e]
        for a, b in zip(inner, inner[1:]):
            if a in NAMED:
                name, file = NAMED[a]
            else:
                stem, file = family(inv, a)
                count[stem] += 1
                name = stem + "%d" % count[stem] if not stem.startswith("MapName") else stem + ("_%d" % count[stem] if count[stem] > 1 else "")
            out.append(Section(name, file, a, b))
    missing = [n for a, (n, _f) in NAMED.items() if a not in {x.start for x in out}]
    if missing:
        raise I.S.TextError("no text at the start of " + ", ".join(missing))
    return out, inv


def manifest():
    """{name: (start offset, size)} of db/assets/text.txt."""
    out = {}
    with open(MANIFEST, encoding="utf-8") as f:
        for line in f:
            m = LINE.match(line.strip())
            if m:
                out[m[5]] = ((int(m[1], 16) & 0x3F) << 16 | int(m[2], 16), int(m[3], 16))
    return out
