"""The font: 16 x 16 pixels a letter, two bits a pixel, as one PNG of 16 letters a row.

A letter is four tiles: upper left, upper right, lower left, lower right. The engine puts letters 12 pixels
apart, always; so there is no table of widths, and the four columns on the right belong to the next letter.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.normpath(os.path.join(HERE, "..", "..")))

from snesdis.codec import png           # noqa: E402

from textstream import TextError            # noqa: E402

GLYPH = 64
ACROSS = 16
PALETTE = [(24, 32, 96), (120, 120, 136), (184, 184, 200), (255, 255, 255)]


def places(n):
    """(byte, x, y) of the rows of all tiles: the two bit planes stand at byte and byte + 1."""
    for g in range(n):
        for t in range(4):
            for y in range(8):
                yield g * GLYPH + t * 16 + y * 2, g % ACROSS * 16 + (t & 1) * 8, g // ACROSS * 16 + (t >> 1) * 8 + y


def size(n):
    return min(n, ACROSS) * 16, (n + ACROSS - 1) // ACROSS * 16


def to_png(data, path):
    n = len(data) // GLYPH
    w, h = size(n)
    pixels = bytearray(w * h)
    for o, x, y in places(n):
        for i in range(8):
            pixels[y * w + x + i] = data[o] >> (7 - i) & 1 | (data[o + 1] >> (7 - i) & 1) << 1
    png.write(path, w, h, bytes(pixels), PALETTE)


def from_png(path, length):
    n = length // GLYPH
    w, h = size(n)
    try:
        got_w, got_h, pixels, _palette, _text = png.read(path)
    except ValueError as e:
        raise TextError("%s: %s" % (os.path.basename(path), e)) from None
    if (got_w, got_h) != (w, h):
        raise TextError("%s: want %d x %d pixels" % (os.path.basename(path), w, h))
    if max(pixels) > 3:
        raise TextError("%s: only the colours 0 to 3" % os.path.basename(path))
    out = bytearray(length)
    for o, x, y in places(n):
        for i in range(8):
            v = pixels[y * w + x + i]
            out[o] |= (v & 1) << (7 - i)
            out[o + 1] |= (v >> 1) << (7 - i)
    return bytes(out)
