"""The codecs of this game for the generic tools (tools/snesdis/codec/registry.py, game.toml [plugins] codecs).

Graphics, maps, palettes, animations, sprites and load scripts share cli.py in this directory. A codec with a
directory of its own has a cli.py there that knows `extract` and `build`, and can have a hooks.py with
pointer_fields(rom).
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)

from snesdis.codec import registry                 # noqa: E402

SHARED = ("anims", "gfx", "maps", "palettes", "scenes", "sprites")
OWN = tuple(sorted(d for d in os.listdir(HERE) if os.path.isfile(os.path.join(HERE, d, "cli.py"))))


def hooks(codec):
    path = os.path.join(HERE, codec, "hooks.py")
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location("hooks_" + codec, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class GameCodecs(registry.Codecs):
    names = tuple(sorted(SHARED + OWN))
    sources = ("tools/formats", "tools/snesdis/codec", "tools/snesdis/spc700")
    whole = ("anims", "gfx", "maps", "palettes", "sprites")     # one picture, map, ... per range

    def extract_command(self, codec):
        if codec in OWN:
            return [sys.executable, os.path.join(HERE, codec, "cli.py"), "extract"]
        return [sys.executable, os.path.join(HERE, "cli.py"), "extract", codec]

    def pointer_fields(self, rom):
        import anims
        import inventory
        import scene
        out = [(0xC00000 | c.field, scene.view_bank(c.target) << 16 | c.target & 0xFFFF, "load script: " + c.name,
                "ptr24 lin=%02X" % scene.view_bank(c.at))
               for _start, records, _end in scene.ranges(rom) for r in records for c in r.commands if c.field is not None]
        for a in inventory.collect().values():
            if a.kind == "palanims":
                out += [(0xC00000 | o, 0xC00000 | t, "palette animation: steps and colours")
                        for o, t in anims.palette_pointers(rom, a.o, a.end)]
        for codec in OWN:
            mod = hooks(codec)
            if mod is not None:
                out += mod.pointer_fields(rom)
        return out

    def text_labels(self, codec, rom, tree=None):
        """Where the maps and the numbered scripts start in the load scripts: they move when one is edited."""
        if codec != "scenes":
            return {}
        import cli
        import scene
        out, items = {}, cli.Tree().items["scenes"]
        for it in items:
            data = rom[it.start:it.start + it.size] if tree is None else it.encode(os.path.join(tree, codec, it.file))
            for name, pos in scene.fields_and_labels(data, it.start)[1].items():
                out[name] = 0xC00000 | it.start + pos
        return out


CODECS = GameCodecs()

import editscenes                                   # noqa: E402

editscenes.install()
