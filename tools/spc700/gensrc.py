"""Thin command: source of a sound CPU program from a map file.

The same as `python -m snesdis spc700 gensrc` (the code: toolkit/snesdis/spc700/gensrc.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("spc700 gensrc", sys.argv[1:]))
