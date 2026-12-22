"""Every graphics, map and sprite asset of the ROM: where it is, what kind it is, who uses it.

    collect()  -> {file offset: Asset}, in ROM order

The list is found from the game's own tables: the load scripts of all maps (scene.py), the graphics sets
of the actors (sprites.records) and code_refs.txt for what code names directly. Names are made from the
first user, so they do not change when something is edited. docs/formats/README.md describes the kinds.
"""
import os

import anims
import lz
import scene
import sprites
from rom import HERE, off, rom, snes, u16

# kind -> (codec, stem of the name)
KINDS = {
    "tiles4": ("gfx", "Tiles"), "tiles2": ("gfx", "Tiles2bpp"), "tiles8": ("gfx", "Tiles8bpp"),
    "mode7": ("gfx", "Mode7Tiles"),
    "palette": ("palettes", "Palette"),
    "tilemap": ("maps", "Tilemap"), "blocks": ("maps", "Blocks"), "attributes": ("maps", "Attributes"),
    "screen": ("maps", "Screen"), "mode7map": ("maps", "Mode7Map"), "picture": ("maps", "Picture"),
    "frames": ("sprites", "Frames"), "paths": ("sprites", "Paths"),
    "input": ("sprites", "Input"),
    "worldmap": ("maps", "WorldMap"),
    "palanims": ("anims", "PaletteAnims"), "animtable": ("anims", "TileAnimTable"), "steps": ("anims", "TileSteps"),
}
CODECS = ("anims", "gfx", "maps", "palettes", "sprites")

OVERLAY_TABLES = 0x0D9A61       # six tables of 15 entries of 4 bytes, for the full-screen scenes $0918 counts
OVERLAYS = 15

# What followed the data in the buffer of the original packer, where that was not zeros: these streams were
# cut out of longer data. Without it the last copy of the stream would come out different (docs/formats/packing.md).
TAILS = {
    0x1C0000: b"\0\x0F", 0x1D0000: b"\xFF", 0x2155D7: b"\x5E", 0x240000: bytes(37) + b"\x80\x80",
    0x25B11D: b"\xFF", 0x26E278: b"\x34", 0x340000: b"\x1C", 0x3663F1: b"\x11" * 15 + b"\x18",
    0x382D90: b"\xA3" * 15,
}

# Two graphics sets name frames that are not packed, although the loader unpacks all it is given, and rows
# behind the end of their palette: leftovers. C5:AA20 names the same frames the right way.
DEAD_SETS = {0x02F4F3, 0x02F508}
SET_PALETTE = 0x100             # a palette of a graphics set: 8 rows of 16 colours, of which it takes some

# Space that holds nothing: long stripes of $00 and $FF with single bits astray, as an erased chip reads. No table,
# record or constant names a place in them. The last one is what the drawing program wrote behind the colours of
# F1:E971 (its name and version, else zeros).
UNUSED = ((0x0F1CC9, 0x0F8000), (0x1A5D25, 0x1A8000), (0x2D6B71, 0x2D8000), (0x3491F0, 0x350000),
          (0x3D4452, 0x3D8000), (0x3E0000, 0x3E8000), (0x3F0000, 0x3F8000), (0x31EA71, 0x31ED71))


class Asset:
    """o: file offset; kind; packed; raw: bytes unpacked; size: bytes in the ROM; users: names of
    scripts, graphics sets ("Set 02:E96D") or code addresses; colours: [(offset of a palette, first colour)]."""
    def __init__(self, o, kind, packed, raw=0):
        self.o, self.kind, self.packed, self.raw = o, kind, packed, raw
        self.size, self.users, self.colours, self.name, self.note = 0, [], [], "", ""
        self.base = 0

    codec = property(lambda self: KINDS[self.kind][0])
    end = property(lambda self: self.o + self.size)


def parse_address(text):
    b, a = text.split(":")
    return off(int(b, 16), int(a, 16))


def code_refs():
    with open(os.path.join(HERE, "code_refs.txt"), encoding="utf-8") as f:
        for line in f:
            w = line.split("#")[0].split()
            if w:
                yield parse_address(w[0]), w[1], dict(x.split("=", 1) for x in w[2:])


def content(a, data=None):
    """The unpacked bytes of an asset; a tilemap keeps its two size bytes in front."""
    data = rom() if data is None else data
    if not a.packed:
        return data[a.o:a.o + a.raw]
    head = 2 if a.kind == "tilemap" else 0
    return data[a.o:a.o + head] + lz.unpack(data, a.o + head)[0]


def built(a, raw):
    """The ROM bytes for unpacked bytes."""
    if not a.packed:
        return raw
    head = 2 if a.kind == "tilemap" else 0
    return raw[:head] + lz.pack(raw[head:], TAILS.get(a.o, b""))


