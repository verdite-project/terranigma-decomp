"""Terranigma for the emulator tools (toolkit/snesdis/emu/game.py; docs/emulator-runs.md; game.toml [plugins] emulator).

**How an action is started** -- by the game's own script machine. Every frame the main loop (80:805D) runs the
list of tasks that starts at $7C: records of 16 bytes in $0E00-$0EFF, used slots in the bit field $80, each with the address
where its code goes on (+$0A, bank +$0C), flags (+$04) and a wait counter (+$0E). On the first frame where the player is in control
(`ready`) a small program is written to $7E:0110 (the unused end of the stack page), a free task slot is taken as 86:8380 takes it,
linked at the end of the list, and pointed at the program. The game runs it in the same frame as its own tasks. It ends with
COP #$AE (delete this task). The program is made of calls of the engine, COP #n, so it is the same on a moved ROM:

    {"warp": "010", "entry": 0}      COP #$14: map number (hexadecimal) with the arrival point of the entry-th door that leads there,
                                     in the order of the door lists (table 81:8000)
    {"warp": "010", "at": [392, 360], "facing": 1}      the same with a point of one's own (pixels)
      "fade": 1                      how the picture goes and comes (0-7; default: that of the door, or 1)
    {"flags": ["0F3", "-012"]}       COP #$07 for each: set a story flag (with - : clear it)
    {"items": ["10", "81"]}          COP #$54 for each: one more of an item, weapon or armour (its number, hexadecimal)
    {"money": 500}                   COP #$5C: that much more money
    {"wear": {"weapon": "81", "armour": "A0", "item": "10"}}     writes the cells of the menu's choice ($064A, $064C, $0648) and calls
                                     85:F555, which works out attack and defence from them, as the menu does
    {"code": "02..."}                any program (hexadecimal; the end is added)

They can stand together; the warp is the last thing done. Warps that are no places: 001 is the start of the title sequence and 004
the list of saved games, both with the save memory as it is, so a game saved before can be loaded.

**Job field** `"mix": SEED` -- with the action every story flag ($06C0-$07BF) is set by a chance of three in eight, the same for the
same seed: other actors appear and say other things. No state that a player can reach; for `forced` jobs.

**Input profile** `visit` (reactive: it reads and writes work RAM): see profile_visit.

**Requirements** beside the generic ones:

    {"map": "010"}                   the main loop ran in this map, with the change to it finished
    {"path": ["004", "00F"]}         these maps ran, one after the other
    {"player": true}                 there was a player in control (any map) for one frame after the action
    {"moved": 8}                     the player's position came that far from where it first was in control after the action
    {"flag": "0F3"}                  the story flag is set
    {"has": "81"}                    the item, weapon or armour is among the player's things (7F:8000, two bytes each: number, count)
    {"menu": true}                   the box is open: the main loop's per-frame part is the menu's (80:80BE)
    {"enemy": "3E"}                  an enemy of that number was there: the table CD:BCC3 gives the address of its record in bank 8D
    {"won": true}                    the player got experience ($0690, decimal) after the action: an enemy was defeated
"""
import os
import random

from snesdis.emu.env import ROM
from snesdis.emu.game import EmuGame, Requirement

W = 0x7E0000
PROGRAM = 0x0110                      # work RAM for the task's code
PROGRAM_MAX = 0x90
MAIN_LOOP = 0xC0805D                  # the per-frame part of ordinary play; $049E holds its address
MENU_LOOP = 0xC080BE                  # and that of the menu
DOORS = 0x018000                      # file offset: a list of doors for each map, 16-bit pointers in the bank
MAPS = 0x450
STRENGTH = 0xC5F555                   # attack, defence and kinds from what is worn
WORN = {"item": 0x0648, "weapon": 0x064A, "armour": 0x064C}
FLAGS = 0x06C0                        # story flags, one bit each
END = bytes((0x02, 0xAE, 0x6B))       # COP #$AE, RTL

NEXT_MAP, MAP = 0x047C, 0x047E
CHANGE = 0x0488                       # not 0 while a map goes or comes
FRAME_PART = 0x049E
STILL = 0x04B8                        # not 0: a picture sequence is asked for
PAD_MASK = 0x045E                     # pad bits the game ignores now (bits 0-3 are no buttons)
MESSAGE = 0x0DC2                      # not 0: a message window is open
PLAYER = 0x0DEA                       # the player's record
COMPANION = 0x0DEE                    # the record that follows the player's about
TASKS, TASK_SLOTS = 0x7C, 0x80
EXPERIENCE = 0x0690                   # six decimal digits, low byte first
THINGS = 0x18000                      # in 7F: items, weapons (+$48), armour (+$68), items $01-$0F (+$80-$9C, table CD:9790)
ENEMIES = 0xCDBCC3                    # 99 words: addresses of the enemies' records; experience is at +$0B
ENEMY = 0x11022                       # 7F:1022 + actor: address in bank 8D of an enemy's record


