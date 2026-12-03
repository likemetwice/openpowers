"""openpowers command line."""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from openpowers import agents, gates, schema

# Executables that must be on PATH, with how to install each one.
REQUIRED_COMMANDS = {
    "openspec": "run `npm install -g @fission-ai/openspec`, or the installer",
    "npx": "install Node.js from https://nodejs.org",
    "python3": "install Python 3 from https://www.python.org",
}

# The one-command installer (ADR-0021); init only checks and points here.
INSTALLER = "curl -fsSL https://raw.githubusercontent.com/likemetwice/openpowers/main/install.sh | bash"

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


OPENSPEC_INIT = ["openspec", "init", "--tools", "opencode", "--scope", "project", "--no-animation", "--no-copilot-cloud"]


def check_dependencies(project, home):
    """Print one line per dependency; return how many are missing."""
    missing = 0
    for name, install in REQUIRED_COMMANDS.items():
        path = shutil.which(name)
        if path is None:
            missing += 1
            print(f"error: {name} not found on PATH; {install}", file=sys.stderr)
        else:
            print(f"ok: {name} {path}")

    plugin_config = find_superpowers(project, home)
    if plugin_config is None:
        missing += 1
        print(
            f'error: superpowers plugin not configured; add "{SUPERPOWERS_SPEC}" '
            'to "plugins" in .opencode/opencode.json, or run the installer',
            file=sys.stderr,
        )
    else:
        print(f"ok: superpowers {plugin_config}")

    skill = find_skill("grilling", project, home)
    if skill is None:
        missing += 1
        print(f"error: grilling skill not found; install it from {GRILLING_SOURCE}, or run the installer", file=sys.stderr)
    else:
        print(f"ok: grilling {skill}")
    if missing:
        print(f"installer: {INSTALLER}", file=sys.stderr)
    return missing


def init_openspec(project):
    """Run `openspec init` for opencode unless the project already has OpenSpec. Return success."""
    if (project / "openspec" / "config.yaml").is_file():
        print("ok: openspec already initialized")
        return True
    result = subprocess.run(
        OPENSPEC_INIT, cwd=project, stdin=subprocess.DEVNULL, capture_output=True, text=True
    )
    if result.returncode != 0:
        output = (result.stderr or result.stdout).strip()
        print(f"error: `{' '.join(OPENSPEC_INIT)}` failed: {output}", file=sys.stderr)
        return False
    print("ok: openspec initialized for opencode")
    return True


def init(_args):
    project, home = Path.cwd(), Path.home()
    if check_dependencies(project, home) or not init_openspec(project):
        return 1
    try:
        path = schema.generate(project)
        print(f"ok: schema {schema.NAME} {path}")
        path = agents.install(project)
        print(f"ok: agents {', '.join(agents.ROLES)} in {path}")
        print(f"ok: skills {', '.join(agents.install_skills(project))} in .opencode/skills")
    except (schema.SchemaError, agents.AgentsError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def gate(args):
    when = "pre" if args.pre else "post"
    run = gates.GATES.get((args.command, when))
    if run is None:
        print(f"error: {args.command} --{when} is not implemented yet", file=sys.stderr)
        return 1
    return run(Path.cwd(), args.change)


def change_name(value):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", value):
        raise argparse.ArgumentTypeError("use kebab-case, like add-csv-export")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(prog="openpowers")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="check dependencies and set up OpenSpec for opencode")
    for name in sorted({step for step, _ in gates.GATES}):
        step = commands.add_parser(name, help=f"gate for the {name} step")
        step.add_argument("--change", required=True, type=change_name, help="openspec change name")
        when = step.add_mutually_exclusive_group(required=True)
        when.add_argument("--pre", action="store_true", help="check that the step may start")
        when.add_argument("--post", action="store_true", help="check the step's output and record evidence")
    args = parser.parse_args(argv)
    return init(args) if args.command == "init" else gate(args)
