"""openpowers command line."""

import argparse
import json
import shutil
import sys
from pathlib import Path

# Executables that must be on PATH, with how to install each one.
REQUIRED_COMMANDS = {
    "openspec": "run `npm install -g @fission-ai/openspec`",
    "npx": "install Node.js from https://nodejs.org",
    "python3": "install Python 3 from https://www.python.org",
}

SUPERPOWERS_SPEC = "superpowers@git+https://github.com/obra/superpowers.git"


def opencode_configs(project, home):
    """opencode config files that may declare plugins: project first, then global."""
    return [
        project / "opencode.json",
        project / ".opencode" / "opencode.json",
        home / ".config" / "opencode" / "opencode.json",
    ]


def find_superpowers(project, home):
    """Return the config file that enables the superpowers plugin, or None."""
    for config in opencode_configs(project, home):
        try:
            data = json.loads(config.read_text())
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        # OpenCode V2 reads "plugins", V1 reads "plugin".
        plugins = [p for key in ("plugins", "plugin") if isinstance(data.get(key), list) for p in data[key]]
        if any(isinstance(p, str) and p.startswith("superpowers") for p in plugins):
            return config
    return None


GRILLING_SOURCE = "https://github.com/mattpocock/skills"


def skill_dirs(project, home):
    """Directories opencode loads skills from: project first, then global."""
    dirs = [base / sub / "skills" for base in (project, home) for sub in (".opencode", ".claude", ".agents")]
    return dirs + [home / ".config" / "opencode" / "skills"]


def find_skill(name, project, home):
    """Return the SKILL.md of the named skill, or None."""
    for d in skill_dirs(project, home):
        skill = d / name / "SKILL.md"
        if skill.is_file():
            return skill
    return None


def init(_args):
    missing = 0
    for name, install in REQUIRED_COMMANDS.items():
        path = shutil.which(name)
        if path is None:
            missing += 1
            print(f"error: {name} not found on PATH; {install}", file=sys.stderr)
        else:
            print(f"ok: {name} {path}")

    config = find_superpowers(Path.cwd(), Path.home())
    if config is None:
        missing += 1
        print(
            f'error: superpowers plugin not configured; add "{SUPERPOWERS_SPEC}" '
            'to "plugins" in .opencode/opencode.json',
            file=sys.stderr,
        )
    else:
        print(f"ok: superpowers {config}")

    skill = find_skill("grilling", Path.cwd(), Path.home())
    if skill is None:
        missing += 1
        print(f"error: grilling skill not found; install it from {GRILLING_SOURCE}", file=sys.stderr)
    else:
        print(f"ok: grilling {skill}")
    return 1 if missing else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="openpowers")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="check that dependencies are installed")
    args = parser.parse_args(argv)
    return {"init": init}[args.command](args)
