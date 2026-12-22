"""Terranigma text: the script, the menus, the dictionary, the staff roll and the font as editable files.

    python tools/formats/text/cli.py extract  [--rom baserom.sfc] [--assets assets/text]
    python tools/formats/text/cli.py build    [--build-dir build/text] [--assets assets/text]
    python tools/formats/text/cli.py verify   [--build-dir build/text] [--rom baserom.sfc]
    python tools/formats/text/cli.py stats    [--rom baserom.sfc]
    python tools/formats/text/cli.py manifest [--check]

extract   writes the asset tree (not tracked): one text file for each map and for each menu area, font.png, cursor.png
build     makes the binaries named in db/assets/text.txt, under <build-dir>/assets/text/. A missing or empty asset
          tree is extracted first; an existing one is never changed.
verify    extracts into <build-dir>/verify/, builds from that copy and compares each range with the ROM.
stats     counts the texts, what refers to them, and what the ROM leaves without a reference.
manifest  writes db/assets/text.txt from the ROM (--check: only compares).

The formats are described in docs/formats/text.md.
"""
import argparse
import collections
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(ROOT, "tools"))

import textfont as font             # noqa: E402
import textrefs as I                # noqa: E402
import textranges as X              # noqa: E402
import textfiles as files           # noqa: E402
from textstream import TextError    # noqa: E402

def manifest_text(rom):
    ranges = [(s.start, s.end - s.start, s.name) for s in X.sections(rom)[0]]
    ranges += [(o, n, name) for name, (o, n, _file) in X.PICTURES.items()]
    out = ["# Written by `python tools/formats/text/cli.py manifest`; docs/formats/text.md describes the codec.",
           "!build {python} tools/formats/text/cli.py build --build-dir {build}"]
    out += ["%s  +$%X  {build}/assets/text/%s.bin  label=%s" % (files.site(o), n, name, name) for o, n, name in sorted(ranges)]
    return "\n".join(out) + "\n"


def extract(rom, assets):
    ss = files.write(rom, assets)
    for o, n, file in X.PICTURES.values():
        font.to_png(rom[o:o + n], os.path.join(assets, file))
    return ss


def build(assets):
    """-> {name of the range: bytes}."""
    out = {name: bytes(b.data) for name, b in files.book(assets).blocks.items()}
    for name, (_o, n, file) in X.PICTURES.items():
        out[name] = font.from_png(os.path.join(assets, file), n)
    return out


def ensure_assets(rom_path, assets):
    if not (os.path.isdir(assets) and os.listdir(assets)):
        with open(rom_path, "rb") as f:
            extract(f.read(), assets)


def verify(rom, build_dir):
    folder = os.path.join(build_dir, "verify", "text")
    if os.path.isdir(folder):
        shutil.rmtree(folder)
    extract(rom, folder)
    built, ranges, bad = build(folder), X.manifest(), 0
    for name, (o, n) in ranges.items():
        if built.get(name) != rom[o:o + n]:
            print("DIFFERENT: %s at %s" % (name, files.site(o)))
            bad += 1
    bad += len(set(built) ^ set(ranges))
    print("text: %d ranges, %d bytes: %s" % (len(ranges), sum(n for _o, n in ranges.values()),
                                              "all equal to the ROM" if not bad else "%d NOT equal" % bad))
    return not bad


def stats(rom):
    ss, inv = X.sections(rom)
    texts = list(inv.texts.values())
    size = lambda ts: sum(t.end - t.start for t in ts)      # noqa: E731
    inner = {i[0] for t in texts for i in t.items if i[0] != t.start}
    print("ranges                       %6d  %7d bytes" % (len(ss), sum(s.end - s.start for s in ss)))
    print("texts                        %6d" % len(texts))
    print("  that begin inside another  %6d" % sum(t.start in inner for t in texts))
    print("tables of texts              %6d  %7d entries" % (len(inv.tables), sum(n for n, _k in inv.tables.values())))
    print("words of the dictionaries    %6d" % sum(I.DICTIONARIES.values()))
    print("pointers to texts            %6d" % len(inv.fields))
    why = collections.Counter(w.split(" $")[0] if not w.startswith("COP") else w for t in texts for w, _f in t.refs if w)
    for k, n in sorted(why.items()):
        print("  %-26s %6d" % (k, n))
    lost = [t for t in texts if not any(w for w, _f in t.refs)]
    own = [t for t in lost if t.start not in inner]
    print("nothing refers to            %6d  %7d bytes (%d of them only an end code)" % (
        len(own), size(own), sum(t.end - t.start == 1 for t in own)))
    use = collections.Counter(i[1] for t in texts for i in t.items if t.start not in inner)
    for kind in ("window", "sprite"):
        got = collections.Counter(i[1] for t in texts if t.kind == kind and t.start not in inner for i in t.items if i[1] >= 0x80)
        print("codes used in %s text: %s" % (kind, " ".join("%02X:%d" % x for x in sorted(got.items()))))
    print("characters without a picture: %s" % (" ".join("%02X:%d" % (c, n) for c, n in sorted(use.items())
                                                           if c < 0x20 or c in (0x3B, 0x3C, 0x3E, 0x5F)) or "none"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["extract", "build", "verify", "stats", "manifest"])
    ap.add_argument("--rom", default=os.path.join(ROOT, "baserom.sfc"))
    ap.add_argument("--assets", default=os.path.join(os.environ.get("TERRANIGMA_ASSETS") or os.path.join(ROOT, "assets"), "text"))
    ap.add_argument("--build-dir", default=os.path.join(ROOT, "build", "text"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    try:
        if args.command == "build":
            ensure_assets(args.rom, args.assets)
            out = os.path.join(args.build_dir, "assets", "text")
            os.makedirs(out, exist_ok=True)
            for name, data in build(args.assets).items():
                with open(os.path.join(out, name + ".bin"), "wb") as f:
                    f.write(data)
            return
        with open(args.rom, "rb") as f:
            rom = f.read()
        if args.command == "extract":
            ss = extract(rom, args.assets)
            print("extracted to %s: %d ranges in %d files, 2 pictures" % (args.assets, len(ss), len({s.file for s in ss})))
        elif args.command == "stats":
            stats(rom)
        elif args.command == "manifest":
            text = manifest_text(rom)
            if args.check:
                with open(X.MANIFEST, encoding="utf-8") as f:
                    if f.read() != text:
                        sys.exit("text: db/assets/text.txt is not what the ROM gives")
                return
            with open(X.MANIFEST, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        elif not verify(rom, args.build_dir):
            sys.exit(1)
    except (TextError, OSError, ValueError) as e:
        sys.exit("text: %s" % e)


if __name__ == "__main__":
    main()
