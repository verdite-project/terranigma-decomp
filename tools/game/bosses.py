"""Plays the fights of the module `enemy` with a player who attacks, and prints which routines of the module ran.

    python tools/game/bosses.py                      every fight of FIGHTS on baserom.sfc (some minutes)
    python tools/game/bosses.py mage bats            some of them
    python tools/game/bosses.py --frames 9000 --seed 5 --workers 2 --missing
                                                     --missing also prints the routines that did not run

The player is put beside one part of the enemy after the other and strikes, and in between stands at the place of the arrival for a
while; the player's life is filled up in every frame. Each fight is played twice: "fresh", and "tired": there the hit points of the
enemies are halved every 400 frames from frame 3000 of the run on (--tire), so that the hits lead to the phases of half life and to
the deaths; those of $6000 and more, which mean "never dies", are left. So the fights are no play that a person could do, but the
scripts of the enemies run as they are. A routine "ran" when the code/data
log of the emulator has its first instruction as code. The number in front of a name is the frame of the run in which an actor
first had its script inside the routine; `-` = it ran, but no actor was found in it at the end of a frame."""
import argparse
import bisect
import concurrent.futures
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools"), ROOT]
import enemies  # noqa: E402

FIGHTS = {  # name: (map, position or None for the first door, flags, source files)
    "shadowkeeper": ("123", [128, 320], [], ["shadowkeeper_room"]),
    "gas": ("140", None, ["-1B6"], ["parasite", "parasite_room"]),
    "parasite": ("140", None, ["1B6"], ["parasite", "parasite_room"]),
    "twins": ("14D", None, ["-15F"], ["dark_twins"]),
    "storm": ("16F", None, [], ["storm_master"]),
    "giant": ("170", [256, 256], [], ["storm_master_giant"]),
    "yeti": ("18B", None, ["-129", "-1A4"], ["dark_morph"]),
    "mage": ("18B", None, ["129", "-1A4"], ["dark_morph"]),
    "bats": ("18B", None, ["129", "1A4"], ["dark_morph"]),
    "starfish": ("24C", None, ["-1A1"], ["hitoderon"]),
    "doll": ("276", [256, 256], [], ["doll"]),
    "mary": ("277", [256, 256], [], ["bloody_mary"]),
    "gaia": ("280", [128, 912], [], ["dark_gaia"]),
    "last": ("281", [256, 256], [], ["dark_gaia_final"]),
}

HIT_POINTS = 0x1102A                     # ActorHooks::hp of the record at 0, from 7E:0000


def routines():
    """[(address, name)] of the entries of the module, without data."""
    out = []
    for line in open(os.path.join(ROOT, "db", "modules", "enemy", "labels.txt"), encoding="utf-8"):
        t = line.split("#")[0].split()
        if len(t) > 2 and t[1] != "local" and not t[2].endswith(("Header", "Text")) and "Text_" not in t[2]:
            out.append((int(t[0].replace(":", ""), 16), t[2]))
    return sorted(out)


def profile_fight(rng, ctx, _opt):
    """Puts the player beside one actor of the module after the other and strikes."""
    from snesdis.emu.inputs import BIT, _hold
    from tools.game.emu import GAME, PLAYER, actors, le, word
    turn, home, n = 0, None, 0

    def put(w, x, y):
        for i, v in enumerate(le(x) + le(y)):
            ctx.m.write(0x7E0000 + word(w, PLAYER) + i, v)
    while True:
        w = ctx.m.wram()
        if GAME.ready(w):
            p = word(w, PLAYER)
            home = home or (word(w, p), word(w, p + 2))
            n += 1
            if n % 12 == 0:                             # keeps away for a while
                put(w, *home)
                for _ in range(rng.randint(3, 8)):
                    yield from _hold(BIT[rng.choice(("Left", "Right", "Up", "Down"))], 8)
                    yield from _hold(0, rng.randint(20, 60))
                continue
        todo = [a for a in actors(w) if w[a[0] + 0x0C] & 0x3F in (0x0E, 0x0F, 0x19)]
        if not GAME.ready(w) or not todo or rng.random() < 0.25:
            yield from _hold(BIT["A"], 3)
            yield from _hold(0, rng.randint(5, 40))
            continue
        a = todo[turn % len(todo)][0]
        turn += 1
        for _ in range(rng.randint(2, 5)):
            w = ctx.m.wram()
            look, dx, dy = rng.choice((("Right", -20, 0), ("Left", 20, 0), ("Up", 0, 20), ("Down", 0, -20)))
            x, y = word(w, a) + dx, word(w, a + 2) + dy
            if 0 < x < 0x1000 and 0 < y < 0x1000:
                put(w, x, y)
            yield from _hold(BIT[look], 3)
            yield from _hold(BIT[look] | BIT["A"], 3)
            yield from _hold(0, 14)


