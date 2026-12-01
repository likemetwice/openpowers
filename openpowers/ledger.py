"""Read the superpowers subagent-driven-development ledger kept as apply-ledger.md (ADR-0018).

SDD writes one completion line per task, `Task <N>: complete (commits <base7>..<head7>, ...)`.
"""

import re
import subprocess

COMPLETE = re.compile(r"Task ([A-Za-z0-9.]+): complete \(commits ([0-9a-f]{7,40})\.\.([0-9a-f]{7,40})\b")


def completed(text):
    """Task ID -> (base commit, head commit) for every completion line."""
    return {m.group(1): (m.group(2), m.group(3)) for m in map(COMPLETE.search, text.splitlines()) if m}


def check(text, task_ids, project):
    """Problems with the ledger: a plan task without a completion line, or commits HEAD does not contain."""
    done = completed(text)
    problems = [f"Task {t} has no `Task {t}: complete (commits ...)` line" for t in task_ids if t not in done]
    for task, (base, head) in done.items():
        for commit in (base, head):
            if not _in_history(project, commit):
                problems.append(f"Task {task}: commit {commit} is not in the history of HEAD")
    return problems


def _in_history(project, commit):
    """The commit exists and HEAD contains it."""
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "HEAD"],
        cwd=project, stdin=subprocess.DEVNULL, capture_output=True,
    )
    return result.returncode == 0
