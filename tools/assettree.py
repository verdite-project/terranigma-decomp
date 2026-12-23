"""Thin command: edited assets against a new extraction.

The same as `python -m snesdis assettree` (the code: toolkit/snesdis/build/assettree.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("assettree", sys.argv[1:]))
