"""Read files from the superpowers plugin that opencode installed, without copying them."""

import re

BUILDER_CHECK = "skills/brainstorming/builder-check-prompt.md"


class SuperpowersError(Exception):
    """The installed superpowers plugin or one of its files could not be found."""


def find_root(home):
    """The newest installed superpowers package: opencode's npm cache, or a global node_modules."""
    candidates = list(home.glob(".cache/opencode/npm/*superpowers*/*/node_modules/superpowers"))
    candidates += [p for p in [home / ".config" / "opencode" / "node_modules" / "superpowers"] if p.is_dir()]
    if not candidates:
        raise SuperpowersError("installed superpowers plugin not found; start opencode once so it installs the plugin")
    return max(candidates, key=lambda p: p.stat().st_mtime)


def builder_check_prompt(home, domain, document):
    """The builder-check prompt from superpowers brainstorming, with its placeholders filled."""
    path = find_root(home) / BUILDER_CHECK
    if not path.is_file():
        raise SuperpowersError(f"{path} not found; the superpowers version may have changed")
    block = re.search(r"^```\n(.*?)^```", path.read_text(), re.MULTILINE | re.DOTALL)
    if not block or "[DOMAIN" not in block.group(1) or "[DOCUMENT_PATH]" not in block.group(1):
        raise SuperpowersError(f"{path} has no prompt block with [DOMAIN] and [DOCUMENT_PATH]; its format may have changed")
    text = re.sub(r"\[DOMAIN[^\]]*\]", domain, block.group(1))
    return text.replace("[DOCUMENT_PATH]", document)
