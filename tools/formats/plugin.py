"""The codecs of this game for the generic tools (game.toml, [plugins] codecs).

A codec is a directory here with a cli.py that knows `extract` and `build`, and a manifest
db/assets/<codec>.txt. Nothing has to be entered in this file for a new one. If the directory has a
hooks.py, its function pointer_fields(rom) gives the 16-bit words the codec writes from labels
(tools/snesdis/codec/registry.py). It can also have text_labels(rom, tree) and install().
"""
import importlib.util
import os
import sys

from snesdis.codec import registry

HERE = os.path.dirname(os.path.abspath(__file__))


def hooks(codec):
    """The hooks.py of a codec as a module, or None."""
    path = os.path.join(HERE, codec, "hooks.py")
    if not os.path.isfile(path):
        return None
    name = "hooks_" + codec
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


class GameCodecs(registry.Codecs):
    names = tuple(sorted(d for d in os.listdir(HERE) if os.path.isfile(os.path.join(HERE, d, "cli.py"))))
    sources = ("tools/formats", "tools/snesdis/codec", "tools/snesdis/spc700")

    def extract_command(self, codec):
        return [sys.executable, os.path.join(HERE, codec, "cli.py"), "extract"]

    def pointer_fields(self, rom):
        return [f for codec in self.names if hasattr(hooks(codec), "pointer_fields") for f in hooks(codec).pointer_fields(rom)]

    def text_labels(self, codec, rom, tree=None):
        mod = hooks(codec)
        return mod.text_labels(rom, tree) if hasattr(mod, "text_labels") else {}


CODECS = GameCodecs()
for _codec in CODECS.names:
    if hasattr(hooks(_codec), "install"):
        hooks(_codec).install()
