#!/usr/bin/env python3
"""Proof that edited exits and actor lists work: a changed copy of the asset tree, built with --mod and played.

    python tools/formats/maplists/editproof.py [--build-dir build/maplists-edit]

    103.txt     an exit more, below the chest, whose goal a flag chooses; an actor more; a jump over two others with a flag
    106.txt     the first exit of a map that had none

Two short games run on the original and on the edited ROM: on map 103 with that flag set the player walks down, on map 106 up.
Read from work RAM: the actors near the three places of map 103 when it has been loaded, and the map at the end of each
game. The proof fails when something was not seen, when the original shows what only the edited lists give, or when the
edited ROM does not show it. The start states are made by mkstate.py for each of the two ROMs. assets/ is not touched.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), HERE]

CURRENT, FLAG = 0x047E, "5F1"
NEW = (40, 20)                          # place of the new actor in blocks
ACTOR = r"(?m)^    actor x (\d+) y (\d+) .*\n"
EXIT = """    exit x 8 y 40 width 9 height 3 choose
        goal flag 5F2 map 100 kind 00 leave 5 shift 0 toX 224 toY 608
        goal flag %s map 10F kind 00 leave 5 shift 0 toX 464 toY 400
        nowhere

""" % FLAG
FIRST_EXIT = """exits
    exit x 0 y 0 width 64 height 64 map 10F kind 00 leave 6 shift 0 toX 464 toY 400

"""
GAMES = {"103": ("Down", [192, 608]), "106": ("Up", [128, 160])}
START, WALK, AFTER = 300, 40, 260


def before(text, word, new):
    """text with new lines in front of the line that begins with word"""
    at = text.index("\n" + word) + 1
    return text[:at] + new + text[at:]


def edit(tree):
    """Changes the two files; -> places of the two actors that the jump leaves out, as the file says."""
    texts = {}
    for file in ("103.txt", "106.txt"):
        with open(os.path.join(tree, "maplists", file), encoding="utf-8") as f:
            texts[file] = f.read()
    found = list(re.finditer(ACTOR, texts["103.txt"]))
    if len(found) < 4 or "\nexits" not in texts["103.txt"] or "\nexits" in texts["106.txt"]:
        sys.exit("the files are not as this proof needs them")
    model, gone = found[1], found[2:4]
    text = texts["103.txt"]
    text = (text[:model.end()] + re.sub(r"x \d+ y \d+", "x %d y %d" % NEW, model[0], count=1) + "    jump over if %s\n" % FLAG
            + text[model.end():gone[1].end()] + "  over:\n" + text[gone[1].end():])
    texts["103.txt"] = before(text, "actors ", EXIT)
    texts["106.txt"] = before(texts["106.txt"], "actors ", FIRST_EXIT)
    for file, text in texts.items():
        with open(os.path.join(tree, "maplists", file), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return [(int(m[1]), int(m[2])) for m in gone]


def play(rom, states, folder, name, number):
    """One game; -> what was seen, as a dictionary."""
    from snesdis.emu import jobs, mesen
    from tools.game.emu import actors
    jobs.use_rom(rom)
    pad, at = GAMES[number]
    m = mesen.Mesen(os.path.join(folder, "home_%s_%s" % (name, number)))
    m.load(rom)
    inputs = os.path.join(folder, "%s_%s.inp" % (name, number))
    with open(inputs, "w", encoding="utf-8", newline="\n") as f:
        f.write("wait %d\nhold %s %d\nwait %d\n" % (START, pad, WALK, AFTER))
    seen = {"maps": []}

    def each_frame(_m, frame, w):
        now = "%03X" % (w[CURRENT] | w[CURRENT + 1] << 8)
        if now not in seen["maps"]:
            seen["maps"].append(now)
        if now == number and frame == START - 60:
            seen["places"] = sorted({(x >> 4, y >> 4) for _a, x, y in actors(w)})
        seen["last"] = now
    action = {"flags": ["0FE", FLAG], "warp": number, "at": at}
    try:
        jobs.run_job(m, {"id": name, "state": os.path.join(states, "control.mss"), "inputs": inputs, "frames": START + WALK + AFTER,
                         "action": action}, on_frame_extra=each_frame)
    finally:
        m.close()
    return seen


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build-dir", default=os.path.join(ROOT, "build", "maplists-edit"))
    ap.add_argument("--play", nargs=4, help=argparse.SUPPRESS)
    args = ap.parse_args()
    folder = os.path.abspath(args.build_dir)
    if args.play:
        print("SEEN " + json.dumps(play(args.play[0], args.play[1], folder, *args.play[2:])))
        return
    tree = os.path.join(folder, "tree")
    if os.path.isdir(tree):
        shutil.rmtree(tree)
    shutil.copytree(os.path.join(ROOT, "assets"), tree)
    gone = edit(tree)
    rom = os.path.join(folder, "terranigma.sfc")
    run = [sys.executable]
    subprocess.check_call(run + [os.path.join(ROOT, "tools", "build.py"), "--mod", "--assets", tree, "--build-dir", folder], cwd=ROOT)
    seen = {}
    for name, path in (("original", os.path.join(ROOT, "baserom.sfc")), ("edited", rom)):
        states = os.path.join(folder, "states_" + name)
        subprocess.check_call(run + [os.path.join(ROOT, "tools", "emu", "mkstate.py"), "--rom", path, "--states", states], cwd=ROOT)
        for number in GAMES:
            out = subprocess.run(run + [os.path.abspath(__file__), "--build-dir", folder, "--play", path, states, name, number],
                                 cwd=ROOT, stdout=subprocess.PIPE, text=True)               # the emulator runs once in a process
            got = re.search(r"(?m)^SEEN (.*)$", out.stdout)
            if out.returncode or not got:
                sys.exit("PROOF FAILS: the game %s of the %s ROM did not run" % (number, name))
            seen[name, number] = json.loads(got[1])
            print("%-9s map %s: %s" % (name, number, got[1]))
    wrong = []

    def near(name, place):
        return any(abs(x - place[0]) <= 1 and abs(y - place[1]) <= 1 for x, y in seen[name, "103"].get("places", []))
    for name, new in (("original", False), ("edited", True)):
        if not seen[name, "103"].get("places"):
            wrong.append("%s: no actor seen on map 103" % name)
        if near(name, NEW) != new:
            wrong.append("%s: actor at %s: %s" % (name, NEW, not new))
        wrong += ["%s: actor at %s: %s" % (name, p, new) for p in gone if near(name, p) == new]
        for number in GAMES:
            if number not in seen[name, number]["maps"] or seen[name, number]["last"] != ("10F" if new else number):
                wrong.append("%s: from map %s to map %s" % (name, number, seen[name, number]["last"]))
    if wrong:
        sys.exit("PROOF FAILS: " + "; ".join(wrong))
    print("proved: the new exits, the new actor and the jump over two others are in the game")


if __name__ == "__main__":
    main()
