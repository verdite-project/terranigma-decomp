"""Thin command: start states, by the same steps on any ROM.

The same as `python -m snesdis emu mkstate` (the code: toolkit/snesdis/emu/mkstate.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu mkstate", sys.argv[1:]))
