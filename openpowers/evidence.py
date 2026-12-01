"""Evidence records: what a step's gate checked, and whether it passed (ADR-0007)."""

import hashlib
import json
from datetime import datetime, timezone


def path(project, change, step):
    return project / ".openpowers" / "evidence" / change / f"{step}.json"


def write(project, change, step, problems, files, **extra):
    """Record a gate result, with the sha256 of every file it checked. Return the record's path."""
    record = {
        "step": step,
        "change": change,
        "pass": not problems,
        "problems": problems,
        "files": {
            str(f.relative_to(project)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in files
            if f.is_file()
        },
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **extra,
    }
    target = path(project, change, step)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record, indent=2) + "\n")
    return target


def changed_files(project, record):
    """Files listed in an evidence record whose content changed or that disappeared since."""
    changed = []
    for name, digest in record["files"].items():
        f = project / name
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != digest:
            changed.append(name)
    return changed
