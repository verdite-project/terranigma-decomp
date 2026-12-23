"""Thin command: build the moved ROMs, play the sample, say yes or no.

The same as `python -m snesdis emu movedcheck` (the code: toolkit/snesdis/emu/movedcheck.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu movedcheck", sys.argv[1:]))
