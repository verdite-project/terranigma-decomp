"""Thin command: self-test and field coverage of the check of moved ROMs.

The same as `python -m snesdis shiftcheck` (the code: toolkit/snesdis/build/shiftcheck.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("shiftcheck", sys.argv[1:]))
