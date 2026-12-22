"""Song packs and the effect pack <-> text files.

A pack is a list of upload blocks (length word, destination word, bytes) with a length of 0 at the end,
then the numbers of the samples to send. Everything in it that follows from something else is calculated
again when it is built, and compared when it is read: the sample directory, the source numbers of the
instruments, the address behind the samples, and the destination of the samples themselves.

    song 5
    memory shared                              below: slots 12 and up, the effects stay loaded
    table_echo_delay 5                         the byte behind the song's address in the song table
    durations 50 101 ...                       8 values, the first digit after a note length
    velocities 25 50 ...                       16 values, the second
    instrument sample=2 loop=0 adsr=15,7,7,0 gain=$B8 tuning=$01A0
    instrument effect_slot=11                  an instrument of the effects, used by the song
    ...
    order: ...                                 the sequence (seq.py)
"""
import re

import layout as L
import seq
from seq import SeqError, word


def le16(v):
    return bytes((v & 0xFF, v >> 8 & 0xFF))


def read_pack(rom, off):
    """-> ([(destination, bytes)], address after them, [sample numbers], offset after the pack)."""
    blocks = []
    while True:
        n, dest = word(rom, off), word(rom, off + 2)
        off += 4
        if n == 0:
            break
        blocks.append((dest, rom[off:off + n]))
        off += n
    n = rom[off]
    return blocks, dest, list(rom[off + 1:off + 1 + n]), off + 1 + n


def places(shared, effects):
    """(first slot, address of the sequence) of a pack."""
    if effects or not shared:
        return 0, L.ARAM_EFFECT_SEQ
    return L.EFFECT_SLOTS, L.ARAM_SONG_SEQ


