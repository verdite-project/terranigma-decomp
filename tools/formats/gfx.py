"""Tile sets and palettes: PNG sheets and text (docs/formats/graphics.md).

    sheet(asset, data, path)       write the PNG of a tile set
    read_sheet(asset, path)        its bytes again
    map_colours(...), draw_map     what a map loads, and a picture of it

A sheet is 16 tiles wide. In a sheet of 16-colour tiles the pixel value is palette * 16 + colour, with the
palette the first block that uses the tile gives it; only the colour counts on the way back, so a tile can
be painted with any row. PNG files must stay indexed.
"""
import bisect

import inventory
import scene
from rom import rom
from snesdis.codec import palette as paltext
from snesdis.codec import png, tiles

FORMAT = {"tiles4": "4", "tiles2": "2", "tiles8": "8", "mode7": "m7"}
COLS = 16


def colours(words):
    """[(r, g, b)] of 256 colour words, 5 bits widened to 8."""
    return [tuple((w >> s & 31) * 255 // 31 for s in (0, 5, 10)) for w in words]


def grey(n=16):
    return [(i * 255 // (n - 1)) >> 3 for i in range(n)]


def cgram(parts, data):
    """256 colour words with the palettes [(offset, first colour, count)] loaded; grey ramps elsewhere."""
    out = [g | g << 5 | g << 10 for _ in range(16) for g in grey()]
    for o, first, count in parts:
        for i in range(count):
            if first + i < 256 and o + 2 * i + 1 < len(data):
                out[first + i] = data[o + 2 * i] | data[o + 2 * i + 1] << 8
    return out


class Loaded:
    """What a map loads: palettes [(offset, first, count)], tiles [(offset, first tile number, 4-bit?)],
    blocks and tilemaps {layer: offset}; layer 0 and 1 are BG1 and BG2."""
    def __init__(self):
        self.palettes, self.tiles, self.blocks, self.tilemaps = [], [], {}, {}


def load_map(names, scripts, table, budget=400):
    """Follow the script `names` as the loader does, without the branches that need an event flag."""
    res, stack, then, cur = Loaded(), [], None, [names, 0]
    while budget:
        budget -= 1
        commands = scripts[table[cur[0]]][1]
        if cur[1] >= len(commands):
            return res
        c = commands[cur[1]]
        cur[1] += 1
        if c.name == "palette":
            a, b, to = c.args
            res.palettes.append((c.target + 2 * a, to, b - a))
        elif c.name == "tiles" and c.args[2] != 0xFF:
            res.tiles.append((c.target, ((c.args[3] & 0x7E) << 8) // 16 - c.args[0] * 16))
        elif c.name == "blocks" and not c.args[3] & 0x80:
            for layer in (0, 1):
                if c.args[3] >> layer & 1:
                    res.blocks.setdefault(layer, []).append((c.target, c.args[0], c.args[1], c.args[2]))
        elif c.name == "tilemap":
            for layer in (0, 1):
                if c.args[0] >> layer & 1:
                    res.tilemaps[layer] = c.target
        elif c.name == "then":
            then = c.args[0]
        elif c.name in ("goto", "call"):
            n = "Script%03X" % (c.args[0] & 0x7FFF)
            if n not in table:
                return res
            if c.name == "call":
                stack.append((cur, c.args[0] & 0x8000))
            cur = [n, 0]
        elif c.name in ("end", "return") or (c.name == "label" and stack and stack[-1][1]):
            if stack:
                cur = stack.pop()[0]
            elif then is not None:
                cur, then = ["Script%03X" % then, 0], None
                if cur[0] not in table:
                    return res
            else:
                return res
    return res


def block_words(loaded, layer, data, assets):
    """512 blocks of four tile words of a layer."""
    out = [0] * 2048
    for o, start, end, at in loaded.blocks.get(layer, []):
        raw = inventory.content(assets[o], data)
        ws = [raw[i] | raw[i + 1] << 8 for i in range(0, len(raw), 2)][start * 32:end * 32]
        out[at * 32:at * 32 + len(ws)] = ws
    return out[:2048]


class Colourist:
    """Finds the colours a tile set is shown with."""
    def __init__(self, assets):
        self.assets, self.data = assets, rom()
        self.scripts = scene.everything(self.data)
        self.table = scene.tables(self.data)
        self.maps = {}
        self.starts = sorted(o for o, a in assets.items() if a.kind == "palette")

    def load(self, name):
        if name not in self.maps:
            self.maps[name] = load_map(name, self.scripts, self.table)
        return self.maps[name]

    def user_map(self, a):
        """A map that shows the asset: one that loads it itself or through numbered scripts."""
        for u in a.users:
            if u.startswith("Map"):
                return u
        for name in self.table:
            if name.startswith("Map") and any(t == a.o for t, _n in self.load(name).tiles):
                return name
        return None

    def colours_from(self, o):
        """Number of colours from offset o to the end of the palette it lies in."""
        i = bisect.bisect_right(self.starts, o) - 1
        return (self.assets[self.starts[i]].end - o) // 2 if i >= 0 else 0

    def overlay_rows(self, a, count):
        """The palette rows the screens of an overlay give its tiles, which start at tile $300."""
        user = a.users[0]
        if not user.startswith("Overlay") or a.colours[0][1] == 240:
            return None
        rows = [a.colours[0][1] >> 4] * count
        for s in self.assets.values():
            if s.kind == "screen" and user in s.users:
                raw = inventory.content(s, self.data)
                for i in range(len(raw) - 2, -2, -2):
                    w = raw[i] | raw[i + 1] << 8
                    if 0x300 <= w & 0x3FF < 0x300 + count:
                        rows[(w & 0x3FF) - 0x300] = w >> 10 & 7
        return rows

    def of(self, a, count):
        """(256 colour words, [palette row of each tile])."""
        rows = [0] * count
        if a.colours:
            parts = [(o, first, self.colours_from(o)) for o, first in a.colours]
            row = 0 if a.kind != "tiles4" else a.colours[0][1] >> 4
            return cgram(reversed(parts), self.data), self.overlay_rows(a, count) or [row] * count
        name = self.user_map(a)
        if name is None:
            return cgram([], self.data), rows
        m = self.load(name)
        first = next((n for o, n in m.tiles if o == a.o), None)
        if first is not None:
            seen = {}
            for layer in (1, 0):
                for w in block_words(m, layer, self.data, self.assets):
                    seen[w & 0x3FF] = w >> 10 & 7
            rows = [seen.get(first + i, 2) for i in range(count)]
        return cgram(m.palettes, self.data), rows


def sheet(a, raw, painter):
    """PNG parameters (width, height, pixels, palette) of a tile set."""
    fmt = FORMAT[a.kind]
    count = len(raw) // tiles.TILE_BYTES[fmt]
    if count * tiles.TILE_BYTES[fmt] != len(raw):
        raise ValueError("%s: not a whole number of tiles" % a.name)
    w, h, pix = tiles.to_sheet(fmt, raw, COLS)
    pal, rows = painter.of(a, count)
    if fmt == "4":
        pix = bytearray(pix)
        for t in range(count):
            r = rows[t] << 4
            if r:
                x0, y0 = t % COLS * 8, t // COLS * 8
                for y in range(y0, y0 + 8):
                    for x in range(y * w + x0, y * w + x0 + 8):
                        pix[x] |= r
    return w, h, bytes(pix), colours(pal)


def write_sheet(a, raw, painter, path):
    w, h, pix, pal = sheet(a, raw, painter)
    png.write(path, w, h, pix, pal)


def read_sheet(a, path):
    fmt = FORMAT[a.kind]
    w, h, pix, _pal, _text = png.read(path)
    if w % 8 or h % 8:
        raise ValueError("%s: %d x %d is not a whole number of tiles" % (path, w, h))
    count = a.raw // tiles.TILE_BYTES[fmt]
    if a.packed:
        full = (w // 8) * (h // 8)
        if full > (count + COLS - 1) // COLS * COLS:
            count = full                                    # a longer sheet: more tiles
    if fmt == "4":
        pix = bytes(p & 15 for p in pix)
    return tiles.from_sheet(fmt, w, h, pix, count)


palette_text, palette_data = paltext.to_text, paltext.from_text


def draw_map(name, assets, painter, layers=(1, 0)):
    """PNG parameters of the picture of a map: its layers over each other, without priorities and sprites."""
    import maps
    m, data = painter.load(name), painter.data
    vram = {}
    for o, first in m.tiles:
        raw = inventory.content(assets[o], data)
        for i in range(len(raw) // 32):
            vram[first + i] = (raw, i * 32)
    cache, width, height, planes = {}, 0, 0, []
    for layer in layers:
        if layer not in m.tilemaps:
            continue
        w, h, rows = maps.tilemap_rows(inventory.content(assets[m.tilemaps[layer]], data))
        planes.append((layer, rows, block_words(m, layer, data, assets)))
        width, height = max(width, w * 256), max(height, h * 256)
    if not planes:
        raise ValueError("%s loads no tilemap" % name)
    pix = bytearray(width * height)
    for _layer, rows, blocks in planes:
        for y, row in enumerate(rows):
            for x, b in enumerate(row):
                for q in range(4):
                    word = blocks[(b & 0x1FF) * 4 + q]
                    key = word & 0xDFFF
                    if key not in cache:
                        src = vram.get(word & 0x3FF)
                        t = tiles.decode_tile("4", *src) if src else bytes(64)
                        lines = [t[i:i + 8] for i in range(0, 64, 8)]
                        if word & 0x4000:
                            lines = [line[::-1] for line in lines]
                        if word & 0x8000:
                            lines.reverse()
                        r = word >> 6 & 0x70
                        cache[key] = [bytes(p | r if p else 0 for p in line) for line in lines]
                    at = (y * 16 + q // 2 * 8) * width + x * 16 + q % 2 * 8
                    for line in cache[key]:
                        if any(line):
                            for i, p in enumerate(line):
                                if p:
                                    pix[at + i] = p
                        at += width
    return width, height, bytes(pix), colours(cgram(m.palettes, data))
