"""The COP services of the game: COP #n calls 80:8378, which takes n through the table at 80:83B2.

    python tools/game/cops.py handlers 1A 22       the code of these handlers, up to their first end
    python tools/game/cops.py lengths              parameter bytes each handler steps over, against the declarations
    python tools/game/cops.py ran                  the same against a recorded run (tools/emu/run.py --trace, coverage.py merge)
    python tools/game/cops.py sites [--write]      db/cops/trace.txt: what depends on the parameters of one call,
                                                   and the code addresses that are stored in the fields of an actor
    python tools/game/cops.py sites --check        exit status 1 when that file is not what ROM and code map give
    python tools/game/cops.py doc [--check]        docs/cop-services.md: numbers, names, parameters and bytes of its table
                                                   from db/services.txt; --check: exit status 1 when they differ
    python tools/game/cops.py all                  actors.py, trace.py and `sites` in turn until nothing changes

db/services.txt holds what is the same for every call of a service. `lengths` finds the numbers by
walking the handler and following the parameter pointer in $36 to its RTI; services with more than one way out
are read by hand. `sites` does the rest, for every call the code map has (so it grows with the map):

  $01        returns to the caller when the code was called with COP $00, else goes on behind itself
  $1A        menu: byte (number of the menu), address of a table of code: one word for "cancelled", then one for each
             choice. The menus are at 92:C407; how many choices one has is the number of its 10-byte records
  $22        branch on the parameter of the actor (+$26): first value, last value, one word of code for each
  $5A        bank, address, colour, count: a palette; $1C, $1E, $6C: bank, address of a text. The bank comes first
  $39, $3A   walk to a column, a row: "already there" skips 6 bytes behind the parameters, 10 with bit 7 of the first:
             the wait and the way back to the call. The code behind them is reached only so
  $74        spell and what it does: a script flag, or a script when the word is $8000 or more
  $C7-$CA    is the way free: one word of code, or in the open world ($0868 bit 7) four words, the first three for
             "blocked", "slip to one side", "slip to the other", and 0 or one for a kind of ground
"""
import argparse
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from snesdis import db as dbmod
from snesdis.c816 import OPS, oplen
import actors
from actors import R, name, w16, w24

T = 0x83B2                      # table of the handlers, a file offset in bank C0
MENUS = 0x12C407                # 92:C407: a word for each menu, then the menus
OUT = os.path.join(ROOT, "db", "cops", "trace.txt")
DOC = os.path.join(ROOT, "docs", "cop-services.md")


def handler(n):
    return w16(T + 2 * n)


def dis(o, n=60, m=0, x=0):
    out = []
    for _ in range(n):
        op = R[o]; ln = oplen(op, m, x); v = int.from_bytes(R[o+1:o+ln], "little")
        out.append("%04X %s %s $%X" % (o, OPS[op][0], OPS[op][1], v))
        if op == 0xC2: m, x = m & ~(v >> 5 & 1), x & ~(v >> 4 & 1)
        if op == 0xE2: m, x = m | (v >> 5 & 1), x | (v >> 4 & 1)
        o += ln
        if op in (0x40, 0x60, 0x6B, 0x4C, 0x80, 0x5C, 0x6C, 0x7C): break
    return out


