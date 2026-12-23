"""Thin command: labels nothing refers to: gaps in the relocation, or dead.

The same as `python -m snesdis unrefcheck` (the code: toolkit/snesdis/unrefcheck.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("unrefcheck", sys.argv[1:]))
