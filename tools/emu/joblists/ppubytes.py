"""ppubytes.py -- which bytes of the picture memory differ in the jobs whose `ppu` channel differs.

    python tools/emu/joblists/ppubytes.py OUT --b NAME=ROM [--states DIR] [--ids ID,...] [--workers 8] [--known FILE]

OUT is a folder of `jobcmp.py run`. Each job of it whose ppu channel differs on ROM NAME is played on both ROMs up to
its end, and VRAM, CGRAM and OAM are compared at every frame end. Printed is, for each job, every byte that differed in
any frame: memory, address, the number of frames and the first one, and the two values there. --known FILE holds lines
`vram 82D4  # why`: a job in which nothing else differs is `explained`; exit status 1 when a job is not.
"""
import argparse
import concurrent.futures as cf
import glob
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
SIZES = (("vram", 0x10000), ("cgram", 0x200), ("oam", 0x220))


def record(rom, job, state, out):
    from snesdis.emu import jobs, mesen
    kinds = (mesen.MEM_VRAM, mesen.MEM_CGRAM, mesen.MEM_OAM)
    jobs.use_rom(rom)
    m = mesen.Mesen(out + ".home")
    m.load(rom)
    rows = []
    jobs.run_job(m, dict(json.loads(job), state=state),
                 on_frame_extra=lambda m_, f, w: rows.append(np.concatenate([np.frombuffer(bytes(m.view(k)), np.uint8) for k in kinds])))
    np.save(out, np.array(rows))
    m.close()
    sys.stdout.flush()
    os._exit(0)


def play(job, name, rom, states, folder):
    """[frames x bytes of VRAM, CGRAM, OAM] of the job on the original and on `rom`, both named in `states`."""
    arrays = []
    for tag, r in (("base", os.path.join(ROOT, "baserom.sfc")), (name, rom)):
        out = os.path.join(folder, "%s.%s.npy" % (job["id"], tag))
        state = os.path.join(states, tag, os.path.basename(job["state"]))
        subprocess.run([sys.executable, os.path.abspath(__file__), "--record", r, json.dumps(job), state, out], check=True)
        arrays.append(np.load(out))
        os.remove(out)
    return arrays


def place(at):
    """Column of such an array -> (memory, address)"""
    for mem, size in SIZES:
        if at < size:
            return mem, at
        at -= size


def one(job, name, rom, states, folder):
    a, b = play(job, name, rom, states, folder)
    n = min(len(a), len(b))
    diff = a[:n] != b[:n]
    out = []
    for i in np.flatnonzero(diff.any(axis=0)):
        f = int(np.argmax(diff[:, i]))
        out.append((*place(int(i)), int(diff[:, i].sum()), f, int(a[f, i]), int(b[f, i])))
    return job["id"], out


def main():
    if sys.argv[1:2] == ["--record"]:
        return record(*sys.argv[2:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--b", required=True, metavar="NAME=ROM")
    ap.add_argument("--states", default=os.path.join(ROOT, "build", "cmp", "states"))
    ap.add_argument("--ids")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--known")
    a = ap.parse_args()
    name, rom = a.b.split("=", 1)
    known = set()
    if a.known:
        with open(a.known, encoding="utf-8") as f:
            for line in f:
                t = line.split("#")[0].split()
                if t:
                    known.add((t[0], int(t[1], 16)))
    jobs, want = {}, []
    for p in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "*.jsonl")):
        with open(p, encoding="utf-8") as f:
            jobs.update((j["id"], j) for j in map(json.loads, f))
    for p in glob.glob(os.path.join(a.out, "results_*.jsonl")):
        with open(p, encoding="utf-8") as f:
            for r in map(json.loads, f):
                c = r.get(name) or {}
                c = c.get("channels", c)
                if c.get("ppu", [0])[0]:
                    want.append(r["id"])
    want = sorted(set(want) & set(a.ids.split(",")) if a.ids else set(want))
    folder = os.path.join(ROOT, "build", "emu", "ppubytes")
    os.makedirs(folder, exist_ok=True)
    bad = 0
    with cf.ThreadPoolExecutor(max(1, a.workers // 1)) as pool:
        for i, rows in pool.map(lambda i: one(jobs[i], name, os.path.abspath(rom), os.path.abspath(a.states), folder), want):
            new = [r for r in rows if r[:2] not in known]
            bad += bool(new) or not rows
            print("%-12s %s" % (i, "explained" if rows and not new else "NOTHING DIFFERS HERE" if not rows else "%d byte(s)" % len(new)), end="")
            print("".join("  %s %04X %dx from %d: %02X %02X" % r for r in (new or rows)[:6]))
    print("%d job(s), %d not explained" % (len(want), bad))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
