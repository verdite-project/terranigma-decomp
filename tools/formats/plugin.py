"""The codecs of this game for the generic tools (tools/snesdis/codec/registry.py, game.toml [plugins] codecs)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)

from snesdis.codec import registry                 # noqa: E402


class GameCodecs(registry.Codecs):
    names = ("gfx", "maps", "palettes", "scenes", "sprites")
    sources = ("tools/formats", "tools/snesdis/codec")
    whole = ("gfx", "maps", "palettes", "sprites")          # one picture, map, ... per range

    def extract_command(self, codec):
        return [sys.executable, os.path.join(HERE, "cli.py"), "extract", codec]


CODECS = GameCodecs()
