"""What the generic tools must know about the tables of the menus: where their pointers are.

    pointer_fields(rom)     the pointers of the original
    install()               an edited range gets its pointers from the text file: records can come and go
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)

import menufiles as M               # noqa: E402

BASE = 0xC00000
WHY = {"Menu_PlaceLists": "menu: places of the cursor", "Shop_Records": "shop: list of goods", "Plan_Records": "plan of a dungeon"}


def pointer_fields(rom):
    out = []
    for name, t in M.TABLES.items():
        for at, target, form in t.encode(t.decode(rom))[1]:
            if isinstance(target, tuple):
                target = BASE | t.start + target[1]
            out.append((BASE | t.start + at, target, WHY[name]) + (() if form == "ptr16" else (form,)))
    return out


def edited_fields(start, tree):
    """The list that snesdis.codec.registry.Codecs.edited_fields describes, for the range at `start`."""
    for name, t in M.TABLES.items():
        if t.start == start & 0x3FFFFF:
            return [(at, (BASE | t.start, target[1]) if isinstance(target, tuple) else target, form)
                    for at, target, form in M.encoded(os.path.join(tree, "menus"), name)[1]]
    return None


def install():
    from snesdis.build import modbuild
    old = modbuild.ModPlan.ask_codecs
    if getattr(old, "menus", False):
        return

    def ask_codecs(self, assets_dir):
        old(self, assets_dir)
        for a in self.changed.values():
            if a.man.codec == "menus":
                a.told = edited_fields(a.o, assets_dir)
    ask_codecs.menus = True
    modbuild.ModPlan.ask_codecs = ask_codecs
