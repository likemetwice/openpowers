"""Deterministic format check for grill.md: the evidence for the grill artifact's instruction."""

import re

METHOD = "Method"
REQUEST = "Request"
# Section heading -> the ID prefix every line in it must carry.
ID_SECTIONS = {"Decisions": "D", "Out of scope": "X", "Constraints": "C"}
SECTIONS = [METHOD, REQUEST, *ID_SECTIONS]

# The skills a grill interview may run through (ADR-0025).
METHODS = ("grilling", "brainstorming", "explore")
# With the brainstorming method, every entry ends with a verbatim quote from brainstorm.md.
SOURCE_QUOTE = re.compile(r' \(source: "(.+)"\)$')


def sections(text):
    """Map each `## Heading` to the non-blank lines under it."""
    result, current = {}, None
    for line in text.splitlines():
        heading = re.match(r"##\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1)
            result.setdefault(current, [])
        elif current is not None and line.strip():
            result[current].append(line.rstrip())
    return result


def check(text):
    """Return format problems in grill.md; an empty list means the format is right."""
    found = sections(text)
    problems = [f"missing section `## {name}`" for name in SECTIONS if name not in found]

    if METHOD in found and found[METHOD] not in [[m] for m in METHODS]:
        problems.append(f"`## {METHOD}` must be one line: {', '.join(f'`{m}`' for m in METHODS)}")

    if REQUEST in found and not found[REQUEST]:
        problems.append("`## Request` is empty")

    seen = set()
    for name, prefix in ID_SECTIONS.items():
        for line in found.get(name, []):
            item = re.fullmatch(rf"- ({prefix}\d+): \S.*", line)
            if not item:
                problems.append(f"`## {name}`: expected `- {prefix}<n>: <text>`, got {line!r}")
            elif item.group(1) in seen:
                problems.append(f"duplicate ID {item.group(1)}")
            else:
                seen.add(item.group(1))

    if "Decisions" in found and not found["Decisions"]:
        problems.append("`## Decisions` has no decisions")
    return problems


def method(text):
    """The method in `## Method`, or None if it is not exactly one known method."""
    lines = sections(text).get(METHOD, [])
    return lines[0] if len(lines) == 1 and lines[0] in METHODS else None


def normalize(text):
    """Text with every run of whitespace as one space, so line wraps do not break a quote."""
    return " ".join(text.split())


def quote_problems(text, source):
    """Every entry ends with a source quote that occurs in `source` (brainstorm.md)."""
    haystack = normalize(source)
    problems = []
    for entry_id, entry in entries(text).items():
        quote = SOURCE_QUOTE.search(entry)
        if not quote:
            problems.append(f'{entry_id} has no source quote; end it with (source: "<quote from brainstorm.md>")')
        elif normalize(quote.group(1)) not in haystack:
            problems.append(f"{entry_id}: source quote not found in brainstorm.md: {quote.group(1)!r}")
    return problems


def decision_ids(text):
    """The D<n> IDs declared in `## Decisions`, in file order."""
    return [i for i in ids(text) if i.startswith("D")]


def ids(text):
    """Every D<n>, X<n> and C<n> ID declared in its own section, in file order."""
    return list(entries(text))


def entries(text):
    """ID -> entry text for every D<n>, X<n> and C<n> declared in its own section, in file order."""
    found = sections(text)
    return {
        m.group(1): m.group(2)
        for name, prefix in ID_SECTIONS.items()
        for line in found.get(name, [])
        if (m := re.fullmatch(rf"- ({prefix}\d+): (\S.*)", line))
    }
