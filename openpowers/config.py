"""Point the project's openspec/config.yaml at the openpowers schema and its rules."""

import re

from openpowers import schema

# Checked by openpowers.trace.check.
TRACES_RULE = (
    "Every Requirement, including REMOVED ones, MUST have exactly one line `Traces: D<n>[, D<n>...]` "
    "listing the grill.md decision IDs it implements, as the last line before its first scenario "
    "(for REMOVED: the last line of the block, after Reason and Migration)"
)
RULES_BLOCK = f'rules:\n  specs:\n    - "{TRACES_RULE}"\n'


class ConfigError(Exception):
    """openspec/config.yaml could not be updated safely."""


def configure(project):
    """Set `schema: openpowers` and add the traces rule. Safe to run repeatedly. Return the config path."""
    path = project / "openspec" / "config.yaml"
    text = path.read_text()

    line = f"schema: {schema.NAME}"
    if re.search(r"^schema:", text, re.MULTILINE):
        text = re.sub(r"^schema:.*$", line, text, count=1, flags=re.MULTILINE)
    else:
        text = f"{line}\n{text}"

    if TRACES_RULE not in text:
        if re.search(r"^rules:", text, re.MULTILINE):
            raise ConfigError(
                f"{path} already has its own `rules:`; add this under `rules.specs` and rerun init:\n"
                f'    - "{TRACES_RULE}"'
            )
        text = text.rstrip("\n") + "\n\n" + RULES_BLOCK

    path.write_text(text)
    return path
