"""What the generic tools must know about the tables by map number: where their pointers are.

    pointer_fields(rom)                     the pointers of the original
    edited_fields(address, data, tree)      the pointers of an edited range, from the text file: records can come and go
    install()                               such a range has no other pointers and may change its size
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)

import mapfiles as M                # noqa: E402
from rom import rom as original     # noqa: E402

BASE = 0xC00000
WHY = {"Screen_Settings": "settings of the screen", "Map_Chests": "chests of a map", "World_Routes": "route of the ship"}


def pointer_fields(rom):
    out = []
    for name, t in M.TABLES.items():
        for at, target, form in t.encode(t.decode(rom))[1]:
            if isinstance(target, tuple):
                target = BASE | t.start + target[1]
            out.append((BASE | t.start + at, target, WHY[name]) + (() if form == "ptr16" else (form,)))
    return out


def edited_fields(start, _data, tree):
    """The list that snesdis.codec.registry.Codecs.edited_fields describes, for the range at `start`."""
    for name, t in M.TABLES.items():
        if t.start == start & 0x3FFFFF:
            return [(at, (BASE | t.start, target[1]) if isinstance(target, tuple) else target, form)
                    for at, target, form in M.encoded(os.path.join(tree, "mapdata"), name)[1]]
    return None


def only_told(prog, asset, rom):
    """In an edited range of this codec only its own pointers count, and units inside it, which say that a table cannot grow,
    do not: every reader goes to the end mark or through the pointers, and all of these are known."""
    own = {at & 0x3FFFFF for at, *_rest in pointer_fields(rom)}
    for x in [x for x in prog.ptr_fields if asset.o <= x < asset.e and x not in own]:
        del prog.ptr_fields[x]
    prog.ptr_field_offs = sorted(prog.ptr_fields)
    prog.db.units = [u for u in prog.db.units if not asset.o <= u[0] & 0x3FFFFF < asset.e]


def install():
    from snesdis.build import modbuild
    old = modbuild.ModPlan.ask_codecs
    if getattr(old, "mapdata", False):
        return

    def ask_codecs(self, assets_dir):
        old(self, assets_dir)
        for a in self.changed.values():
            if a.man.codec == "mapdata":
                only_told(self.p, a, original())
    ask_codecs.mapdata = True
    modbuild.ModPlan.ask_codecs = ask_codecs