def walk(h):
    """-> {("ret"|"yield", delta)}, {("code16", offset)}, set of problems. Values: ("p", delta) the pointer after the
    COP's number, ("w", offset) a parameter word, None unknown."""
    conts, codes, bad = set(), set(), set()
    seen = set()
    work = [(h, 0, 0, None, 0, 0, (), ())]     # pc, m, x, A, delta of $36, stack depth, cells, call stack
    while work:
        pc, m, x, A, d, sp, cells, calls = work.pop()
        while True:
            key = (pc, m, x, A, d, sp, calls)
            if key in seen or len(seen) > 40000: break
            seen.add(key)
            op = R[pc]; ln = oplen(op, m, x); v = int.from_bytes(R[pc+1:pc+ln], "little"); mn, md = OPS[op][:2]
            nx = pc + ln
            rel = lambda: nx + (v - 256 if v > 127 else v)
            if op == 0xC2: m, x = m & ~(v >> 5 & 1), x & ~(v >> 4 & 1)
            elif op == 0xE2: m, x = m | (v >> 5 & 1), x | (v >> 4 & 1)
            elif mn == "LDA":
                if md == "dil" and v == 0x36: A = ("w", d)
                elif md == "d" and v == 0x36: A = ("p", d)
                else: A = None
            elif md == "dily" and v == 0x36: A = None; bad.add("y-indexed at %04X" % pc)
            elif mn == "INC" and md == "d" and v == 0x36: d += 1 if not m else 1
            elif mn == "DEC" and md == "d" and v == 0x36: d -= 1
            elif mn == "STA":
                if A and A[0] == "w" and (md == "ax" and v == 0xC or md == "alx" and v == 0x7F0006 or md == "sr" and v - sp == 4):
                    codes.add(("bank", A[1]))
                if md == "d" and v == 0x36:
                    if A and A[0] == "p": d = A[1]
                    elif A and A[0] == "w": codes.add(("code16", A[1])); d = -1000
                    else: bad.add("$36 loaded at %04X" % pc); d = -1000
                elif md == "sr" and v - sp == 2 and not calls:
                    if A and A[0] == "p" and d > -500: conts.add(("ret", A[1]))
                    elif A and A[0] == "w": codes.add(("code16", A[1]))
                elif (md == "ax" and v == 0xA or md == "alx" and v == 0x7F0004):
                    if A and A[0] == "p" and d > -500: conts.add(("resume", A[1]))
                    elif A and A[0] == "w": codes.add(("code16", A[1]))
            elif md == "acc" and A and A[0] == "p": A = ("p", A[1] + (mn == "INC") - (mn == "DEC")) if mn in ("INC", "DEC") else None
            elif mn == "AND" and v == 0xFF: pass
            elif mn in ("ADC", "SBC", "AND", "ORA", "EOR", "TXA", "TYA", "PLA", "XBA", "TDC", "TSC") or md == "acc": A = None
            if mn in ("PHA",): sp += 1 if m else 2
            elif mn in ("PHX", "PHY"): sp += 1 if x else 2
            elif mn in ("PHP", "PHB", "PHK"): sp += 1
            elif mn == "PHD": sp += 2
            elif mn == "PLA": sp -= 1 if m else 2
            elif mn in ("PLX", "PLY"): sp -= 1 if x else 2
            elif mn in ("PLP", "PLB"): sp -= 1
            elif mn == "PLD": sp -= 2
            if md == "r" and op != 0x80: work.append((rel(), m, x, A, d, sp, cells, calls))
            if op == 0x80: pc = rel(); continue
            if op == 0x82: pc = nx + (v - 65536 if v > 32767 else v); continue
            if op == 0x4C: pc = v; continue
            if op == 0x5C and v >> 16 == 0x80: pc = v & 0xFFFF; continue
            if op in (0x20, 0x22):
                if (op == 0x20 and v >= 0x8000 or v >> 16 == 0x80) and len(calls) < 3:
                    calls = calls + (nx,); pc = v & 0xFFFF; continue
                A = None; pc = nx; continue
            if op in (0x60, 0x6B):
                if calls: pc, calls = calls[-1], calls[:-1]; continue
                break
            if op in (0x40, 0x5C, 0x6C, 0x7C, 0x00, 0x02): 
                if op not in (0x40,): bad.add("%s at %04X" % (mn, pc))
                break
            pc = nx
    return conts, codes, bad


def cop_lines():
    """{number: [(condition or None, bytes, [offsets of code addresses], returns)]} as the trace takes it from db/services.txt and
    the `cop` lines of db/seeds.txt; a condition is (bytes compared, value, their offset)"""
    return {n: [(s.when, s.size, [o for o, _size in s.code], s.returns) for s in lines]
            for (op, n), lines in dbmod.DB(load_code=False).services.items() if op == 0x02 and n is not None}


