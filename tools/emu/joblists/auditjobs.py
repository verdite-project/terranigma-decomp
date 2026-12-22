"""auditjobs.py -- emu audit over the jobs of a list: addresses that the jobs use and the database does not know.

    python tools/emu/joblists/auditjobs.py LIST.jsonl [--ids ID,ID...|@FILE] [--every N] [--frames N] [--workers 8]
                                           [--moved BUILD_DIR ...] [--all] [--seeds FILE] [--out DIR]

`audit.py` plays an input script. This plays `inputs/start.inp` up to the state `control`, so that the origin of what is
in work RAM is known, and then one job of the list after the other in the same log, each from the state `control` of
DIR of --states (default build/cmp/states/base). The report is that of audit.py. A job that needs another state is left out.
Loading a state fills work RAM behind the back of the log: a cell that then holds the same number as in the job before keeps
that job's origin. So a finding under "in another bank" or "reach another byte" can name an instruction of the job before
($8000 is the start of several tables; C0:805A and C6:80A5 use what the state had in $049E and on the stack). Play the one
job with --ids before believing it.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from snesdis.emu import audit as A      # noqa: E402


def record(rom, listing, state, config, out):
    from snesdis.emu import inputs as inp
    from snesdis.emu import jobs, mesen
    with open(listing, encoding="utf-8") as f:
        todo = [json.loads(line) for line in f]
    pipe = r"\\.\pipe\%saudit_%d" % (A.P.name, os.getpid())
    p = subprocess.Popen([A.program(), config, out, pipe], stdout=subprocess.PIPE, text=True)
    m = None
    try:
        if p.stdout.readline().strip() != "ready":
            raise SystemExit("origins did not start")
        with open(os.path.join(ROOT, "inputs", "start.inp"), encoding="utf-8") as f:
            text = f.read().split("save control")[0]
        with open(out + ".inp", "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        src = inp.InputSource.from_file(out + ".inp")
        ctx = type("Ctx", (), {})()
        jobs.use_rom(rom)
        m = mesen.Mesen(out + ".home")
        m.load(rom)
        ctx.m, ctx.frame, ctx.rom = m, 0, rom
        m.set_input(inp.mask_to_names(src.next(ctx)[0] or 0))

        def on_frame(_m, _f):
            ctx.frame += 1
            m.set_input(inp.mask_to_names(src.next(ctx)[0] or 0))
        m.trace_options(A.FORMAT)
        m.dll.StartLogTraceToFile(pipe.encode("ascii"))
        m._trace_on = True
        m.run(on_frame, src.total_frames())
        for job in todo:
            r = jobs.run_job(m, dict(job, state=state))
            if r["fired"] is None or r.get("crash"):
                print("%s: %s" % (job["id"], r.get("crash") or "its action was not started"), flush=True)
        m.trace_stop()
        if p.wait(600):
            raise SystemExit("origins failed")
    finally:
        if m is not None:
            m.close()
        if p.poll() is None:
            p.kill()                                # our own child
    shutil.rmtree(out + ".home", ignore_errors=True)


def main():
    if sys.argv[1:2] == ["--record"]:
        return record(*sys.argv[2:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("list")
    ap.add_argument("--ids")
    ap.add_argument("--every", type=int, default=1, help="only every N-th job")
    ap.add_argument("--frames", type=int, help="frames of each job (default: as in the list)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--moved", action="append", default=[], metavar="BUILD_DIR")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--seeds")
    ap.add_argument("--states", default=os.path.join(ROOT, "build", "cmp", "states", "base"))
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "emu", "auditjobs"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with open(a.list, encoding="utf-8") as f:
        jobs = [j for j in map(json.loads, f) if os.path.basename(j.get("state", "")) == "control.mss"]
    if a.ids:
        want = set(open(a.ids[1:], encoding="utf-8").read().split() if a.ids[0] == "@" else a.ids.split(","))
        jobs = [j for j in jobs if j["id"] in want]
    jobs = [dict(j, frames=min(j["frames"], a.frames or j["frames"])) for j in jobs[::a.every]]
    with open(A.ROM, "rb") as f:
        rom = f.read()
    known = A.Known()
    A.program()
    config = os.path.join(a.out, "config.bin")
    A.write_config(config, rom, known.bytes, [A.load_build(d) for d in a.moved])
    n = min(a.workers, len(jobs))
    ps, outs = [], []
    for i in range(n):
        outs.append(os.path.join(a.out, "%d.tsv" % i))
        with open(outs[i] + ".jobs", "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(j) + "\n" for j in jobs[i::n])
        ps.append(subprocess.Popen([sys.executable, os.path.abspath(__file__), "--record", os.path.abspath(A.ROM), outs[i] + ".jobs",
                                    os.path.join(a.states, "control.mss"), config, outs[i]]))
    if any([p.wait() for p in ps]):
        raise SystemExit(2)
    head, ran, finds, held = A.merge([A.read_result(o) for o in outs])
    seeds = []
    lines, bad = A.report(head, ran, finds, known, rom, [A.moved_by(d) for d in a.moved], False, a.all, A.accepted(), seeds)
    if a.seeds:
        with open(a.seeds, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(s + "\n" for s in seeds)
    print("%d jobs, %d instructions followed, %d places in the ROM; loads from work RAM that did not agree: %d of %d" % (
        len(jobs), head["rows"], len(ran), head["mismatch"], head["loads"]))
    if head["full"]:
        print("WARNING: the list of findings overflowed; fix what is listed and run it again")
    print("\n".join(lines))
    print("\nAUDIT: %d finding(s)" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
