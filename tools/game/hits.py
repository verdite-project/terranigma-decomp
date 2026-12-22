"""Plays fights and compares every hit with the formulas of docs/battle.md.

    python tools/game/hits.py [--workers 3] [--only ID,ID]
    python tools/game/hits.py --keep            looks at the notes of the last run again
    python tools/game/hits.py --kinds           which presses give which kind of attack of the player

The jobs: the fights with eight weapons, the eight maps of strong enemies and the defeat of tools/emu/joblists/extra.jsonl,
and those of more_jobs(): the fifteen spells, higher levels, armour with resistances, halved strength and
defence, the ways to attack, a rise of the level, and six pairs of equipment with bonuses. At the entry of each routine in NAMES a script in the emulator writes the values down.
The formulas are written a second time here, from the description, and work out what the routine makes of them;
the next entry says what it made.

Needs the start states: python tools/emu/mkstate.py --rom baserom.sfc --states build/emu/states
Exit status 1 when a result differs. The notes are in build/emu/hits/<job>/hits.txt, or hits-edited.
"""
import argparse
import collections
import concurrent.futures
import json
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), ROOT]
OUT = os.path.join(ROOT, "build", "emu", "hits")
LIST = os.path.join(ROOT, "tools", "emu", "joblists", "extra.jsonl")

NAMES = ("Damage_AttackOfPlayerSide", "Damage_SubtractEnemyDefense", "Damage_ApplyElements", "Damage_RollAilmentAndCritical", "Damage_Vary",
         "Damage_AttackOfEnemy", "Damage_SubtractPlayerDefense", "Damage_SubtractLife", "Damage_PlaceNumber", "Experience_Add",
         "Level_TestExperience", "Player_ComputeStats")
ROLLS = {"rollAilment": 7, "rollCritical": 7}   # local label -> bytes to the instruction that compares
DUMP, SIZE = 0x0648, 0x5E                       # what is worn, the player's values
PLAYER_RECORD = 0x064E

ALIVE = [["7E065D", "E703"], ["7E0657", "E703"]]


def more_jobs():
    base = {"state": "build/emu/states/control.mss", "set": "forced", "profile": "visit", "input_after": 140, "frames": 1500}
    for n in range(1, 16):
        yield dict(base, id="spell_%d" % n, seed=n, frames=2500, profile="cast", repoke=ALIVE, profile_opt={"spell": n},
                   action={"warp": "102", "entry": 0, "items": ["%02X" % n], "wear": {"weapon": "85", "armour": "A5"}})
    for name, level, wear, extra in (
            ("level_30", 30, {"weapon": "91", "armour": "B1"}, []), ("level_45", 45, {"weapon": "9C", "armour": "BC"}, []),
            ("weak", 20, {"weapon": "8F", "armour": "A6"}, [["7E066C", "0006"]]), ("clothes", 12, {"weapon": "8C", "armour": "A0"}, [])):
        for place in ("172", "18B", "231"):
            values = [["7E0656", "%02X" % level], ["7E0662", "%02X00" % (level * 2)], ["7E065F", "%02X00" % (level * 2)],
                      ["7E0661", "%02X" % level], ["7E0666", "%02X" % level]]
            yield dict(base, id="%s_%s" % (name, place), seed=level, action={"warp": place, "entry": 0, "wear": wear}, repoke=ALIVE + values + extra)
    for place, weapon in (("102", "81"), ("172", "85"), ("123", "8A"), ("16F", "91")):
        yield dict(base, id="ways_" + place, profile="ways", frames=3000, action={"warp": place, "entry": 0, "wear": {"weapon": weapon, "armour": "A5"}}, repoke=ALIVE)
    yield dict(base, id="ways_horn", profile="ways", frames=3000, repoke=ALIVE + [["7E068A", "5802"]], late_pokes=[[k, "7E066C", "0800"] for k in range(200, 3000, 400)],
               action={"warp": "172", "entry": 0, "wear": {"weapon": "85", "armour": "A0"}})      # as after spell 14
    for level, points in ((1, "370000"), (13, "000001"), (44, "999999")):      # experience: BCD, the lowest byte first
        yield dict(base, id="rise_%d" % level, seed=5, late_pokes=[[170, "7E0656", "%02X" % level], [170, "7E0690", points]], repoke=ALIVE[:1],
                   action={"warp": "102", "entry": 0, "wear": {"weapon": "9C", "armour": "A9"}})
    for weapon, armour in (("82", "B0"), ("89", "B2"), ("8E", "B3"), ("93", "B5"), ("96", "BD"), ("9E", "AF")):
        yield dict(base, id="worn_" + weapon, profile="none", frames=200, action={"wear": {"weapon": weapon, "armour": armour}})


