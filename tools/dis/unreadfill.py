"""Thin command: the fill runs a padded ROM may use.

The same as `python -m snesdis unreadfill` (the code: toolkit/snesdis/build/unreadfill.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("unreadfill", sys.argv[1:]))