def behind(L, o, n):
    """Where the call of COP n at o goes on, by its line in L = cop_lines(); None when it does not"""
    best = None
    for when, size, _code, returns in L.get(n, ()):
        if when is None and best is None or when and int.from_bytes(R[o + 2 + when[2]:o + 2 + when[2] + when[0]], "little") == when[1]:
            best = o + 2 + size if returns else -1
    return best if best and best > 0 else None


def code_ranges():
    """[(start, end, m, x)] of the code map, by offset"""
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "db", "modules", "*", "code.txt"))):
        for l in open(f, encoding="utf-8"):
            q = re.match(r"code ([0-9A-F]{2}):([0-9A-F]{4})-([0-9A-F]{2,3}):([0-9A-F]{4}) m(\d+) x(\d+)", l)
            if q:
                o, e = ((int(q[i], 16) - 0xC0 << 16) + int(q[i + 1], 16) for i in (1, 3))
                out.append((o, e, int(q[5] == "8"), int(q[6] == "8")))
    return sorted(out)


def instructions(ranges):
    """(offset, opcode, operand, length) of each instruction"""
    for o, e, m, x in ranges:
        while o < e:
            op = R[o]
            n = oplen(op, m, x)
            v = int.from_bytes(R[o + 1:o + n], "little")
            yield o, op, v, n
            if op == 0xC2: m, x = m & ~(v >> 5 & 1), x & ~(v >> 4 & 1)
            if op == 0xE2: m, x = m | (v >> 5 & 1), x | (v >> 4 & 1)
            o += n


def calls(ranges):
    """Every COP of the code map: (offset, number)"""
    return [(o, v) for o, op, v, _n in instructions(ranges) if op == 0x02]


# Fields of an actor (or task) that hold where its code goes on, and the field with the bank; None: the bank of its script.
# 80:C9C1 has the routines that take the $7F10xx ones up; +$0A is what 80:C6F0 jumps to.
CODE_FIELDS = {0x0A: 0x0C, 0x7F0000: None, 0x7F0004: 0x7F0006, 0x7F001C: 0x7F2014, 0x7F1012: 0x7F1014}
CODE_FIELDS.update({f: None for f in (0x7F1000, 0x7F1002, 0x7F1004, 0x7F1006, 0x7F1008, 0x7F100A, 0x7F100C, 0x7F100E,
                                      0x7F1010, 0x7F1016)})
STORES = {0x9D, 0x99, 0x9F}         # sta a,x / a,y / al,x
KEEP_A = {0x8D, 0x8F, 0x85, 0xAE, 0xAC, 0xA6, 0xA4, 0xDA, 0x5A, 0xFA, 0x7A, 0xBC, 0xBE}  # between LDA and STA: A stays
SLOT_ACTORS = {0x0DF4: 0x84, 0x0DF6: 0x84}      # cells with the address of an actor whose scripts all are in one bank
PLAYER = {0x0DEE: 0x84}              # the same when no bank is stored with the address
HELPERS = {0x04D6C1: 0x84, 0x04BD83: 0x84, 0x19A9EB: 0x99}      # routines that store A in +$0A, and the bank of it


def stored_code(ranges):
    """Constants stored to CODE_FIELDS: [(offset of the LDA, bank, address)]"""
    out = []
    I = list(instructions(ranges))
    where = {i[0]: k for k, i in enumerate(I)}

    def bank_near(j, want):
        """The constant that goes to the field `want` near the store I[j]: LDA #bank, STA want,x"""
        for k in sorted(range(max(1, j - 7), min(j + 8, len(I))), key=lambda k: abs(k - j)):
            if I[k][1] in STORES and I[k][2] == want:
                q = k - 1
                while I[q][1] in STORES:
                    q -= 1
                if I[q][1] == 0xA9:
                    return I[q][2] & 0xFF
        return None

    for i, (o, op, v, n) in enumerate(I):
        if op != 0xA9 or n != 3 or v < 0x8000 or v == 0xFFFF:
            continue
        j = i
        for _step in range(11):
            j, last = j + 1, I[j]
            if last[1] == 0x80:                     # BRA: one of several constants for one store
                j = where[last[0] & 0x3F0000 | last[0] + 2 + (last[2] ^ 0x80) - 0x80 & 0xFFFF]
            elif j >= len(I) or I[j][0] != last[0] + last[3]:
                break
            at, sop, field, _n = I[j]
            if sop in (0x20, 0x22):
                to = field & 0x3FFFFF if sop == 0x22 else o & 0x3F0000 | field
                if to in HELPERS:
                    out.append((o, HELPERS[to], v))
                break
            if sop not in STORES | KEEP_A | {0x80}:
                break
            if sop in STORES and field in CODE_FIELDS:
                cell = next((I[k][2] for k in range(j - 1, max(0, j - 7), -1)
                             if I[k][1] == (0xAC if sop == 0x99 else 0xAE)), None)
                want = CODE_FIELDS[field]
                bank = bank_near(j, want) if want is not None and cell not in SLOT_ACTORS else None
                if bank is None and want is not None:
                    bank = SLOT_ACTORS.get(cell, PLAYER.get(cell))
                out.append((o, bank or 0x80 | o >> 16, v))
                break
    return out


