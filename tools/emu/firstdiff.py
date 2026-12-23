"""Thin command: the first instruction at which each differing job leaves the original's path, in groups.

The same as `python -m snesdis emu firstdiff` (the code: toolkit/snesdis/emu/firstdiff.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu firstdiff", sys.argv[1:]))
