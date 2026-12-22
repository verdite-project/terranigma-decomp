"""The codecs of graphics, maps, palettes, sprites and load scripts: from the ROM to files and back.

    python tools/formats/cli.py extract CODEC [--missing]     write assets/CODEC/ (anims gfx maps palettes scenes sprites)
    python tools/formats/cli.py build CODEC --build-dir DIR   write DIR/assets/CODEC/*.bin from those files
    python tools/formats/cli.py verify                        decode and encode everything, compare with the ROM
    python tools/formats/cli.py list [NAME ...]               all assets: address, sizes, kind, users
    python tools/formats/cli.py rommap                        what share of each bank is explained
    python tools/formats/cli.py picture MAP OUT.png           a map as its two layers show it (MAP: 00C)
    python tools/formats/cli.py manifest                      write db/assets/CODEC.txt from the list

A build takes files that are missing from the ROM first, and packs only what changed since the last one.
"""
import argparse
import bisect
import collections
import glob
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.dirname(HERE), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import anims                        # noqa: E402
import inventory                    # noqa: E402
import maps                         # noqa: E402
import scene                        # noqa: E402
import sprites                      # noqa: E402
from rom import ROOT, asset_dir, off, rom, snes, write_file      # noqa: E402

CODECS = ("anims", "gfx", "maps", "palettes", "scenes", "sprites")
SOURCES = ("anims.py", "lz.py", "rom.py", "inventory.py", "code_refs.txt", "maps.py", "gfx.py", "sprites.py", "scene.py", "cli.py")


class Item:
    """One range of the ROM and its file. decode(path) writes the file, encode(path) gives the bytes."""
    def __init__(self, name, codec, start, size, ext, decode, encode, note=""):
        self.name, self.codec, self.start, self.size, self.ext = name, codec, start, size, ext
        self.decode, self.encode, self.note = decode, encode, note

    file = property(lambda self: "%s%s" % (self.name, self.ext))


class Tree:
    """All items, made once per run."""
    def __init__(self):
        self.assets = inventory.collect()
        self.starts = sorted(self.assets)
        self.by_name = {a.name: a for a in self.assets.values()}
        self._painter = None
        self.items = collections.OrderedDict((c, []) for c in CODECS)
        for a in self.assets.values():
            self.items[a.codec].append(self.asset_item(a))
        for i, (start, records, end) in enumerate(scene.ranges(rom())):
            self.items["scenes"].append(self.scene_item("LoadScripts%d" % i, start, records, end))

    def painter(self):
        import gfx
        if self._painter is None:
            self._painter = gfx.Colourist(self.assets)
        return self._painter

    def asset_item(self, a):
        note = a.note
        if a.codec == "gfx":
            import gfx
            return Item(a.name, "gfx", a.o, a.size, ".png",
                        lambda path: gfx.write_sheet(a, inventory.content(a), self.painter(), path),
                        lambda path: inventory.built(a, gfx.read_sheet(a, path)), note)
        if a.codec == "palettes":
            import gfx
            to_text, from_text = gfx.palette_text, gfx.palette_data
        elif a.kind == "palanims":
            to_text = lambda d: anims.palette_text(d, a.o & 0xFFFF)         # noqa: E731
            from_text = lambda t: anims.palette_data(t, a.o & 0xFFFF)       # noqa: E731
        elif a.kind == "steps":
            to_text, from_text = anims.steps_text, anims.steps_data
        elif a.kind == "animtable":
            to_text, from_text = anims.table_text, anims.table_data
        elif a.kind == "frames":
            to_text, from_text = sprites.frames_to_text, sprites.frames_from_text
        elif a.kind == "paths":
            to_text = lambda d: sprites.paths_to_text(d, a.base)            # noqa: E731
            from_text = lambda t: sprites.paths_from_text(t, a.base)        # noqa: E731
        else:
            to_text = lambda d: maps.to_text(a.kind, d)                     # noqa: E731
            from_text = lambda t: maps.from_text(a.kind, t)                 # noqa: E731
        return self.text_item(a.name, a.codec, a.o, a.size, lambda: to_text(inventory.content(a)),
                              lambda t: inventory.built(a, from_text(t)), note)

    @staticmethod
    def text_item(name, codec, start, size, text, data, note=""):
        def encode(path):
            with open(path, encoding="utf-8") as f:
                return data(f.read())
        return Item(name, codec, start, size, ".txt", lambda path: write_file(path, text()), encode, note)

    def scene_item(self, name, start, records, end):
        return self.text_item(name, "scenes", start, end - start, lambda: scene.area_text(records, self.name_of),
                              lambda t: scene.area_data(t, start, self.address_of))

    def name_of(self, o):
        i = bisect.bisect_right(self.starts, o) - 1
        if i >= 0 and o < self.assets[self.starts[i]].end:
            a = self.assets[self.starts[i]]
            return a.name if a.o == o else "%s+$%X" % (a.name, o - a.o)
        return snes(o)

    def address_of(self, text):
        name, _plus, more = text.partition("+")
        if name in self.by_name:
            return self.by_name[name].o + (scene.number(more) if more else 0)
        bank, colon, addr = name.partition(":")
        if not colon:
            raise ValueError("no data is named %s" % name)
        return off(int(bank, 16), int(addr, 16))