def menus():
    """[(offset of a menu, number of its choices)]: 10 bytes for each choice, the last four words lead to its neighbours."""
    first, n = 0x10000, 0
    while (MENUS & 0xFFFF) + 2 * n < first:
        first = min(first, w16(MENUS + 2 * n))
        n += 1
    out = []
    for i in range(n):
        a = w16(MENUS + 2 * i)
        seen, todo = set(), [a]
        while todo:
            q = todo.pop()
            if q not in seen:
                seen.add(q)
                todo += [w for w in (w16(MENUS & 0xFF0000 | q + k) for k in (2, 4, 6, 8)) if w]
        out.append((MENUS & 0xFF0000 | a, len(seen)))
        if max(seen) != a + 10 * (len(seen) - 1):
            raise SystemExit("cops: menu %d is not one block" % i)
    for (a, k), (b, _k) in zip(sorted(out), sorted(out)[1:]):
        if a + 10 * k != b:
            raise SystemExit("cops: the menus are not one block")
    return out


def sites():
    """Lines for db/cops/trace.txt"""
    M = menus()
    end = M[-1][0] + 10 * M[-1][1]
    lines = ["# Written by `python tools/game/cops.py sites --write`: the calls whose parameters have no fixed length or form.",
             "# Do not edit; the docstring of the tool says what is what.",
             "# menus: a table of words, then a record of 10 bytes for each choice, the last four words lead to other choices",
             "unit %s-%s" % (name(MENUS), name(end)),
             "ptrfield %s ptr16 bank=92 stride=2 count=%d" % (name(MENUS), len(M))]
    for a, n in M:
        for i in range(n):
            for k in (2, 4, 6, 8):
                if w16(a + 10 * i + k):
                    lines.append("ptrfield %s ptr16 bank=92" % name(a + 10 * i + k))
    headers = {actors.off(a) for a in actors.parse().scripts}
    ranges = code_ranges()
    found = calls(ranges)
    tables = {o & 0x3F0000 | w16(o + 3): (M[R[o + 2]][1] + 1, name(o)) for o, n in found if n == 0x1A}
    tables_read = set()                             # where the map's code reads a table with an index
    for o, op, v, n in instructions(ranges):
        if n == 4 and op not in (0x22, 0x5C):
            tables_read.add(v & 0x3FFFFF)
    known, L = {o for o, _op, _v, _n in instructions(ranges)}, cop_lines()

    def follow(o):
        """The calls of a place the map does not have yet, up to the next jump: saves a round of the trace for each"""
        while o not in known:
            known.add(o)
            op = R[o]
            if op in (0x00, 0x20, 0x22, 0x40, 0x4C, 0x5C, 0x60, 0x6B, 0x6C, 0x7C, 0x80, 0x82, 0xC2, 0xDC, 0xE2):
                return
            if op == 0x02:
                found.append((o, R[o + 1]))
                o = behind(L, o, R[o + 1])
                if o is None:
                    return
            else:
                o += oplen(op, 0, 0)

    for o, n in found:                              # grows on the way
        bank, p = 0x80 | o >> 16, o + 2
        at, go = name(o), None
        if n == 0x01:
            # not when a script, a menu's table, a table that code reads, two bytes 0 or a text ($C4 opens its
            # window) start there
            if p not in headers | tables_read and p not in tables and w16(p) and R[p] != 0xC4:
                go = p
        elif n == 0x22:
            k = want = R[p + 1] - R[p] + 1
            for i in range(want):               # the code of the first case often comes right behind the table
                if p + 2 + 2 * i < o & 0x3F0000 | w16(p + 2 + 2 * i) < p + 2 + 2 * k:
                    k = ((o & 0x3F0000 | w16(p + 2 + 2 * i)) - p - 2) // 2
            lines.append("codetable %s +%d m16 x16 bank=%02X   # COP $22 at %s" % (name(p + 2), 2 * k, bank, at))
            if k == want:                       # else the last value never comes: D9:A79D has one word too few
                go = p + 2 + 2 * k
        elif n in (0x5A, 0x1C, 0x1E, 0x6C):
            lines.append("ptrfield %s ptr16 bank=%02X   # COP $%02X at %s" % (name(p + 1), R[p], n, at))
        elif 0xC7 <= n <= 0xCA:
            k = 1 if R[p + 2] == 0x02 else 4        # one word: the next COP follows at once
            for i in range(k):
                if w16(p + 2 * i):
                    lines.append("codetable %s +2 m16 x16 bank=%02X   # COP $%02X at %s" % (name(p + 2 * i), bank, n, at))
            go = p + 2 * k
        elif n == 0x74 and w16(p + 1) >= 0x8000:    # below: a script flag
            lines.append("codetable %s +2 m16 x16 bank=%02X   # COP $74 at %s" % (name(p + 1), bank, at))
        elif n in (0x39, 0x3A):                     # already there: the wait and the way back behind the call are skipped
            go = p + 3 + (10 if R[p] & 0x80 else 6)
        if go is not None:
            follow(go)
            lines.append("seed %02X:%04X m16 x16 t1 entry   # goes on behind COP $%02X at %s" % (bank, go & 0xFFFF, n, at))
            lines.append("unit %s-%s" % (at, name(go + 1)))
    for a, (k, at) in sorted(tables.items()):
        lines.append("codetable %s +%d m16 x16 bank=%02X   # COP $1A at %s" % (name(a), 2 * k, 0x80 | a >> 16, at))
    lines += ["", "# constants stored where an actor keeps the address its code goes on at (CODE_FIELDS of the tool)"]
    targets = {}
    for o, bank, a in stored_code(ranges):
        lines.append("ptrimm %s bank=%02X" % (name(o), bank))
        targets.setdefault(bank << 16 | a, o)
    for a, o in sorted(targets.items()):
        lines.append("seed %02X:%04X m16 x16 t1 entry   # stored by %s" % (a >> 16, a & 0xFFFF, name(o)))
    return "\n".join(lines) + "\n"