def word(w, a):
    return w[a] | w[a + 1] << 8


def flag_set(w, n):
    return bool(w[FLAGS + (n >> 3)] >> (n & 7) & 1)


def doors(rom):
    """{map: [(from map, x, y, facing, fade)]}: every door of the ROM by the map it leads to."""
    out = {}

    def w16(o):
        return rom[o] | rom[o + 1] << 8
    for m in range(MAPS):
        p = w16(DOORS + 2 * m)
        if not p:
            continue
        o = (DOORS & 0xFF0000) | p
        while rom[o] != 0xFF:
            to = w16(o + 4)
            targets = [to]
            if to & 0x8000:                     # by story flags: a list of (flag, map, ...), ended by flag 0 or $FFFF
                targets, q = [], (DOORS & 0xFF0000) | to
                while w16(q) != 0xFFFF:
                    targets.append((w16(q + 2), q + 4))
                    if w16(q) == 0:
                        break
                    q += 10
            for t in targets:
                n, a = t if isinstance(t, tuple) else (t, o + 6)
                if 0 < n < MAPS:
                    out.setdefault(n, []).append((m, w16(a + 2), w16(a + 4), rom[a + 1], rom[a] & 7))
            o += 12
    return out


_doors = None


def entry(number, k):
    global _doors
    if _doors is None:
        with open(ROM, "rb") as f:
            _doors = doors(f.read())
    lst = _doors.get(number, [])
    if k >= len(lst):
        raise ValueError("map %03X has %d entries, not %d" % (number, len(lst), k + 1))
    return lst[k]


_zones = {}


def in_door(number, x, y):
    """Is the tile in the area of one of the map's doors (record: x, y, width, height)?"""
    if number not in _zones:
        with open(ROM, "rb") as f:
            f.seek(DOORS)
            bank = f.read(0x8000)
        z, o = [], (bank[2 * number] | bank[2 * number + 1] << 8) & 0x7FFF
        while o and bank[o] != 0xFF:
            z.append(tuple(bank[o:o + 4]))
            o += 12
        _zones[number] = z
    return any(a <= x < a + wide and b <= y < b + high for a, b, wide, high in _zones[number])


def le(v):
    return bytes((v & 0xFF, v >> 8 & 0xFF))


KINDS = {"warp", "flags", "items", "money", "wear", "code"}


def program(action, strength=STRENGTH):
    """The code of a job's action. strength: where 85:F555 is in the ROM that runs."""
    if set(action) - KINDS - {"entry", "at", "facing", "fade"} or not set(action) & KINDS:
        raise ValueError("unknown action %r" % (action,))
    b = b""
    for f in action.get("flags", ()):
        n = int(f.lstrip("-"), 16)
        if not 0 <= n < 0x1000:
            raise ValueError("flag %s" % f)
        b += b"\x02\x07" + le(n | (0 if f.startswith("-") else 0x8000))
    for i in action.get("items", ()):
        n = int(i, 16)
        if not 0 < n < 0xC0:
            raise ValueError("item %s" % i)
        b += bytes((0x02, 0x54, n)) + le(PROGRAM + len(b) + 5)         # where to go on when there are nine: the same place
    if "money" in action:
        v = "%06d" % int(action["money"])
        if len(v) != 6:
            raise ValueError("money %s" % v)
        b += b"\x02\x5C" + bytes.fromhex(v)[::-1]
    if "wear" in action:
        for k, v in sorted(action["wear"].items()):
            b += b"\xA9" + le(int(v, 16)) + b"\x8D" + le(WORN[k])      # LDA #v; STA cell
        b += b"\x22" + le(strength) + bytes((strength >> 16 & 0x3F | 0x80,))
    if "code" in action:
        b += bytes.fromhex(action["code"])
    if "warp" in action:
        n = int(action["warp"], 16)
        if not 0 < n < MAPS:
            raise ValueError("no map %s" % action["warp"])
        if "at" in action:
            (x, y), facing, fade = action["at"], 0, 1
        else:
            _, x, y, facing, fade = entry(n, int(action.get("entry", 0)))
        b += b"\x02\x14" + le(n) + bytes((int(action.get("fade", fade)), int(action.get("facing", facing)))) + le(x) + le(y)
    b += END
    if len(b) > PROGRAM_MAX:
        raise ValueError("the action takes %d bytes of code, more than %d" % (len(b), PROGRAM_MAX))
    return b


