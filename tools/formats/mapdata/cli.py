"""Terranigma tables by map number: chests, camera limits, flag changes, screen settings, places of the vehicles as text files.

    python tools/formats/mapdata/cli.py extract  [--rom baserom.sfc] [--assets assets/mapdata]
    python tools/formats/mapdata/cli.py build    [--build-dir build/mapdata] [--assets assets/mapdata]
    python tools/formats/mapdata/cli.py verify   [--build-dir build/mapdata] [--rom baserom.sfc]
    python tools/formats/mapdata/cli.py stats    [--rom baserom.sfc]
    python tools/formats/mapdata/cli.py manifest [--check]

extract   writes the asset tree (not tracked), one text file for each range.
build     makes the binaries named in db/assets/mapdata.txt, under <build-dir>/assets/mapdata/. A missing or empty asset
          tree is extracted first; an existing one is never changed.
verify    decodes each range, encodes the text again and compares with the ROM.
stats     counts the records.
manifest  writes db/assets/mapdata.txt from the ROM (--check: only compares).

The formats are described in docs/formats/mapdata.md.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import mapfiles as M                # noqa: E402

MANIFEST = os.path.join(M.ROOT, "db", "assets", "mapdata.txt")


def manifest_text(rom):
    out = ["# Written by `python tools/formats/mapdata/cli.py manifest`; docs/formats/mapdata.md describes the codec.",
           "!build {python} tools/formats/mapdata/cli.py build --build-dir {build}"]
    for name, t in sorted(M.TABLES.items(), key=lambda x: x[1].start):
        out.append("%s  +$%X  {build}/assets/mapdata/%s.bin  label=%s" % (M.snes(t.start), t.size(rom), name, name))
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
    print("mapdata: %d ranges, %d bytes: %s" % (len(M.TABLES), total, "%d NOT equal" % bad if bad else "all equal to the ROM"))
    return not bad


def stats(rom):
    words = {name: [w for _where, w in M.lines(t.decode(rom))] for name, t in M.TABLES.items()}

    def count(name, first):
        return sum(w[0] == first for w in words[name])
    chests = [w for w in words["Map_Chests"] if w[0] == "chest"]
    print("screen settings       %5d" % len(words["Screen_Settings"]))
    print("maps with limits      %5d" % len(words["Camera_Limits"]))
    print("flags that change maps%5d, pieces %d, blocks %d" % tuple(count("Map_FlagChanges", k) for k in ("flag", "piece", "block")))
    print("chests                %5d in %d lists, money %d, great %d, needs a flag %d" % (
        len(chests), len(words["Map_Chests"]) - len(chests), *(sum(k in w for w in chests) for k in ("money", "great", "needs"))))
    print("landings %d, ports %d, routes %d, flights %d" % (count("World_Landings", "landing"), count("World_Ports", "port"),
                                                           count("World_Routes", "route"), count("World_Flights", "flight")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["extract", "build", "verify", "stats", "manifest"])
    ap.add_argument("--rom", default=os.path.join(M.ROOT, "baserom.sfc"))
    ap.add_argument("--assets", default=os.path.join(M.asset_dir(), "mapdata"))
    ap.add_argument("--build-dir", default=os.path.join(M.ROOT, "build", "mapdata"))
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
            out = os.path.join(args.build_dir, "assets", "mapdata")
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
                        sys.exit("mapdata: db/assets/mapdata.txt is not what the ROM gives")
                return
            with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        elif not verify(rom):
            sys.exit(1)
    except (M.MenuError, OSError) as e:
        sys.exit("mapdata: %s" % e)


if __name__ == "__main__":
    main()
