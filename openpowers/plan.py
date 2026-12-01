"""Deterministic format check for plan.md, the superpowers writing-plans output (ADR-0010).

writing-plans already gives each task a `### Task <id>` heading and the plan a `**Spec:**` line.
openpowers adds two instructions: the plan names the command that runs the project's tests, and
every task names the Requirements it implements, so that every Requirement reaches a task.
This module is the evidence for both.
"""

import re

REQUIREMENTS = "**Requirements:**"
TEST_COMMAND = "**Test command:**"
# The heading superpowers' task-brief script splits on: "Task" and an ID holding a digit.
TASK = re.compile(r"#{2,4}\s+Task\s+([A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*)")


def tasks(text):
    """Task ID -> the lines under its heading, ignoring headings inside code fences."""
    result, current, fenced = {}, None, False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        heading = None if fenced else TASK.match(line)
        if heading and re.search(r"\d", heading.group(1)):
            current = heading.group(1)
            result[current] = []
        elif not fenced and re.match(r"#{1,3}\s", line):
            current = None
        elif current is not None:
            result[current].append(line)
    return result


def check(text, change_path, requirement_names):
    """Return format problems in plan.md.

    `change_path` is the change directory relative to the project, `requirement_names` every
    Requirement name in the change's specs.
    """
    problems = []
    spec = [line for line in text.splitlines() if line.startswith("**Spec:**")]
    if not spec:
        problems.append("no `**Spec:**` line")
    elif change_path not in spec[0]:
        problems.append(f"`**Spec:**` must point at {change_path}, got {spec[0]!r}")

    if test_command(text) is None:
        problems.append(f"no `{TEST_COMMAND} <command>` line")

    found = tasks(text)
    if not found:
        problems.append("no `### Task <n>` headings")
    covered = set()
    for task, lines in found.items():
        cited = [line for line in lines if line.startswith(REQUIREMENTS)]
        if len(cited) != 1:
            problems.append(f"Task {task} must have exactly one `{REQUIREMENTS}` line, found {len(cited)}")
            continue
        names = [n.strip() for n in cited[0][len(REQUIREMENTS):].split(";") if n.strip()]
        if not names:
            problems.append(f"Task {task}: `{REQUIREMENTS}` names no requirement")
        for name in names:
            if name in requirement_names:
                covered.add(name)
            else:
                problems.append(f"Task {task} cites requirement {name!r}, which is not in the specs")

    problems += [f"requirement {n!r} is not implemented by any task" for n in requirement_names if n not in covered]
    return problems


def test_command(text):
    """The command after `**Test command:**`, without surrounding backticks, or None."""
    for line in text.splitlines():
        if line.startswith(TEST_COMMAND):
            command = line[len(TEST_COMMAND):].strip().strip("`").strip()
            return command or None
    return None
