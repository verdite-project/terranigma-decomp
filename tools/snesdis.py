"""The package `snesdis` for everything in tools/: it lies in toolkit/, a git submodule with
https://github.com/verdite-project/snesdis at a fixed commit.

`python tools/snesdis.py` lists its commands. For work on the toolkit itself, SNESDIS_TOOLKIT=<folder of
a checkout> takes the package from there instead."""
import os
import sys

GAME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = os.path.abspath(os.environ.get("SNESDIS_TOOLKIT") or os.path.join(GAME, "toolkit"))
if not os.path.isfile(os.path.join(TOOLKIT, "snesdis", "cli.py")):
    if os.environ.get("SNESDIS_TOOLKIT"):
        raise SystemExit("SNESDIS_TOOLKIT: no checkout of the toolkit in %s" % TOOLKIT)
    if not os.path.exists(os.path.join(GAME, ".git")):
        raise SystemExit("toolkit/ is empty: a downloaded ZIP does not hold it. Use: git clone --recursive")
    raise SystemExit("toolkit/ is empty. Run: git submodule update --init")
os.environ["SNESDIS_GAME"] = GAME
__path__ = [os.path.join(TOOLKIT, "snesdis")]

if __name__ == "__main__":
    from snesdis import cli
    sys.exit(cli.main(sys.argv[1:]))
