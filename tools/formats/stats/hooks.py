"""What the generic tools must know about the numbers of the fights: the table of addresses in front of the monsters.

    pointer_fields(rom)                     its addresses in the ROM
    edited_fields(address, data, tree)      the same in an edited range: records may have become longer or shorter
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)

import stats as S                   # noqa: E402

START = S.RANGES["Monster_Records"][0]


def pointer_fields(rom):
    o = START - S.BASE
    values = [S.u16(rom, o + 2 * i) for i in range(S.MONSTERS)]
    return [(START + 2 * i, START & 0xFF0000 | v, "table of the monsters") for i, v in enumerate(values) if v not in (0, S.PLAYER_RECORD)]


def edited_fields(address, _data, tree):
    if address != START:
        return None if address not in [a for a, _n in S.RANGES.values()] else []
    return [(at, (START, to)) for at, to in S.build(os.path.join(tree, "stats"))[1]]
