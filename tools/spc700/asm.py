"""Thin command: assembler for the sound CPU.

The same as `python -m snesdis spc700 asm` (the code: toolkit/snesdis/spc700/asm.py)."""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.abspath(sys.path[0]) != TOOLS:
    sys.path[0] = TOOLS
from snesdis import cli           # noqa: E402

if __name__ == "__main__":
    sys.exit(cli.run("spc700 asm", sys.argv[1:]))
