"""Thin command: a routine, its callers, the uses of an address.

The same as `python -m snesdis show` (the code: toolkit/snesdis/show.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("show", sys.argv[1:]))
