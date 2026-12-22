"""Thin command: where a moved ROM reads other bytes than the original.

The same as `python -m snesdis emu strayread` (the code: tools/snesdis/emu/strayread.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu strayread", sys.argv[1:]))
