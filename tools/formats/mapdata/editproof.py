#!/usr/bin/env python3
"""Proof that edited tables by map number work: a changed copy of the asset tree, built with --mod and played.

    python tools/formats/mapdata/editproof.py [--build-dir build/mapdata-edit]

    chests.txt          map 103: money 777 in the chest instead of an item, another flag; map 00B gets one more chest, so all lists
                        behind it and the tables behind the chests move
    camera.txt          map 103 is one screen narrower
    flag_changes.txt    one more flag at the end: it puts the block of a closed chest next to the player on map 103

The same short game runs on the original and on the edited ROM: the player opens the chest of map 103 with the new flag set.
Read from work RAM and compared with what the text files say: what the chest holds (itemNumber), its flag (chestFlag, and
the bit in scriptFlags), the money at the end, the right limit of the camera, and how many blocks of a closed chest the
map has. Pictures of both runs are in <build-dir>/shots. The proof fails when a value was not seen, when the original does
not give what its own tables say, or when an edit made no difference. The start states are made by mkstate.py for each
of the two ROMs. assets/ is not touched.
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

MAP, NEW_FLAG = 0x103, 0x5F1
EDITS = [("chests.txt", r"(?m)^map 00B\n", lambda m: m[0] + "    chest x 1 y 1 item 10 flag 5F0\n"),
         ("chests.txt", r"(?m)^(map 103\n    chest x \d+ y \d+) item [0-9A-F]+ flag [0-9A-F]+", lambda m: m[1] + " money 777 flag 5F1"),
         ("camera.txt", r"(?m)^(map 103 .* width )(\d+)", lambda m: m[1] + str(int(m[2]) - 1)),
         ("flag_changes.txt", r"\Z", lambda m: "flag %03X\n    block map 103 layer 1 number 0F0 toX 13 toY 38\n")]
ITEM, CHEST_FLAG, MONEY, FLAGS, MAX_X, CURRENT, BLOCKS = 0x09C7, 0x09C9, 0x0694, 0x06C0, 0x0878, 0x047E, 0xA000
CLOSED = 0x0F0
STEPS = [("wait", 300), ("Up", 10), ("wait", 10), ("A", 6), ("wait", 250), ("shot", "text"), ("A", 6), ("wait", 100), ("shot", "end")]


def shot(path):
    return ("local done = false\nemu.addEventCallback(function()\n  if done then return end\n  done = true\n"
            "  local f = io.open(%r, 'wb')\n  f:write(emu.takeScreenshot())\n  f:close()\nend, emu.eventType.endFrame)\n"
            % path.replace("\\", "/"))


def look(rom, states, folder, name, change_flag):
    """Plays the game; -> what was seen, as a dictionary."""
    from snesdis.emu import jobs, mesen
    jobs.use_rom(rom)
    m = mesen.Mesen(os.path.join(folder, "home_" + name))
    m.load(rom)
    os.makedirs(os.path.join(folder, "shots"), exist_ok=True)
    frame, script, wanted, running, seen = 0, [], {}, [], {}
    for what, value in STEPS:
        if what == "shot":
            wanted[frame] = os.path.join(folder, "shots", "%s_%s.png" % (name, value))
            continue
        script.append("wait %d" % value if what == "wait" else "hold %s %d" % (what, value))
        frame += value
    inputs = os.path.join(folder, name + ".inp")
    with open(inputs, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(script) + "\n")
    last = frame

    def word(w, a):
        return w[a] | w[a + 1] << 8

    def each_frame(m_, frame_, w):
        while running and running[0][1] <= frame_:
            m_.remove_script(running.pop(0)[0])
        if frame_ in wanted:
            running.append((m_.load_script("shot", shot(wanted[frame_])), frame_ + 3))
        if word(w, CURRENT) != MAP:
            return
        if frame_ == 300:
            seen["limit"] = word(w, MAX_X)
            seen["closed"] = sum(word(w, BLOCKS + i) & 0x1FF == CLOSED for i in range(0, 0x4000, 2))
        if word(w, CHEST_FLAG):
            seen.setdefault("item", word(w, ITEM))
            seen.setdefault("flag", word(w, CHEST_FLAG))
        if frame_ == last:
            seen["money"] = word(w, MONEY)
            seen["set"] = [n for n in range(0x500, 0x600) if w[FLAGS + n // 8] >> (n & 7) & 1]
    job = {"id": name, "state": os.path.join(states, "control.mss"), "inputs": inputs, "frames": frame + 6,
           "action": {"flags": ["0FE", "%03X" % change_flag], "warp": "%03X" % MAP, "at": [192, 608]}}
    try:
        jobs.run_job(m, job, on_frame_extra=each_frame)
    finally:
        for script_id, _end in running:
            m.remove_script(script_id)
        m.close()
    return seen


def expected(tree, original):
    """What the text files of a tree say about the map: item word, flag, right limit of the camera."""
    def text(name):
        with open(os.path.join(tree, "mapdata", name), encoding="utf-8") as f:
            return f.read()
    chest = re.search(r"(?m)^map 103\n    chest x \d+ y \d+ (item|money) (\w+) flag (\w+)", text("chests.txt"))
    camera = re.search(r"(?m)^map 103 left (\d+) .*width (\d+)", text("camera.txt"))
    out = {"item": int(chest[2], 16) | (0x8000 if chest[1] == "money" else 0), "flag": int(chest[3], 16) | 0x8000,
           "limit": 256 * (int(camera[1]) + int(camera[2])), "money": int(chest[2], 16) if chest[1] == "money" else 0,
           "set": [int(chest[3], 16)]}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build-dir", default=os.path.join(ROOT, "build", "mapdata-edit"))
    ap.add_argument("--look", nargs=4, help=argparse.SUPPRESS)
    args = ap.parse_args()
    folder = os.path.abspath(args.build_dir)
    if args.look:
        print("SEEN " + json.dumps(look(args.look[0], args.look[1], folder, args.look[2], int(args.look[3], 16))))
        return
    tree = os.path.join(folder, "tree")
    if os.path.isdir(tree):
        shutil.rmtree(tree)
    shutil.copytree(os.path.join(ROOT, "assets"), tree)
    flag = None
    for file, pattern, new in EDITS:
        path = os.path.join(tree, "mapdata", file)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        text, n = re.subn(pattern, new, text, count=1)
        if n != 1:
            sys.exit("%s: no place for the edit" % file)
        if file == "flag_changes.txt":
            flag = 1 + max(int(x, 16) for x in re.findall(r"(?m)^flag ([0-9A-F]{3})$", text))
            text = text.replace("%03X", "%03X" % flag)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    rom = os.path.join(folder, "terranigma.sfc")
    run = [sys.executable]
    subprocess.check_call(run + [os.path.join(ROOT, "tools", "build.py"), "--mod", "--assets", tree, "--build-dir", folder], cwd=ROOT)
    seen = {}
    for name, path, assets in (("original", os.path.join(ROOT, "baserom.sfc"), os.path.join(ROOT, "assets")), ("edited", rom, tree)):
        states = os.path.join(folder, "states_" + name)
        subprocess.check_call(run + [os.path.join(ROOT, "tools", "emu", "mkstate.py"), "--rom", path, "--states", states], cwd=ROOT)
        out = subprocess.run(run + [os.path.abspath(__file__), "--build-dir", folder, "--look", path, states, name, "%03X" % flag],
                             cwd=ROOT, stdout=subprocess.PIPE, text=True)                   # the emulator runs once in a process
        got = re.search(r"(?m)^SEEN (.*)$", out.stdout)
        seen[name] = json.loads(got[1]) if got and out.returncode == 0 else {}
        want = expected(assets, name == "original")
        print("%-9s" % name, " ".join("%s %s" % (k, "$%04X" % v if isinstance(v, int) else ["$%03X" % x for x in v]) for k, v in seen[name].items()))
        wrong = [k for k, v in want.items() if seen[name].get(k) != v]
        if wrong or "closed" not in seen[name]:
            sys.exit("PROOF FAILS: %s: %s not as the text files say: %s" % (name, ", ".join(wrong) or "blocks", want))
    same = [k for k in seen["original"] if seen["original"][k] == seen["edited"][k]]
    if same or seen["edited"]["closed"] != seen["original"]["closed"] + 1:
        sys.exit("PROOF FAILS: no difference in %s" % (", ".join(same) or "the blocks"))
    print("proved: the edited chest, its flag, the camera and the change by flag %03X are in the game" % flag)


if __name__ == "__main__":
    main()
