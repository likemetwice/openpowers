"""The state of an openpowers change, for tools built on the CLI (ADR-0026).

Read-only: it reads the change's files and the evidence the gates recorded, and never runs a gate.
"""

import json
import re

from openpowers import evidence, gates, grill, history, ledger, plan, schema, spec_review, trace as traces

VERSION = 1
STEPS = history.STEPS
# Steps whose `--pre` records a run of its own (ADR-0025, ADR-0023).
PRE_RECORDS = {"grill": "grill-pre", "spec-review": "spec-review-pre"}
SPEC_FILES = ("proposal.md", "design.md")
KINDS = {"D": "decision", "X": "out-of-scope", "C": "constraint"}


class StatusError(Exception):
    pass


def locate(project, change):
    """The change's directory and whether it is archived; raise StatusError if there is none."""
    problems = gates.project_problems(project)
    if problems:
        raise StatusError(problems[0])
    directory = gates.change_dir(project, change)
    if directory.is_dir():
        problems = gates.change_problems(project, change)
        if problems:
            raise StatusError(problems[0])
        return directory, False
    archived = gates.archived_dir(project, change)
    if archived is None:
        raise StatusError(f"change {change!r} not found at {directory.relative_to(project)} or in the archive")
    if gates.change_schema(archived) != schema.NAME:
        raise StatusError(f"archived change {change!r} does not use schema {schema.NAME!r}")
    return archived, True


def record(project, change, name):
    """An evidence record, or None."""
    path = evidence.path(project, change, name)
    return json.loads(path.read_text()) if path.is_file() else None


def artifacts(project, directory, step, archived):
    """The files the step produces that exist now, relative to the project."""
    if step == "archive":
        found = [directory] if archived else []
    elif step == "grill":
        found = [directory / "grill.md", directory / "brainstorm.md"]
    elif step in ("propose", "update-change"):
        found = [directory / name for name in SPEC_FILES] + sorted((directory / "specs").glob("**/spec.md"))
    else:
        name = {"spec-review": "spec-review.md", "plan": "plan.md", "apply": "apply-ledger.md"}[step]
        found = [directory / name]
    return [str(f.relative_to(project)) for f in found if f.exists()]


def state(post, pre):
    """pending, started, passed or failed.

    `checked_at` has second resolution: a `--pre` in the same second as the last `--post` counts as
    before it, which only a script can do.
    """
    if pre is not None and (post is None or pre["checked_at"] > post["checked_at"]):
        return "started"
    if post is None:
        return "pending"
    return "passed" if post.get("pass") else "failed"


def next_step(steps, records):
    """The step to run now: the first that has not passed, with the review loop (ADR-0005)."""
    states = {s["step"]: s["state"] for s in steps}
    for step in ("grill", "propose", "spec-review"):
        if states[step] != "passed":
            return step
    review = records["spec-review"]
    if review.get("verdict") != "PASS":
        update = records["update-change"]
        answered = update is not None and update.get("pass") and update["checked_at"] > review["checked_at"]
        return "spec-review" if answered else "update-change"
    for step in ("plan", "apply", "archive"):
        if states[step] != "passed":
            return step
    return None


def status(project, change):
    """The status document of one change."""
    return document(project, change, *locate(project, change))


def document(project, change, directory, archived):
    """The status document of a change found at `directory`."""
    records = {step: record(project, change, step) for step in STEPS}
    commits = history.step_commits(project, change)
    steps = []
    for step in STEPS:
        post = records[step]
        pre = record(project, change, PRE_RECORDS[step]) if step in PRE_RECORDS else None
        item = {"step": step, "state": state(post, pre), "checked_at": post["checked_at"] if post else None,
                "commit": commits.get(step)}
        if step == "spec-review":
            item["verdict"] = post.get("verdict") if post else None
        item["problems"] = post["problems"] if post else []
        item["changed"] = evidence.changed_files(project, post) if post and not archived else []
        item["artifacts"] = artifacts(project, directory, step, archived)
        steps.append(item)
    grill_pre = record(project, change, "grill-pre")
    return {
        "version": VERSION,
        "change": change,
        "path": str(directory.relative_to(project)),
        "archived": archived,
        "method": grill_pre.get("method") if grill_pre else None,
        "steps": steps,
        "next": next_step(steps, records),
    }


