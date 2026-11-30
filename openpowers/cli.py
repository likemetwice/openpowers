"""openpowers command line."""

import argparse
import shutil
import sys

OPENSPEC_INSTALL = "npm install -g @fission-ai/openspec"


def init(_args):
    path = shutil.which("openspec")
    if path is None:
        print(f"error: openspec not found on PATH (install: {OPENSPEC_INSTALL})", file=sys.stderr)
        return 1
    print(f"ok: openspec {path}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="openpowers")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="check that dependencies are installed")
    args = parser.parse_args(argv)
    return {"init": init}[args.command](args)
