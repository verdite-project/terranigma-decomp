"""Thin command: a copy of a ROM with some bytes changed.

The same as `python -m snesdis emu mkpatch` (the code: toolkit/snesdis/emu/mkpatch.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu mkpatch", sys.argv[1:]))
