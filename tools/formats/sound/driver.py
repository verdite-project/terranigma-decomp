"""The program of the sound CPU: ROM -> source, source -> ROM.

The game sends it in three pieces ($01E0 addresses for tcall, $0300 the driver, $FF16 the page for
pcall). The source is made from the ROM and driver.map when the assets are extracted, and is then an
asset like the others: assets/sound/driver/driver.s and the files it includes. The free memory between
the pieces is in the source as `.res` up to the next piece, so a piece that grows too long is an error.
"""
import os
import shutil

import layout as L
from pack import le16
from seq import SeqError, word
from snesdis.spc700 import asm, gensrc
from snesdis.spc700.disasm import trace

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.join(HERE, "driver.map")
PCALL, TCALLS = 0x4F, 16
NUMBERS = ("Pitch_Table",)
# (start, name of the label at the end of the piece, what lies behind it, highest end)
PIECES = [(0x01E0, "Vectors_End", 0x0200), (0x0300, "Driver_End", 0x0F00), (0xFF16, None, 0xFFAB)]


def read_blocks(rom, off):
    """-> ([(address, bytes)], start address, offset after the list)."""
    out = []
    while True:
        n, dest = word(rom, off), word(rom, off + 2)
        off += 4
        if n == 0:
            return out, dest, off
        out.append((dest, rom[off:off + n]))
        off += n


def extract(rom, outdir):
    """Write the source. -> (bytes in the ROM, global labels, automatic names)."""
    off = L.rom_offset(L.DRIVER)
    blocks, _start, end = read_blocks(rom, off)
    if [a for a, _b in blocks] != [p[0] for p in PIECES]:
        raise SeqError("the driver has other pieces than expected")
    mp = gensrc.Map(MAP)
    image = bytearray(blocks[-1][0] + len(blocks[-1][1]) - mp.org)
    for a, b in blocks:
        image[a - mp.org:a - mp.org + len(b)] = b
    image = bytes(image)
    gaps = []
    for (a, b), (nxt, _b) in zip(blocks, blocks[1:]):
        lo = a + len(b)
        gaps.append((lo, nxt, "free_%04X.s" % lo))
        mp.files.append((lo, gaps[-1][2], ""))
        mp.data.append((lo, "bytes", nxt - lo, None, 256))
    # words that are numbers: `words` in the map would print one that equals an address as its label
    for a, _k, n, _nm, per in [d for d in mp.data if d[3] in NUMBERS]:
        for r in range(a, a + n, per):
            mp.rows[r] = ".word " + ", ".join("$%04X" % word(image, q - mp.org) for q in range(r, min(r + per, a + n), 2))
    tables = [(a, n) for a, k, n, _nm, _p in mp.data if k == "ptrs"]
    inside = [i for lo, hi, _f in gaps for i in range(lo, hi)]
    code, _t = trace(image, mp.org, mp.entries, tables, inside)
    names = {a: n for a, n, _s, _c in mp.vars + mp.exts if a is not None}
    sizes = {a: s for a, _n, s, _c in mp.vars + mp.exts if a is not None}
    vectors = [word(image, 2 * i) for i in range(TCALLS)]
    for n, v in enumerate(vectors):
        mp.eol[mp.org + 2 * n] = "tcall %d" % (TCALLS - 1 - n)
    for pc, ins in code.items():
        if ins.op == PCALL:
            mp.opnd[(pc, 0)] = "<" + mp.labels[0xFF00 | ins.operands[0][1]]
        elif ins.mnem == "tcall":
            n = int(ins.tmpl)
            mp.eol[pc] = mp.labels[vectors[TCALLS - 1 - n]]
        for i, (k, v) in enumerate(ins.operands):       # variables that lie between the pieces
            if k == "a" and (pc, i) not in mp.opnd and any(lo <= v < hi for lo, hi, _f in gaps):
                a = next((q for q in (v, v - 1) if q in names and v < q + sizes[q]), None)
                if a is None:
                    raise SeqError("driver.map has no name for $%04X, used at $%04X" % (v, pc))
                mp.opnd[(pc, i)] = names[a] + ("+%d" % (v - a) if v > a else "")
    if os.path.isdir(outdir):
        shutil.rmtree(outdir)
    os.makedirs(outdir)
    shutil.copy(os.path.join(HERE, "spc700.inc"), outdir)
    # gensrc.py counts an operand as a reference to its address even where the map gives its text, and
    # then stops at one inside an instruction (the loader changes its own store): hide those addresses
    def traced(*args):
        found, targets = trace(*args)
        for pc, ins in found.items():
            ins.operands = [(k, 0xFFFF if k == "a" and (pc, i) in mp.opnd else v) for i, (k, v) in enumerate(ins.operands)]
        return found, targets
    gensrc.trace, plain = traced, gensrc.trace
    try:
        labels, locs = gensrc.write(image, mp, outdir)
    finally:
        gensrc.trace = plain
    for (lo, hi, name), (_a, label, limit) in zip(gaps, PIECES):
        with open(os.path.join(outdir, name), "w", encoding="utf-8", newline="\n") as f:
            f.write("; Memory between two pieces of the driver: variables and what the main CPU sends with a song.\n"
                    "; (tools/formats/sound/driver.py: the piece in front must end at $%04X at the latest)\n\n"
                    "%s:\n        .res $%04X-%s\n" % (limit, label, hi, label))
    built = build(outdir)
    if built != rom[off:end]:
        raise SeqError("the source of the driver does not give the bytes of the ROM")
    auto = [n for n in list(labels.values()) + list(locs.values()) if n.startswith(("sub_", "loc_", "data_"))]
    return end - off, sum(1 for a in labels if a not in inside), auto


def build(srcdir):
    """-> the block list as the main CPU sends it."""
    try:
        image, org, syms, _lst = asm.assemble(os.path.join(srcdir, "driver.s"))
    except asm.AsmError as e:
        raise SeqError("sound driver: %s" % e) from None
    ends = [syms[p[1]] for p in PIECES[:-1]] + [org + len(image)]
    for (a, _n, limit), e in zip(PIECES, ends):
        if e > limit:
            raise SeqError("sound driver: the piece at $%04X ends at $%04X, more than $%04X" % (a, e, limit))
    out = b"".join(le16(e - a) + le16(a) + image[a - org:e - org] for (a, _n, _l), e in zip(PIECES, ends))
    return out + le16(0) + le16(syms["Driver_Start"])
