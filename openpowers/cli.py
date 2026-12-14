"""openpowers command line."""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from openpowers import brainstorming, gates, grill, history, schema, skills, status, superpowers
from openpowers.skills import find_skill

# Executables that must be on PATH, with how to install each one.
REQUIRED_COMMANDS = {
    "openspec": "run `npm install -g @fission-ai/openspec`, or the installer",
    "npx": "install Node.js from https://nodejs.org",
    "python3": "install Python 3 from https://www.python.org",
}

# The one-command installer (ADR-0021); init only checks and points here.
INSTALLER = "curl -fsSL https://raw.githubusercontent.com/likemetwice/openpowers/main/install.sh | bash"

SUPERPOWERS_SKILLS = "npx skills@latest add obra/superpowers -a universal -g -y"


def opencode_configs(project, home):
    """opencode config files that may declare plugins: project first, then global."""
    return [
        project / "opencode.json",
        project / ".opencode" / "opencode.json",
        home / ".config" / "opencode" / "opencode.json",
    ]


def find_superpowers(project, home):
    """Return the brainstorming skill of superpowers, or an opencode config that enables its plugin, or None."""
    # The skills installed by `npx skills` (ADR-0024); earlier versions installed the opencode plugin.
    skill = find_skill("brainstorming", project, home)
    if skill:
        return skill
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


GRILLING_INSTALL = "npx skills@latest add mattpocock/skills --skill grilling -a universal -g -y"


# `agents` writes the same skills to .agents/skills as `opencode` and `codex` (ADR-0024).
OPENSPEC_INIT = ["openspec", "init", "--tools", "agents", "--scope", "project", "--no-animation", "--no-copilot-cloud"]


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
            f"error: superpowers not found; run `{SUPERPOWERS_SKILLS}`, or the installer",
            file=sys.stderr,
        )
    else:
        print(f"ok: superpowers {plugin_config}")

    # Optional: only the grilling grill method needs it (ADR-0025).
    skill = find_skill("grilling", project, home)
    if skill is None:
        print(f"note: grilling skill not found; optional, for the grilling method: `{GRILLING_INSTALL}`")
    else:
        print(f"ok: grilling {skill}")
    if missing:
        print(f"installer: {INSTALLER}", file=sys.stderr)
    return missing


def init_openspec(project):
    """Run `openspec init` unless the project already has OpenSpec. Return success."""
    pending = project / ".openpowers" / "openspec-init-pending"
    if (project / "openspec" / "config.yaml").is_file() and not pending.exists():
        print("ok: openspec already initialized")
        return True
    pending.parent.mkdir(parents=True, exist_ok=True)
    pending.touch()
    result = subprocess.run(
        OPENSPEC_INIT, cwd=project, stdin=subprocess.DEVNULL, capture_output=True, text=True
    )
    if result.returncode != 0:
        output = "\n".join(part.strip() for part in (result.stdout, result.stderr) if part.strip())
        print(f"error: `{' '.join(OPENSPEC_INIT)}` failed: {output}", file=sys.stderr)
        return False
    pending.unlink()
    print("ok: openspec initialized")
    return True


def init_git(project):
    """Create a repository and its initial commit when no repository exists."""
    if history.in_repository(project):
        print("ok: git repository already exists")
        return True
    for args in (("var", "GIT_AUTHOR_IDENT"), ("var", "GIT_COMMITTER_IDENT"),
                 ("init", "-b", "main"), ("commit", "--allow-empty", "-m", "Initial commit")):
        result = history.git(project, *args)
        if result is None or result.returncode:
            detail = "git not found on PATH" if result is None else history.output(result)
            print(f"error: git {' '.join(args)} failed: {detail}", file=sys.stderr)
            return False
    print("ok: git repository initialized with an empty commit")
    return True


def init(_args):
    project, home = Path.cwd(), Path.home()
    if check_dependencies(project, home) or not init_git(project) or not init_openspec(project):
        return 1
    try:
        path = schema.generate(project)
        print(f"ok: schema {schema.NAME} {path}")
        print(f"ok: skills {', '.join(skills.install(project))} in {skills.TARGET}")
        old = skills.remove_old_copies(project)
        if old:
            print(f"ok: removed old copies {', '.join(old)} from {skills.OLD_TARGET}")
        path = brainstorming.generate(project, home)
        print(f"ok: skill {brainstorming.NAME} {path}")
    except (schema.SchemaError, brainstorming.BrainstormingError, superpowers.SuperpowersError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def gate(args):
    when = "pre" if args.pre else "post"
    run = gates.GATES.get((args.command, when))
    if run is None:
        print(f"error: {args.command} --{when} is not implemented yet", file=sys.stderr)
        return 1
    if args.command == "grill" and args.pre:
        if args.method is None:
            print("error: grill --pre needs --method: " + ", ".join(grill.METHODS), file=sys.stderr)
            return 2
        return run(Path.cwd(), args.change, args.method)
    if getattr(args, "method", None) is not None:
        print("error: --method is only for grill --pre", file=sys.stderr)
        return 2
    return run(Path.cwd(), args.change)


def report(args):
    """Print a read-only JSON report (ADR-0026)."""
    try:
        if args.command == "changes":
            document = status.changes(Path.cwd())
        elif args.command == "trace":
            document = status.trace(Path.cwd(), args.change)
        else:
            document = status.status(Path.cwd(), args.change)
    except status.StatusError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(document, indent=2))
    return 0


def reset(args):
    """Return a change to the state after a step (ADR-0028)."""
    try:
        lines = history.reset(Path.cwd(), args.change, args.to)
    except history.HistoryError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


def change_name(value):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", value):
        raise argparse.ArgumentTypeError("use kebab-case, like add-csv-export")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(prog="openpowers")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="check dependencies and set up the project")
    for name in sorted({step for step, _ in gates.GATES}):
        step = commands.add_parser(name, help=f"gate for the {name} step")
        step.add_argument("--change", required=True, type=change_name, help="openspec change name")
        when = step.add_mutually_exclusive_group(required=True)
        when.add_argument("--pre", action="store_true", help="check that the step may start")
        when.add_argument("--post", action="store_true", help="check the step's output and record evidence")
        if name == "grill":
            step.add_argument("--method", choices=grill.METHODS, help="skill the interview runs through (--pre only)")
    for name, about in (("status", "report where a change is in the flow"),
                        ("trace", "report how the IDs of a change link up")):
        reports = commands.add_parser(name, help=about)
        reports.add_argument("--change", required=True, type=change_name, help="openspec change name")
        reports.add_argument("--json", required=True, action="store_true", help="print JSON (the only format for now)")
    reports = commands.add_parser("changes", help="list the openpowers changes of the project")
    reports.add_argument("--json", required=True, action="store_true", help="print JSON (the only format for now)")
    back = commands.add_parser("reset", help="return a change to the state after a step")
    back.add_argument("--change", required=True, type=change_name, help="openspec change name")
    back.add_argument("--to", required=True, help="a step, a step commit, or `start`")
    args = parser.parse_args(argv)
    if args.command == "init":
        return init(args)
    if args.command == "reset":
        return reset(args)
    return report(args) if args.command in ("status", "changes", "trace") else gate(args)
