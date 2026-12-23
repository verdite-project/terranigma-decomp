"""What the generic tools must know about the exits and the actor lists of the maps.

    edited_fields(address, data, tree)      the pointers of an edited range, from the text files: entries can come and go
    install()                               an edited range may change its size: its units say only how the original is read

The pointers of the original are in db/actors/trace.txt and db/tables/trace.txt (tools/game/actors.py, tables.py).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)

import listfiles as F               # noqa: E402
from rom import rom as original     # noqa: E402

BASE = 0xC00000
_trees, _home = {}, {}


def home():
    if not _home:
        _home.update({r.name: r for r in F.ranges(original())})
    return _home


def tree_of(tree):
    if tree not in _trees:
        _trees[tree] = F.Tree(os.path.join(tree, "maplists"), home())
    return _trees[tree]


def edited_fields(start, _data, tree):
    """The list that snesdis.codec.registry.Codecs.edited_fields describes, for the range at `start`."""
    for r in home().values():
        if r.start == start & 0x3FFFFF:
            return [(at, (BASE | r.start, target[1]) if isinstance(target, tuple) else target, form)
                    for at, target, form in tree_of(tree).data(r.name)[1]]
    return None


def install():
    from snesdis.build import modbuild
    old = modbuild.ModPlan.ask_codecs
    if getattr(old, "maplists", False):
        return

    def ask_codecs(self, assets_dir):
        old(self, assets_dir)
        for a in self.changed.values():
            if a.man.codec == "maplists":
                self.p.db.units = [u for u in self.p.db.units if not a.o <= u[0] & 0x3FFFFF < a.e]
    ask_codecs.maplists = True
    modbuild.ModPlan.ask_codecs = ask_codecs
