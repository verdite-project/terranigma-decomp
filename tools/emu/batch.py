"""Thin command: traced jobs, for coverage.

The same as `python -m snesdis emu batch` (the code: toolkit/snesdis/emu/batch.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("emu batch", sys.argv[1:]))