def collect():
    data = rom()
    found = {}

    def add(o, kind, user, packed=True, raw=0):
        a = found.get(o)
        if a is None:
            a = found[o] = Asset(o, kind, packed, raw)
        elif (a.kind, a.packed) != (kind, packed):
            if not {a.kind, kind} <= {"tiles4", "tiles2"}:
                raise ValueError("%s is used as %s and as %s" % (snes(o), a.kind, kind))
        a.raw = max(a.raw, raw)
        if user not in a.users:
            a.users.append(user)
        return a

    for names, commands, _end in scene.everything(data).values():
        for c in commands:
            if c.name == "tiles":
                kind = "mode7" if c.args[2] == 0xFF else "tiles2" if c.args[3] & 0x7F == 0x70 else "tiles4"
            elif c.name == "blocks":
                kind = "attributes" if c.args[3] & 0x80 else "blocks"
            elif c.name in ("tilemap", "palette", "picture"):
                kind = c.name
            elif c.name == "sprites":
                kind = "paths" if c.args[0] else "frames"
            else:
                continue
            for n in names:
                a = add(c.target, kind, n, kind != "palette", c.args[1] * 2 if kind == "palette" else 0)
                if kind == "paths":
                    a.base = 0x4000 + 0x1000 * c.args[1]    # where in bank $7F it goes; it holds addresses
    for o, r in sprites.records(data).items():
        if o in DEAD_SETS:
            continue
        user = "Set " + snes(o)
        if r.frames is not None:
            add(r.frames, "frames", user)
        if r.paths is not None:
            add(r.paths, "paths", user)
        if r.palette is not None:
            b, row, count, _to = r.palette_args
            start = r.palette + (((row & 0x0E) - (0 if b & 0x80 else b & 0x3F)) << 4)
            a = add(r.palette, "palette", user, False, start - r.palette + (count << 4))
            a.note = "rows"
        if r.tiles is not None:
            a = add(r.tiles, "tiles4", user)
            if r.palette is not None and not a.colours:
                a.colours = [(start, 0)]
    for o, kind, args in code_refs():
        raw = int(args["raw"][1:], 16) if "raw" in args else 0
        a = add(o, kind, args.get("by", "").split(",")[0] or "none", not raw, raw)
        a.users += [u for u in args.get("by", "").split(",")[1:]]
        if "seen" in args:
            a.users, a.note = [], "no use is known"
        if "colours" in args and not a.colours:
            a.colours = [(parse_address(x.split("@")[0]), int(x.split("@")[1])) for x in args["colours"].split(",")]
    for o, kind, raw, user, palettes in overlays(data):
        a = add(o, kind, user, False, raw)
        if palettes and not a.colours:
            a.colours = palettes
    for o, end in anims.TILE_BANKS.items():
        for at, size, kind in anims.tile_parts(data, o, end):
            add(at, kind, "Animation", False, size)
    for i in range(sprites.PALETTES):
        p = sprites.PALETTE_TABLE + 3 * i
        o = off(data[p + 2], u16(data, p))
        add(o, "palette", "Table %d" % i, False, SET_PALETTE).note = "rows"
    found = merge_palettes(dict(sorted(found.items())))
    places = sorted(found)
    for a, after in zip([found[o] for o in places], places[1:]):
        if a.note == "rows":
            a.note = ""
            if a.o + SET_PALETTE <= min(after, (a.o | 0x7FFF) + 1):
                a.raw = max(a.raw, SET_PALETTE)
    number, loads = {}, {}
    for a in found.values():
        for u in a.users:
            loads[u] = loads.get(u, 0) + 1
    for a in found.values():
        if a.packed:
            head = 2 if a.kind == "tilemap" else 0
            raw, used = lz.unpack(data, a.o + head)
            a.raw, a.size = len(raw) + head, used + head
        else:
            a.size = a.raw
        if a.kind == "paths" and a.packed and not a.base:
            a.base = sprites.PACKED_PATHS
        a.users.sort(key=lambda u: (u.startswith("Script"), loads[u], u))
        user = a.users[0] if a.users else ""                # the one that loads least: the most particular
        group = user if user.startswith(("Map", "Script")) else {"S": "Actor", "T": "Actor", "O": "Overlay", "A": "Anim"}.get(user[:1], "Extra")
        stem = "%s_%s" % (group, KINDS[a.kind][1])
        if group == "Extra":                                # by address: a new line in code_refs.txt renames nothing
            a.name = "Extra_%s%06X" % (KINDS[a.kind][1], 0xC00000 | a.o)
            continue
        number[stem] = number.get(stem, -1) + 1
        a.name = stem + ("%d" % number[stem] if group.startswith(("Map", "Script")) else "%03d" % number[stem])
    last = None
    for a in found.values():
        if last is not None and a.o < last.end:
            raise ValueError("%s %s overlaps %s %s" % (snes(last.o), last.kind, snes(a.o), a.kind))
        last = a
    return found


def overlays(data):
    """[(offset, kind, bytes, user, colours)] of the scenes in the tables at CD:9A61 (read by CD:983A-CD:9A5B):
    tiles for VRAM $3000, screens for $6000 and $6400, sprite tiles for $4B00, colours 32 on and 240 on."""
    out = []
    for i in range(OVERLAYS):
        rows = []
        for t in range(6):
            p = OVERLAY_TABLES + 4 * (t * OVERLAYS + i)
            rows.append((off(data[p + 2], u16(data, p)), data[p + 3]) if data[p + 2] else None)
        tiles, screen1, screen2, sprite_tiles, colours1, colours2 = rows
        user = "Overlay %d" % (i + 1)
        if tiles:
            out.append((tiles[0], "tiles4", tiles[1] << 8, user, [(colours1[0], 32)] if colours1 else []))
        for s in (screen1, screen2):
            if s:
                out.append((s[0], "screen", 0x800 * (s[1] & 15), user, []))
        if sprite_tiles:
            out.append((sprite_tiles[0], "tiles4", sprite_tiles[1] << 8, user, [(colours2[0], 240)] if colours2 else []))
        for c in (colours1, colours2):
            if c:
                out.append((c[0], "palette", c[1] + 1, user, []))
    return out


def merge_palettes(found):
    """Palettes that overlap become one asset: the loader reads parts of one table of colours."""
    out, last = {}, None
    for o, a in found.items():
        if a.kind == "palette":
            if last is not None and o < last.o + last.raw:
                last.raw = max(last.raw, o + a.raw - last.o)
                last.users += [u for u in a.users if u not in last.users]
                continue
            last = a
        out[o] = a
    return out
