#!/usr/bin/env python3
"""Proof that edited tables of the menus work: a changed copy of the asset tree, built with --mod and played.

    python tools/formats/menus/editproof.py [--build-dir build/menus-edit]

    shops.txt           one more thing in the first list of goods: the lists behind it move, and so do the tables behind the shops
    spell_costs.txt     spell 1 costs 5 Magirock
    cursor_places.txt   from the middle door of the main room, down leads to the right shelf
    plans.txt           plan 1: one more room, and one more area in front of the others: the plans behind it move

Bank D9 is full, so the last list of goods and the last plan become shorter by as much.
Then three short games on the new ROM, with pictures in <build-dir>/shots: shop (the longer list, at its end), plan (the new room
and the text of the new area), main (the cursor after "down"; then the status page with the Magirock of spell 1).
The start states are made on the new ROM by its own mkstate.py run. assets/ is not touched.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), HERE]

EDITS = [("shops.txt", r"(?m)^goods00:\n(    .*\n)+", lambda m: m[0] + "    item 12 price 77\n"),
         ("shops.txt", r"(?m)^    item .*\n\Z", lambda m: ""),
         ("spell_costs.txt", r"(?m)^spell 1 cost \d+", lambda m: "spell 1 cost 5"),
         ("cursor_places.txt", r"(?m)^(    7 .* down) \d+", lambda m: m[1] + " 5"),
         ("plans.txt", r"(?m)^plan 1\n.*\n(?=    room)",
          lambda m: m[0] + "    room x 48 y 80 map 103 shape 0 flag - flag2 -\n"),
         ("plans.txt", r"(?m)^    area ", lambda m: "    area x 0 y 0 width 100 height 150 text D2B912\n" + m[0]),
         ("plans.txt", r"(?m)^    room .*\n\Z", lambda m: ""),
         ("plans.txt", r"(?ms)^    area [^\n]*\n(?!.*^    area )", lambda m: "")]

WAIT_BOX = [("wait", 330), ("Select", 4), ("wait", 170)]
GAMES = {
    "shop": ({"flags": ["0FE"], "money": 500, "warp": "01E", "at": [632, 120], "facing": 1},
             [("wait", 700), ("shot", "front"), ("Up", 20), ("A", 4), ("wait", 200), ("shot", "first"),
              ("Left", 4), ("wait", 60), ("shot", "last")]),
    "plan": ({"flags": ["0FE"], "warp": "101", "entry": 0},
             WAIT_BOX + [("Down", 4), ("wait", 26), ("Down", 4), ("wait", 26), ("Right", 4), ("wait", 40), ("A", 4), ("wait", 120),
                         ("Up+Y", 200), ("Up", 60), ("Left+Y", 100), ("shot", "room"), ("Down", 10), ("A", 4), ("wait", 120),
                         ("shot", "area")]),
    "main": ({"flags": ["0FE"], "items": ["01"], "warp": "101", "entry": 0},
             WAIT_BOX + [("Down", 4), ("wait", 40), ("shot", "cursor"), ("Down", 4), ("wait", 26), ("Left", 4), ("wait", 26), ("Left", 4),
                         ("wait", 26), ("A", 4), ("wait", 60), ("shot", "status")]),
}


def shot(path):
    return ("local done = false\nemu.addEventCallback(function()\n  if done then return end\n  done = true\n"
            "  local f = io.open(%r, 'wb')\n  f:write(emu.takeScreenshot())\n  f:close()\nend, emu.eventType.endFrame)\n"
            % path.replace("\\", "/"))


def play(rom, folder):
    from snesdis.emu import jobs, mesen
    jobs.use_rom(rom)
    m = mesen.Mesen(os.path.join(folder, "home"))
    m.load(rom)
    shots = os.path.join(folder, "shots")
    os.makedirs(shots, exist_ok=True)
    for name, (action, steps) in GAMES.items():
        frame, script, wanted, running = 0, [], {}, []
        for what, value in steps:
            if what == "shot":
                wanted[frame] = os.path.join(shots, "%s_%s.png" % (name, value))
                continue
            script.append("wait %d" % value if what == "wait" else "hold %s %d" % (what, value))
            frame += value
        inputs = os.path.join(folder, name + ".inp")
        with open(inputs, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(script) + "\n")

        def each_frame(m_, frame_, _wram):
            while running and running[0][1] <= frame_:
                m_.remove_script(running.pop(0)[0])
            if frame_ in wanted:
                running.append((m_.load_script("shot", shot(wanted[frame_])), frame_ + 3))
        job = {"id": name, "state": os.path.join(folder, "states", "control.mss"), "action": action, "inputs": inputs, "frames": frame + 6}
        print(jobs.run_job(m, job, on_frame_extra=each_frame))
        for script_id, _end in running:
            m.remove_script(script_id)
    m.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build-dir", default=os.path.join(ROOT, "build", "menus-edit"))
    folder = os.path.abspath(ap.parse_args().build_dir)
    tree = os.path.join(folder, "tree")
    if os.path.isdir(tree):
        shutil.rmtree(tree)
    shutil.copytree(os.path.join(ROOT, "assets"), tree)
    for file, pattern, new in EDITS:
        path = os.path.join(tree, "menus", file)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        text, n = re.subn(pattern, new, text, count=1)
        if n != 1:
            sys.exit("%s: no place for the edit" % file)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    rom = os.path.join(folder, "terranigma.sfc")
    subprocess.check_call([sys.executable, os.path.join(ROOT, "tools", "build.py"), "--mod", "--assets", tree, "--build-dir", folder], cwd=ROOT)
    subprocess.check_call([sys.executable, os.path.join(ROOT, "tools", "emu", "mkstate.py"), "--rom", rom,
                           "--states", os.path.join(folder, "states")], cwd=ROOT)
    play(rom, folder)


if __name__ == "__main__":
    main()
