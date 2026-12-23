"""verdict.py -- is a job that differs on a moved ROM only shifted in time, or does it do something else?

    python tools/emu/joblists/verdict.py OUT... [--b NAME=ROM ...] [--known FILE] [--apart ADDR,...] [--states DIR] [--ids ID,ID...]
                                         [--explained FILE] [--tail 30] [--list]
    python tools/emu/joblists/verdict.py --moved DIR [--jobs LIST] [--layout NAME=SPEC ...] [--workers N] [--known FILE] [--apart ADDR,...]
                                         [--explained FILE] [--tail 30] [--list]

OUT is a folder of `jobcmp.py run` (several: parts of one check). With --moved, movedcheck.py first builds the moved
ROMs `rot` and `pad` in DIR, or those of --layout (a name and a --shift of tools/build.py), and plays LIST on them (default: the
profile's sample); every job must have a result.

Moved code takes another number of cycles, so an interrupt meets it at another instruction, a transfer starts a frame
later and the sound CPU sees a command earlier. `jobcmp.py` compares frame by frame and calls all that a difference. Here each job gets one of three verdicts per ROM:

    identical   jobcmp.py found no difference in any channel
    shifted     the ROM does the same things in the same order, some of them in another frame:
                  video   the same pictures in the same order (a picture that stays counts once)
                  map     the same places in the same order
                  apu     the running hash of all writes to $2140-$2143 is the same again at an equal number of writes,
                          at most --tail frames before the end. The hash can only be equal when every write before it
                          was the same, so this says that the whole stream is the same
                  ppu     VRAM, CGRAM and OAM are the same again at a frame at most --tail frames before the end
                At the end one ROM may be ahead by at most --tail frames (default 30).
    different   anything else, with the reason. Only these count: exit status 1 when there is one

The sound CPU's RAM and the values it reads (spc, spcio) are not judged: it runs on its own clock, and what the game
tells it is the apu channel. The jobs in which only they differ are `shifted`.

--known FILE names bytes of picture memory whose difference is explained (the form of ppubytes.py: `vram 82D4  # why`).
A job that is `different` by its ppu channel is then played once more on both ROMs (this needs --b and --states), and that reason
goes when the rest of the picture memory is the same again.

--apart C5:FB8A[,...] names instructions of the original that write the sound ports once a frame, in an interrupt. When
a loop waits for the sound CPU and ends a frame earlier, such a write comes at another place among the others, and the
hash is never the same again. A job that is `different` by its apu channel is played once more on both ROMs, and that
reason goes when all writes of other instructions are the same in the same order (less what falls in the last --tail
frames), and so are the values other than 0 that these instructions write. This needs --b and --states as well.

--explained FILE holds lines `JOB ROM CHANNELS  # cause`: a job that would be `different` in no other channels than
these is printed as `explained` and does not count. A line is written when the cause was read
in the code. --list prints every job that is not identical.
"""
import argparse
import collections
import concurrent.futures as cf
import glob
import json
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import ppubytes                     # noqa: E402
from snesdis.emu import jobcmp      # noqa: E402
from snesdis.emu.env import P       # noqa: E402

COLS = dict(jobcmp.CHANNELS)
VERDICTS = ("identical", "shifted", "explained", "different")


def runs(x):
    """The values of a column in their order, one for a value that stays."""
    return x[np.r_[True, x[1:] != x[:-1]]] if len(x) else x


def same_order(a, b, tail):
    """None when both columns hold the same values in the same order, else the frame of a where they part.
    One may end before the other: the values it lacks must lie in the last `tail` frames of the other."""
    ra, rb = runs(a), runs(b)
    n = min(len(ra), len(rb))
    bad = np.flatnonzero(ra[:n] != rb[:n])
    if len(bad):
        starts = np.flatnonzero(np.r_[True, a[1:] != a[:-1]])
        return int(starts[bad[0]]) + 1
    longer = a if len(ra) > n else b
    starts = np.flatnonzero(np.r_[True, longer[1:] != longer[:-1]])
    return None if len(starts) == n or starts[n] >= len(longer) - tail else int(starts[n]) + 1


def last_equal(a, b, tail):
    """None when a row of the last `tail` frames of a is also one of the last `tail` frames of b, else the last frame
    in which both were the same (0: never)."""
    ends = [{tuple(r) for r in x[-tail:].tolist()} for x in (a, b)]
    if ends[0] & ends[1]:
        return None
    n = min(len(a), len(b))
    eq = np.flatnonzero((a[:n] == b[:n]).all(1))
    return int(eq[-1]) + 1 if len(eq) else 0


def judge(a, b, tail):
    """The reasons why b is not a only shifted: [(channel, words)]"""
    out = []
    for ch in ("video", "map"):
        f = same_order(a[:, COLS[ch][0]], b[:, COLS[ch][0]], tail)
        if f is not None:
            out.append((ch, "%s: another order from frame %d on" % (ch, f)))
    for ch in ("apu", "ppu"):
        f = last_equal(a[:, list(COLS[ch])], b[:, list(COLS[ch])], tail)
        if f is not None:
            out.append((ch, "%s: not equal again after frame %d of %d" % (ch, f, len(a))))
    return out


