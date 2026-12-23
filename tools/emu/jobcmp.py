"""Thin command: job lists on the original and on moved ROMs.

The same as `python -m snesdis emu jobcmp` (the code: toolkit/snesdis/emu/jobcmp.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu jobcmp", sys.argv[1:]))
