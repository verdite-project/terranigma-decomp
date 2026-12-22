"""Own analysis: how many parameter bytes each COP service takes (dispatcher 80:8378, table 80:83B2).
Walks each handler and follows the parameter pointer in $36 up to its RTI."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from snesdis.c816 import OPS, oplen
R = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "baserom.sfc"), "rb").read()
T = 0x83B2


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


if __name__ == "__main__":
    for a in sys.argv[1:]:
        n = int(a, 16); h = R[T+2*n] | R[T+2*n+1] << 8
        print("== COP %02X -> %04X" % (n, h)); print("\n".join(dis(h)))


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
