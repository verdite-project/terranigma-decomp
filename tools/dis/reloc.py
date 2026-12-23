"""Thin command: direct page, data bank and pointer operands for a source that can move.

The same as `python -m snesdis reloc` (the code: toolkit/snesdis/model/reloc.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("reloc", sys.argv[1:]))
