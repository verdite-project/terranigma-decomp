"""Thin command: docs/layout.md.

The same as `python -m snesdis layoutdoc` (the code: toolkit/snesdis/source/layoutdoc.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("layoutdoc", sys.argv[1:]))
