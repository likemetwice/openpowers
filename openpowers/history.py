"""The change's branch and one commit per passed step (ADR-0027)."""

import fnmatch
import json
import re
import subprocess
from datetime import datetime, timezone

MAIN_BRANCHES = ("main", "master")
STEPS = ("grill", "propose", "spec-review", "update-change", "plan", "apply", "archive")
CHANGE_TRAILER = "Openpowers-Change"
STEP_TRAILER = "Openpowers-Step"
# The date openspec puts before an archived change's name, as a glob that git and fnmatch both read.
ARCHIVED_DATE = "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]"
NO_REPO = ("not a git repository; openpowers commits every step (ADR-0027): run `git init`, "
           "or turn step commits off with {\"commit_steps\": false} in .openpowers/config.json")


class HistoryError(Exception):
    pass


def git(project, *args):
    """Run git in the project; None when git is not installed."""
    try:
        return subprocess.run(["git", *args], cwd=project, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    except FileNotFoundError:
        return None


def output(result):
    return (result.stderr or result.stdout).strip()


def enabled(project):
    """Whether step commits are on: `.openpowers/config.json` may turn them off with `commit_steps: false`."""
    config = project / ".openpowers" / "config.json"
    if not config.is_file():
        return True
    try:
        data = json.loads(config.read_text())
    except ValueError as error:
        raise HistoryError(f".openpowers/config.json is not valid JSON: {error}")
    value = data.get("commit_steps", True) if isinstance(data, dict) else None
    if not isinstance(value, bool):
        raise HistoryError("`commit_steps` in .openpowers/config.json must be true or false")
    return value


def in_repository(project):
    result = git(project, "rev-parse", "--is-inside-work-tree")
    return result is not None and result.returncode == 0 and result.stdout.strip() == "true"


def branch(change):
    return f"openpowers/{change}"


def enter_branch(project, change):
    """Check out the change's branch when on main or master. Return (problems, lines to print)."""
    if not enabled(project):
        return [], []
    if not in_repository(project):
        return [NO_REPO], []
    current = git(project, "branch", "--show-current").stdout.strip()
    if not current:
        return ["HEAD is detached; check out a branch first"], []
    if current not in MAIN_BRANCHES:
        return [], []
    target = branch(change)
    exists = git(project, "rev-parse", "--verify", "--quiet", f"refs/heads/{target}").returncode == 0
    switched = git(project, "switch", *([] if exists else ["-c"]), target)
    if switched.returncode != 0:
        return [f"git switch to {target} failed: {output(switched)}"], []
    return [], [f"ok: {'switched to' if exists else 'created'} branch {target}"]


def message(change, step):
    return f"openpowers({change}): {step}", f"{CHANGE_TRAILER}: {change}\n{STEP_TRAILER}: {step}"


def commit(project, change, step, paths):
    """Commit the step's paths and nothing else. Return (problem or None, lines to print)."""
    if not enabled(project):
        return None, []
    if not in_repository(project):
        return NO_REPO, []
    # A path that is gone is kept only when git tracks it: its deletion belongs to the step (archive).
    names = [str(p.relative_to(project)) for p in paths]
    names = [n for n, p in zip(names, paths) if p.exists() or git(project, "ls-files", "--", n).stdout.strip()]
    if not names:
        return None, ["note: nothing to commit"]
    added = git(project, "add", "--all", "--force", "--", *names)
    if added.returncode != 0:
        return f"commit failed: {output(added)}", []
    if git(project, "diff", "--cached", "--quiet", "--", *names).returncode == 0:
        return None, ["note: nothing to commit"]
    subject, trailers = message(change, step)
    done = git(project, "commit", "--quiet", "-m", subject, "-m", trailers, "--", *names)
    if done.returncode != 0:
        return f"commit failed: {output(done)}", []
    head = git(project, "rev-parse", "--short", "HEAD").stdout.strip()
    return None, [f"ok: committed {head} {subject}"]


def change_commits(project, change):
    """(full hash, step) of every step commit of the change in the history of HEAD, newest first."""
    if not in_repository(project):
        return []
    log = git(project, "log", "--fixed-strings", f"--grep={CHANGE_TRAILER}: {change}", "--format=%H%x1f%B%x1e")
    if log.returncode != 0:  # no commits yet
        return []
    found = []
    for entry in log.stdout.split("\x1e"):
        if "\x1f" not in entry:
            continue
        sha, body = entry.split("\x1f", 1)
        if not re.search(rf"^{CHANGE_TRAILER}: {re.escape(change)}$", body, re.MULTILINE):
            continue
        step = re.search(rf"^{STEP_TRAILER}: (\S+)$", body, re.MULTILINE)
        if step:
            found.append((sha.strip(), step.group(1)))
    return found


def step_commits(project, change):
    """Step -> the full hash of its latest commit in the history of HEAD."""
    found = {}
    for sha, step in change_commits(project, change):
        found.setdefault(step, sha)
    return found


def change_paths(change):
    """Pathspecs of everything that belongs to the change (ADR-0028)."""
    return [f"openspec/changes/{change}", f"openspec/changes/archive/{ARCHIVED_DATE}-{change}",
            f".openpowers/evidence/{change}", f".openpowers/prompts/{change}"]


def inside(name, change):
    return any(fnmatch.fnmatch(name, spec) or fnmatch.fnmatch(name, spec + "/*") for spec in change_paths(change))


def resolve(project, change, target):
    """The full hash of the commit `target` names (ADR-0028)."""
    commits = change_commits(project, change)
    if not commits:
        raise HistoryError(f"change {change!r} has no step commits in the history of HEAD")
    if target == "start":
        parent = git(project, "rev-parse", "--verify", "--quiet", f"{commits[-1][0]}^")
        if parent.returncode != 0:
            raise HistoryError(f"the first step commit of {change!r} has no parent to go back to")
        return parent.stdout.strip()
    if target in STEPS:
        found = [sha for sha, step in commits if step == target]
        if not found:
            raise HistoryError(f"step {target} of {change!r} has no commit in the history of HEAD")
        return found[0]
    named = git(project, "rev-parse", "--verify", "--quiet", f"{target}^{{commit}}")
    sha = named.stdout.strip() if named.returncode == 0 else None
    if sha not in [c for c, _ in commits]:
        raise HistoryError(f"{target!r} is not a step, `start`, or a step commit of {change!r} in the history of HEAD")
    return sha


def backup(project, change, head):
    """Point a new backup ref at `head`; return its name."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for n in range(100):
        ref = f"refs/openpowers/backup/{change}/{stamp}" + (f"-{n}" if n else "")
        if git(project, "update-ref", ref, head, "").returncode == 0:
            return ref
    raise HistoryError("could not create a backup ref")


def reset(project, change, target):
    """Return the change to the state after a step (ADR-0028). Return the lines to print."""
    if not in_repository(project):
        raise HistoryError("not a git repository; reset needs the step commits (ADR-0027)")
    if not enabled(project):
        raise HistoryError("step commits are off in .openpowers/config.json; there is nothing to reset to")
    current = git(project, "branch", "--show-current").stdout.strip()
    if not current:
        raise HistoryError("HEAD is detached; check out the change's branch")
    if current in MAIN_BRANCHES:
        raise HistoryError(f"on branch {current}; reset works on the change's branch, never on {current}")
    sha = resolve(project, change, target)

    changed = git(project, "diff", "--name-only", "-z", "HEAD", "--").stdout.split("\0")
    changed = [name for name in changed if name]
    theirs = [name for name in changed if not inside(name, change)]
    if theirs:
        raise HistoryError("uncommitted changes outside the change would be lost; commit or stash them: "
                           + ", ".join(theirs))
    if git(project, "rev-parse", "--verify", "--quiet", "@{upstream}").returncode == 0:
        shared = git(project, "merge-base", "HEAD", "@{upstream}").stdout.strip()
        if shared and git(project, "rev-list", "--count", f"{sha}..{shared}").stdout.strip() != "0":
            raise HistoryError("the upstream branch has commits after the target; they are pushed, "
                               "so rewriting them is up to you with git")

    head = git(project, "rev-parse", "HEAD").stdout.strip()
    lines = [f"ok: backup {backup(project, change, head)}"]
    log = git(project, "log", "--format=%h %s", f"{sha}..HEAD").stdout.splitlines()
    lines += [f"reset: {entry}" for entry in log]
    lines += [f"discarded: {name}" for name in changed]
    done = git(project, "reset", "--hard", "--quiet", sha)
    if done.returncode != 0:
        raise HistoryError(f"git reset failed: {output(done)}")
    cleaned = git(project, "clean", "-f", "-d", "-x", "--", *change_paths(change))
    lines += [f"removed: {line.removeprefix('Removing ')}" for line in cleaned.stdout.splitlines()]
    where = "before its first step" if target == "start" else f"after {target}"
    lines.append(f"ok: change {change} is {where} ({sha[:7]})")
    lines.append(f"undo: git reset --hard {lines[0].removeprefix('ok: backup ')}")
    return lines
