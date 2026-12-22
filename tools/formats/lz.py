"""The packing of Terranigma: unpack a stream, pack bytes as the original packer did.

The format and the packer's rules are described in docs/formats/packing.md. The game's readers are
C6:83BE (to RAM), C6:84B9 and C6:84E1 (to VRAM through a ring of 8 KB at 7E:5000).

    unpack(data, off=0) -> (bytes, number of packed bytes read)
    pack(data, tail=b"") -> packed stream
"""
WINDOW = 8192           # farthest copy source
SHORT_WINDOW = 256      # farthest source of the short form, and of any copy of two bytes
LONGEST = 256           # longest copy
SHORT_LONGEST = 5       # longest copy of the short form


class PackError(ValueError):
    pass


def unpack(data, off=0):
    """Unpack the stream at data[off:]. Raises PackError for bytes that are no stream of one block."""
    p = off
    try:
        if data[p] != 0:
            raise PackError("%d further blocks: not used in this game" % data[p])
        size = data[p + 1] | data[p + 2] << 8
        out = bytearray((data[p + 3],))
        p += 4
        bits, left = 0, 0
        while True:
            if not left:
                bits, left, p = data[p], 8, p + 1
            left -= 1
            if bits >> left & 1:                            # 1: a byte as it is
                out.append(data[p])
                p += 1
                continue
            if not left:
                bits, left, p = data[p], 8, p + 1
            left -= 1
            if bits >> left & 1:                            # 01: far copy
                w = data[p] << 8 | data[p + 1]
                p += 2
                dist, n = WINDOW - (w >> 3), w & 7
                if n:
                    n += 2
                else:
                    n = data[p]
                    p += 1
                    if n == 0:
                        break
                    n += 1
            else:                                           # 00nn: short copy
                n = 2
                for weight in (2, 1):
                    if not left:
                        bits, left, p = data[p], 8, p + 1
                    left -= 1
                    n += weight * (bits >> left & 1)
                dist = SHORT_WINDOW - data[p]
                p += 1
            if dist > len(out):
                raise PackError("copy from %d bytes back at +%d" % (dist, len(out)))
            if dist >= n:
                out += out[-dist:][:n]
            else:
                out += (bytes(out[-dist:]) * (n // dist + 1))[:n]
            if len(out) > size:
                raise PackError("more than the %d bytes of the header" % size)
    except IndexError:
        raise PackError("the stream runs over the end of the data")
    if len(out) != size:
        raise PackError("%d bytes, the header says %d" % (len(out), size))
    return bytes(out), p - off


def longest_match(buf, i):
    """(length, distance) of the longest match for buf[i:], the nearest of equals; (1, 0) for none."""
    low = max(0, i - WINDOW)
    best, dist, end = 2, 0, i + 2
    while best < LONGEST:
        q = buf.rfind(buf[i:i + best + 1], low, end)
        if q < 0:
            break
        k = best + 1
        while k < LONGEST and buf[q + k] == buf[i + k]:
            k += 1
        best, dist = k, i - q
        end = q + best                                      # only older places can be longer
    if dist:
        return best, dist
    q = buf.rfind(buf[i:i + 2], max(0, i - SHORT_WINDOW), i + 1)
    return (2, i - q) if q >= 0 else (1, 0)


def pack(data, tail=b""):
    """Pack 1 to 65535 bytes. `tail`: what lay behind the data in the packer's buffer (see
    docs/formats/packing.md); zeros follow it."""
    n = len(data)
    if not 1 <= n <= 0xFFFF:
        raise PackError("%d bytes: a stream holds 1 to 65535" % n)
    buf = bytes(data) + bytes(tail) + bytes(LONGEST + 1)
    out = bytearray((0, n & 255, n >> 8, data[0]))
    flag, left = 0, 0

    def put(bits):
        nonlocal flag, left
        for b in bits:
            if not left:
                flag, left = len(out), 8
                out.append(0)
            left -= 1
            out[flag] |= b << left

    i = 1
    while i < n:
        k, dist = longest_match(buf, i)
        k = min(k, n - i)
        if k == 1 or (k == 2 and dist > SHORT_WINDOW):
            put((1,))
            out.append(data[i])
            i += 1
            continue
        if k <= SHORT_LONGEST and dist <= SHORT_WINDOW:
            put((0, 0, k - 2 >> 1, k - 2 & 1))
            out.append(SHORT_WINDOW - dist)
        else:
            put((0, 1))
            w = WINDOW - dist << 3 | (k - 2 if k <= 9 else 0)
            out += bytes((w >> 8, w & 255))
            if k > 9:
                out.append(k - 1)
        i += k
    put((0, 1))
    out += b"\0\0\0"
    return bytes(out)