def folder_of(rom, job):
    return os.path.join(OUT, job) if os.path.basename(rom) == "baserom.sfc" else os.path.join(OUT + "-edited", job)


def jobs():
    with open(LIST, encoding="utf-8") as f:
        out = [json.loads(line) for line in f if line.strip()]
    return [j for j in out if j["id"].startswith(("fight_", "boss_")) or j["id"] == "defeat"] + list(more_jobs())


def addresses():
    """name -> address of the labels of the module, also the local ones of the routine that rolls."""
    out, routine = {}, None
    with open(os.path.join(ROOT, "db", "modules", "battle", "labels.txt"), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"([0-9A-F]{2}):([0-9A-F]{4}) (\w+) (\w+)", line)
            if m:
                if m[3] != "local":
                    routine = m[4]
                if m[3] != "local" or routine == "Damage_RollAilmentAndCritical":
                    out[m[4]] = int(m[1] + m[2], 16)
    return out


def ram_cells():
    out = {}
    for folder in ["global"] + ["modules/" + d for d in sorted(os.listdir(os.path.join(ROOT, "db", "modules")))]:
        path = os.path.join(ROOT, "db", folder, "ram.txt")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    m = re.match(r"7E:([0-9A-F]{4}) \S+ (\w+)", line)
                    if m:
                        out.setdefault(m[2], int(m[1], 16))
    return out


RAM = ram_cells()

LUA = r'''
local out = assert(io.open(OUT_PATH, "w"))
local SN = emu.memType.snesMemory
local function r8(a) return emu.read(a, SN) end
local function r16(a) return r8(a) + 256 * r8(a + 1) end
local function hex(a, n) local t = {} for i = 0, n - 1 do t[#t + 1] = string.format("%02X", r8(a + i)) end return table.concat(t) end
local function actor(x)
  if x < 0x1000 or x >= 0x2000 then return "0 0 0 0 0" end
  return string.format("%d %d %d %d %d", x, r16(0x7E0006 + x), r16(0x7F1022 + x), r16(0x7F102C + x), r16(0x7F102A + x))
end
local last = ""
local function note(name)
  return function()
    local s = emu.getState()
    local d = hex(0x7E0000 + DUMP, SIZE)
    if name == "Level_TestExperience" then          -- runs in every frame: only when something is new
      if d == last then return end
      last = d
    end
    out:write(string.format("%s|%d %d %d %d %d|%s|%s|%s|%s|%d %d|%s\n", name, r16(0x7E0042), s["cpu.a"], s["cpu.x"], s["cpu.y"],
      r8(0x7E0000 + s["cpu.sp"] + 1), hex(0x7E000E, 14), actor(r16(0x7E00C9)), actor(r16(0x7E00CB)), actor(s["cpu.x"]), r16(PLAYER), r16(SPELL), d))
  end
end
'''


def lua(path):
    at = addresses()
    text = "OUT_PATH = %s\nDUMP = %d\nSIZE = %d\nPLAYER = 0x7E%04X\nSPELL = 0x7E%04X\n" % (
        json.dumps(path.replace("\\", "/")), DUMP, SIZE, RAM["playerActor"], RAM["spellActor"]) + LUA
    for name, a in [(n, at[n]) for n in NAMES] + [(n, at[n] + d) for n, d in ROLLS.items()]:
        a = a & 0xBFFFFF                        # the code runs in bank $85
        text += 'emu.addMemoryCallback(note("%s"), emu.callbackType.exec, 0x%06X, 0x%06X, emu.cpuType.snes, SN)\n' % (name, a, a)
    return text + "emu.addEventCallback(function() out:close() end, emu.eventType.scriptEnded)\n"


