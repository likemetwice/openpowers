"""openpowers command line."""

import argparse
import shutil
import sys

# Executables that must be on PATH, with how to install each one.
REQUIRED_COMMANDS = {
    "openspec": "run `npm install -g @fission-ai/openspec`",
    "npx": "install Node.js from https://nodejs.org",
    "python3": "install Python 3 from https://www.python.org",
}


def init(_args):
    missing = 0
    for name, install in REQUIRED_COMMANDS.items():
        path = shutil.which(name)
        if path is None:
            missing += 1
            print(f"error: {name} not found on PATH; {install}", file=sys.stderr)
        else:
            print(f"ok: {name} {path}")
    return 1 if missing else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="openpowers")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="check that dependencies are installed")
    args = parser.parse_args(argv)
    return {"init": init}[args.command](args)
