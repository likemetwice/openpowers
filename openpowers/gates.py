"""Step gates (ADR-0007): `--pre` decides whether a step may start, `--post` records evidence after it."""

import json
import re
import subprocess
import sys

from openpowers import evidence, grill, schema, trace


def change_dir(project, change):
    return project / "openspec" / "changes" / change


def project_problems(project):
    """Problems that mean `openpowers init` has not been run (or was undone)."""
    config_file = project / "openspec" / "config.yaml"
    if not config_file.is_file():
        return [f"{config_file.relative_to(project)} not found; run `openpowers init`"]
    if not (project / "openspec" / "schemas" / schema.NAME / "schema.yaml").is_file():
        return [f"schema {schema.NAME} not found; run `openpowers init`"]
    return []


def change_schema(directory):
    """The schema a change was created with, from its .openspec.yaml."""
    meta = directory / ".openspec.yaml"
    match = meta.is_file() and re.search(r"^schema:\s*(\S+)", meta.read_text(), re.MULTILINE)
    return match.group(1) if match else None


def change_problems(project, change):
    """The change must exist and use the openpowers schema."""
    directory = change_dir(project, change)
    if not directory.is_dir():
        return [f"change {change!r} not found at {directory.relative_to(project)}"]
    used = change_schema(directory)
    if used != schema.NAME:
        return [f"change {change!r} uses schema {used!r}, not {schema.NAME!r}; start a new change"]
    return []


def evidence_problems(project, change, step):
    """The previous step's `--post` must have recorded a passing result."""
    record = evidence.path(project, change, step)
    if not record.is_file():
        return [f"no evidence for step {step}; run `openpowers {step} --change {change} --post`"]
    if not json.loads(record.read_text()).get("pass"):
        return [f"step {step} did not pass; fix it and run `openpowers {step} --change {change} --post`"]
    return []


def grill_problems(project, change):
    """Format check of grill.md, and the file it checked."""
    grill_file = change_dir(project, change) / "grill.md"
    if not grill_file.is_file():
        return [f"{grill_file.relative_to(project)} not found"], [grill_file]
    return [f"grill.md: {p}" for p in grill.check(grill_file.read_text())], [grill_file]


def finish(step, when, problems, record=None):
    """Print the gate result and return the exit code."""
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    line = f"{step} --{when} {'failed' if problems else 'passed'}"
    print(f"{line}; evidence {record}" if record else line)
    return 1 if problems else 0


def grill_pre(project, change):
    """The project is initialized; create the change on the openpowers schema if it does not exist."""
    problems = project_problems(project)
    if not problems and change_dir(project, change).is_dir():
        problems = change_problems(project, change)
    elif not problems:
        created = subprocess.run(
            ["openspec", "new", "change", change, "--schema", schema.NAME],
            cwd=project, stdin=subprocess.DEVNULL, capture_output=True, text=True,
        )
        if created.returncode != 0:
            problems = [f"openspec new change failed: {(created.stderr or created.stdout).strip()}"]
        else:
            print(f"ok: created change {change}")
    code = finish("grill", "pre", problems)
    if code == 0:
        print(f"next: write openspec/changes/{change}/grill.md "
              f"(template: `openspec instructions grill --change {change} --json`)")
    return code


def grill_post(project, change):
    problems = change_problems(project, change)
    if problems:
        return finish("grill", "post", problems)
    problems, files = grill_problems(project, change)
    return finish("grill", "post", problems, evidence.write(project, change, "grill", problems, files))


def propose_pre(project, change):
    """grill passed, and grill.md still passes now (it may have been edited since)."""
    problems = project_problems(project) or change_problems(project, change)
    if not problems:
        problems = evidence_problems(project, change, "grill") or grill_problems(project, change)[0]
    code = finish("propose", "pre", problems)
    if code == 0:
        print(f"next: run openspec-propose for change {change}")
    return code


def openspec_json(project, *args):
    """Run an openspec command with --json; return (data, problem)."""
    result = subprocess.run(
        ["openspec", *args, "--json"], cwd=project, stdin=subprocess.DEVNULL, capture_output=True, text=True
    )
    try:
        return json.loads(result.stdout), None
    except ValueError:
        return None, f"`openspec {' '.join(args)}` failed: {(result.stderr or result.stdout).strip()}"


def spec_problems(project, change):
    """Every artifact done, `openspec validate` clean, traceability intact. Return (problems, files)."""
    directory = change_dir(project, change)
    problems = []

    status, error = openspec_json(project, "status", "--change", change)
    if error:
        problems.append(error)
    else:
        problems += [
            f"artifact {a['id']} is {a['status']}, not done" for a in status["artifacts"] if a["status"] != "done"
        ]

    report, error = openspec_json(project, "validate", change)
    if error:
        problems.append(error)
    else:
        for item in report["items"]:
            problems += [f"openspec validate: {i['message']}" for i in item["issues"] if i["level"] == "ERROR"]

    problems += trace.check(directory).problems
    files = [directory / name for name in ("grill.md", "proposal.md", "design.md")]
    files += sorted((directory / "specs").glob("**/spec.md"))
    return problems, files


def propose_post(project, change):
    problems = change_problems(project, change)
    if problems:
        return finish("propose", "post", problems)
    problems, files = spec_problems(project, change)
    return finish("propose", "post", problems, evidence.write(project, change, "propose", problems, files))


GATES = {
    ("grill", "pre"): grill_pre,
    ("grill", "post"): grill_post,
    ("propose", "pre"): propose_pre,
    ("propose", "post"): propose_post,
}
