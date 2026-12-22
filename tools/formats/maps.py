"""Tilemaps, block definitions, attributes and screens as text (docs/formats/maps.md).

    to_text(kind, data) / from_text(kind, text)

A tile word (what the PPU reads: tile number, palette, priority, flips) is written as `1A3.2`, tile $1A3
in palette 2, followed by `!` for priority, `h` and `v` for the flips.
"""
import re

TILE = re.compile(r"([0-9A-F]{1,3})\.([0-7])(!?)(h?)(v?)$")
SCREEN = 16                     # blocks across and down one screen of a tilemap

WORLD_WIDTH = {0x1000: 64, 0x8000: 256}         # size of a world map (or its half) -> blocks per row


class MapError(ValueError):
    pass


def tile_text(w):
    return "%03X.%d%s%s%s" % (w & 0x3FF, w >> 10 & 7, "!" if w & 0x2000 else "", "h" if w & 0x4000 else "",
                              "v" if w & 0x8000 else "")


def tile_word(text):
    m = TILE.match(text)
    if not m or int(m[1], 16) > 0x3FF:
        raise MapError("%r is no tile (like 1A3.2!hv)" % text)
    return (int(m[1], 16) | int(m[2]) << 10 | (0x2000 if m[3] else 0) | (0x4000 if m[4] else 0)
            | (0x8000 if m[5] else 0))


def words(data):
    if len(data) & 1:
        raise MapError("odd length")
    return [data[i] | data[i + 1] << 8 for i in range(0, len(data), 2)]


def pack_words(ws):
    return b"".join(w.to_bytes(2, "little") for w in ws)


def tilemap_rows(data):
    """-> (screens across, down, rows of block numbers of the whole map)."""
    w, h = data[0], data[1]
    ws, across = words(data[2:]), w * SCREEN
    if len(ws) != across * h * SCREEN:
        raise MapError("%d words for %d x %d screens" % (len(ws), w, h))
    return w, h, [ws[i:i + across] for i in range(0, len(ws), across)]


def tilemap_data(w, h, rows):
    return bytes((w, h)) + pack_words(v for row in rows for v in row)


def to_text(kind, data):
    out = []
    if kind == "tilemap":
        w, h, rows = tilemap_rows(data)
        out = ["tilemap %d %d    # screens of 16 x 16 blocks across, down; then a row of block numbers per line" % (w, h)]
        out += [" ".join("%03X" % v for v in row) for row in rows]
    elif kind == "blocks":
        out = ["# a block of 16 x 16 pixels per line: its upper left, upper right, lower left, lower right tile"]
        ws = words(data)
        out += ["  ".join(tile_text(v) for v in ws[i:i + 4]) + "    # %03X" % (i // 4) for i in range(0, len(ws), 4)]
    elif kind == "attributes":
        out = ["# one byte per block"]
        out += [" ".join("%02X" % v for v in data[i:i + 16]) + "    # %03X" % i for i in range(0, len(data), 16)]
    elif kind == "screen":
        out = ["# tiles, 32 per line; 32 lines make a screen"]
        ws = words(data)
        out += [" ".join(tile_text(v) for v in ws[i:i + 32]) for i in range(0, len(ws), 32)]
    elif kind == "mode7map":
        out = ["# tile numbers, 128 per line"]
        out += [" ".join("%02X" % v for v in data[i:i + 128]) for i in range(0, len(data), 128)]
    elif kind == "worldmap":
        w = WORLD_WIDTH.get(len(data), 256)
        out = ["# block numbers, %d per line" % w]
        out += [" ".join("%02X" % v for v in data[i:i + w]) for i in range(0, len(data), w)]
    elif kind == "picture":
        ws = words(data)
        out = ["picture %d %d    # the first two words; then tiles" % tuple(ws[:2])]
        out += [" ".join(tile_text(v) for v in ws[i:i + 32]) for i in range(2, len(ws), 32)]
    elif kind == "input":
        out = ["# frames, buttons held (as in $4218: B Y select start up down left right, A X L R)"]
        out += ["%d %04X" % (data[i], data[i + 1] | data[i + 2] << 8) for i in range(0, len(data), 3)]
        if len(data) % 3:
            raise MapError("not a whole number of steps")
    else:
        raise MapError("kind " + kind)
    return "\n".join(out) + "\n"


def from_text(kind, text):
    rows = [line.split("#")[0].split() for line in text.splitlines()]
    rows = [r for r in rows if r]
    if kind == "tilemap":
        if rows[0][0] != "tilemap" or len(rows[0]) != 3:
            raise MapError("the first line must be: tilemap ACROSS DOWN")
        w, h = int(rows[0][1]), int(rows[0][2])
        rows = [[int(v, 16) for v in r] for r in rows[1:]]
        if not (0 < w < 256 and 0 < h < 256) or len(rows) != h * SCREEN or any(len(r) != w * SCREEN for r in rows):
            raise MapError("a tilemap of %d x %d screens needs %d lines of %d numbers" % (w, h, h * SCREEN, w * SCREEN))
        return tilemap_data(w, h, rows)
    if kind in ("blocks", "screen"):
        if kind == "blocks" and any(len(r) != 4 for r in rows):
            raise MapError("a block has 4 tiles")
        return pack_words(tile_word(t) for r in rows for t in r)
    if kind in ("attributes", "mode7map", "worldmap"):
        return bytes(int(v, 16) for r in rows for v in r)
    if kind == "picture":
        return pack_words([int(rows[0][1]), int(rows[0][2])] + [tile_word(t) for r in rows[1:] for t in r])
    if kind == "input":
        return b"".join(bytes((int(a),)) + int(b, 16).to_bytes(2, "little") for a, b in rows)
    raise MapError("kind " + kind)