PORT_LUA = """
local out = assert(io.open(OUT_PATH, "w"))
local frame = 0
emu.addMemoryCallback(function(address, value)
  local lo = address & 0xFFFF
  if lo >= 0x2140 and lo <= 0x217F and (address & 0x400000) == 0 then
    local s = emu.getState()
    out:write(string.format("%d %x %d %d\\n", frame, s["cpu.k"] << 16 | s["cpu.pc"], lo & 3, value))
  end
end, emu.callbackType.write, 0x000000, 0xBFFFFF)
emu.addEventCallback(function() frame = frame + 1 end, emu.eventType.endFrame)
emu.addEventCallback(function() out:close() end, emu.eventType.scriptEnded)
"""


def record_ports(rom, job, state, out):
    """(own process) Play a job and log every write to the sound ports: frame, K:PC behind the instruction, port, value"""
    from snesdis.emu import jobs, mesen
    jobs.use_rom(rom)
    job = dict(json.loads(job), state=state)
    m = mesen.Mesen(out + ".home")
    m.set_port2(job.get("port2", "none"))
    m.load(rom)
    sid = m.load_script("ports", "OUT_PATH = %r\n" % out.replace("\\", "/") + PORT_LUA)
    jobs.run_job(m, job)
    m.remove_script(sid)
    m.close()
    sys.stdout.flush()
    os._exit(0)


def port_writes(job, name, rom, states, folder, apart):
    """For the original and `rom`: ([(frame, port, value)] of all other instructions, the same of those in apart)"""
    import subprocess
    from snesdis.emu.diverge import Back
    both = []
    for tag, r, back in (("base", jobcmp.ROM, lambda o: o), (name, rom, Back(rom))):
        out = os.path.join(folder, "%s.%s.ports" % (job["id"], tag))
        subprocess.run([sys.executable, os.path.abspath(__file__), "--record-ports", r, json.dumps(job),
                        os.path.join(states, tag, os.path.basename(job["state"])), out], check=True)
        rows = ([], [])
        with open(out, encoding="utf-8") as f:
            for frame, pc, port, value in (line.split() for line in f):
                at = back(int(pc, 16) - 3 & 0x3FFFFF)           # STA of a 16-bit address
                rows[at in apart].append((int(frame), int(port), int(value)))
        both.append((rows, max((r[0] for x in rows for r in x), default=0)))
    return both


def ports_reason(job, name, rom, states, folder, apart, tail):
    """"" when only the place of the writes of `apart` differs, else words"""
    (a, end_a), (b, end_b) = port_writes(job, name, rom, states, folder, apart)
    for what, x, y in (("writes of other instructions", a[0], b[0]),
                       ("values of the interrupt", [r for r in a[1] if r[2]], [r for r in b[1] if r[2]])):
        n = min(len(x), len(y))
        k = next((i for i in range(n) if x[i][1:] != y[i][1:]), None)
        if k is not None:
            return "%s: number %d differs, in frame %d" % (what, k, x[k][0] + 1)
        if x[n:] and x[n][0] < end_a - tail or y[n:] and y[n][0] < end_b - tail:
            return "%s: %d and %d" % (what, len(x), len(y))
    return ""


def memory_reason(job, name, rom, states, folder, known, tail):
    """"" when the picture memory is the same again apart from the known bytes, else words"""
    a, b = ppubytes.play(job, name, rom, states, folder)
    for at in range(a.shape[1]):
        if "%s %04X" % ppubytes.place(at) in known:
            a[:, at] = b[:, at] = 0
    fewest = min((np.flatnonzero(x != y) for x in a[-tail:] for y in b[-tail:]), key=len)
    return " ".join("%s %04X" % ppubytes.place(int(i)) for i in fewest[:8]) + (" and %d more" % (len(fewest) - 8) if len(fewest) > 8 else "")


def replay(found, name, rom, states, channel, reason, *args):
    """Play the jobs again that have `channel` among their reasons; take the reason away where reason(job, ...) is ""."""
    jobs = {j["id"]: j for f in sorted(glob.glob(os.path.join(HERE, "*.jsonl"))) for j in jobcmp.load_list(f)}
    todo = [i for i, (_v, r) in sorted(found.items()) if channel in [ch for ch, _w in r]]
    folder = os.path.join(ROOT, "build", "emu", "verdict-%d" % os.getpid())
    os.makedirs(folder)
    try:
        with cf.ThreadPoolExecutor(6) as ex:            # one emulator each
            for i, w in zip(todo, ex.map(lambda i: reason(jobs[i], name, os.path.abspath(rom), os.path.abspath(states), folder, *args), todo)):
                rest = [x for x in found[i][1] if x[0] != channel] + ([(channel, "%s: %s" % (channel, w))] if w else [])
                found[i] = ("different" if rest else "shifted", rest)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def moved(folder, jobs, workers, layouts):
    """movedcheck.py on a list -> (its exit status, folders of results, {ROM name: ROM})"""
    import subprocess
    cmd = [sys.executable, os.path.join(ROOT, "tools", "emu", "movedcheck.py"), folder] + (["--list", jobs] if jobs else ["--sample"]) + \
        (["--workers", str(workers)] if workers else []) + [x for l in layouts for x in ("--layout", l)]
    outs = []
    with subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace") as p:
        for line in p.stdout:
            if line.startswith("results: "):
                outs.append(line[9:].strip())
            if not any(w in line for w in ("[EXPECTED", " differ: ", "no recorded results", "NOT OK,")):     # the verdict is given here
                print(line, end="", flush=True)
    return p.returncode, outs, {n: os.path.join(folder, n, P.output("sfc")) for n in ([l.split("=", 1)[0] for l in layouts] or ["rot", "pad"])}