def do_sites(a):
    new = sites()
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    if a.write:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
    print("cops: %d lines for db/cops/trace.txt, %s" % (new.count("\n"), "no change" if new == old else "CHANGED"))
    return new != old


def do_all(_a):
    def run(*cmd):
        r = subprocess.run([sys.executable] + list(cmd), cwd=ROOT, capture_output=True, text=True)
        print("\n".join(l for l in r.stdout.splitlines() if re.search(r"code bytes|actors:|cops:|damage|overlap|io_call|not followed|LOST", l)))
        return r.returncode

    run("tools/game/actors.py", "--write")
    for _ in range(20):
        run("tools/dis/trace.py", "--accept-drop")
        if not do_sites(argparse.Namespace(write=True)):
            return 0
    print("cops: still changing after 20 rounds")
    return 1


def do_lengths(_a):
    bad, L = 0, cop_lines()
    for n in range(240):
        h = handler(n)
        if h == 0xFFFF:
            continue
        ways, codes, problems = walk(h)
        found = sorted({d for _k, d in ways if d >= 0})
        code = sorted({d for k, d in codes if k == "code16"})
        if n not in L:
            print("%02X  %04X  no `cop` line" % (n, h))
            bad += 1
            continue
        size, given = sorted(s for _w, s, _c, _r in L[n]), L[n][0][2]
        if found != size or sorted(given) != code:
            print("%02X  %04X  line: %s, code at %s;  handler goes on at %s, code at %s%s" % (
                n, h, size, given, found, code, "  (%s)" % ", ".join(sorted(problems)[:2]) if problems else ""))
    return bad


