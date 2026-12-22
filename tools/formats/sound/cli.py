"""Terranigma sound data: extract to editable files, rebuild, verify.

    python tools/formats/sound/cli.py extract [--rom baserom.sfc] [--assets assets/sound]
    python tools/formats/sound/cli.py build   [--build-dir build/sound] [--assets assets/sound]
    python tools/formats/sound/cli.py verify  [--build-dir build/sound] [--rom baserom.sfc]
    python tools/formats/sound/cli.py stats   [--rom baserom.sfc]

extract  writes the asset tree (not tracked):
             driver/*.s                the program of the sound CPU
             songs/song_NN.txt         one song each: instruments and sequence
             effects.txt               the sound effects
             samples/NN.wav, NN.blocks one sample each
build    makes the binaries named in db/assets/sound.txt, under <build-dir>/assets/sound/. A missing or
         empty asset tree is extracted first; an existing one is never changed.
verify   extracts into <build-dir>/verify/, builds from that copy and compares each range with the ROM.
stats    counts what the ROM holds.

A song that is longer than its place in the ROM goes into the unused bytes at E3:D000 (range `spare`), and
both tables get its new address. Everything that does not fit or cannot be encoded is an error.
The formats are described in docs/formats/sound.md.
"""
import argparse
import collections
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(ROOT, "tools"))

import driver                    # noqa: E402
import layout as L               # noqa: E402
import pack                      # noqa: E402
import samples as smp            # noqa: E402
import seq                       # noqa: E402
from seq import SeqError         # noqa: E402

FILL = 0xFF


def song_name(n):
    return "song_%02d" % n


