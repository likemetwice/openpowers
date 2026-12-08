"""Deterministic format check for spec-review.md, the spec review's report (ADR-0005, ADR-0013).

A finding is a defect with an obvious fix; a question is a gap only the user can close.
"""

import re

from openpowers.grill import sections

VERDICTS = ("PASS", "CHANGES_REQUIRED")
SECTIONS = ("Verdict", "Findings", "Questions")
# What a finding may point at: a grill.md ID, or the design or the specs as a whole.
FINDING = re.compile(r"- (F\d+): \[((?:[DXC]\d+)|design|spec)\] (\S.*)")
QUESTION = re.compile(r"- (Q\d+): (\S.*)")


def check(text, grill_ids):
    """Return format problems in spec-review.md; `grill_ids` are the IDs declared in grill.md."""
    found = sections(text)
    problems = [f"missing section `## {name}`" for name in SECTIONS if name not in found]

    verdict = found.get("Verdict", [])
    if "Verdict" in found and verdict not in ([v] for v in VERDICTS):
        problems.append(f"`## Verdict` must be one line, PASS or CHANGES_REQUIRED, got {verdict!r}")

    seen = set()
    for name, pattern, shape in (
        ("Findings", FINDING, "- F<n>: [D<n>|X<n>|C<n>|design|spec] <text>"),
        ("Questions", QUESTION, "- Q<n>: <text>"),
    ):
        for line in found.get(name, []):
            item = pattern.fullmatch(line)
            if not item:
                problems.append(f"`## {name}`: expected `{shape}`, got {line!r}")
            elif item.group(1) in seen:
                problems.append(f"duplicate ID {item.group(1)}")
            else:
                seen.add(item.group(1))
                target = item.group(2) if name == "Findings" else None
                if target and target[0] in "DXC" and target not in grill_ids:
                    problems.append(f"{item.group(1)} points at {target}, which is not in grill.md")

    open_items = found.get("Findings", []) + found.get("Questions", [])
    if verdict == ["PASS"] and open_items:
        problems.append("verdict PASS with findings or questions; use CHANGES_REQUIRED")
    if verdict == ["CHANGES_REQUIRED"] and not open_items:
        problems.append("verdict CHANGES_REQUIRED without findings or questions")
    return problems


def verdict(text):
    """PASS, CHANGES_REQUIRED, or None if the verdict is malformed."""
    lines = sections(text).get("Verdict", [])
    return lines[0] if len(lines) == 1 and lines[0] in VERDICTS else None


def item_ids(text):
    """The F<n> and Q<n> IDs declared in spec-review.md."""
    found = sections(text)
    return [
        m.group(1)
        for name, pattern in (("Findings", FINDING), ("Questions", QUESTION))
        for line in found.get(name, [])
        if (m := pattern.fullmatch(line))
    ]
