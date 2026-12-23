"""Thin command: find the code from the seeds, with register widths.

The same as `python -m snesdis trace` (the code: toolkit/snesdis/trace/run.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("trace", sys.argv[1:]))
