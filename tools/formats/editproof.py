#!/usr/bin/env python3
"""editproof.py -- a build with edited assets that grow, in a copy of the asset tree.

    python tools/formats/editproof.py --build-dir build/editproof
    python tools/emu/run.py --rom build/editproof/terranigma.sfc --inputs inputs/walk.inp --shot-every 600 --out build/editproof/run

It changes three files of the first room the scripts in inputs/ reach (map $00F) and one that they never load:

    maps/Map020_Tilemap0.txt    other blocks on the floor of that room: the packed map grows, what follows moves
    gfx/Map00E_Tiles0.png       a stripe pattern over the first eight rows of tiles: the packed tiles grow
    scenes/LoadScripts1.txt     three more commands for map $00F, and the record of map $0FD without commands: the
                                scripts between them move, and the addresses in the table at C6:959C with them
    gfx/Map088_Tiles0.png       its lower half empty: the room the tiles above need, for their half bank is full

The pictures of the run show the room with the new blocks and stripes. assets/ is not touched.
"""
import argparse
import os
import random
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), HERE]
from snesdis.codec import png                   # noqa: E402

FLOOR = ("001", "002")
OTHER = ("0D3", "0D4", "072", "073", "18B", "193", "0B4", "0C4", "0C5")


def edit_text(path, change):
    with open(path, newline="", encoding="utf-8") as f:
        text = f.read()
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write(change(text))


def new_floor(text):
    rnd = random.Random(5)
    lines = text.split("\n")
    for y in range(8, 15):
        row = lines[y].split(" ")
        for x in range(18, 30):
            if row[x] in FLOOR and rnd.random() < .6:
                row[x] = rnd.choice(OTHER)
        lines[y] = " ".join(row)
    return "\n".join(lines)


def longer_script(text):
    head = "map $00F:\n    then $0001\n"
    if text.count(head) != 1:
        raise SystemExit("editproof: the record of map $00F looks different")
    line = next(x for x in text[text.index(head):].splitlines(True) if x.startswith("    palette "))
    text = text.replace(head, head + line * 3)
    at = text.index("map $0FD:\n") + len("map $0FD:\n")
    return text[:at] + text[text.index("    end", at):]


def edit_sheet(path, change):
    width, height, pixels, palette, _text = png.read(path)
    pixels = bytearray(pixels)
    change(width, height, pixels)
    png.write(path, width, height, bytes(pixels), palette)


def stripes(width, _height, pixels):
    for y in range(64):
        for x in range(width):
            if (7 * x + 3 * y) % 11 == 0:
                p = y * width + x
                pixels[p] = pixels[p] & 0xF0 | pixels[p] + 5 & 15


def lower_half_empty(width, height, pixels):
    pixels[width * (height // 2):] = bytes(width * (height - height // 2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build-dir", default="build/editproof")
    a = ap.parse_args()
    tree = os.path.join(ROOT, a.build_dir, "edited")
    shutil.rmtree(tree, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "assets"), tree)
    edit_text(os.path.join(tree, "maps", "Map020_Tilemap0.txt"), new_floor)
    edit_text(os.path.join(tree, "scenes", "LoadScripts1.txt"), longer_script)
    edit_sheet(os.path.join(tree, "gfx", "Map00E_Tiles0.png"), stripes)
    edit_sheet(os.path.join(tree, "gfx", "Map088_Tiles0.png"), lower_half_empty)
    return subprocess.call([sys.executable, os.path.join(ROOT, "tools", "build.py"), "--mod", "--assets", tree, "--build-dir", a.build_dir], cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
