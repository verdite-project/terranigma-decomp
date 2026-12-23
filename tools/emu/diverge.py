"""Thin command: the first instruction at which a moved ROM leaves the original's path.

The same as `python -m snesdis emu diverge` (the code: toolkit/snesdis/emu/diverge.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu diverge", sys.argv[1:]))
