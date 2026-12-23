"""Terranigma exits and actor lists of the maps as text, one file for each map.

    python tools/formats/maplists/cli.py extract  [--rom baserom.sfc] [--assets assets/maplists]
    python tools/formats/maplists/cli.py build    [--build-dir build/maplists] [--assets assets/maplists]
    python tools/formats/maplists/cli.py verify   [--rom baserom.sfc]
    python tools/formats/maplists/cli.py stats    [--rom baserom.sfc]
    python tools/formats/maplists/cli.py manifest [--check]

extract   writes the asset tree (not tracked): 000.txt to 455.txt, and layout.txt with the order of the lists in the ROM.
build     makes the binaries named in db/assets/maplists.txt, under <build-dir>/assets/maplists/. A missing or empty asset
          tree is extracted first; an existing one is never changed.
verify    decodes all lists, encodes the text again and compares with the ROM.
stats     counts the entries.
manifest  writes db/assets/maplists.txt from the ROM (--check: only compares).

The formats are described in docs/formats/maplists.md.
"""
import argparse
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import listfiles as F               # noqa: E402

MANIFEST = os.path.join(F.ROOT, "db", "assets", "maplists.txt")


def manifest_text(rom):
    out = ["# Written by `python tools/formats/maplists/cli.py manifest`; docs/formats/maplists.md describes the codec.",
           "!build {python} tools/formats/maplists/cli.py build --build-dir {build}"]
    for r in F.ranges(rom):
        out.append("%s  +$%X  {build}/assets/maplists/%s.bin  label=%s" % (F.snes(r.start), r.end - r.start, r.name, r.name))
    return "\n".join(out) + "\n"


def homes():
    """{name: Range} of the original, from the manifest: a build needs no ROM for it."""
    out = {}
    with open(MANIFEST, encoding="utf-8") as f:
        for line in f:
            if line[0] not in "#!":
                place, size, _path, label = line.split()
                start = (int(place[:2], 16) & 0x3F) << 16 | int(place[3:], 16)
                out[label[6:]] = F.Range(label[6:], start, start + int(size[2:], 16))
    return out


def extract(rom, assets):
    os.makedirs(assets, exist_ok=True)
    book = F.book_of_rom(rom)
    for name, text in book.items():
        with open(os.path.join(assets, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return len(book)


def verify(rom):
    ranges = F.ranges(rom)
    tree = F.Tree(F.book_of_rom(rom), {r.name: r for r in ranges})
    bad = [r for r in ranges if tree.data(r.name)[0] != rom[r.start:r.end]]
    for r in bad[:20]:
        print("DIFFERENT: %s at %s" % (r.name, F.snes(r.start)))
    print("maplists: %d ranges, %d bytes: %s" % (len(ranges), sum(r.end - r.start for r in ranges),
                                                 "%d NOT equal" % len(bad) if bad else "all equal to the ROM"))
    return not bad


def stats(rom):
    book, count = F.book_of_rom(rom), collections.Counter()
    for name, text in book.items():
        if name != F.LAYOUT:
            count["files"] += 1
            for _where, w in F.lines(text):
                count[w[0]] += 1
                count["choose"] += "choose" in w
                count["break"] += "break" in w
    print("maps %d: with exits %d, with actors %d, further parts of a list %d" % tuple(count[k] for k in ("files", "exits", "actors", "part")))
    print("exits %d, of them %d where flags choose; map changes in those lists %d" % tuple(count[k] for k in ("exit", "choose", "goal")))
    print("actors %d (with a break script %d), helpers %d, unplaced %d, tasks %d, jumps %d, turned backgrounds %d" % tuple(
        count[k] for k in ("actor", "break", "helper", "unplaced", "task", "jump", "turned")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["extract", "build", "verify", "stats", "manifest"])
    ap.add_argument("--rom", default=os.path.join(F.ROOT, "baserom.sfc"))
    ap.add_argument("--assets", default=os.path.join(F.asset_dir(), "maplists"))
    ap.add_argument("--build-dir", default=os.path.join(F.ROOT, "build", "maplists"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    try:
        rom = None
        if args.command != "build" or not (os.path.isdir(args.assets) and os.listdir(args.assets)):
            with open(args.rom, "rb") as f:
                rom = f.read()
        if args.command == "extract":
            print("extracted to %s: %d files" % (args.assets, extract(rom, args.assets)))
        elif args.command == "build":
            if rom is not None:
                extract(rom, args.assets)
            out = os.path.join(args.build_dir, "assets", "maplists")
            os.makedirs(out, exist_ok=True)
            home = homes()
            tree = F.Tree(args.assets, home)
            for name in home:
                with open(os.path.join(out, name + ".bin"), "wb") as f:
                    f.write(tree.data(name)[0])
        elif args.command == "stats":
            stats(rom)
        elif args.command == "manifest":
            text = manifest_text(rom)
            if args.check:
                with open(MANIFEST, encoding="utf-8") as f:
                    if f.read() != text:
                        sys.exit("maplists: db/assets/maplists.txt is not what the ROM gives")
                return
            with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        elif not verify(rom):
            sys.exit(1)
    except (F.MenuError, OSError) as e:
        sys.exit("maplists: %s" % e)


if __name__ == "__main__":
    main()
