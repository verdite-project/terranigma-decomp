"""Thin command: routines no run reached.

The same as `python -m snesdis emu unexec` (the code: toolkit/snesdis/emu/unexec.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu unexec", sys.argv[1:]))