# ---- actors and the ground
ACTORS = 0x0DFA                       # the first record; +$00 x, +$02 y, +$04 flags, +$06 flags, +$2E the next
SIZE = (0x0827, 0x082B)               # of layer 1, in 16 tiles
GROUND = 0xA000                       # layer 1, a word per tile of 16 x 16 pixels; its kind is bits 9-13
WALK = (0x00, 0x01, 0x02, 0x16)


def actors(w):
    """(record, x, y) of every actor but the player that is somewhere on the map."""
    a, out, seen = word(w, ACTORS), [], set()
    while 0x1000 <= a < 0x1FC0 and a not in seen:
        seen.add(a)
        if a != word(w, PLAYER) and not w[a + 5] & 0x80 and word(w, a) and word(w, a + 2) and a != word(w, COMPANION):
            out.append((a, word(w, a), word(w, a + 2)))
        a = word(w, a + 0x2E)
    return out


def ground(w, x, y):
    """The kind of the tile at a pixel; None outside of the map."""
    x, y, wide, high = x >> 4, y >> 4, w[SIZE[0]] * 16, w[SIZE[1]] * 16
    if not (0 <= x < wide and 0 <= y < high):
        return None
    return w[GROUND + 2 * (y * wide + x & 0x1FFF) + 1] >> 1 & 0x1F


def profile_visit(rng, ctx, opt):
    """Goes to one actor after the other -- the player's position is written -- looks at it and presses A a few times; goes through
    texts, now and then with another answer; walks and presses buttons when everyone has been seen. For `forced` jobs only."""
    from snesdis.emu.explore import profile_buttons
    from snesdis.emu.inputs import BIT, _hold, _press
    seen, walk = set(), profile_buttons(rng, ctx, opt)
    while True:
        w = ctx.m.wram()
        if not GAME.ready(w):
            b = "A" if rng.random() < 0.8 else rng.choice(("Down", "Up", "B", "Right", "Left"))
            yield from _press(BIT[b], 3, 5)
            continue
        todo = [a for a in actors(w) if a[0] not in seen]
        spot = None
        if todo:
            a, x, y = todo[0]
            seen.add(a)
            for far in (16, 32):
                for dx, dy, look in ((0, far, "Up"), (0, -far, "Down"), (-far, 0, "Right"), (far, 0, "Left")):
                    at = ((x & ~15) + 8 + dx, (y - 1 & ~15) + 16 + dy)
                    if not spot and ground(w, at[0], at[1] - 1) in WALK and not in_door(word(w, MAP), at[0] >> 4, at[1] - 1 >> 4):
                        spot = at + (look,)
        if not spot:
            for _ in range(rng.randint(40, 90)):
                yield next(walk)
            if not todo and rng.random() < 0.3:
                seen.clear()
            continue
        p = word(w, PLAYER)
        for i, v in enumerate(le(spot[0]) + le(spot[1])):
            ctx.m.write(W + p + i, v)
        yield from _hold(0, 2)
        yield from _hold(BIT[spot[2]], 10)
        yield from _hold(0, 2)
        for _ in range(rng.randint(1, 4)):
            yield from _press(BIT["A"], 4, 10)


class InMap(Requirement):
    def prepare(self, v, rom, image):
        return {"map": int(v, 16)}

    def frame(self, it, w):
        return word(w, MAP) == it["map"] and GAME.runs(w)


class Path(Requirement):
    def prepare(self, v, rom, image):
        return {"left": [int(m, 16) for m in v]}

    def frame(self, it, w):
        if word(w, MAP) == it["left"][0] and GAME.runs(w):
            del it["left"][0]
        return not it["left"]


class PlayerFree(Requirement):
    def frame(self, it, w):
        return GAME.ready(w)


class Moved(Requirement):
    def prepare(self, v, rom, image):
        return {"by": int(v), "at": None}

    def frame(self, it, w):
        if not GAME.ready(w):
            return False
        p = word(w, PLAYER)
        now = (word(w, MAP), word(w, p), word(w, p + 2))
        if it["at"] is None or it["at"][0] != now[0]:
            it["at"] = now
        return abs(now[1] - it["at"][1]) + abs(now[2] - it["at"][2]) >= it["by"]


class FlagSet(Requirement):
    def prepare(self, v, rom, image):
        return {"flag": int(v, 16)}

    def frame(self, it, w):
        return flag_set(w, it["flag"])


