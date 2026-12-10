"""Check the SDD implementer reports kept in apply-reports/ for test-first evidence (ADR-0029).

Each plan task has `task-<N>-report.md` with a `RED:` and a `GREEN:` line, or a `No test:` line.
"""

import re

DIRECTORY = "apply-reports"
LINE = re.compile(r"^\s*(?:[-*]\s+)?(RED|GREEN|No test):\s*(\S.*)$")


def report_name(task):
    """The report file SDD names after the task's brief."""
    return f"task-{task}-report.md"


def evidence(text):
    """Label (`RED`, `GREEN`, `No test`) -> the text of its first non-empty line."""
    found = {}
    for match in map(LINE.match, text.splitlines()):
        if match:
            found.setdefault(match.group(1), match.group(2).strip())
    return found


def check(directory, task_ids):
    """Problems: a plan task without its report, or a report with neither RED and GREEN nor No test."""
    problems = []
    for task in task_ids:
        report = directory / report_name(task)
        if not report.is_file():
            problems.append(f"{DIRECTORY}/{report.name} not found; copy the SDD implementer report there")
            continue
        found = evidence(report.read_text())
        if "No test" in found or ("RED" in found and "GREEN" in found):
            continue
        missing = [label for label in ("RED", "GREEN") if label not in found]
        problems.append(
            f"{DIRECTORY}/{report.name} has no {' and no '.join(f'`{m}:` line' for m in missing)}; "
            "the implementer records `RED:` and `GREEN:`, or `No test: <reason>`"
        )
    return problems
