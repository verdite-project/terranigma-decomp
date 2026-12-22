"""Sprite frame sets and path sets, and the records that name them (docs/formats/graphics.md).

    frames_length(data, o)          bytes of the frame set at o
    frames_to_text / frames_from_text
    paths_length(data, o, base)     bytes of the path set at o
    paths_to_text / paths_from_text
    record(rom, o)                  one graphics set record of an actor
"""
from rom import u16, u24, off

END = 0xFFFF
FLIPS = ("", " h", " v", " hv")
PACKED_PATHS = 0x4000           # a packed path set holds addresses: it is unpacked to 7F:4000, 5000 ...
RECORD_AREAS = ((0x02E96D, 0x02F327), (0x02F329, 0x02F978), (0x03EB8C, 0x03F941))
PALETTE_TABLE = 0x00FC72        # 3 bytes each: palettes named by number in a record
PALETTES = 32
TILE_TABLE = 0x00FDA4           # 3 bytes each: tile sets named by number
TILE_SETS = 32


class SpriteError(ValueError):
    pass


def _words(data, o, n):
    return [u16(data, o + 2 * i) for i in range(n)]


def _split_frames(data, o):
    """-> (table, {place: [(duration, frame place)]}, {place: record}, length), places relative to o."""
    n = u16(data, o)
    if n < 4 or n & 1:
        raise SpriteError("no table of animations")
    table = _words(data, o, n // 2)
    first = table.pop()                                     # the last word leads to the frames
    seqs, p = {}, n
    while p < first:
        start, seq = p, []
        while u16(data, o + p) != END:
            seq.append((u16(data, o + p), u16(data, o + p + 2)))
            p += 4
        p += 2
        seqs[start] = seq
    if p != first or not set(table) <= set(seqs):
        raise SpriteError("the animations do not fill the space up to the frames")
    frames = {}
    while u16(data, o + p) != END:
        size = 17 + 7 * data[o + p + 16]
        frames[p] = bytes(data[o + p:o + p + size])
        p += size
    if any(f not in frames for seq in seqs.values() for _d, f in seq):
        raise SpriteError("an animation names a place that is no frame")
    return table, seqs, frames, p + 2


def frames_length(data, o=0):
    return _split_frames(data, o)[3]


def frames_to_text(data):
    table, seqs, frames, size = _split_frames(data, 0)
    if size != len(data):
        raise SpriteError("%d bytes behind the last frame" % (len(data) - size))
    snum = {p: i for i, p in enumerate(seqs)}
    fnum = {p: i for i, p in enumerate(frames)}
    out = ["# animation number -> list", "animations " + " ".join(str(snum[p]) for p in table), "",
           "# lists: frames to wait, effect number, frame number"]
    for i, seq in enumerate(seqs.values()):
        out.append("list %d" % i)
        out += ["    %d %d %d" % (d & 255, d >> 8, fnum[f]) for d, f in seq]
    out += ["", "# origin: x, x when mirrored, y, y when upside down; box: 12 bytes",
            "# pieces: size, x, x when mirrored, y, y when upside down, tile, palette, priority, flips"]
    for i, f in enumerate(frames.values()):
        out.append("frame %d  origin %d %d %d %d  box %s" % ((i,) + tuple(f[:4]) + (f[4:16].hex(),)))
        for k in range(17, len(f), 7):
            s, x, xm, y, ym = f[k:k + 5]
            w = u16(f, k + 5)
            out.append("    %d  %3d %3d %3d %3d  $%03X p%d o%d%s" % (
                s, x, xm, y, ym, w & 0x1FF, w >> 9 & 7, w >> 12 & 3, FLIPS[w >> 14]))
    return "\n".join(out) + "\n"


def _lines(text):
    for n, line in enumerate(text.splitlines(), 1):
        words = line.split("#")[0].split()
        if words:
            yield n, words


def _num(word):
    return int(word[1:], 16) if word.startswith("$") else int(word)


def _word(v):
    if not -0x8000 <= v <= 0xFFFF:
        raise SpriteError("%d does not fit 16 bits" % v)
    return (v & 0xFFFF).to_bytes(2, "little")


def frames_from_text(text):
    table, seqs, frames = [], [], []
    for n, w in _lines(text):
        try:
            if w[0] == "animations":
                table = [int(x) for x in w[1:]]
            elif w[0] == "list":
                cur = []
                seqs.append(cur)
            elif w[0] == "frame":
                box = bytes.fromhex(w[8])
                if w[2] != "origin" or w[7] != "box" or len(box) != 12:
                    raise SpriteError("frame N origin 4 numbers box 12 bytes")
                cur = [bytes(int(x) for x in w[3:7]) + box]
                frames.append(cur)
            elif seqs and cur is seqs[-1]:
                d, v, f = (int(x) for x in w)
                cur.append((d | v << 8, f))
            else:
                flips = w[8] if len(w) > 8 else ""
                tile = _num(w[5]) | int(w[6][1:]) << 9 | int(w[7][1:]) << 12
                tile |= ("h" in flips) << 14 | ("v" in flips) << 15
                cur.append(bytes(int(x) for x in w[:5]) + _word(tile))
        except (ValueError, IndexError, UnboundLocalError) as e:
            raise SpriteError("line %d: %s" % (n, e))
    p = 2 * (len(table) + 1)
    places = []
    for seq in seqs:
        places.append(p)
        p += 4 * len(seq) + 2
    first, fplaces = p, []
    for f in frames:
        if len(f) > 256:
            raise SpriteError("a frame has more than 255 pieces")
        fplaces.append(p)
        p += 17 + 7 * (len(f) - 1)
    out = bytearray(b"".join(_word(places[i]) for i in table) + _word(first))
    for seq in seqs:
        for d, f in seq:
            out += _word(d) + _word(fplaces[f])
        out += _word(END)
    for f in frames:
        out += f[0] + bytes((len(f) - 1,)) + b"".join(f[1:])
    return bytes(out + _word(END))


def _split_paths(data, o, base):
    """-> (table of list numbers or None, [[(duration, value)]], length)."""
    p, table = o, []
    while u16(data, p) != END:
        table.append(u16(data, p))
        p += 2
    p += 2
    lists = {}
    while u16(data, p) != END or (p + 2 < len(data) and u16(data, p + 2) == p + 2 - o + base):
        start, cur = p, []
        while u16(data, p) != END:
            cur.append((u16(data, p), u16(data, p + 2)))
            p += 4
        if u16(data, p + 2) != start - o + base:
            raise SpriteError("a path does not go round")
        lists[start - 2 - o + base] = cur                   # the table names the word before the first step
        p += 4
    num = {a: i for i, a in enumerate(lists)}
    if any(a and a not in num for a in table):
        raise SpriteError("the table names a place that is no path")
    return [num[a] if a else None for a in table], list(lists.values()), p + 2 - o


def paths_length(data, o=0, base=0):
    return _split_paths(data, o, base)[2]


def paths_to_text(data, base):
    table, lists, size = _split_paths(data, 0, base)
    if size != len(data):
        raise SpriteError("%d bytes behind the last path" % (len(data) - size))
    out = ["# number -> path, - for none", "paths " + " ".join("-" if i is None else str(i) for i in table), "",
           "# steps: frames, value; the last step is followed by the first"]
    for i, steps in enumerate(lists):
        out.append("path %d" % i)
        out += ["    %d %d" % (d, v - 0x10000 if v & 0x8000 else v) for d, v in steps]
    return "\n".join(out) + "\n"


def paths_from_text(text, base):
    table, lists = [], []
    for n, w in _lines(text):
        try:
            if w[0] == "paths":
                table = [None if x == "-" else int(x) for x in w[1:]]
            elif w[0] == "path":
                lists.append([])
            else:
                d, v = (int(x) for x in w)
                if d == END:
                    raise SpriteError("65535 frames mean the end of a path")
                lists[-1].append((d, v))
        except (ValueError, IndexError) as e:
            raise SpriteError("line %d: %s" % (n, e))
    places, p = [], 2 * len(table) + 2
    for steps in lists:
        places.append(p)
        p += 4 * len(steps) + 4
    out = bytearray(b"".join(_word(0 if i is None else places[i] - 2 + base) for i in table) + _word(END))
    for steps, at in zip(lists, places):
        for d, v in steps:
            out += _word(d) + _word(v)
        out += _word(END) + _word(at + base)
    return bytes(out + _word(END))


class Record:
    """A graphics set: file offsets of frames, paths, palette, tiles (None: keeps what is loaded), the
    bytes beside them, and `end`."""
    frames = paths = palette = tiles = None
    frame_flags = palette_args = tile_args = None
    end = 0

    def __init__(self):
        self.fields = []        # [(file offset of the three bytes, file offset they name)]


def record(rom, o):
    """Parse the record at o as 80:FA65, FB5A, FBE4 and FCD2 read it."""
    r = Record()

    def pointer(p):
        v = u24(rom, p)
        if v >> 16 < 0x80:
            raise SpriteError("no address at %06X" % p)
        r.fields.append((p, off(v >> 16, v & 0xFFFF)))
        return r.fields[-1][1]

    if u16(rom, o) == END:
        o += 2
    else:
        r.frames, r.frame_flags = pointer(o), (rom[o + 3], rom[o + 4])
        o += 5
    if r.frames is None or r.frame_flags[0] & 0x70 != 0x20:
        if u16(rom, o) == END:
            o += 2
        else:
            r.paths = pointer(o)
            o += 3
    if u16(rom, o) == END:
        o += 2
    else:
        b = rom[o]
        if b & 0x80:
            r.palette = pointer(PALETTE_TABLE + 3 * (b & 0x3F))
            o += 1
        else:
            r.palette = pointer(o + 1)
            o += 4
        r.palette_args = (b,) + tuple(rom[o:o + 3])
        o += 3
    if u16(rom, o) == END:
        o += 2
    else:
        r.tile_args = tuple(rom[o:o + 3])
        o += 3
        if r.tile_args[2] & 0x80:
            r.tiles = pointer(TILE_TABLE + rom[o])          # the byte is the place in the table: number * 3
            o += 1
        else:
            r.tiles = pointer(o)
            o += 3
    r.end = o
    return r


def records(rom):
    """{file offset: Record} of all graphics sets."""
    out = {}
    for a, b in RECORD_AREAS:
        while a < b:
            out[a] = record(rom, a)
            a = out[a].end
    return out
