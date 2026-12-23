"""Thin command: old module names in the documents after that.

The same as `python -m snesdis relayout_text` (the code: toolkit/snesdis/source/relayout_text.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("relayout_text", sys.argv[1:]))
