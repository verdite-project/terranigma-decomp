"""Terranigma menus: shops, prices of the spells, places of the menu cursor, plans of the dungeons as text files.

    python tools/formats/menus/cli.py extract  [--rom baserom.sfc] [--assets assets/menus]
    python tools/formats/menus/cli.py build    [--build-dir build/menus] [--assets assets/menus]
    python tools/formats/menus/cli.py verify   [--build-dir build/menus] [--rom baserom.sfc]
    python tools/formats/menus/cli.py stats    [--rom baserom.sfc]
    python tools/formats/menus/cli.py manifest [--check]

extract   writes the asset tree (not tracked), one text file for each range.
build     makes the binaries named in db/assets/menus.txt, under <build-dir>/assets/menus/. A missing or empty asset
          tree is extracted first; an existing one is never changed.
verify    decodes each range, encodes the text again and compares with the ROM.
stats     counts the records.
manifest  writes db/assets/menus.txt from the ROM (--check: only compares).

The formats are described in docs/formats/menus.md.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import menufiles as M               # noqa: E402

MANIFEST = os.path.join(M.ROOT, "db", "assets", "menus.txt")


def manifest_text(rom):
    out = ["# Written by `python tools/formats/menus/cli.py manifest`; docs/formats/menus.md describes the codec.",
           "!build {python} tools/formats/menus/cli.py build --build-dir {build}"]
    for name, t in sorted(M.TABLES.items(), key=lambda x: x[1].start):
        out.append("%s  +$%X  {build}/assets/menus/%s.bin  label=%s" % (M.snes(t.start), t.size(rom), name, name))
    return "\n".join(out) + "\n"


def extract(rom, assets):
    os.makedirs(assets, exist_ok=True)
    for t in M.TABLES.values():
        with open(os.path.join(assets, t.file), "w", encoding="utf-8", newline="\n") as f:
            f.write(t.decode(rom))


def verify(rom):
    bad, total = 0, 0
    for name, t in M.TABLES.items():
        n = t.size(rom)
        total += n
        if t.encode(t.decode(rom))[0] != rom[t.start:t.start + n]:
            print("DIFFERENT: %s at %s" % (name, M.snes(t.start)))
            bad += 1
    print("menus: %d ranges, %d bytes: %s" % (len(M.TABLES), total, "%d NOT equal" % bad if bad else "all equal to the ROM"))
    return not bad


def stats(rom):
    words = {name: [w for _where, w in M.lines(t.decode(rom))] for name, t in M.TABLES.items()}

    def count(name, first):
        return sum(w[0] == first for w in words[name])
    shops = words["Shop_Records"]
    print("shops                 %5d, lists of goods %d, goods %d, of them once %d" % (
        count("Shop_Records", "shop"), sum(w[0].endswith(":") for w in shops), count("Shop_Records", "item"),
        sum(w[0] == "item" and w[-1] == "once" for w in shops)))
    print("spells with a price   %5d" % len(words["Shop_SpellCosts"]))
    print("places of the cursor  %5d on %d screens" % (sum(w[0] != "screen" for w in words["Menu_PlaceLists"]),
                                                       count("Menu_PlaceLists", "screen")))
    print("maps with a plan      %5d" % count("Plan_OfMap", "map"))
    print("plans                 %5d, rooms %d, areas %d" % tuple(count("Plan_Records", k) for k in ("plan", "room", "area")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["extract", "build", "verify", "stats", "manifest"])
    ap.add_argument("--rom", default=os.path.join(M.ROOT, "baserom.sfc"))
    ap.add_argument("--assets", default=os.path.join(M.asset_dir(), "menus"))
    ap.add_argument("--build-dir", default=os.path.join(M.ROOT, "build", "menus"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    try:
        rom = None
        if args.command != "build" or not (os.path.isdir(args.assets) and os.listdir(args.assets)):
            with open(args.rom, "rb") as f:
                rom = f.read()
        if args.command == "extract":
            extract(rom, args.assets)
            print("extracted to %s: %d files" % (args.assets, len(M.TABLES)))
        elif args.command == "build":
            if rom is not None:
                extract(rom, args.assets)
            out = os.path.join(args.build_dir, "assets", "menus")
            os.makedirs(out, exist_ok=True)
            for name in M.TABLES:
                with open(os.path.join(out, name + ".bin"), "wb") as f:
                    f.write(M.encoded(args.assets, name)[0])
        elif args.command == "stats":
            stats(rom)
        elif args.command == "manifest":
            text = manifest_text(rom)
            if args.check:
                with open(MANIFEST, encoding="utf-8") as f:
                    if f.read() != text:
                        sys.exit("menus: db/assets/menus.txt is not what the ROM gives")
                return
            with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        elif not verify(rom):
            sys.exit(1)
    except (M.MenuError, OSError) as e:
        sys.exit("menus: %s" % e)


if __name__ == "__main__":
    main()
