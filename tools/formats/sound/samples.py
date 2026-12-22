"""BRR samples <-> WAV.

A sample is edited as a WAV file (16-bit, mono): the values the sound chip decodes, without its
interpolation. What the WAV cannot hold stands beside it in NN.blocks: whether the sample loops, and
for each block of 16 values its shift and filter, as `shift.filter`. Where several nibbles decode to
the same values and the ROM does not have the one the encoder would take, the 16 nibbles follow.

Encoding uses the shift and filter of the text as long as they give exactly the values of the WAV, and
otherwise tries all of them and takes the nearest. An unedited sample gives the bytes of the ROM; there
is no way around the encoder.
"""
import struct
import wave

BLOCK = 9
VALUES = 16


class SampleError(Exception):
    pass


def _signed(n):
    return n - 16 if n > 7 else n


def _predict(filt, p1, p2):
    """p1, p2: the last two values, halved (15 bits)."""
    if filt == 0:
        return 0
    if filt == 1:
        return p1 + (-p1 >> 4)
    if filt == 2:
        return p1 * 2 + (-(p1 * 3) >> 5) - p2 + (p2 >> 4)
    return p1 * 2 + (-(p1 * 13) >> 6) - p2 + (p2 * 3 >> 4)


def _value(n, shift, pred):
    s = (n << shift) >> 1 if shift <= 12 else (-2048 if n < 0 else 0)
    s = max(-32768, min(32767, s + pred)) * 2 & 0xFFFF
    return s - 65536 if s & 0x8000 else s


ORDER = sorted(range(-8, 8), key=lambda n: (abs(n), n < 0))          # among equals: the smallest


def _exact(want, shift, filt, p1, p2, hint=None):
    """The nibbles that decode to exactly these values, or None."""
    out = []
    for k, v in enumerate(want):
        pred = _predict(filt, p1 >> 1, p2 >> 1)
        if hint is not None:
            n = hint[k] if _value(hint[k], shift, pred) == v else None
        else:
            n = next((n for n in ORDER if _value(n, shift, pred) == v), None)
        if n is None:
            return None
        out.append(n)
        p2, p1 = p1, v
    return out


def _nearest(want, p1, p2, first):
    """(shift, filter, nibbles, last two values) with the smallest error."""
    best = None
    for filt in (0,) if first else (0, 1, 2, 3):      # nothing comes before the first block
        for shift in range(13):
            a1, a2, err, nibs = p1, p2, 0, []
            for v in want:
                pred = _predict(filt, a1 >> 1, a2 >> 1)
                guess = ((v >> 1) - pred) * 2 >> shift
                n = min((max(-8, min(7, g)) for g in (guess, guess + 1)), key=lambda g: abs(_value(g, shift, pred) - v))
                got = _value(n, shift, pred)
                err += (got - v) ** 2
                nibs.append(n)
                a2, a1 = a1, got
                if best is not None and err >= best[0]:
                    break
            else:
                best = (err, shift, filt, nibs, a1, a2)
    return best[1:]


