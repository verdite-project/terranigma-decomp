"""Thin command: jumps with unknown targets, lines for them, and how much code is not traced.

The same as `python -m snesdis dispatch` (the code: toolkit/snesdis/trace/dispatch.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("dispatch", sys.argv[1:]))
