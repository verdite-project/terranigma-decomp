"""firstdiff.py -- the first instruction at which each differing job leaves the original's path, in groups.

    python tools/emu/joblists/firstdiff.py OUT --states DIR --b NAME=ROM [--ids ID,ID...] [--workers 2]

OUT is a folder of jobcmp.py run, DIR the same --states. For every job of OUT that differs on NAME, both ROMs play
it again from its start state and log the instructions around the first differing frame; the logs are matched as
diverge.py does it (moved interrupts, wait loops, pointer carries). A detour of at most 40 instructions after which both
do the same again is passed over and counted. One line per group: number of jobs, the last common instruction,
the instruction behind it in the original, and the nearest load before it whose value differs and is not the same
address moved. Two emulators per worker.
"""
import argparse
import collections
import concurrent.futures
import glob
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from snesdis.emu import diverge as D      # noqa: E402

BEFORE = (4, 14, 45, 100)                 # frames logged before the differing one; more when they are apart at the start
DETOUR = 40
CHANNELS = ("video", "apu", "spc", "ppu")


def record(job, rom, state, start, frames, out):
    """Log the instructions of `frames` frames behind frame `start` of a job (own process: one emulator per process)."""
    from snesdis.emu import jobs, mesen
    job = dict(json.loads(job), state=state)
    job["frames"] = min(job["frames"], start + frames + 1)
    jobs.use_rom(rom)
    m = mesen.Mesen(out + ".home")
    m.load(rom)
    n = [0]

    def on_frame(m_, _f, _w):
        n[0] += 1
        if n[0] == start:
            m.trace_options(D.FORMAT)
            m.trace_start(out)
        if n[0] == start + frames:
            m.trace_stop()
    jobs.run_job(m, job, on_frame_extra=on_frame)
    m.trace_stop()
    m.close()
    os._exit(0)


def meet(pa, pb, x, y, la, lb):
    """(u, v): both streams are together again u and v instructions behind the difference, with the same X and Y."""
    for t in range(1, DETOUR):
        for u in range(t + 1):
            v = t - u
            if x + u + 8 < len(pa) and y + v + 8 < len(pb) and pa[x + u:x + u + 8] == pb[y + v:y + v + 8] \
                    and D._axy(la(x + u + 7))[5:] == D._axy(lb(y + v + 7))[5:]:
                return u, v
    return None


def search(pa, pb, la, lb, entries):
    """-> (index in a, index in b) or None, and the number of detours passed over."""
    i = j = detours = 0
    while True:
        r = D.first(pa[i:], pb[j:], entries, lambda k: la(k + i), lambda k: lb(k + j))
        if r is None:
            return None, detours
        x, y = r[0] + i, r[1] + j
        w = meet(pa, pb, x, y, la, lb) if x >= 2 else None
        if w is None or detours > 400:
            return (x, y), detours
        i, j, detours = x + w[0], y + w[1], detours + 1


def moved(pieces, a, b):
    """The 16-bit value b is a in the moved ROM, whatever the bank."""
    return any(s <= (k << 16 | b) < e and (o + (k << 16 | b) - s) & 0xFFFF == a
               for s, e, o in pieces for k in range(s >> 16, (e - 1 >> 16) + 1))


def wrong_value(pa, pb, x, y, la, lb, pieces):
    for k in range(1, min(x, y, 4000)):
        if pa[x - k] != pb[y - k]:
            break
        op = D._op(la(x - k))
        if op[:3] in ("LDA", "LDX", "LDY", "ADC", "PLA", "PLX", "PLY"):
            reg = "AXY".index(op[2] if op[2] in "AXY" else "A")
            va, vb = (int(re.findall(r"[0-9A-F]{4}", D._axy(s))[reg], 16) for s in (la(x - k + 1), lb(y - k + 1)))
            if va != vb and not moved(pieces, va, vb):
                return "%s %s" % (la(x - k)[:6], op.split(" A:")[0].strip()[:18].strip())
    return ""


def one(job, a, b, states, frame, work):
    """The group a job belongs to."""
    os.makedirs(work, exist_ok=True)
    back = D.Back(b)
    try:
        for n in BEFORE:
            start = max(1, frame - n)
            logs = [os.path.join(work, s + ".txt") for s in "ab"]
            ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "--record", json.dumps(job), rom,
                                    os.path.join(st, os.path.basename(job["state"])), str(start), str(frame - start + 1), log],
                                   stdout=subprocess.DEVNULL) for rom, st, log in zip((a, b), states, logs)]
            if any([p.wait() for p in ps]):
                return "no log"
            la, lb = D.Lines(logs[0]), D.Lines(logs[1])
            pa, pb = D.places(logs[0]), D.places(logs[1], back)
            r, detours = search(pa, pb, la, lb, D.handlers(a))
            if not r or r[0] >= 2 or start == 1:
                break
        if r is None:
            return "the same instructions, other data" if not detours else "short detours only"
        x, y = r
        if x < 2:
            return "apart before the log"
        last = D._op(la(x - 1)).split(" A:")[0].strip()
        v = wrong_value(pa, pb, x, y, la, lb, back.pieces) if last[0] == "B" or last[:5] == "JMP (" else ""
        return "%s %-20s -> %s%s" % (la(x - 1)[:6], last[:20].strip(), la(x)[:6], "   value from " + v if v else "")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    if sys.argv[1:2] == ["--record"]:
        job, rom, state, start, frames, out = sys.argv[2:]
        record(job, rom, state, int(start), int(frames), out)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--states", required=True)
    ap.add_argument("--b", required=True, help="NAME=ROM")
    ap.add_argument("--a", default=os.path.join(ROOT, "baserom.sfc"))
    ap.add_argument("--ids")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    name, rom = a.b.split("=", 1)
    jobs = {}
    for f in glob.glob(os.path.join(ROOT, "tools", "emu", "joblists", "*.jsonl")):
        with open(f, encoding="utf-8") as fh:
            jobs.update((j["id"], j) for j in map(json.loads, fh))
    todo = {}
    for f in glob.glob(os.path.join(a.out, "results_*.jsonl")):
        with open(f, encoding="utf-8") as fh:
            for r in map(json.loads, fh):
                c = r.get(name)
                if c and (not a.ids or r["id"] in a.ids.split(",")):
                    at = [c[k][1] for k in CHANNELS if c[k][0]]
                    if at or c["len_a"] != c["len_b"]:
                        todo[r["id"]] = min(at or [c["frames"]])
    states = [os.path.abspath(os.path.join(a.states, n)) for n in ("base", name)]
    work = os.path.join(ROOT, "build", "emu", "firstdiff_%d" % os.getpid())
    groups = collections.defaultdict(list)
    with concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
        ids = sorted(todo)
        for i, g in zip(ids, ex.map(lambda i: one(jobs[i], os.path.abspath(a.a), os.path.abspath(rom), states, todo[i],
                                                  os.path.join(work, i)), ids)):
            groups[g].append(i)
    shutil.rmtree(work, ignore_errors=True)
    print("%d differing job(s), %d group(s)" % (len(ids), len(groups)))
    for g, v in sorted(groups.items(), key=lambda t: (-len(t[1]), t[0])):
        print("%4d  %s   %s" % (len(v), g, " ".join(v[:4])))


if __name__ == "__main__":
    main()
