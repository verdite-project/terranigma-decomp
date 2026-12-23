"""Thin command: listing of a sound CPU program.

The same as `python -m snesdis spc700 disasm` (the code: toolkit/snesdis/spc700/disasm.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("spc700 disasm", sys.argv[1:]))