def cast(m, spell):
    w = m.wram()
    x = w[RAM["controllerActor"]] | w[RAM["controllerActor"] + 1] << 8
    start, loop = addresses()["SpellMenu_CastScript"] & 0xBFFFFF, 0x8487C1
    for a, v, size in ((RAM["activeSpell"], spell, 2), (RAM["actorsFrozen"], 1, 2), (0x18080, 0x0900 | spell, 2), (x + 0x0A, start, 3), (x + 0x0E, 0, 2),
                       (0x1001C + x, loop & 0xFFFF, 2), (0x12014 + x, loop >> 16, 2)):
        for i in range(size):
            m.write(0x7E0000 + a + i, v >> 8 * i & 0xFF)


def profile_cast(rng, ctx, opt):
    """Puts the player three tiles beside one actor after the other, looking at it, and casts the spell the way the
    box screen does (85:A1D3): SpellMenu_CastScript becomes the script of the controller."""
    from snesdis.emu.inputs import BIT, _hold
    from tools.game.emu import WALK, actors, ground, le, word
    seen = set()
    while True:
        w = ctx.m.wram()
        todo = [a for a in actors(w) if a[0] not in seen]
        if not todo:
            seen.clear()
        for a, x, y in todo[:1]:
            seen.add(a)
            for dx, dy, look in ((-48, 0, "Right"), (48, 0, "Left"), (0, 48, "Up"), (0, -48, "Down"), (-32, 0, "Right"), (32, 0, "Left")):
                at = (x & ~15) + 8 + dx, (y - 1 & ~15) + 16 + dy
                if ground(w, at[0], at[1] - 1) in WALK:
                    for i, v in enumerate(le(at[0]) + le(at[1])):
                        ctx.m.write(0x7E0000 + word(w, RAM["playerActor"]) + i, v)
                    yield from _hold(0, 2)
                    yield from _hold(BIT[look], 8)
                    cast(ctx.m, opt["spell"])
                    yield from _hold(0, 60)
                    w = ctx.m.wram()
                    while word(w, RAM["playerState"]) & 0x0810 or word(w, RAM["actorsFrozen"]):      # the spell runs
                        yield 0
                        w = ctx.m.wram()
                    yield from _hold(0, 100)
                    break
        yield from _hold(0, 10)


def play(job, rom, shots):
    from snesdis.emu import jobs as J
    from snesdis.emu import explore, mesen
    from snesdis.emu.probe import shot_script
    explore.PROFILES.update(cast=profile_cast, ways=profile_ways)
    folder = folder_of(rom, job["id"])
    os.makedirs(folder, exist_ok=True)
    m = mesen.Mesen(os.path.join(folder, "home"))
    try:
        m.load(rom)
        if shots:
            m.load_script("shots", shot_script(folder, shots))
        script = m.load_script("hits", lua(os.path.join(folder, "hits.txt")))
        result = J.run_job(m, job, None, timeout=900)
        m.remove_script(script)
        return result
    finally:
        m.close()


RUN = ["Right:4", ":4", "Right:20"]
WAYS = (("A", ["A:3"]), ("A again and again", ["Right+A:3", "Right:5"] * 8), ("B, A in the air", ["Right+B:4", "Right:10", "Right+A:3"]), ("running, A", RUN + ["Right+A:3"]),
        ("running, B, A in the air", RUN + ["Right+B:3", "Right:14", "Right+A:4"]),
        ("running, B, A in the air, A", RUN + ["Right+B:3", "Right:14", "Right+A:4", "Right:16", "Right+A:20"]))


