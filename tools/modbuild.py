"""Thin command: room for growth of every memory area.

The same as `python -m snesdis modbuild` (the code: toolkit/snesdis/build/modbuild.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("modbuild", sys.argv[1:]))
