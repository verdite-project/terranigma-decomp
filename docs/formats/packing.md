# Packing

One format packs graphics, maps, sprite frames, screens and recorded input. No dialogue is packed with it.

```
python tools/formats/cli.py verify       # last line: number of packed blocks, bytes packed and unpacked
python tools/formats/cli.py list         # every asset; the second column is the packed size, - for data that is not packed
```

1299 blocks, 2,234,496 bytes in the ROM, 5,694,748 unpacked. All 1299 come out byte for byte from `lz.pack(lz.unpack(block))`;
9 of them need the bytes that lay behind the data in the packer's buffer (see below). No choice of the packer is stored.

## Stream

| Bytes | Meaning |
|---|---|
| 1 | block count, always 0: one block |
| 2 | size of the unpacked data |
| 1 | the first byte, as it is |
| .. | flag bytes with 8 bits each, highest first, mixed with the bytes their codes need: a flag byte stands where its first bit is asked for |

| Bits | Bytes that follow | Meaning |
|---|---|---|
| `1` | b | the byte b |
| `00` n n | d | copy nn + 2 bytes (2 to 5) from 256 - d bytes back |
| `01` | w, high byte first | the distance is 8192 - (w >> 3); the low 3 bits l give the length: l + 2 (3 to 9), or when l = 0 one more byte L follows |
| | L | 0 ends the stream; else the length is L + 1 (up to 256) |

A copy may overlap its own output.

## The packer

- Greedy: at each place it takes the longest match, up to 256 bytes, that starts at most 8192 bytes back. It never waits for a better one at the next place.
- Of matches of the same length it takes the nearest.
- A match of 2 is only used from at most 256 bytes back. Lengths up to 5 from at most 256 bytes back take the short form, everything else the long one.
- **It looks past the end of the data.** A match is searched in the buffer behind the last byte too and cut off afterwards. So the last code can be a nearer or farther copy than the data alone explains.
  Behind the data were zeros, except for 9 streams, where bytes of something else were left; `TAILS` in `tools/formats/inventory.py` gives how many bytes and what they were like.
  An edited asset does not need them.

## Readers

All in bank C6 (runs in 86).

| Address | What it does |
|---|---|
| C6:83BE | unpacks [$66] to $BB:$B9 in RAM. $AF blocks left, $B1 flag bits left, $B2 flag byte, $B3 length, $B5 distance, $B7 size, which it returns |
| C6:84B9 | the same through [$66] to VRAM when $B9 is 0 |
| C6:84E1 | to VRAM in pieces through a ring of 8 KB at 7E:5000. A = 0, 1, 2 picks the DMA mode in the table C6:84AD (both bytes, low byte, high byte); $0800 and $0802 limit what is sent |
| C6:83D4, C6:852A | entries behind the setting up |

The ring is as long as the largest distance, 8192: a packer for this game must not go farther back.
