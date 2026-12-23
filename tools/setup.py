"""Thin command: fetch and build the pinned assembler and linker.

The same as `python -m snesdis setup` (the code: toolkit/snesdis/toolchain.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("setup", sys.argv[1:]))