def extract(tree, codec, missing=False):
    top, n = os.path.join(asset_dir(), codec), 0
    os.makedirs(top, exist_ok=True)
    for it in tree.items[codec]:
        path = os.path.join(top, it.file)
        if not missing or not os.path.isfile(path):
            it.decode(path)
            n += 1
    return n


def digest(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(p)
    return h.hexdigest()


def read(path):
    with open(path, "rb") as f:
        return f.read()


def build(tree, codec, build_dir):
    extract(tree, codec, True)
    src, out = os.path.join(asset_dir(), codec), os.path.join(build_dir, "assets", codec)
    os.makedirs(out, exist_ok=True)
    tools = digest(*(read(os.path.join(HERE, s)) for s in SOURCES)).encode()
    stamps, old = os.path.join(out, "stamps.txt"), {}
    if os.path.isfile(stamps):
        old = dict(line.split() for line in read(stamps).decode().splitlines())
    new, packed = {}, 0
    for it in tree.items[codec]:
        path, target = os.path.join(src, it.file), os.path.join(out, it.name + ".bin")
        data = read(target) if os.path.isfile(target) else b""
        source = digest(tools, read(path))
        if old.get(it.name) != digest(source.encode(), data):
            try:
                data = it.encode(path)
            except (ValueError, KeyError, IndexError) as e:
                sys.exit("%s: %s" % (path, e))
            write_file(target, data)
            packed += 1
        new[it.name] = digest(source.encode(), data)
    write_file(stamps, "".join("%s %s\n" % t for t in new.items()))
    return packed


def verify(tree):
    import tempfile
    data, bad = rom(), 0
    for codec, items in tree.items.items():
        good = size = 0
        with tempfile.TemporaryDirectory() as tmp:
            for it in items:
                path = os.path.join(tmp, it.file)
                it.decode(path)
                if it.encode(path) == data[it.start:it.start + it.size]:
                    good, size = good + 1, size + it.size
                else:
                    print("DIFFERS: %s %s" % (codec, it.name))
                    bad += 1
        print("%-9s %4d of %4d ranges rebuilt, %7d bytes" % (codec, good, len(items), size))
    streams = [a for a in tree.assets.values() if a.packed]
    print("packed blocks: %d, %d bytes packed, %d unpacked; %d need the bytes that followed them" % (
        len(streams), sum(a.size for a in streams), sum(a.raw for a in streams), len(inventory.TAILS)))
    return bad


def list_assets(tree, names):
    print("address\tpacked\tunpacked\tkind\tname\tused by")
    for a in tree.assets.values():
        if not names or a.name in names or a.kind in names:
            print("%s\t%s\t%d\t%s\t%s\t%s" % (snes(a.o), a.size if a.packed else "-", a.raw, a.kind, a.name,
                                              ", ".join(a.users) or a.note))


def rommap(tree):
    data = rom()
    kinds = collections.Counter()
    share = [collections.Counter() for _ in range(64)]
    owned = bytearray(len(data))
    for items in tree.items.values():
        for it in items:
            kinds[it.codec] += it.size
            for o in range(it.start, it.start + it.size):
                owned[o] = 1
    for path in sorted(glob.glob(os.path.join(ROOT, "db", "assets", "*.txt"))):       # codecs with a directory of their own
        codec = os.path.basename(path)[:-4]
        if codec in tree.items:
            continue
        with open(path, encoding="utf-8") as f:
            for m in re.finditer(r"^([0-9A-F]{2}):([0-9A-F]{4})\s+\+\$([0-9A-F]+)", f.read(), re.M):
                start, size = off(int(m[1], 16), int(m[2], 16)), int(m[3], 16)
                kinds[codec] += size
                owned[start:start + size] = b"\1" * size
    fill = 0
    unused = bytearray(len(data))
    for a, b in inventory.UNUSED:
        unused[a:b] = b"\1" * (b - a)
    for bank in range(64):
        o, end = bank << 16, (bank + 1) << 16
        while o < end:
            e = o
            if owned[o]:
                while e < end and owned[e]:
                    e += 1
                share[bank]["asset"] += e - o
            elif unused[o]:
                while e < end and unused[e]:
                    e += 1
                share[bank]["fill"] += e - o
                fill += e - o
            else:
                while e < end and not owned[e] and not unused[e] and data[e] == data[o]:
                    e += 1
                if e - o >= 32 and data[o] in (0, 0xFF):
                    share[bank]["fill"] += e - o
                    fill += e - o
            o = max(e, o + 1)
    print("bank  assets  unused  other")
    for bank, c in enumerate(share):
        print("%02X   %6d  %6d  %6d" % (0xC0 + bank, c["asset"], c["fill"], 65536 - c["asset"] - c["fill"]))
    for c, n in kinds.items():
        print("%-9s %8d  %4.1f %%" % (c, n, 100 * n / len(data)))
    n = sum(kinds.values())
    print("all codecs %7d  %4.1f %%; unused or runs of 32 and more $00 or $FF %d  %4.1f %%; other %d  %4.1f %%" % (
        n, 100 * n / len(data), fill, 100 * fill / len(data), len(data) - n - fill,
        100 * (len(data) - n - fill) / len(data)))


def manifest(tree):
    for codec, items in tree.items.items():
        out = ["# Written by `python tools/formats/cli.py manifest`; docs/formats/README.md describes the codec.",
               "!build {python} tools/formats/cli.py build %s --build-dir {build}" % codec]
        for it in sorted(items, key=lambda i: i.start):
            out.append("%s  +$%-5X {build}/assets/%s/%s.bin  label=%s%s" % (
                snes(it.start), it.size, codec, it.name, it.name, " note=%s" % it.note.replace(" ", "_") if it.note else ""))
        write_file(os.path.join(ROOT, "db", "assets", codec + ".txt"), "\n".join(out) + "\n")
        print("db/assets/%s.txt: %d ranges" % (codec, len(items)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("extract", "build", "verify", "list", "rommap", "picture", "manifest"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--missing", action="store_true", help="extract only files that are not there")
    ap.add_argument("--build-dir", default="build/default")
    a = ap.parse_args()
    if a.command in ("extract", "build") and (len(a.args) != 1 or a.args[0] not in CODECS):
        ap.error("name one codec: " + " ".join(CODECS))
    tree = Tree()
    if a.command == "extract":
        print("%s: %d files written" % (a.args[0], extract(tree, a.args[0], a.missing)))
    elif a.command == "build":
        print("%s: %d built" % (a.args[0], build(tree, a.args[0], os.path.join(ROOT, a.build_dir))))
    elif a.command == "verify":
        return 1 if verify(tree) else 0
    elif a.command == "list":
        list_assets(tree, set(a.args))
    elif a.command == "rommap":
        rommap(tree)
    elif a.command == "picture":
        import gfx
        from snesdis.codec import png
        png.write(a.args[1], *gfx.draw_map("Map" + a.args[0].upper(), tree.assets, tree.painter()))
    else:
        manifest(tree)
    return 0


if __name__ == "__main__":
    sys.exit(main())
