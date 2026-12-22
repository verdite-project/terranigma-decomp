"""The numbers of the fights as editable text: levels, weapons, armour, spells, ailments, monsters.

    python tools/formats/stats/cli.py extract  [--rom baserom.sfc] [--assets assets/stats]
    python tools/formats/stats/cli.py build    [--build-dir build/stats] [--assets assets/stats]
    python tools/formats/stats/cli.py verify   [--rom baserom.sfc]
    python tools/formats/stats/cli.py manifest [--check]

extract   writes the six text files (not tracked).
build     makes the binaries named in db/assets/stats.txt, under <build-dir>/assets/stats/. A missing or empty asset
          tree is extracted first; an existing one is never changed.
verify    ROM -> text -> bytes, compared range by range, with counts.
manifest  writes db/assets/stats.txt (--check: only compares).

The files are described in docs/formats/stats.md.
"""
import argparse
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)

import stats as S                   # noqa: E402

MANIFEST = os.path.join(ROOT, "db", "assets", "stats.txt")


def manifest_text():
    out = ["# Written by `python tools/formats/stats/cli.py manifest`; docs/formats/stats.md describes the codec.",
           "!build {python} tools/formats/stats/cli.py build --build-dir {build}"]
    out += ["%02X:%04X  +$%X  {build}/assets/stats/%s.bin  label=%s" % (a >> 16, a & 0xFFFF, n, name, name)
            for name, (a, n) in sorted(S.RANGES.items(), key=lambda r: r[1])]
    return "\n".join(out) + "\n"


def write_files(folder, files, mode="w"):
    os.makedirs(folder, exist_ok=True)
    for name, data in files.items():
        with open(os.path.join(folder, name), mode, **({} if "b" in mode else {"encoding": "utf-8", "newline": "\n"})) as f:
            f.write(data)


def read(path):
    with open(path, "rb") as f:
        return f.read()


def verify(rom):
    with tempfile.TemporaryDirectory() as folder:
        write_files(folder, S.extract(rom))
        built, pointers = S.build(folder)
    bad = 0
    for name, (a, n) in S.RANGES.items():
        if built[name] != rom[a - S.BASE:a - S.BASE + n]:
            print("DIFFERENT: %s" % name)
            bad += 1
    c = S.counts(rom)
    print("stats: %d ranges, %d bytes: %s" % (len(S.RANGES), sum(n for _a, n in S.RANGES.values()), "%d NOT equal" % bad if bad else "all equal to the ROM"))
    print("levels %d; monsters %d, records %d; records with n attacks: %s; pointers %d"
          % (c["levels"], c["monsters"], c["records"], " ".join("%d:%d" % p for p in c["attacks"].items()), len(pointers)))
    return not bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["extract", "build", "verify", "manifest"])
    ap.add_argument("--rom", default=os.path.join(ROOT, "baserom.sfc"))
    ap.add_argument("--assets", default=os.path.join(os.environ.get("TERRANIGMA_ASSETS") or os.path.join(ROOT, "assets"), "stats"))
    ap.add_argument("--build-dir", default=os.path.join(ROOT, "build", "stats"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    try:
        if args.command == "extract":
            write_files(args.assets, S.extract(read(args.rom)))
            print("extracted to %s: %d files" % (args.assets, len(S.FILES)))
        elif args.command == "build":
            if not (os.path.isdir(args.assets) and os.listdir(args.assets)):
                write_files(args.assets, S.extract(read(args.rom)))
            write_files(os.path.join(args.build_dir, "assets", "stats"), {n + ".bin": d for n, d in S.build(args.assets)[0].items()}, "wb")
        elif args.command == "manifest":
            if args.check:
                if read(MANIFEST).decode("utf-8") != manifest_text():
                    sys.exit("stats: db/assets/stats.txt is not up to date")
            else:
                write_files(os.path.dirname(MANIFEST), {os.path.basename(MANIFEST): manifest_text()})
        elif not verify(read(args.rom)):
            sys.exit(1)
    except (S.StatsError, OSError) as e:
        sys.exit("stats: %s" % e)


if __name__ == "__main__":
    main()