def write_text(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------------- ROM -> files
def stream_bytes(rom):
    """The upper halves of the four banks the sample stream runs through."""
    base = L.rom_offset(L.SAMPLES)
    return b"".join(rom[base + 0x10000 * i:base + 0x10000 * i + 0x8000] for i in range(4))


def song_offsets(rom):
    """[(offset of the pack, echo delay of the table)] of all songs."""
    t = L.rom_offset(L.SONG_TABLE)
    return [(L.rom_offset(int.from_bytes(rom[t + 4 * n:t + 4 * n + 3], "little")), rom[t + 4 * n + 3])
            for n in range(L.SONG_COUNT)]


def extract(rom, out):
    brr, _used = smp.split_stream(stream_bytes(rom), L.SAMPLE_COUNT)
    sizes = [len(b) for b in brr]
    os.makedirs(os.path.join(out, "samples"), exist_ok=True)
    for n, b in enumerate(brr):
        smp.write_files(os.path.join(out, "samples", "%02d" % n), b)
    for n, (off, delay) in enumerate(song_offsets(rom)):
        try:
            lines, _end = pack.decode(rom, off, sizes, n, delay)
        except SeqError as e:
            raise SeqError("song %d: %s" % (n, e)) from None
        write_text(os.path.join(out, "songs", song_name(n) + ".txt"), lines)
    lines, _end = pack.decode(rom, L.rom_offset(L.EFFECTS), sizes)
    write_text(os.path.join(out, "effects.txt"), lines)
    driver.extract(rom, os.path.join(out, "driver"))
    return {"songs": L.SONG_COUNT, "effects": L.EFFECT_COUNT, "samples": len(brr)}


# ---------------------------------------------------------------------------------- files -> binaries
def build(assets):
    """-> {base name of the range: bytes}."""
    ranges = L.ranges()
    out = {}
    brr = []
    for n in range(L.SAMPLE_COUNT):
        b, changed = smp.read_files(os.path.join(assets, "samples", "%02d" % n))
        if changed:
            print("sound: sample %d: %d of %d blocks are the nearest BRR can do" % (n, changed, len(b) // 9), file=sys.stderr)
        brr.append(b)
    if os.path.exists(os.path.join(assets, "samples", "%02d.wav" % L.SAMPLE_COUNT)):
        raise SeqError("samples: only the numbers 0-%d are read" % (L.SAMPLE_COUNT - 1))
    sizes = [len(b) for b in brr]
    stream = smp.join_stream(brr)
    names = ["samples_%X" % (0xFA + i) for i in range(4)]
    room = sum(ranges[k][1] for k in names)
    if len(stream) > room:
        raise SeqError("the samples take %d bytes, the ROM has room for %d" % (len(stream), room))
    stream += bytes([FILL]) * (room - len(stream))
    for k in names:
        out[k], stream = stream[:ranges[k][1]], stream[ranges[k][1]:]

    spare_at, spare = ranges["spare"][0], b""
    table, script = bytearray(), bytearray()
    for n in range(L.SONG_COUNT):
        name = song_name(n)
        song = pack.Pack(os.path.join(assets, "songs", name + ".txt"), name + ".txt")
        if song.song != n or song.table_byte is None:
            raise SeqError("%s.txt: want `song %d` and `table_echo_delay`" % (name, n))
        data = song.build(sizes)
        addr, room = ranges[name]
        if len(data) > room:
            if len(spare) + len(data) > ranges["spare"][1]:
                raise SeqError("%s is %d bytes longer than its place, and the %d spare bytes do not hold it" % (
                    name, len(data) - room, ranges["spare"][1] - len(spare)))
            addr, spare = spare_at + len(spare), spare + data
            data = b""
        out[name] = data + bytes([FILL]) * (room - len(data))
        table += L.fast(addr).to_bytes(3, "little") + bytes([song.table_byte])
        script += bytes(L.LOAD_COMMAND) + bytes([n]) + L.packed(addr).to_bytes(3, "little")
    out["spare"] = spare + bytes([FILL]) * (ranges["spare"][1] - len(spare))
    out["song_table"], out["song_script"] = bytes(table), bytes(script)

    fx = pack.Pack(os.path.join(assets, "effects.txt"), "effects.txt")
    data = fx.build(sizes)
    for k in ("effects", "effects_copy"):
        if len(data) > ranges[k][1]:
            raise SeqError("the effects take %d bytes, the ROM has room for %d" % (len(data), ranges[k][1]))
        out[k] = data + bytes([FILL]) * (ranges[k][1] - len(data))
    out["driver"] = driver.build(os.path.join(assets, "driver"))
    if len(out["driver"]) > ranges["driver"][1]:
        raise SeqError("the driver takes %d bytes, the ROM has room for %d" % (len(out["driver"]), ranges["driver"][1]))
    out["driver"] += bytes([FILL]) * (ranges["driver"][1] - len(out["driver"]))
    return out


def ensure_assets(rom_path, assets):
    if os.path.isdir(assets) and os.listdir(assets):
        return
    with open(rom_path, "rb") as f:
        extract(f.read(), assets)


def verify(rom, build_dir):
    tree = os.path.join(build_dir, "verify", "sound")
    if os.path.isdir(tree):
        shutil.rmtree(tree)
    extract(rom, tree)
    built = build(tree)
    ok, total = True, 0
    ranges = L.ranges()
    for name, (addr, size) in ranges.items():
        o = L.rom_offset(addr)
        data = built.get(name)
        if data != rom[o:o + size]:
            print("DIFFERENT: %s at %02X:%04X" % (name, addr >> 16, addr & 0xFFFF))
            ok = False
        total += size
    if set(built) != set(ranges):
        print("DIFFERENT: ranges %s" % sorted(set(built) ^ set(ranges)))
        ok = False
    spare = ranges["spare"][1]
    print("sound: %d ranges, %d bytes (%d of them the unused bytes for longer songs): %s" % (
        len(ranges), total, spare, "all equal to the ROM" if ok else "NOT equal"))
    return ok


# ---------------------------------------------------------------------------------- counts
def stats(rom):
    brr, used = smp.split_stream(stream_bytes(rom), L.SAMPLE_COUNT)
    sizes = [len(b) for b in brr]
    ops, args, songs, seqs = collections.Counter(), collections.defaultdict(set), 0, 0
    first_echo, sample_use = {}, collections.Counter()
    offs = [(o, n) for n, (o, _d) in enumerate(song_offsets(rom))] + [(L.rom_offset(L.EFFECTS), None)]
    for off, n in offs:
        blocks, _dest, lst, end = pack.read_pack(rom, off)
        base, data = blocks[2]
        sample_use.update(lst)
        pack.decode(rom, off, sizes, n, 0)
        start = min(a for a in walk_starts(data, base, n is None))
        for _a, op, vals in seq.items_of(data, base, start, base + len(data)):
            kind = "end" if op == 0 else "length" if op < 0x80 else "note" if op < seq.TIE else "tie" if op == seq.TIE \
                else "rest" if op == seq.REST else "percussion" if op < seq.FIRST_COMMAND else seq.COMMANDS[op][0]
            ops[kind] += 1
            args[kind].add(tuple(vals))
            if op == 0xF7 and n is not None:
                first_echo.setdefault(n, vals[0])
        songs, seqs = songs + (end - off if n is not None else 0), seqs + len(data)
    print("songs            %6d  %7d bytes" % (L.SONG_COUNT, songs))
    print("effects          %6d  %7d bytes, twice in the ROM" % (L.EFFECT_COUNT, end - off))
    print("samples          %6d  %7d bytes (with length words), %d blocks" % (len(brr), used, sum(sizes) // 9))
    print("driver                   %7d bytes" % len(driver.build(os.path.join(ROOT, "build", "sound", "verify", "sound", "driver"))
                                                     if os.path.isdir(os.path.join(ROOT, "build", "sound", "verify", "sound", "driver"))
                                                     else rom[L.rom_offset(L.DRIVER):driver.read_blocks(rom, L.rom_offset(L.DRIVER))[2]]))
    print("sequence bytes   %6s  %7d" % ("", seqs))
    print("samples that no song and no effect uses: %s" % (sorted(set(range(len(brr))) - set(sample_use)) or "none"))
    delays = [d for _o, d in song_offsets(rom)]
    print("songs with an echo_setup: %d; the byte in the table is its delay in %d of them" % (
        len(first_echo), sum(delays[n] == v for n, v in first_echo.items())))
    print("echo filters used: %s" % sorted({v[2] for v in args["echo_setup"]}))
    for k, c in ops.most_common():
        print("  %-18s %6d" % (k, c))
    print("never used: %s" % ", ".join(sorted(name for name, _a in seq.COMMANDS.values() if name not in ops)))


def walk_starts(data, base, effects):
    """Address of the first track of a sequence."""
    if effects:
        n = 1
        while base + 2 * n < min(seq.word(data, 2 * i) for i in range(1, n + 1)):
            n += 1
        return [base + 2 * n]
    a, last = base + 2, 0
    while True:
        v = seq.word(data, a - base)
        a += 2
        if v == 0:
            return [last + 16]
        if v >> 8:
            last = max(last, v)
        else:
            a += 2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["extract", "build", "verify", "stats"])
    ap.add_argument("--rom", default=os.path.join(ROOT, "baserom.sfc"))
    ap.add_argument("--assets", default=os.path.join(os.environ.get("TERRANIGMA_ASSETS") or os.path.join(ROOT, "assets"), "sound"))
    ap.add_argument("--build-dir", default=os.path.join(ROOT, "build", "sound"))
    args = ap.parse_args()
    try:
        if args.command == "build":
            ensure_assets(args.rom, args.assets)
            outdir = os.path.join(args.build_dir, "assets", "sound")
            os.makedirs(outdir, exist_ok=True)
            for name, data in build(args.assets).items():
                with open(os.path.join(outdir, name + ".bin"), "wb") as f:
                    f.write(data)
            return
        with open(args.rom, "rb") as f:
            rom = f.read()
        if args.command == "extract":
            counts = extract(rom, args.assets)
            print("extracted to %s: %s" % (args.assets, ", ".join("%d %s" % (v, k) for k, v in counts.items())))
        elif args.command == "stats":
            stats(rom)
        elif not verify(rom, args.build_dir):
            sys.exit(1)
    except (SeqError, smp.SampleError, OSError, ValueError) as e:
        sys.exit("sound: %s" % e)


if __name__ == "__main__":
    main()