# ---------------------------------------------------------------------------------- bytes -> text
def decode(rom, off, sizes, song=None, table_byte=None):
    """One pack -> (lines, offset after it). sizes: length of every sample. song None = the effects."""
    blocks, dest, samples, end = read_pack(rom, off)
    if any(n & 0x80 for n in samples):
        raise SeqError("a sample number has bit 7 set: left out by the game, not known to this format")
    shared = blocks[0][0] != L.ARAM_INSTRUMENTS
    first, base = places(shared, song is None)
    want = [L.ARAM_INSTRUMENTS + 6 * first, L.ARAM_LEVELS, base, L.ARAM_DIRECTORY + 4 * first]
    if song is not None:
        want += [L.ARAM_ORDER, L.ARAM_ECHO, L.ARAM_MAP]
    if [d for d, _b in blocks] != want:
        raise SeqError("the blocks go to %s, not to %s" % (["%04X" % d for d, _b in blocks], ["%04X" % d for d in want]))
    inst, levels, data, directory = (b for _d, b in blocks[:4])
    if dest != base + len(data):
        raise SeqError("the samples go to $%04X, not behind the sequence" % dest)
    if not len(inst) // 6 == len(directory) // 4 == len(samples) or len(levels) != L.LEVEL_BYTES:
        raise SeqError("the counts of instruments, directory entries and samples differ")
    rows, at = [], dest
    for i, n in enumerate(samples):
        rec, start, loop = inst[6 * i:6 * i + 6], word(directory, 4 * i), word(directory, 4 * i + 2)
        if start != at or rec[0] != first + i or (loop - start) % 9 or not 0 <= loop - start <= sizes[n]:
            raise SeqError("slot %d does not follow from the list of samples" % (first + i))
        rows.append("instrument sample=%d loop=%d %s gain=$%02X tuning=$%02X%02X" % (
            n, (loop - start) // 9, adsr_text(rec[1], rec[2]), rec[3], rec[4], rec[5]))
        at += sizes[n]
    if song is not None:
        order, echo, table = (b for _d, b in blocks[4:])
        if word(order, 0) != base or word(echo, 0) != at:
            raise SeqError("the words at $10FC and $10FE are not the sequence and the end of the samples")
        out, k = [], 0
        for v in table:
            if v == first + k and k < len(rows):
                out.append(rows[k])
                k += 1
            elif shared and v < L.EFFECT_SLOTS:
                out.append("instrument effect_slot=%d" % v)
            else:
                raise SeqError("instrument map entry %d is out of order" % v)
        if k != len(rows):
            raise SeqError("the instrument map leaves out a slot")
        rows = out
    head = ["effects"] if song is None else ["song %d" % song, "memory %s" % ("shared" if shared else "all"),
                                             "table_echo_delay %d" % table_byte]
    head += ["durations " + " ".join("%d" % v for v in levels[:8]),
             "velocities " + " ".join("%d" % v for v in levels[8:])]
    body = seq.decode_effects(data, base) if song is None else seq.decode_song(data, base)
    return head + rows + [""] + body, end


def adsr_text(a1, a2):
    return "adsr=%s%d,%d,%d,%d" % ("" if a1 & 0x80 else "off,", a1 & 15, a1 >> 4 & 7, a2 >> 5, a2 & 31)


def adsr_bytes(text, fail):
    t = text.split(",")
    on = t[0] != "off"
    try:
        a, d, s, r = (int(v) for v in t[0 if on else 1:])
    except ValueError:
        fail("adsr wants attack 0-15, decay 0-7, sustain level 0-7, sustain rate 0-31")
    if not (0 <= a < 16 and 0 <= d < 8 and 0 <= s < 8 and 0 <= r < 32):
        fail("adsr: a value is out of range")
    return bytes(((0x80 if on else 0) | d << 4 | a, s << 5 | r))


# ---------------------------------------------------------------------------------- text -> bytes
class Pack:
    """One text file, read."""

    def __init__(self, path, name):
        self.name, self.line = name, 0
        self.song = None
        self.effects = False
        self.shared = True
        self.table_byte = None
        self.levels = {}
        self.slots = []                   # (sample, loop, adsr bytes, gain, tuning)
        self.map = []
        body = None
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        for n, raw in enumerate(lines, 1):
            text = raw.split(";")[0].strip()
            self.line = n
            if not text:
                continue
            if text in ("order:", "effects:"):
                body = n - 1
                break
            self._header(text.split())
        if body is None:
            self.fail("no sequence: want a line `order:` or `effects:`")
        if self.effects != (lines[body].split(";")[0].strip() == "effects:"):
            self.fail("a song has an `order:`, the effects file has `effects:`")
        self.body = list(enumerate(lines[body:], body + 1))
        if len(self.levels) != 2:
            self.fail("durations or velocities are missing")

    def fail(self, text):
        raise SeqError("%s:%d: %s" % (self.name, self.line, text))

    def _num(self, text, hi):
        try:
            v = int(text[1:], 16) if text.startswith("$") else int(text)
        except ValueError:
            self.fail("%r is no number" % text)
        if not 0 <= v <= hi:
            self.fail("%d is outside 0..%d" % (v, hi))
        return v

    def _header(self, t):
        if t == ["effects"]:
            self.effects, self.shared = True, False
        elif t[0] == "song" and len(t) == 2:
            self.song = self._num(t[1], 255)
        elif t[0] == "memory" and t[1:] in (["shared"], ["all"]):
            self.shared = t[1] == "shared"
        elif t[0] == "table_echo_delay" and len(t) == 2:
            self.table_byte = self._num(t[1], 15)
        elif t[0] in ("durations", "velocities"):
            if len(t) - 1 != (8 if t[0] == "durations" else 16):
                self.fail("wrong number of values")
            self.levels[t[0]] = bytes(self._num(v, 255) for v in t[1:])
        elif t[0] == "instrument":
            self._instrument(t[1:])
        else:
            self.fail("unknown line %r" % " ".join(t))

    def _instrument(self, t):
        kv = dict(re.match(r"^(\w*)=?(.*)$", v).groups() for v in t)
        first, _base = places(self.shared, self.effects)
        if set(kv) == {"effect_slot"} and self.shared:
            self.map.append(self._num(kv["effect_slot"], L.EFFECT_SLOTS - 1))
            return
        if set(kv) != {"sample", "loop", "adsr", "gain", "tuning"}:
            self.fail("want: instrument sample= loop= adsr= gain= tuning=, or instrument effect_slot=")
        self.map.append(first + len(self.slots))
        self.slots.append((self._num(kv["sample"], 127), self._num(kv["loop"], 7281),
                           adsr_bytes(kv["adsr"], self.fail), self._num(kv["gain"], 255),
                           self._num(kv["tuning"], 0xFFFF)))

    def echo_delays(self):
        """The first parameter of every echo_setup."""
        rows = [raw.split(";")[0].split() for _n, raw in self.body]
        return [self._num(t[1], 15) for t in rows if len(t) > 1 and t[0] == "echo_setup"]

    def build(self, sizes):
        """-> the bytes of the pack. sizes: length of every sample in the tree."""
        first, base = places(self.shared, self.effects)
        data = seq.encode(self.body, base, self.name)
        inst, directory, at = bytearray(), bytearray(), base + len(data)
        end = at
        for i, (n, loop, adsr, gain, tuning) in enumerate(self.slots):
            if n >= len(sizes):
                self.fail("there is no sample %d" % n)
            if 9 * loop > sizes[n]:
                self.fail("the loop of sample %d starts behind its end" % n)
            inst += bytes([first + i]) + adsr + bytes([gain, tuning >> 8, tuning & 0xFF])
            directory += le16(at) + le16(at + 9 * loop)
            at += sizes[n]
        delay = max([self.table_byte or 0] + self.echo_delays())
        if at > L.ARAM_ECHO_END - L.ECHO_STEP * delay:
            self.fail("sequence and samples end at $%05X, and the echo buffer (delay %d) starts at $%04X" % (
                at, delay, L.ARAM_ECHO_END - L.ECHO_STEP * delay))
        if first + len(self.slots) > 40:
            self.fail("more than 40 instrument slots")
        blocks = [(L.ARAM_INSTRUMENTS + 6 * first, bytes(inst)),
                  (L.ARAM_LEVELS, self.levels["durations"] + self.levels["velocities"]),
                  (base, data), (L.ARAM_DIRECTORY + 4 * first, bytes(directory))]
        if not self.effects:
            blocks += [(L.ARAM_ORDER, le16(base)), (L.ARAM_ECHO, le16(at)), (L.ARAM_MAP, bytes(self.map))]
        elif at > L.ARAM_SONG_SEQ:
            self.fail("the effects end at $%04X, the songs start at $%04X" % (at, L.ARAM_SONG_SEQ))
        out = b"".join(le16(len(b)) + le16(d) + b for d, b in blocks if b)
        return out + le16(0) + le16(end) + bytes([len(self.slots)]) + bytes(s[0] for s in self.slots)
