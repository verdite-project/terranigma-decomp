"""Thin command: play the original: code and pointers it uses that the database does not know.

The same as `python -m snesdis emu audit` (the code: toolkit/snesdis/emu/audit.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu audit", sys.argv[1:]))
