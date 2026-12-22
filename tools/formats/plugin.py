"""The codecs of this game for the generic tools (game.toml, [plugins] codecs).

A codec is a directory here with a cli.py that knows `extract` and `build`, and a manifest
db/assets/<codec>.txt. Nothing has to be entered in this file for a new one. If the directory has a
hooks.py, its function pointer_fields(rom) gives the 16-bit words the codec writes from labels
(tools/snesdis/codec/registry.py).
"""
import importlib.util
import os
import sys

from snesdis.codec import registry

HERE = os.path.dirname(os.path.abspath(__file__))


class GameCodecs(registry.Codecs):
    names = tuple(sorted(d for d in os.listdir(HERE) if os.path.isfile(os.path.join(HERE, d, "cli.py"))))
    sources = ("tools/formats", "tools/snesdis/codec", "tools/snesdis/spc700")

    def extract_command(self, codec):
        return [sys.executable, os.path.join(HERE, codec, "cli.py"), "extract"]

    def pointer_fields(self, rom):
        out = []
        for codec in self.names:
            path = os.path.join(HERE, codec, "hooks.py")
            if os.path.isfile(path):
                spec = importlib.util.spec_from_file_location("hooks_" + codec, path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                out += mod.pointer_fields(rom)
        return out


CODECS = GameCodecs()