def profile_ways(rng, ctx, opt):
    """Attacks one actor after the other from the side in the ways of WAYS."""
    from snesdis.emu.inputs import _hold, parse_buttons
    from tools.game.emu import WALK, actors, ground, le, word
    turn = 0
    while True:
        w = ctx.m.wram()
        todo = actors(w)
        for a, _x, _y in todo:
            w = ctx.m.wram()
            x, y = word(w, a), word(w, a + 2)
            name, presses = WAYS[turn % len(WAYS)]
            for look, sign in (("Right", -1), ("Left", 1)):
                far = (24, 24, 40, 88, 88, 88)[turn % len(WAYS)]
                if any(ground(w, x + sign * d, y - 1) not in WALK for d in range(8, far + 1, 8)):
                    continue
                for i, v in enumerate(le(x + sign * far) + le(y)):
                    ctx.m.write(0x7E0000 + word(w, RAM["playerActor"]) + i, v)
                yield from _hold(0, 2)
                if far < 88:
                    yield from _hold(parse_buttons(look), 3)
                for part in presses:
                    buttons, frames = part.replace("Right", look).split(":")
                    yield from _hold(parse_buttons(buttons) if buttons else 0, int(frames))
                yield from _hold(0, 40)
                break
            turn += 1
        yield from _hold(0, 10)


def kinds(rom):
    """Presses the buttons as WAYS says, in a map with fights, and prints what playerAttackTypes and attackKind become."""
    from snesdis.emu import explore
    from snesdis.emu import jobs as J
    from snesdis.emu import mesen
    from snesdis.emu.inputs import _hold, parse_buttons
    from tools.game.emu import WALK, ground, le
    now, seen = [None], {name: [] for name, _ in WAYS}

    def profile(_rng, ctx, _opt):
        w, wide = ctx.m.wram(), 16
        x = w16(w, RAM["playerActor"])
        start = next((col * 16 + 8, row * 16 + 15) for row in range(8, 60) for col in range(60)
                     if all(ground(w, (col + i) * 16 + 8, row * 16 + k) in WALK for i in range(wide) for k in (-8, 8, 24)))
        for name, presses in WAYS:
            for i, v in enumerate(le(start[0]) + le(start[1])):
                ctx.m.write(0x7E0000 + x + i, v)
            yield from _hold(0, 60)
            now[0] = name
            for part in presses:
                buttons, frames = part.split(":")
                yield from _hold(parse_buttons(buttons) if buttons else 0, int(frames))
            yield from _hold(0, 50)
            now[0] = None
        while True:
            yield 0

    def watch(_m, _f, w):
        x = w16(w, RAM["playerActor"])
        value = w16(w, RAM["playerAttackTypes"]), w16(w, 0x1102C + x)
        if now[0] and value[1] < 16 and value not in seen[now[0]]:
            seen[now[0]].append(value)
    explore.PROFILES["kinds"] = profile
    m = mesen.Mesen(os.path.join(OUT, "kinds", "home"))
    try:
        m.load(rom)
        J.run_job(m, {"id": "kinds", "state": "build/emu/states/control.mss", "frames": 1300, "profile": "kinds", "input_after": 140, "repoke": ALIVE,
                      "action": {"warp": "102", "entry": 0, "wear": {"weapon": "85", "armour": "A5"}}}, None, on_frame_extra=watch)
    finally:
        m.close()
    for name, values in seen.items():
        print("%-26s %s" % (name, ", ".join("types $%04X kind %d" % v for v in values)))


# --- the formulas ---------------------------------------------------------------------------

def w16(b, o):
    return b[o] | b[o + 1] << 8


def decimal(v):
    return int("%X" % v)


