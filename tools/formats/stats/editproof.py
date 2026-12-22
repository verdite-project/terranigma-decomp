"""Proof that edited numbers work: a changed copy of the asset tree, built with --mod and played.

    python tools/formats/stats/editproof.py [--build-dir build/stats-edit] [--life 777]

Edits in monsters.txt: monster 1, the first that map 102 holds, gets --life points of life and one attack more, and
monster 57 loses its second one, so that the table keeps its size and the save states stay good. All records between
the two move; the table of numbers in front of the records leads to them. Then the original and
the edited ROM play the same fight (job fight_81 of tools/emu/joblists/extra.jsonl); printed is the life of each monster
on the map when it appears. tools/game/hits.py checks the hits of the edited ROM against the formulas with the numbers
that are in it: also the monsters whose records moved give what they should.

Needs the start states: python tools/emu/mkstate.py --rom baserom.sfc --states build/emu/states
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
RECORD, LIFE = 0x11022, 0x1102A             # offset in work RAM of actorHooks.statRecord and .hp
NUMBER_TABLE = 0x0DBCC3


def life_of_monsters(rom):
    """-> {monster number: life of the first actor that has it}, from the fight."""
    import json
    from snesdis.emu import jobs, mesen
    from tools.game.emu import actors
    with open(os.path.join(ROOT, "tools", "emu", "joblists", "extra.jsonl"), encoding="utf-8") as f:
        job = next(j for j in map(json.loads, f) if j["id"] == "fight_81")
    with open(rom, "rb") as f:
        table = f.read()[NUMBER_TABLE:][:0x100]
    number = {}
    for n in range(99):
        number.setdefault(table[2 * n] | table[2 * n + 1] << 8, n)
    found = {}

    def look(_m, _f, w):
        if w[0x047E] | w[0x047F] << 8 != 0x102:
            return
        for a, _x, _y in actors(w):
            record, life = (w[o + a] | w[o + a + 1] << 8 for o in (RECORD, LIFE))
            if record in number and life:
                found.setdefault(number[record], life)
    m = mesen.Mesen(os.path.join(ROOT, "build", "emu", "stats-edit"))
    try:
        m.load(os.path.abspath(rom))
        jobs.run_job(m, dict(job, frames=300), None, on_frame_extra=look)
    finally:
        m.close()
    return found


def edit(path, number, change):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"^monster %d\n.*?(?=^monster )" % number, text, re.M | re.S)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text[:m.start()] + change(m[0]) + text[m.end():])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build-dir", default=os.path.join(ROOT, "build", "stats-edit"))
    ap.add_argument("--life", type=int, default=777)
    ap.add_argument("--look", help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.look:
        print(" ".join("monster %d: %d" % p for p in sorted(life_of_monsters(args.look).items())))
        return
    tree = os.path.join(args.build_dir, "tree")
    if os.path.isdir(tree):
        shutil.rmtree(tree)
    shutil.copytree(os.path.join(ROOT, "assets"), tree)
    path = os.path.join(tree, "stats", "monsters.txt")
    edit(path, 1, lambda t: re.sub(r"(^  attack .*\n)", r"\1\1", re.sub(r"(  life )\d+", r"\g<1>%d" % args.life, t, count=1), count=1, flags=re.M))
    edit(path, 57, lambda t: re.sub(r"(^  attack .*\n)  attack .*\n", r"\1", t, count=1, flags=re.M))
    rom = os.path.join(args.build_dir, "terranigma.sfc")
    run = [sys.executable]
    if subprocess.run(run + [os.path.join(ROOT, "tools", "build.py"), "--build-dir", args.build_dir, "--mod", "--assets", tree], cwd=ROOT).returncode:
        sys.exit(1)
    for name, path in (("original", os.path.join(ROOT, "baserom.sfc")), ("edited", rom)):       # the emulator runs once in a process
        sys.stdout.write("%-9s " % name)
        sys.stdout.flush()
        if subprocess.run(run + [os.path.abspath(__file__), "--look", path], cwd=ROOT).returncode:
            sys.exit(1)
    sys.exit(subprocess.run(run + [os.path.join(ROOT, "tools", "game", "hits.py"), "--rom", rom, "--only", "fight_81,ways_172", "--workers", "2"],
                            cwd=ROOT).returncode)


if __name__ == "__main__":
    main()
