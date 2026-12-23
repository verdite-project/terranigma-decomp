"""Thin command: is the harness telling the truth on this machine?.

The same as `python -m snesdis emu selftest` (the code: toolkit/snesdis/emu/selftest.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu selftest", sys.argv[1:]))
