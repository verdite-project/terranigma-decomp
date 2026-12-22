"""Proof that an edited text works: a changed copy of the asset tree, built with --mod and played.

    python tools/formats/text/editproof.py [--build-dir build/text-edit] [--inputs inputs/scout.inp]

Two edits, both visible in the first scene of the game:
  - a text in the middle of a range becomes longer, and one that nothing refers to, in front of it, shorter by the
    same number of bytes: the pointers to the texts of that range move, the code behind it stays;
  - a name of SpeakerNames becomes longer, an item description shorter: all of bank D2 between them moves.
Then the ROM is played with a picture every 120 frames, <build-dir>/run/shots. Look at frames 2800-3600.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(ROOT, "tools"))

import textfiles as files           # noqa: E402

# file, number of the text, place to insert at, new words; file and number of the text that gives the room
EDITS = [("map_00F.txt", "C89C15", r"\?<page>", ", tell me", "map_00F.txt", "C89BF2"),
         ("speakers.txt", "D2C614", r": <plain>", " (longer)", "items.txt", "D2A146")]


def change(folder, file, number, edit):
    path = os.path.join(folder, file)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"^@%s [^\n]*\n(.*?)(?=^@|^\[|\Z)" % number, text, re.M | re.S)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text[:m.start(1)] + edit(m[1]) + text[m.end(1):])


def total(folder):
    return sum(len(b.data) for b in files.book(folder).blocks.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build-dir", default=os.path.join(ROOT, "build", "text-edit"))
    ap.add_argument("--inputs", default=os.path.join(ROOT, "inputs", "scout.inp"))
    args = ap.parse_args()
    tree = os.path.join(args.build_dir, "tree")
    if os.path.isdir(tree):
        shutil.rmtree(tree)
    shutil.copytree(os.path.join(ROOT, "assets"), tree)
    folder = os.path.join(tree, "text")
    for file, number, place, words, file2, number2 in EDITS:
        size = total(folder)
        change(folder, file, number, lambda t: re.sub(place, lambda m: words + m[0], t, count=1))
        grown = total(folder)
        while total(folder) > size:             # one letter after the other, from the last line of words
            change(folder, file2, number2, lambda t: re.sub(r"[A-Za-z ](?=[^A-Za-z<>]*(<[a-z ]+>\s*)*\Z)", "", t, count=1))
        print("%s: %+d bytes, %s: %+d" % (number, grown - size, number2, total(folder) - grown))
        if total(folder) != size:
            sys.exit("editproof: the room is not the same")
    for command in (["tools/build.py", "--build-dir", args.build_dir, "--mod", "--assets", tree],
                    ["tools/emu/run.py", "--rom", os.path.join(args.build_dir, "terranigma.sfc"), "--inputs", args.inputs,
                     "--shot-every", "120", "--out", os.path.join(args.build_dir, "run"), "--quiet"]):
        if subprocess.run([sys.executable, os.path.join(ROOT, command[0])] + command[1:], cwd=ROOT).returncode:
            sys.exit(1)
    print("pictures: %s" % os.path.join(args.build_dir, "run", "shots"))


if __name__ == "__main__":
    main()
