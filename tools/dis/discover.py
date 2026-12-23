"""Thin command: propose seeds for code that nothing known reaches.

The same as `python -m snesdis discover` (the code: toolkit/snesdis/trace/discover.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("discover", sys.argv[1:]))