def play(name, frames, seed, tire, rom):
    from snesdis.emu import explore, jobs, mesen
    explore.PROFILES["fight"] = profile_fight
    number, at, flags, _ = FIGHTS[name]
    action = {"warp": number, "items": ["10"], "wear": {"weapon": "80", "armour": "B9", "item": "10"}}
    action.update({"at": at} if at else {"entry": 0})
    if flags:
        action["flags"] = flags
    job = {"id": name, "state": "build/emu/states/control.mss", "action": action, "frames": frames, "set": "forced", "profile": "fight",
           "seed": seed, "input_after": 140, "repoke": [["7E065D", "E703"], ["7E0657", "E703"]]}
    R = routines()
    starts = [a for a, _ in R]
    first, maps, n = {}, [], [0]

    def extra(m, _f, w):
        n[0] += 1
        if tire and n[0] >= tire and (n[0] - tire) % 400 == 0:
            for a in range(0x1000, 0x1FC0, 0x40):
                hp = w[HIT_POINTS + a] | w[HIT_POINTS + a + 1] << 8
                if w[a + 0x0C] & 0x3F in (0x0E, 0x0F) and 1 < hp < 0x6000:
                    m.write(0x7E0000 + HIT_POINTS + a, (hp + 1 >> 1) & 0xFF)
                    m.write(0x7E0001 + HIT_POINTS + a, hp + 1 >> 9)
        here = w[0x47E] | w[0x47F] << 8
        if not maps or maps[-1][1] != here:
            maps.append((n[0], here))
        for a in range(0x1000, 0x1FC0, 0x40):
            bank = w[a + 0x0C] & 0x3F
            if bank in (0x0E, 0x0F):
                i = bisect.bisect_right(starts, 0xC00000 | bank << 16 | w[a + 0x0A] | w[a + 0x0B] << 8) - 1
                if i >= 0:
                    first.setdefault(R[i][1], n[0])
    m = mesen.Mesen(os.path.join(ROOT, "build", "emu", "bosses", name + ("_tired" if tire else ""), "home"))
    try:
        m.load(rom)
        jobs.run_job(m, job, None, timeout=900, on_frame_extra=extra)
        cdl = bytes(m.cdl())
    finally:
        m.close()
    ran = {s for a, s in R if cdl[a - 0xC00000] & 1}
    return name, bool(tire), first, ran, maps


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("fights", nargs="*", metavar="FIGHT", help=", ".join(FIGHTS))
    ap.add_argument("--rom", default=os.path.join(ROOT, "baserom.sfc"))
    ap.add_argument("--frames", type=int, default=8000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--tire", type=int, default=3000, metavar="FRAME", help="first frame of the second run in which the enemies lose half of their life")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--missing", action="store_true")
    a = ap.parse_args()
    for f in a.fights:
        if f not in FIGHTS:
            ap.error("no fight %s" % f)
    where = {os.path.basename(f)[:-2]: (lo, hi) for lo, hi, f in enemies.files("enemy")}
    R = routines()
    ran_in = {}
    with concurrent.futures.ProcessPoolExecutor(a.workers, max_tasks_per_child=1) as ex:
        todo = [ex.submit(play, f, a.frames, a.seed, tire, a.rom) for f in a.fights or FIGHTS for tire in (0, a.tire)]
        for t in todo:
            name, tired, first, ran, maps = t.result()
            print("\n%s, %s: maps %s" % (name, "tired" if tired else "fresh", " ".join("%d:%03X" % m for m in maps)))
            for f in FIGHTS[name][3]:
                lo, hi = where[f]
                mine = [s for x, s in R if lo <= x < hi]
                ran_in.setdefault(f, set()).update(ran & set(mine))
                print("  %s: %d of %d routines ran" % (f, len(ran & set(mine)), len(mine)))
                print("    " + ", ".join("%s %s" % (first.get(s, "-"), s.split("_", 1)[-1]) for s in mine if s in ran))
    print()
    for f, ran in sorted(ran_in.items()):
        lo, hi = where[f]
        rest = [s for x, s in R if lo <= x < hi and s not in ran]
        print("%-20s %d of %d" % (f, len(ran), len(ran) + len(rest)))
        if a.missing:
            print("    not run: " + ", ".join(rest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