class Event:
    """One line of the notes: a routine is about to begin."""

    def __init__(self, line, rom):
        self.name, regs, cells, attacker, target, index, more, dump = line.rstrip("\n").split("|")
        self.clock, self.a, self.x, self.y, self.top = map(int, regs.split())
        b = bytes.fromhex(cells)                                                # $0E-$1B
        self.damage, self.shown, self.row, self.w18 = int.from_bytes(b[:4], "little"), w16(b, 4), w16(b, 8), w16(b, 10)
        self.attacker, self.flags2, a_stat, self.kind, _hp = map(int, attacker.split())
        self.target, _flags2, t_stat, _kind, self.life = map(int, target.split())
        self.player, spell = map(int, more.split())
        self.dump, self.rom = bytes.fromhex(dump), rom
        self.by_player, self.on_player = self.attacker == self.player, self.target == self.player
        self.by_spell = self.attacker == spell or (not self.by_player and bool(self.flags2 & 1))
        self.level, self.luck, self.chance = (self.p(a) & 0xFF for a in (0x656, 0x661, 0x666))
        self.of_index = self.record(int(index.split()[2]))                      # monster of the actor in X
        # the attack: the player's weapon is number 1 of the player's record, the spell number 2
        self.enemy, self.attacker_record = self.record(t_stat), self.record(a_stat)
        self.own = self.record(PLAYER_RECORD) if self.by_spell else self.attacker_record
        self.number = 2 if self.by_spell else 1 if self.by_player else self.kind
        self.attack = self.own[0x0F + 5 * self.number:][:5]

    def p(self, address):
        return w16(self.dump, address - DUMP)

    def record(self, address):
        return self.dump[address - DUMP:] + bytes(8) if address < 0x8000 else self.rom[0x0D0000 | address:][:64]

    def experience(self):
        return decimal(self.p(0x690) | (self.p(0x692) & 0xFF) << 16)


