"""openpowers command line."""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from openpowers import config, evidence, grill, schema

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
            'to "plugins" in .opencode/opencode.json',
            file=sys.stderr,
        )
    else:
        print(f"ok: superpowers {plugin_config}")

    skill = find_skill("grilling", project, home)
    if skill is None:
        missing += 1
        print(f"error: grilling skill not found; install it from {GRILLING_SOURCE}", file=sys.stderr)
    else:
        print(f"ok: grilling {skill}")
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
        path = config.configure(project)
        print(f"ok: config {path} uses schema {schema.NAME} and the traces rule")
    except (schema.SchemaError, config.ConfigError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def report_gate(project, change, step, problems, files):
    """Write the evidence record and print the gate result. Return the exit code."""
    record = evidence.write(project, change, step, problems, files)
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    status = "failed" if problems else "passed"
    print(f"{step} --post {status}; evidence {record}")
    return 1 if problems else 0


def grill_step(args):
    project = Path.cwd()
    change_dir = project / "openspec" / "changes" / args.change
    if not change_dir.is_dir():
        print(f"error: change {args.change!r} not found at {change_dir}", file=sys.stderr)
        return 1
    grill_file = change_dir / "grill.md"
    if grill_file.is_file():
        problems = [f"grill.md: {p}" for p in grill.check(grill_file.read_text())]
    else:
        problems = [f"{grill_file.relative_to(project)} not found"]
    return report_gate(project, args.change, "grill", problems, [grill_file])


def change_name(value):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", value):
        raise argparse.ArgumentTypeError("use kebab-case, like add-csv-export")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(prog="openpowers")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="check dependencies and set up OpenSpec for opencode")
    step = commands.add_parser("grill", help="gate for the grill step")
    step.add_argument("--change", required=True, type=change_name, help="openspec change name")
    step.add_argument("--post", action="store_true", required=True, help="check grill.md and record evidence")
    args = parser.parse_args(argv)
    return {"init": init, "grill": grill_step}[args.command](args)
