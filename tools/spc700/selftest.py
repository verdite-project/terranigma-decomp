"""Thin command: every sound CPU instruction there and back.

The same as `python -m snesdis spc700 selftest` (the code: toolkit/snesdis/spc700/selftest.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("spc700 selftest", sys.argv[1:]))
