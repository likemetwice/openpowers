"""Generate the project-local `openpowers` OpenSpec schema from the installed `spec-driven` one."""

import json
import re
import subprocess
from pathlib import Path

from openpowers.trace import TRACES_RULE

SOURCE = "spec-driven"
NAME = "openpowers"
TEMPLATES = Path(__file__).parent / "templates"

# First artifact of the openpowers schema. Its format is checked by openpowers.grill.check.
GRILL_ARTIFACT = """\
  - id: grill
    generates: grill.md
    description: The user's requirements, agreed in a grill interview before any spec is written
    template: grill.md
    instruction: |
      Record what the user decided in the grill interview. Do not add decisions
      the user did not make.

      Fill every section of the template:
      - Method: one line, the method the interview ran through: `grilling`,
        `brainstorming` or `explore`.
      - Request: the user's original request, in their words.
      - Decisions: one line per decision, `- D<n>: <decision>`, numbered from D1.
      - Out of scope: one line per excluded item, `- X<n>: <item>`.
      - Constraints: one line per constraint, `- C<n>: <constraint>`.

      With the `brainstorming` method, take every entry from brainstorm.md in this
      change and end it with a verbatim quote from that file that says it:
      `- D1: <decision> (source: "<quote>")`.

      Leave Out of scope or Constraints empty only if there is nothing to list.
      Never reuse or renumber an ID: specs cite them in `Traces:` lines.
    requires: []

"""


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


def add_grill_artifact(text):
    """Insert the grill artifact before proposal and make proposal require it."""
    lines = text.splitlines(keepends=True)
    start = _find(lines, r"  - id: proposal\s*$", "artifact 'proposal'")
    end = _next(lines, start, r"  - id: |\S")
    for i in range(start, end):
        if lines[i] == "    requires: []\n":
            lines[i] = "    requires:\n      - grill\n"
            break
    else:
        raise SchemaError(f"`requires: []` of artifact 'proposal' not found in {SOURCE} schema")
    return "".join(lines[:start]) + GRILL_ARTIFACT + "".join(lines[start:])


def add_traces_rule(text):
    """Append the Traces rule to the specs instruction and make specs depend on grill."""
    lines = text.splitlines(keepends=True)
    start = _find(lines, r"  - id: specs\s*$", "artifact 'specs'")
    end = _next(lines, start, r"  - id: |\S")
    requires = next((i for i in range(start, end) if lines[i] == "    requires:\n"), None)
    if requires is None:
        raise SchemaError(f"`requires:` list of artifact 'specs' not found in {SOURCE} schema")
    last_item = requires
    while last_item + 1 < end and lines[last_item + 1].startswith("      - "):
        last_item += 1
    lines.insert(last_item + 1, "      - grill\n")
    lines[requires:requires] = ["\n", "      Traceability:\n", f"      {TRACES_RULE}.\n"]
    return "".join(lines)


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
    """Fork spec-driven into openspec/schemas/openpowers: drop tasks and apply, add grill and the
    Traces rule, then validate.

    Return the schema directory.
    """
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
    text = add_grill_artifact(text)
    text = add_traces_rule(text)
    schema.write_text(text)
    (path / "templates" / "tasks.md").unlink(missing_ok=True)
    (path / "templates" / "grill.md").write_text((TEMPLATES / "grill.md").read_text())

    check = _openspec(["schema", "validate", NAME, "--json"], project)
    if check.returncode != 0:
        raise SchemaError(f"generated schema is invalid: {(check.stdout or check.stderr).strip()}")
    return path