class Has(Requirement):
    def prepare(self, v, rom, image):
        return {"item": int(v, 16)}

    def frame(self, it, w):
        return any(w[a] == it["item"] and w[a + 1] for a in range(THINGS, THINGS + 0x9E, 2))


class Menu(Requirement):
    def frame(self, it, w):
        return word(w, FRAME_PART) == GAME.menu


class Enemy(Requirement):
    def prepare(self, v, rom, image):
        o = image(ENEMIES + 2 * int(v, 16))
        return {"record": rom[o] | rom[o + 1] << 8}

    def frame(self, it, w):
        return any(word(w, ENEMY + a[0]) == it["record"] for a in actors(w))


class Won(Requirement):
    def prepare(self, v, rom, image):
        return {"at": None}

    def frame(self, it, w):
        now = w[EXPERIENCE + 2], word(w, EXPERIENCE)
        if it["at"] is None:
            it["at"] = now
        return now > it["at"]


class Terranigma(EmuGame):
    requirements = {"map": InMap(), "path": Path(), "player": PlayerFree(), "moved": Moved(), "flag": FlagSet(), "has": Has(),
                    "menu": Menu(), "enemy": Enemy(), "won": Won()}
    boot = (("inputs/start.inp", ("control", "saved")),)
    confirm = ("A", "B")
    profiles = {"visit": profile_visit}
    reactive = ("visit",)
    job_fields = ("mix",)

    def __init__(self):
        self.use_rom(None, None)

    def use_rom(self, rom_path, shift_map):
        def image(a):
            n = a & 0x3FFFFF if shift_map is None else shift_map.image(a)
            if n is None:
                raise ValueError("%06X has no place in the shift map of %s" % (a, rom_path))
            return n
        self.loop, self.menu = image(MAIN_LOOP) & 0xFFFF, image(MENU_LOOP) & 0xFFFF
        self.strength = image(STRENGTH)

    def runs(self, w):
        """Ordinary play, no change of map under way."""
        return word(w, FRAME_PART) == self.loop and not word(w, NEXT_MAP) and not w[CHANGE] and not word(w, STILL)

    def ready(self, w):
        return self.runs(w) and not word(w, PAD_MASK) & 0xFFF0 and not word(w, MESSAGE) and 0x1000 <= word(w, PLAYER) < 0x2000

    def room(self, w):
        return word(w, MAP)

    # ---- actions
    def compile_action(self, action):
        return program(action, self.strength)

    def start(self, m, code):
        def put(a, b):
            for i, v in enumerate(b):
                m.write(W + a + i, v)
        w = m.wram()
        used = word(w, TASK_SLOTS)
        for bit in range(15):                       # as 86:8380
            if not used >> bit & 1:
                break
        else:
            raise RuntimeError("no free task")
        rec, last = 0x0E00 + 16 * (15 - bit), word(w, TASKS + 2)
        put(TASK_SLOTS, le(used | 1 << bit))
        put(PROGRAM, code)
        put(rec, le(last) + le(0) + le(0x4000) + le(0) + le(0) + le(PROGRAM) + le(0x7E) + le(0))
        put(last + 2 if last else TASKS, le(rec))
        put(TASKS + 2, le(rec))

    def step_action(self, kind, arg):
        """mkstate.py steps: warp:NNN (entry 0), flag:NNN, code:HEX."""
        return {"warp": {"warp": arg}, "flag": {"flags": [arg]}, "code": {"code": arg}}.get(kind)

    # ---- one job
    def job_frame(self, m, st, job, w, rel):
        if rel == 0 and "mix" in job:
            r = random.Random(job["mix"])
            for a in range(FLAGS, FLAGS + 0x100):
                m.write(W + a, r.randrange(256) & (r.randrange(256) | r.randrange(256)))

    def lint_job(self, job):
        return ["mix is for forced jobs with an action"] if "mix" in job and (job.get("set") != "forced" or not job.get("action")) else []

    def new_run(self, job):
        return {"maps": [], "last": None, "enemies": set()}

    def watch(self, st, w, f):
        n = word(w, MAP)
        if n != st["last"]:
            st["last"] = n
            st["maps"].append("%d:%03X" % (f, n))
        if f % 16 == 0:
            st["enemies"].update(word(w, ENEMY + a[0]) for a in actors(w))

    def result(self, st, w):
        return {"maps": st["maps"][:64], "end_map": "%03X" % word(w, MAP), "loop": "%04X" % word(w, FRAME_PART), "ready_end": self.ready(w),
                "enemies": sorted("%04X" % e for e in st["enemies"] if e >= 0x8000)}


GAME = Terranigma()
