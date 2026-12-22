"""Thin command: add the pointers that a moved ROM shows to be missing, round by round.

The same as `python -m snesdis emu movefix` (the code: tools/snesdis/emu/movefix.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu movefix", sys.argv[1:]))
