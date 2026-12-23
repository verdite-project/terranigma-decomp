"""Thin command: cut the source into other files and modules.

The same as `python -m snesdis relayout` (the code: toolkit/snesdis/source/relayout.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("relayout", sys.argv[1:]))
