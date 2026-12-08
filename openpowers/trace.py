"""Traceability check: every Requirement cites grill.md decisions, and every decision is cited.

This is the deterministic evidence for TRACES_RULE, which the openpowers schema gives the agent
in the `specs` artifact instruction.
"""

import re
from dataclasses import dataclass, field

from openpowers import grill

TRACES_RULE = (
    "Every Requirement, including REMOVED ones, MUST have exactly one line `Traces: D<n>[, D<n>...]` "
    "listing the grill.md decision IDs it implements, as the last line before its first scenario "
    "(for REMOVED: the last line of the block, after Reason and Migration)"
)
TRACES = re.compile(r"Traces: (D\d+(?:, D\d+)*)")
# Delta sections whose `### Requirement:` blocks must be traced. RENAMED lists FROM/TO pairs, not blocks.
TRACED_SECTIONS = {"ADDED", "MODIFIED", "REMOVED"}


@dataclass
class Requirement:
    file: str
    section: str
    name: str
    line: int = 0  # of the `### Requirement:` heading, from 1
    lines: list = field(default_factory=list)

    @property
    def label(self):
        return f"{self.file}: {self.section} Requirement {self.name!r}"


@dataclass
class Report:
    problems: list
    links: dict  # requirement label -> cited decision IDs


def requirements(path, text):
    """Yield the ADDED/MODIFIED/REMOVED requirement blocks of one delta spec, skipping fenced code."""
    section, current, fenced = None, None, False
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("```"):
            fenced = not fenced
        if fenced or line.startswith("```"):
            if current:
                current.lines.append(line)
            continue
        delta = re.fullmatch(r"## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements\s*", line)
        block = re.fullmatch(r"### Requirement: (.+?)\s*", line)
        if delta or line.startswith("## ") or block:
            if current:
                yield current
            current = None
            if delta or line.startswith("## "):
                section = delta.group(1) if delta else None
            elif section in TRACED_SECTIONS:
                current = Requirement(path, section, block.group(1), number)
        elif current:
            current.lines.append(line)
    if current:
        yield current


def requirement_names(change_dir):
    """Names of every traced Requirement in a change's specs, in file order."""
    return [
        req.name
        for spec in sorted((change_dir / "specs").glob("**/spec.md"))
        for req in requirements(str(spec.relative_to(change_dir)), spec.read_text())
    ]


def cited_ids(req):
    """Check one requirement's Traces line; return (problems, cited IDs)."""
    traces = [line for line in req.lines if line.startswith("Traces:")]
    if not traces:
        return [f"{req.label} has no `Traces:` line"], []
    if len(traces) > 1:
        return [f"{req.label} has {len(traces)} `Traces:` lines, expected one"], []

    match = TRACES.fullmatch(traces[0].rstrip())
    if not match:
        return [f"{req.label}: expected `Traces: D<n>[, D<n>...]`, got {traces[0]!r}"], []

    # The last line before the first scenario (REMOVED blocks have no scenarios: their last line).
    description = []
    for line in req.lines:
        if line.startswith("#### "):
            break
        description.append(line)
    last = [line for line in description if line.strip()][-1:]
    if last != [traces[0]]:
        return [f"{req.label}: `Traces:` must be the last line before the first scenario"], []
    return [], match.group(1).split(", ")


def check(change_dir):
    """Run the traceability check on one openspec change directory."""
    grill_file = change_dir / "grill.md"
    if not grill_file.is_file():
        return Report([f"{grill_file} not found"], {})
    grill_text = grill_file.read_text()
    grill_problems = grill.check(grill_text)
    if grill_problems:
        return Report([f"grill.md: {p}" for p in grill_problems], {})
    decisions = grill.decision_ids(grill_text)

    spec_files = sorted((change_dir / "specs").glob("**/spec.md"))
    if not spec_files:
        return Report([f"no spec files under {change_dir / 'specs'}"], {})

    problems, links = [], {}
    for spec in spec_files:
        name = str(spec.relative_to(change_dir))
        found = list(requirements(name, spec.read_text()))
        if not found:
            problems.append(f"{name} has no requirements")
        for req in found:
            req_problems, ids = cited_ids(req)
            problems += req_problems
            links[req.label] = ids
            problems += [f"{req.label} cites {i}, which is not a decision in grill.md" for i in ids if i not in decisions]

    cited = {i for ids in links.values() for i in ids}
    problems += [f"{d} from grill.md is not traced by any Requirement" for d in decisions if d not in cited]
    return Report(problems, links)


def strip(text):
    """Delete `Traces:` lines outside fenced code, with the blank line each leaves doubled (ADR-0020).

    Returns (new text, number of lines deleted).
    """
    lines = text.splitlines(keepends=True)
    kept, fenced, deleted = [], False, 0
    for i, line in enumerate(lines):
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and TRACES.fullmatch(line.rstrip()):
            deleted += 1
            after = lines[i + 1] if i + 1 < len(lines) else ""
            if kept and not kept[-1].strip() and not after.strip():
                kept.pop()
            continue
        kept.append(line)
    return "".join(kept), deleted


def strip_main_specs(project):
    """Strip `Traces:` lines from every main spec; return {relative path: lines deleted} for changed files."""
    changed = {}
    for spec in sorted((project / "openspec" / "specs").glob("**/spec.md")):
        text, deleted = strip(spec.read_text())
        if deleted:
            spec.write_text(text)
            changed[str(spec.relative_to(project))] = deleted
    return changed
