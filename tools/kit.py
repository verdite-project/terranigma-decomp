"""Thin command: the copy of this package in a game: verify, sync.

The same as `python -m snesdis kit` (the code: tools/snesdis/kit/vendor.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("kit", sys.argv[1:]))
