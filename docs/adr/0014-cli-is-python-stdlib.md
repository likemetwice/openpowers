# The CLI is written in Python 3 with the standard library only

**Status**: accepted

The `openpowers` CLI is a Python 3 program that uses only the standard library (`argparse`, `json`, `subprocess`, `hashlib`, `pathlib`, `re`). `python3` is already a checked dependency (0009), so the CLI adds no runtime dependencies of its own. It shells out to `openspec` and parses its `--json` output; it never starts agents (0003).
