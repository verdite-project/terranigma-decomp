"""Everything that has to stay true (what `make check` runs), with independent parts side by side.

    python tools/check.py [--build-dir build/x] [--jobs N]

Each part is a process of its own with its own log in <build-dir>/check/. The toolkit's unit tests are
split by file. No part is skipped: the exit status is 0 only when every one passed.
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parts(build):
    py = sys.executable
    yield "kit", [py, "tools/kit.py", "verify"]
    yield "trace", [py, "tools/dis/trace.py", "--check"]
    yield "lint", [py, "tools/lint.py"]
    yield "shiftcheck", [py, "tools/dis/shiftcheck.py", "selftest"]
    yield "build", [py, "tools/build.py", "--build-dir", build]
    tests = sorted((ROOT / "tools/snesdis/tests").glob("test*.py"))
    if not tests:
        raise SystemExit("check: no unit test found under tools/snesdis/tests")
    for t in tests:
        yield "unit-" + t.stem, [py, "-m", "unittest", "discover", "-s", "tools/snesdis/tests", "-t", "tools", "-p", t.name]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--build-dir", default="build/default")
    ap.add_argument("--jobs", type=int, default=max(2, min(4, os.cpu_count() or 4)))
    a = ap.parse_args()
    logs = ROOT / a.build_dir / "check"
    logs.mkdir(parents=True, exist_ok=True)

    def run(part):
        name, cmd = part
        start = time.time()
        with open(logs / (name + ".log"), "w", encoding="utf-8") as f:
            code = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode
        return name, code, time.time() - start

    start, failed = time.time(), []
    with ThreadPoolExecutor(a.jobs) as pool:
        for name, code, took in pool.map(run, list(parts(a.build_dir))):
            lines = (logs / (name + ".log")).read_text(encoding="utf-8", errors="replace").strip().splitlines()
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name:24} {took:5.1f}s  {lines[-1][:120] if lines else ''}")
            if code:
                failed.append(name)
                print("     " + "\n     ".join(lines[-15:]))
    print(f"check: {'FAILED: ' + ', '.join(failed) if failed else 'all passed'} ({time.time() - start:.1f}s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
