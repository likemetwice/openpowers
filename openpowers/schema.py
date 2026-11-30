"""Generate the project-local `openpowers` OpenSpec schema from the installed `spec-driven` one."""

import json
import re
import subprocess
from pathlib import Path

SOURCE = "spec-driven"
NAME = "openpowers"


class SchemaError(Exception):
    """The schema could not be generated."""


def remove_artifact(text, artifact_id):
    """Remove one `- id: <artifact_id>` entry from the `artifacts:` list."""
    lines = text.splitlines(keepends=True)
    start = _find(lines, rf"  - id: {re.escape(artifact_id)}\s*$", f"artifact {artifact_id!r}")
    end = _next(lines, start, r"  - id: |\S")
    return "".join(lines[:start] + lines[end:])


def remove_top_level(text, key):
    """Remove one top-level `<key>:` block."""
    lines = text.splitlines(keepends=True)
    start = _find(lines, rf"{re.escape(key)}:", f"top-level key {key!r}")
    end = _next(lines, start, r"\S")
    return "".join(lines[:start] + lines[end:])


def _find(lines, pattern, what):
    for i, line in enumerate(lines):
        if re.match(pattern, line):
            return i
    raise SchemaError(f"{what} not found in {SOURCE} schema; its format may have changed")


def _next(lines, start, pattern):
    """Index of the first line after `start` that matches `pattern`, or the end."""
    for i in range(start + 1, len(lines)):
        if re.match(pattern, lines[i]):
            return i
    return len(lines)


def _openspec(args, project):
    return subprocess.run(
        ["openspec", *args], cwd=project, stdin=subprocess.DEVNULL, capture_output=True, text=True
    )


def generate(project):
    """Fork spec-driven into openspec/schemas/openpowers, drop tasks and apply, validate. Return its path."""
    fork = _openspec(["schema", "fork", SOURCE, NAME, "--force", "--json"], project)
    if fork.returncode != 0:
        raise SchemaError(f"openspec schema fork failed: {(fork.stderr or fork.stdout).strip()}")
    try:
        path = Path(json.loads(fork.stdout)["destinationPath"])
    except (ValueError, KeyError, TypeError):
        raise SchemaError(f"unexpected output from openspec schema fork: {fork.stdout.strip()!r}") from None

    schema = path / "schema.yaml"
    text = schema.read_text()
    text = remove_artifact(text, "tasks")
    text = remove_top_level(text, "apply")
    schema.write_text(text)
    (path / "templates" / "tasks.md").unlink(missing_ok=True)

    check = _openspec(["schema", "validate", NAME, "--json"], project)
    if check.returncode != 0:
        raise SchemaError(f"generated schema is invalid: {(check.stdout or check.stderr).strip()}")
    return path