def do_ran(_a):
    ran = set()
    with open(os.path.join(ROOT, "build", "emu", "coverage", "merged.cov.tsv")) as f:
        for l in f:
            if l[0] != "#":
                ran.add(actors.off(int(l.split("\t")[0], 16)))
    L, good, n_all = cop_lines(), 0, 0
    for o, n in calls(code_ranges()):
        go = behind(L, o, n)
        if o in ran and go is not None:
            n_all += 1
            if go in ran:
                good += 1
            else:
                print("%s COP $%02X: the place behind %d bytes did not run" % (name(o), n, go - o - 2))
    print("%d of the %d calls that ran went on behind the parameters of their line" % (good, n_all))
    return 0


def doc_cells(forms):
    """What the table in DOC says of a service in its columns for name, parameters and bytes"""
    def one(q):
        return "%s %s%s" % ({1: "b", 2: "w", 3: "l"}[q.size], q.name, ".." if q.mask or q.table else "")
    forms = sorted(forms, key=lambda f: f.when is not None)
    params = [", ".join(map(one, f.params)) for f in forms]
    if len(forms) == 2:                             # one with some more in the middle or at the end: `b a [, b more], w c`
        less, more = sorted((list(map(one, f.params)) for f in forms), key=len)
        k = next((i for i, (a, b) in enumerate(zip(less, more)) if a != b), len(less))
        n = len(more) - len(less)
        if n and more[:k] + more[k + n:] == less:
            params = [", ".join(more[:k]) + " [, " + ", ".join(more[k:k + n]) + "]" + "".join(", " + x for x in more[k + n:])]
    size = ["list" if f.has_list else "%d + table" % f.size if f.has_table else "%d" % f.size for f in forms]
    return ["`%s`" % forms[0].name, " / ".join(params) or "-", " or ".join(size) + ("" if forms[0].returns else " end")]


def do_doc(a):
    db = dbmod.DB(load_code=False)
    left = {n: fs for (op, n), fs in db.forms.items() if op == 0x02}
    out, changed = [], 0
    with open(DOC, encoding="utf-8") as f:
        lines = f.read().split("\n")
    for l in lines:
        m = re.match(r"\| \$([0-9A-F]{2}) \|", l)
        if m:
            c, fs = l.split(" | "), left.pop(int(m[1], 16), None)
            if fs is None:
                print("cops: $%s has a row and no line in db/services.txt" % m[1])
                changed += 1
            elif c[1:4] != doc_cells(fs):
                changed += 1
                print("cops: $%s: %s -> %s" % (m[1], " | ".join(c[1:4]), " | ".join(doc_cells(fs))))
                c[1:4] = doc_cells(fs)
                l = " | ".join(c)
        out.append(l)
    for n in left:
        print("cops: %s ($%02X) has no row" % (left[n][0].name, n))
    if not a.check:
        with open(DOC, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(out))
    print("cops: docs/cop-services.md against db/services.txt: %d row(s) differ, %d missing" % (changed, len(left)))
    return int(bool(left) or a.check and changed > 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("handlers").add_argument("number", nargs="+")
    sub.add_parser("lengths")
    sub.add_parser("ran")
    s = sub.add_parser("sites")
    s.add_argument("--write", action="store_true")
    s.add_argument("--check", action="store_true")
    sub.add_parser("doc").add_argument("--check", action="store_true")
    sub.add_parser("all")
    a = ap.parse_args()
    if a.cmd == "handlers":
        for x in a.number:
            h = handler(int(x, 16))
            print("== COP $%02X -> 80:%04X" % (int(x, 16), h))
            print("\n".join(dis(h)))
        return 0
    if a.cmd == "sites":
        changed = do_sites(a)
        return int(changed and a.check)
    return {"lengths": do_lengths, "ran": do_ran, "doc": do_doc, "all": do_all}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
