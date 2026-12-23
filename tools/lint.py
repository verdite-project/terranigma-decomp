"""Thin command: problems in the database.

The same as `python -m snesdis lint` (the code: toolkit/snesdis/lint.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("lint", sys.argv[1:]))