def attack_of_player_side(e):
    if e.by_spell:
        return {"damage": max(1, (e.level + 7) * e.chance // 8 + e.p(0x667)), "row": 0, "w18": e.p(0x667)}
    if e.by_player:
        strength = e.p(0x662) // (2 if e.p(0x66C) & 0x0400 else 1)
        return {"damage": max(1, (e.level + 7) * strength // 8 + e.p(0x659)), "row": 0x68, "w18": e.p(0x659)}
    return {"damage": max(1, (e.attacker_record[8] + 7) * (w16(e.attack, 0) & 0x3FF) // 8), "row": 0x68, "w18": 0}


def subtract_enemy_defense(e):
    defense = e.enemy[0x13] if e.by_spell else w16(e.enemy, 0x11)
    left = e.damage - (e.enemy[8] + 11) * defense // 12
    CASES["defence of the enemy too high"] += left <= 0
    return {"damage": left if left > 0 else e.w18 // 32 + 1}


def attack_of_enemy(e):
    return {"damage": (e.attacker_record[8] + 7) * (w16(e.attack, 0) & 0x3FF) // 8, "row": e.attack[1] & 0x78}


def subtract_player_defense(e):
    defense = e.p(0x65F) // (2 if e.p(0x66C) & 0x0200 else 1)
    left = e.damage - e.p(0x65B) - (e.level + 7) * defense // 12
    CASES["defence of the player too high"] += left <= 0
    return {"damage": left if left > 0 else e.attacker_record[8] // 4 + 1}


CASES = collections.Counter()          # how often each branch of the formulas was needed


def common(attack, word):
    """Degree of the highest element in both words, or None."""
    both = attack & word & 0xF800
    return None if not both else word >> 2 * (16 - both.bit_length()) & 3


def apply_elements(e):
    """-> damage, or None for no harm."""
    d, record = e.damage, e.enemy
    if e.by_player and e.kind:
        q = d // 4 + 1
        d += {1: -q, 2: q, 3: 2 * q}.get(e.kind, d // 2 + 2 * q)
    half, end = d // 2, False
    words = []
    if e.by_player or e.kind:
        element = w16(e.attack, 2)
        if element & 0x0400:
            words = [(element, 2)]
        else:
            words = [(element, 0)] + ([(e.p(0x66E), 2)] if e.by_player else [])
    for word, at in words:
        resist, weak = common(word, w16(record, at)), common(word, w16(record, at + 4))
        kind = "type" if at else "element"
        if resist is not None:
            CASES["%s resisted: %s" % (kind, ("no harm", "half", "a quarter", "a quarter")[resist])] += 1
        if weak is not None:
            CASES["%s, weak: %s" % (kind, ("as usual", "half more", "double", "double")[weak])] += 1
        if resist == 0:
            return None
        d = d if resist is None else d // 2 if resist == 1 else d // 4
        if weak is not None:
            d += half * (0, 1, 2, 2)[weak]
            end = weak == 0 or at == 2
            if end:
                break
    open_to = w16(record, 4) | w16(record, 6)
    if not end and open_to & 0xF800 and not open_to & 0x03FF:
        CASES["harmed by its weakness only"] += 1
        return None
    return max(1, d)


def vary(e):
    if not e.clock & 8:
        return {"damage": e.damage}
    part = max(1, e.damage // (4 if e.clock & 4 else 8))
    return {"damage": max(1, e.damage - part) if e.clock & 0x100 else e.damage + part}


def gain(rom, level, o):
    return w16(rom, 0x0DB92A + 11 * (level - 1) + o) - w16(rom, 0x0DB92A + 11 * (level - 2) + o)


SIMPLE = {"Damage_AttackOfPlayerSide": attack_of_player_side, "Damage_SubtractEnemyDefense": subtract_enemy_defense, "Damage_Vary": vary,
          "Damage_AttackOfEnemy": attack_of_enemy, "Damage_SubtractPlayerDefense": subtract_player_defense}


def check(events, result):
    """Goes through the notes of a job; calls result(name, expected, got)."""
    before = None
    for i, e in enumerate(events):
        rest = events[i + 1:i + 6]
        n = rest[0] if rest else None
        if e.name == "Level_TestExperience":
            if before is not None and e.level == before.level + 1:
                for what, cell, o in (("life", 0x69C, 3), ("strength", 0x6A0, 5), ("defense", 0x6A2, 7), ("luck", 0x69E, 9)):
                    result("level: " + what, gain(e.rom, e.level, o), e.p(cell) - before.p(cell))
            before = e
        if n is None:
            continue
        if e.name in SIMPLE:
            want = SIMPLE[e.name](e)
            result(e.name, want, {k: getattr(n, k) for k in want})
        elif e.name == "Damage_ApplyElements":
            harm = n.name in ("Damage_RollAilmentAndCritical", "Damage_Vary")
            result(e.name, apply_elements(e), n.damage if harm else None)
        elif e.name == "Damage_RollAilmentAndCritical":
            critical, ailments = False, e.p(0x66C)
            while rest and rest[0].name in ROLLS:
                r = rest.pop(0)
                if r.name == "rollAilment" and r.a & 0xFF < r.top:
                    blocked, keeps, sets, time = (w16(e.rom, 0x05DBF7 + r.row + k) for k in (0, 2, 4, 6))
                    ailments &= ~0x0060
                    if not ailments & blocked:
                        CASES["ailment begins%s" % (" in spite of AIL_SPELL14" if ailments & 8 else "")] += bool(sets)
                        ailments = ailments & keeps | sets
                        timer = 0x670 + r.row // 4
                        if rest and sets:
                            result("ailment: timer", time, rest[0].p(timer) if timer < 0x690 else time)
                luck = e.luck if e.on_player else e.enemy[0x13]
                result(r.name, max(4, e.attack[4] + 8 - luck), r.top)
                critical |= r.name == "rollCritical" and r.a & 0xFF < r.top
            CASES["critical"] += critical
            if rest:
                result("ailment: bits", ailments, rest[0].p(0x66C))
                result(e.name, (e.damage * (1 + critical), critical), (rest[0].damage, rest[0].w18 == 1))
        elif e.name == "Damage_SubtractLife" and n.name == "Damage_PlaceNumber":
            result(e.name, (min(9999, e.damage), max(0, e.life - e.shown)), (e.shown, n.life))
        elif e.name == "Experience_Add":
            n = next((x for x in events[i + 1:] if x.name in ("Level_TestExperience", "Experience_Add")), None)
            if n is not None:
                result(e.name, min(999999, e.experience() + decimal(w16(e.of_index, 0x0B))), n.experience())
        elif e.name == "Player_ComputeStats":
            n = next((x for x in rest if x.name == "Level_TestExperience"), None)
            if n is not None and e.level == n.level and not n.held:
                want = worn_values(n)
                result(e.name, want, {k: n.p(k) & 0xFF if k in (0x661, 0x666) else n.p(k) for k in want})


def worn_values(e):
    """The cells that Player_ComputeStats writes, from the values without equipment and the two items worn."""
    signed = lambda v: v - 256 if v > 127 else v                            # noqa: E731
    bonus, value = [0, 0, 0, 0], [(0, 0), (0, 0)]
    for i, item in enumerate((e.p(0x64A), e.p(0x64C))):
        if item:
            o = 0x0DBB5B + 4 * (item - 0x80)
            v = w16(e.rom, o)
            value[i] = v & 0x3FF, w16(e.rom, o + 2)
            if v & 0x8000:
                bonus = [a + signed(b) for a, b in zip(bonus, e.rom[0x05F68A + 4 * (v >> 10 & 31):][:4])]
    luck = max(1, e.p(0x69E) + bonus[3])
    return {0x657: min(999, max(1, e.p(0x69C) + bonus[0])), 0x662: max(0, e.p(0x6A0) + bonus[1]), 0x65F: max(0, e.p(0x6A2) + bonus[2]),
            0x661: luck, 0x666: luck, 0x659: value[0][0], 0x664: value[0][1], 0x65B: value[1][0]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=os.path.join(ROOT, "baserom.sfc"), help="also an edited one, when no code has moved")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--only", default="", help="names of jobs, or their beginnings")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--shots", type=int, default=0, help="a picture every N frames")
    ap.add_argument("--kinds", action="store_true")
    args = ap.parse_args()
    if args.kinds:
        return kinds(os.path.abspath(args.rom))
    todo = [j for j in jobs() if not args.only or j["id"].startswith(tuple(args.only.split(",")))]
    if not args.keep:
        with concurrent.futures.ProcessPoolExecutor(args.workers, max_tasks_per_child=1) as pool:
            for r in pool.map(play, todo, [os.path.abspath(args.rom)] * len(todo), [args.shots] * len(todo)):
                if r.get("crash") or r.get("fired") is None:
                    print("%s: %s" % (r["id"], r))
    with open(args.rom, "rb") as f:
        rom = f.read()
    count, ways, bad = collections.Counter(), collections.Counter(), collections.defaultdict(list)
    for j in todo:
        with open(os.path.join(folder_of(args.rom, j["id"]), "hits.txt"), encoding="utf-8") as f:
            events = [Event(line, rom) for line in f]
        for e in events:
            ways[e.kind] += e.name == "Damage_ApplyElements" and e.by_player
            e.held = any(k in ("7E0657", "7E0662") for k, _v in j.get("repoke", ()))

        def result(name, want, got):
            count[name] += 1
            if want != got:
                bad[name].append("%s: expected %s, got %s" % (j["id"], want, got))
        known = sum(map(len, bad.values()))
        check(events, result)
        print("%-14s hits on enemies %3d, on the player %3d; differences %d" % (
            j["id"], sum(e.name == "Damage_AttackOfPlayerSide" for e in events), sum(e.name == "Damage_AttackOfEnemy" for e in events),
            sum(map(len, bad.values())) - known))
    print("attack kinds of the player that hit:", dict(sorted(ways.items())))
    print("cases:", ", ".join("%s %d" % c for c in sorted(CASES.items())))
    for name in sorted(count):
        print("%-30s %5d results, %d differ%s" % (name, count[name], len(bad[name]), "".join("\n      " + t for t in bad[name][:3])))
    if not sum(count.values()):
        print("NOTHING MEASURED: no hit in any job")
    sys.exit(1 if any(bad.values()) or not sum(count.values()) else 0)


if __name__ == "__main__":
    main()