def changes(project):
    """Every change on the openpowers schema: active ones by name, then archived ones by folder name."""
    problems = gates.project_problems(project)
    if problems:
        raise StatusError(problems[0])
    root = project / "openspec" / "changes"
    if not root.is_dir():
        return {"version": VERSION, "changes": []}
    found = [(d.name, d, False) for d in sorted(root.iterdir()) if d.is_dir() and d.name != "archive"]
    archive = root / "archive"
    if archive.is_dir():
        for d in sorted(archive.iterdir()):
            name = re.fullmatch(r"\d{4}-\d{2}-\d{2}-([a-z0-9][a-z0-9-]*)", d.name)
            if d.is_dir() and name:
                found.append((name.group(1), d, True))
    result = []
    for change, directory, archived in found:
        if gates.change_schema(directory) != schema.NAME:
            continue
        item = document(project, change, directory, archived)
        result.append({key: item[key] for key in ("change", "path", "archived", "next")})
    return {"version": VERSION, "changes": result}


def section_lines(text):
    """(section heading, line number from 1, line) for every line under a `## Heading`."""
    section = None
    for number, line in enumerate(text.splitlines(), 1):
        heading = re.match(r"##\s+(.+?)\s*$", line)
        if heading:
            section = heading.group(1)
        elif section is not None:
            yield section, number, line.rstrip()


def entries(grill_file, relative):
    """The D<n>, X<n> and C<n> of grill.md with their lines; the first of a duplicate ID wins."""
    found = {}
    for section, number, line in section_lines(grill_file.read_text()):
        prefix = grill.ID_SECTIONS.get(section)
        item = prefix and re.fullmatch(rf"- ({prefix}\d+): (\S.*)", line)
        if item and item.group(1) not in found:
            found[item.group(1)] = {"id": item.group(1), "kind": KINDS[prefix], "text": item.group(2),
                                    "file": relative, "line": number}
    return list(found.values())


def requirements(project, directory):
    """The traced Requirements of the change's specs, with the IDs of their first well-formed `Traces:` line."""
    result = []
    for spec in sorted((directory / "specs").glob("**/spec.md")):
        relative = str(spec.relative_to(project))
        for req in traces.requirements(relative, spec.read_text()):
            cited = [m for m in map(traces.TRACES.fullmatch, (line.rstrip() for line in req.lines)) if m]
            result.append({"name": req.name, "section": req.section,
                           "traces": cited[0].group(1).split(", ") if cited else [],
                           "file": relative, "line": req.line})
    return result


def tasks(plan_file, ledger_file, relative):
    """The tasks of plan.md with their Requirements, and their commits from apply-ledger.md."""
    done = ledger.completed(ledger_file.read_text()) if ledger_file.is_file() else {}
    result = []
    for task, number, lines in plan.task_blocks(plan_file.read_text()):
        cited = [line for line in lines if line.startswith(plan.REQUIREMENTS)][:1]
        names = [n.strip() for line in cited for n in line[len(plan.REQUIREMENTS):].split(";") if n.strip()]
        commits = {"base": done[task][0], "head": done[task][1]} if task in done else None
        result.append({"id": task, "requirements": names, "commits": commits, "file": relative, "line": number})
    return result


def review(report, relative):
    """The verdict and the findings and questions of spec-review.md."""
    text = report.read_text()
    items = []
    for section, number, line in section_lines(text):
        finding = section == "Findings" and spec_review.FINDING.fullmatch(line)
        question = section == "Questions" and spec_review.QUESTION.fullmatch(line)
        if finding:
            items.append({"id": finding.group(1), "kind": "finding", "target": finding.group(2),
                          "text": finding.group(3), "line": number})
        elif question:
            items.append({"id": question.group(1), "kind": "question", "text": question.group(2), "line": number})
    return {"verdict": spec_review.verdict(text), "file": relative, "items": items}


def trace(project, change):
    """How the IDs of a change link up: grill.md entries, Requirements, plan tasks and the review."""
    directory, _ = locate(project, change)
    files = {name: directory / name for name in ("grill.md", "plan.md", "apply-ledger.md", "spec-review.md")}
    relative = {name: str(path.relative_to(project)) for name, path in files.items()}
    return {
        "version": VERSION,
        "change": change,
        "entries": entries(files["grill.md"], relative["grill.md"]) if files["grill.md"].is_file() else [],
        "requirements": requirements(project, directory),
        "tasks": tasks(files["plan.md"], files["apply-ledger.md"], relative["plan.md"])
        if files["plan.md"].is_file() else [],
        "review": review(files["spec-review.md"], relative["spec-review.md"])
        if files["spec-review.md"].is_file() else None,
    }
