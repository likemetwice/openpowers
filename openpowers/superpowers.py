"""Read files from the installed superpowers skills, without copying them."""

import re

from openpowers.skills import find_skill

BUILDER_CHECK = "builder-check-prompt.md"


class SuperpowersError(Exception):
    """The installed superpowers or one of its files could not be found."""


def find_brainstorming(project, home):
    """The superpowers brainstorming skill: the newest in opencode's plugin cache, else the first in a skill directory."""
    plugins = list(home.glob(".cache/opencode/npm/*superpowers*/*/node_modules/superpowers"))
    plugins += [p for p in [home / ".config" / "opencode" / "node_modules" / "superpowers"] if p.is_dir()]
    if plugins:
        return max(plugins, key=lambda p: p.stat().st_mtime) / "skills" / "brainstorming"
    skill = find_skill("brainstorming", project, home)
    if skill:
        return skill.parent
    raise SuperpowersError(
        "superpowers not found: no brainstorming skill in a skill directory and no opencode plugin cache; "
        "run the installer"
    )


def builder_check_prompt(project, home, domain, document):
    """The builder-check prompt from superpowers brainstorming, with its placeholders filled."""
    path = find_brainstorming(project, home) / BUILDER_CHECK
    if not path.is_file():
        raise SuperpowersError(f"{path} not found; the superpowers version may have changed")
    block = re.search(r"^```\n(.*?)^```", path.read_text(), re.MULTILINE | re.DOTALL)
    if not block or "[DOMAIN" not in block.group(1) or "[DOCUMENT_PATH]" not in block.group(1):
        raise SuperpowersError(f"{path} has no prompt block with [DOMAIN] and [DOCUMENT_PATH]; its format may have changed")
    text = re.sub(r"\[DOMAIN[^\]]*\]", domain, block.group(1))
    return text.replace("[DOCUMENT_PATH]", document)
