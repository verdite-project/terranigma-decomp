"""Checks of the sound codec beyond the round trip.

    python tools/formats/sound/selftest.py errors            edits that must be refused, and two that must not
    python tools/formats/sound/selftest.py longer DIR        copies the asset tree to DIR and makes two songs longer

`longer` prepares the end-to-end check (docs/formats/sound.md, "Check of a longer song"). Song 27 is reached through
the load commands of the scene loader and song 28 through the song table, so the two test both tables. Song 27 gets
a new pattern in front of its loop, song 28 one behind its only pattern. The asset tree itself is never changed.
"""
import contextlib
import io
import math
import os
import re
import shutil
import struct
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cli                       # noqa: E402
import samples as smp            # noqa: E402
from seq import SeqError         # noqa: E402

ASSETS = os.environ.get("TERRANIGMA_ASSETS") or os.path.join(cli.ROOT, "assets")
BAR = "    c4 d#4 g4 c5 g4 d#4 c4 r\n"
LONGER = {
    27: ("order:\n    play longer\nloop:\n    play p1\n    repeat forever loop\n    stop\n",
         "x1:\n    percussion 5\n    mastervolume 165\n    tempo 45\n    echo_setup 5 -99 0\n    echo $DE 50 50\n"
         "    instrument 1\n    volume 200\n    l12,7,13\n" + 2 * BAR + "    end\n"
         "x2:\n    instrument 0\n    volume 200\n    l96,7,13 c3 g2\n    end\n"),
    28: ("order:\n    play p1\n    play longer\n    stop\n",
         "x1:\n    instrument 0\n    volume 200\n    l12,7,13\n" + 3 * BAR + "    end\n"
         "x2:\n    instrument 2\n    volume 200\n    l96,7,13 c2 g2 c2\n    end\n"),
}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def longer(out):
    if os.path.exists(out):
        sys.exit("selftest: %s is there already" % out)
    shutil.copytree(ASSETS, out)
    for n, (order, tracks) in LONGER.items():
        path = os.path.join(out, "sound", "songs", cli.song_name(n) + ".txt")
        s = read(path)
        a, b = s.index("order:"), s.index("pattern p1:")
        e = s.index("\n", b) + 1
        write(path, s[:a] + order + "\n" + s[b:e] + "pattern longer: x1 x2 - - - - - -\n" + s[e:] + "\n" + tracks)
    print("songs %s are longer in %s" % (" and ".join("%d" % n for n in LONGER), out))


# ---------------------------------------------------------------------------------- errors
def change(name, pattern, new):
    """An edit of a text file: the first match of the pattern is replaced."""
    def edit(tree):
        path = os.path.join(tree, *name.split("/"))
        s, n = re.subn(pattern, new, read(path), count=1, flags=re.M)
        if not n:
            raise AssertionError("%s: nothing matches %s" % (name, pattern))
        write(path, s)
    return edit


def sound(n, values):
    def edit(tree):
        with wave.open(os.path.join(tree, "samples", "%02d.wav" % n), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(32000)
            w.writeframes(struct.pack("<%dh" % len(values), *values))
    return edit


def errors():
    song = "songs/song_28.txt"
    blocks = len(smp.read_files(os.path.join(ASSETS, "sound", "samples", "13"))[0]) // smp.BLOCK
    sine = [int(9000 * math.sin(i / 9)) for i in range(smp.VALUES * blocks)]
    cases = [
        ("unknown command", change(song, r"^    tempo (\d+)", r"    tempoo \1"), "neither a note nor a command"),
        ("parameter too large", change(song, r"^    tempo \d+", "    tempo 337"), "outside 0..255"),
        ("unknown label", change(song, r"play p1", "play p9"), "no label p9"),
        ("two note lengths", change(song, r"^    end", "    l12\n    l96 r\n    end"), "two note lengths"),
        ("unknown sample", change(song, r"sample=\d+", "sample=99"), "no sample 99"),
        ("song longer than all room", change(song, r"^    end", "    ~\n" * 18000 + "    end"), "longer than its place|echo buffer"),
        ("samples reach the echo buffer", change("songs/song_03.txt", r"echo_setup \d+", "echo_setup 15"), "echo buffer"),
        ("effects reach the songs", change("effects.txt", r"^e1:", "e1:\n    volume 1"), "songs start at"),
        ("driver piece too long", change("driver/tables.s", r"\A", "        .res 100\n"), "more than"),
        ("samples longer than the ROM's room", sound(13, [0] * smp.VALUES * 4000), "room for"),
        ("a sample of other values", sound(13, sine), None),
        ("a comment in the driver", change("driver/main.s", r"\A", "; text\n"), None),
    ]
    bad = 0
    for name, edit, want in cases:
        with tempfile.TemporaryDirectory() as tmp:
            tree = os.path.join(tmp, "sound")
            shutil.copytree(os.path.join(ASSETS, "sound"), tree)
            edit(tree)
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    cli.build(tree)
                got = None
            except (SeqError, smp.SampleError) as e:
                got = str(e)
            ok = got is None if want is None else got is not None and re.search(want, got)
            bad += not ok
            print("%-6s %-36s %s" % ("ok" if ok else "WRONG", name, got or "built"))
    print("sound codec self-test: %d case(s), %d failure(s)" % (len(cases), bad))
    return bad


if __name__ == "__main__":
    if sys.argv[1:] == ["errors"]:
        sys.exit(1 if errors() else 0)
    elif len(sys.argv) == 3 and sys.argv[1] == "longer":
        longer(sys.argv[2])
    else:
        sys.exit(__doc__)
