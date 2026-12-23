"""Thin command: generate the source, assemble, link, compare; --shift, --mod, --move.

The same as `python -m snesdis build` (the code: toolkit/snesdis/build/build.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("build", sys.argv[1:]))