def main():
    if sys.argv[1:2] == ["--record-ports"]:
        return record_ports(*sys.argv[2:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="*")
    ap.add_argument("--moved", metavar="DIR")
    ap.add_argument("--jobs", metavar="LIST")
    ap.add_argument("--layout", action="append", default=[], metavar="NAME=SPEC")
    ap.add_argument("--workers", type=int)
    ap.add_argument("--b", action="append", default=[], metavar="NAME=ROM", help="only these ROMs (default: all of OUT)")
    ap.add_argument("--known")
    ap.add_argument("--apart", default="")
    ap.add_argument("--explained")
    ap.add_argument("--states", default=os.path.join(ROOT, "build", "cmp", "states"))
    ap.add_argument("--ids")
    ap.add_argument("--tail", type=int, default=30)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if bool(a.out) == bool(a.moved):
        ap.error("either folders of results or --moved DIR")
    roms = jobcmp.parse_b(a.b)
    expected = set()
    if a.moved:
        rc, a.out, roms = moved(os.path.abspath(a.moved), a.jobs, a.workers, a.layout)
        if not a.out:                                   # passed before, or not even played
            return rc
        a.states = os.path.join(a.moved, "states")
        expected = {j["id"] for j in jobcmp.load_list(os.path.abspath(a.jobs) if a.jobs else P.at(*P.sample.split("/")))}
    want = jobcmp.want_ids(a.ids) if a.ids else None
    known = set()
    if (a.known or a.apart) and not roms:
        ap.error("--known and --apart need --b NAME=ROM")
    if a.known:
        with open(a.known, encoding="utf-8") as f:
            known = {" ".join(line.split("#")[0].split()) for line in f} - {""}

    found = collections.defaultdict(dict)               # ROM name -> job id -> (verdict, reasons)
    failed = []
    for out in a.out:
        recs = jobcmp.results(out)
        for i, (good, errors) in recs.items():
            if want is not None and i not in want:
                continue
            if not good:
                failed.append("%s: %s" % (i, "no result"))
            for x in good:
                for name in [n for n in x if isinstance(x[n], dict) and "spcio" in x[n] and (not roms or n in roms)]:
                    c = x[name]
                    for rom, r in (("the original", x["a"]), (name, c["b"])):
                        if r.get("unmet"):
                            failed.append("%s on %s: %s" % (i, rom, "; ".join(r["unmet"])))
                    if not jobcmp.differs(c):
                        found[name][i] = ("identical", [])
                        continue
                    r = judge(np.load(os.path.join(out, "base", i + ".npy")), np.load(os.path.join(out, name, i + ".npy")), a.tail)
                    found[name][i] = ("different" if r else "shifted", r)
    apart = {int(x.replace(":", ""), 16) & 0x3FFFFF for x in a.apart.split(",") if x}
    for name, rom in roms.items():
        if apart:
            replay(found[name], name, rom, a.states, "apu", ports_reason, apart, a.tail)
        if known:
            replay(found[name], name, rom, a.states, "ppu", memory_reason, known, a.tail)
    if a.explained:
        with open(a.explained, encoding="utf-8") as f:
            for t in (line.split("#")[0].split() for line in f):
                v, r = found.get(t[1], {}).get(t[0], ("", [])) if t else ("", [])
                if v == "different" and {ch for ch, _w in r} <= set(t[2].split(",")):
                    found[t[1]][t[0]] = ("explained", r)
    bad = 0
    for name in sorted(found):
        n = collections.Counter(v for v, _r in found[name].values())
        print("%-6s %d job(s): %s" % (name, len(found[name]), ", ".join("%d %s" % (n[v], v) for v in VERDICTS if n[v] or v != "explained")))
        for i, (v, r) in sorted(found[name].items()):
            if v in ("different", "explained") or a.list and v == "shifted":
                print("    %-9s %-12s %s" % (v, i, "; ".join(w for _ch, w in r)))
        bad += n["different"]
    failed += ["%s on %s: not played" % (i, name) for name in roms for i in sorted(expected - set(found[name]))]
    for x in failed:
        print("FAILED " + x)
    return 1 if bad or failed or not found else 0


if __name__ == "__main__":
    sys.exit(main())
