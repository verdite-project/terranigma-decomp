"""make.py -- writes the job lists of this directory from the tables of the ROM (maps, doors) and from the rules below.

    python tools/emu/joblists/make.py            maps.jsonl, flags.jsonl, extra.jsonl, legit.jsonl (all beside this file)

maps.jsonl    one job for each of the maps that exist (those with a list of actors, tables 82:8000 and 83:8000): the game's own map change
              to the first door that leads there, the player armed, then the input profile `visit`
flags.jsonl   the same maps with three in eight of the story flags set at random with the change, so that other actors and other texts appear
extra.jsonl   the menu, items, the saved games, long fights
legit.jsonl   from the start states with nothing but the pad

The lists are tracked; docs/emulator-runs.md says how they are run. A map without a door gets the point where a script sends the
player (POINTS), or else a point in its corner.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "game")]
import emu                                                      # noqa: E402  (tools/game/emu.py)

HERE = os.path.dirname(os.path.abspath(__file__))
CONTROL, SAVED = "build/emu/states/control.mss", "build/emu/states/saved.mss"
LIFE = [["7E065D", "E703"], ["7E0657", "E703"]]                 # 999 of 999, written every frame
STRONG = [["7E0662", "4000"]]                                   # strength 64: with it the weapons 81, 84, 98 and 9B win with each of the seeds 0-15
BOSSES = {0x123: 0x3C, 0x14D: 0x3E, 0x16F: 0x3F, 0x170: 0x42, 0x18B: 0x49, 0x231: 0x45, 0x24C: 0x44, 0x277: 0x43}     # map: enemy with the
#                                                 most experience to win there (table CD:BCC3), of those the lists met
WEAPONS, ARMOURS = range(0x80, 0x9C), range(0xA0, 0xBC)
POINTS = {0x001: (0, 0), 0x004: (296, 96), 0x022: (0, 0), 0x023: (0, 0), 0x024: (0, 0), 0x025: (496, 752), 0x041: (128, 192), 0x094: (112, 112),
          0x11B: (128, 112), 0x129: (0, 0), 0x21A: (144, 352), 0x3C7: (416, 1136)}

PASSES_ON = {0x15F: 0x15E, 0x1EB: 0x1EC, 0x3FB: 0x3FA}         # maps whose script asks for the next map before the change to them is over:
#                                                 the main loop never runs there, the job has to reach the next one


FLAGS_PASS_ON = {**PASSES_ON, 0x005: 0x002}                     # with the flags of its job map 005 does so too


def exists(rom):
    w = lambda o: rom[o] | rom[o + 1] << 8
    return [m for m in range(1, emu.MAPS) if w(0x28000 + 2 * m) or w(0x38000 + 2 * m)]


def warp(m, doors):
    a = {"warp": "%03X" % m}
    if m in doors:
        a["entry"] = 0
    elif m in POINTS:
        a["at"] = list(POINTS[m])
    else:
        a["at"] = [256, 256]
    return a


def arms(n):
    return {"weapon": "%02X" % WEAPONS[n % len(WEAPONS)], "armour": "%02X" % ARMOURS[n % len(ARMOURS)], "item": "10"}


def job(i, action, frames, require, **more):
    d = {"id": i, "state": CONTROL}
    if action:
        d["action"] = action
    d.update({"frames": frames, "set": "forced" if action else "legit"}, **more)
    d["require"] = require
    return d


def visit(i, m, doors, frames, seed, passes_on=PASSES_ON, **more):
    return job(i, dict(warp(m, doors), items=["10"], wear=arms(seed)), frames, [{"map": "%03X" % passes_on.get(m, m)}],
               profile="visit", seed=seed, input_after=140, repoke=LIFE, **more)


def write(name, jobs):
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
        for j in jobs:
            f.write(json.dumps(j) + "\n")
    print("%-14s %4d jobs %7d frames" % (name, len(jobs), sum(j["frames"] for j in jobs)))


def main():
    with open(emu.ROM, "rb") as f:
        rom = f.read()
    doors, maps = emu.doors(rom), exists(rom)
    write("maps.jsonl", [visit("map_%03X" % m, m, doors, 600, m) for m in maps])
    write("flags.jsonl", [visit("flags_%03X" % m, m, doors, 600, m + 0x1000, FLAGS_PASS_ON, mix=m) for m in maps])

    extra = []
    bag = lambda k: ["%02X" % v for v in range(0x10 + k % 6 * 8, 0x10 + k % 6 * 8 + 8)] + \
        ["%02X" % WEAPONS[(k * 3 + v) % 28] for v in range(3)] + ["%02X" % ARMOURS[(k * 3 + v) % 28] for v in range(3)]
    for k in range(12):
        extra.append(job("menu_%d" % k, {"flags": ["0FE"], "items": bag(k), "money": 9999}, 1200, [{"menu": True}],
                         inputs="inputs/menu.inp", profile="buttons", seed=k, profile_opt={"start": 0.01}))
    for n in list(range(0x01, 0x10)) + list(range(0x10, 0x36)):
        i = "%02X" % n
        extra.append(job("item_%s" % i, dict(warp(0x101, doors), items=[i], wear={"weapon": "81", "item": i}), 420,
                         [{"map": "101"}, {"has": i}], profile="buttons", seed=n, input_after=140, repoke=LIFE))
    for n in (0x81, 0x84, 0x88, 0x8C, 0x90, 0x94, 0x98, 0x9B):
        extra.append(job("fight_%02X" % n, dict(warp(0x102, doors), wear={"weapon": "%02X" % n, "armour": "A5"}), 900,
                         [{"map": "102"}, {"won": True}], profile="visit", seed=n, input_after=140, repoke=LIFE + STRONG))
    for m, e in BOSSES.items():
        extra.append(dict(visit("boss_%03X" % m, m, doors, 1800, m), require=[{"map": "%03X" % m}, {"enemy": "%02X" % e}]))
    for name, script in (("load", "load"), ("copy", "copy"), ("erase", "erase"), ("title", "title")):
        extra.append(dict(job("games_%s" % name, {"warp": "001" if name == "title" else "004", "at": [0, 0]}, 1500 if name == "title" else 900,
                              [{"path": ["004"] if name == "erase" else ["004", "00F"]}], inputs="inputs/games_%s.inp" % script, profile="buttons", seed=5), state=SAVED))
    extra.append(job("defeat", dict(warp(0x102, doors)), 1500, [{"map": "102"}, {"ram": [["7E065D", "FF", "00"], ["7E065E", "FF", "00"]]}],
                     profile="visit", seed=3, input_after=140, late_pokes=[[300, "7E065D", "0100"]]))
    write("extra.jsonl", extra)

    legit = [job("room_%d" % k, None, 900, [{"player": True}], profile="buttons", seed=k) for k in range(6)]
    legit += [dict(job("save_again", None, 700, [{"player": True}], inputs="inputs/save_again.inp"), state=SAVED)]
    write("legit.jsonl", legit)


if __name__ == "__main__":
    main()