def decode(data):
    """BRR -> (values, loops, [(shift, filter, nibbles or None)])."""
    if len(data) % BLOCK or not data:
        raise SampleError("length %d is no multiple of %d" % (len(data), BLOCK))
    pcm, heads, p1, p2 = [], [], 0, 0
    loops = data[-BLOCK] >> 1 & 1
    for i in range(0, len(data), BLOCK):
        h = data[i]
        if h & 1 != (i + BLOCK == len(data)) or h >> 1 & 1 != loops:
            raise SampleError("block %d: end and loop bits are not those of the whole sample" % (i // BLOCK))
        shift, filt = h >> 4, h >> 2 & 3
        nibs = [_signed(b >> s & 15) for b in data[i + 1:i + BLOCK] for s in (4, 0)]
        vals, a1, a2 = [], p1, p2
        for n in nibs:
            v = _value(n, shift, _predict(filt, a1 >> 1, a2 >> 1))
            vals.append(v)
            a2, a1 = a1, v
        heads.append((shift, filt, None if _exact(vals, shift, filt, p1, p2) == nibs else nibs))
        pcm += vals
        p1, p2 = a1, a2
    return pcm, bool(loops), heads


def encode(pcm, loops, heads):
    """-> (BRR, number of blocks that are not exactly the values asked for)."""
    pcm = list(pcm) + [0] * (-len(pcm) % VALUES)
    if not pcm:
        raise SampleError("the sample is empty")
    out, p1, p2, changed = bytearray(), 0, 0, 0
    count = len(pcm) // VALUES
    for b in range(count):
        want = pcm[VALUES * b:VALUES * b + VALUES]
        got = None
        if b < len(heads):
            shift, filt, hint = heads[b]
            got = (hint and _exact(want, shift, filt, p1, p2, hint)) or _exact(want, shift, filt, p1, p2)
        if got:
            p1, p2 = want[-1], want[-2]
        else:
            shift, filt, got, p1, p2 = _nearest(want, p1, p2, b == 0)
            changed += 1
        out.append(shift << 4 | filt << 2 | (2 if loops else 0) | (b == count - 1))
        out += bytes((got[k] & 15) << 4 | got[k + 1] & 15 for k in range(0, VALUES, 2))
    return bytes(out), changed


# ---------------------------------------------------------------------------------- files
def write_files(path, data, rate=32000):
    """path without extension."""
    pcm, loops, heads = decode(data)
    with wave.open(path + ".wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack("<%dh" % len(pcm), *pcm))
    lines = ["loops %s" % ("yes" if loops else "no")]
    row = []
    for shift, filt, nibs in heads:
        row.append("%d.%d%s" % (shift, filt, "" if nibs is None else ":" + "".join("%X" % (n & 15) for n in nibs)))
        if len(row) == 16:
            lines.append(" ".join(row))
            row = []
    if row:
        lines.append(" ".join(row))
    with open(path + ".blocks", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def read_files(path):
    """-> (BRR, changed blocks)."""
    try:
        with wave.open(path + ".wav", "rb") as w:
            if w.getnchannels() != 1 or w.getsampwidth() != 2:
                raise SampleError("%s.wav: want 16-bit mono" % path)
            raw = w.readframes(w.getnframes())
    except wave.Error as e:
        raise SampleError("%s.wav: %s" % (path, e)) from None
    pcm = struct.unpack("<%dh" % (len(raw) // 2), raw)
    with open(path + ".blocks", encoding="utf-8") as f:
        t = f.read().split()
    if t[:1] != ["loops"] or t[1:2] not in (["yes"], ["no"]):
        raise SampleError("%s.blocks: want `loops yes` or `loops no` first" % path)
    heads = []
    for v in t[2:]:
        try:
            head, _, nibs = v.partition(":")
            shift, filt = (int(x) for x in head.split("."))
            if not (0 <= shift < 16 and 0 <= filt < 4 and len(nibs) in (0, VALUES)):
                raise ValueError
            heads.append((shift, filt, [_signed(int(c, 16)) for c in nibs] or None))
        except ValueError:
            raise SampleError("%s.blocks: %r is not shift.filter[:16 nibbles]" % (path, v)) from None
    try:
        return encode(pcm, t[1] == "yes", heads)
    except SampleError as e:
        raise SampleError("%s: %s" % (path, e)) from None


# ---------------------------------------------------------------------------------- the stream in the ROM
def split_stream(data, count):
    """The bytes of the stream (length word + BRR, one after the other) -> ([BRR], bytes used)."""
    out, p = [], 0
    for _ in range(count):
        n = data[p] | data[p + 1] << 8
        out.append(bytes(data[p + 2:p + 2 + n]))
        p += 2 + n
    return out, p


def join_stream(samples):
    return b"".join(len(s).to_bytes(2, "little") + s for s in samples)
