"""What the generic tools must know about the text: its pointers, and where each text is in an edited tree.

    pointer_fields(rom)         every 16-bit pointer to a text, also the parameters of COP in the scripts
    text_labels(rom, tree)      {number of a text: address}, from the ROM or from an asset tree
    install()                   an edited range takes the places of its pointers from the text files

The last one is needed because a text can be edited in front of and behind a jump or a call: comparing the old
and the new bytes, as the generic build does, cannot tell where such a pointer went.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)

import textfiles as files           # noqa: E402
import textranges as X              # noqa: E402
import textrefs as I                # noqa: E402

BASE = 0xC00000
_books = {}


def book(tree):
    """The text files of the asset tree `tree`, read once."""
    if tree not in _books:
        _books[tree] = files.book(os.path.join(tree, "text"))
    return _books[tree]


def pointer_fields(rom):
    _sections, inv = X.sections(rom)
    out = [(BASE | f, BASE | to, "text: " + (why or "table")) for f, (to, why) in inv.fields.items()]
    for table, n in I.DICTIONARIES.items():
        out += [(BASE | table + 2 * i, BASE | table & 0x3F0000 | I.u16(rom, table + 2 * i), "text: dictionary") for i in range(n)]
    return out


def text_labels(rom, tree=None):
    if tree is None:
        _sections, inv = X.sections(rom)
        starts = list(inv.texts) + list(inv.tables) + list(I.DICTIONARIES) + [I.STAFF]
        return {"%06X" % (BASE | o): BASE | o for o in starts}
    return {lab: BASE | b.start + pos for b in book(tree).blocks.values() for lab, pos in b.labels.items()}


def install():
    from snesdis.build import modbuild
    if getattr(modbuild.ModAsset, "_text_fields", False):
        return
    modbuild.ModAsset._text_fields = True
    generic = modbuild.ModAsset.plan_fields

    def plan_fields(self, plan, errors, warns):
        block = None
        if self.man.codec == "text" and _books:
            books = next(reversed(_books.values()))
            block = books.blocks.get(self.name)
        if block is None:
            return generic(self, plan, errors, warns)
        self.align()
        p = self.p
        goals = [(at, books.blocks[books.home[lab]].start, books.blocks[books.home[lab]].labels[lab]) for at, lab, _w, _b in block.fields]
        goals += [(at, self.o, to) for at, to in block.word_places]
        # each pointer is written under the number of one that was there; a new one borrows a byte that has none
        keys = [x for x in self._field_offs()]
        spare = (x for x in range(self.o, self.e) if x not in p.ptr_fields)
        for at, start, pos in sorted(goals):
            key = keys.pop(0) if keys else next(spare)
            p.ptr_fields.setdefault(key, (2, start + pos, BASE | start + pos))
            if p.region_of(start) is not p.region_of(self.o):
                p.labels[start].exported = True
            self.fields.append((at, key, "tgt", (start, pos, BASE | start + pos)))
    modbuild.ModAsset.plan_fields = plan_fields
