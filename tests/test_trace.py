import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from openpowers import schema, trace

GRILL = """\
## Method

grilling

## Request

Export todos to CSV.

## Decisions

- D1: Export prints CSV to stdout.
- D2: Header row `id,title,done`.
- D3: Drop the legacy JSON export.

## Out of scope

## Constraints
"""

SPEC = """\
## ADDED Requirements

### Requirement: Export to CSV
The CLI SHALL print all todos to stdout as CSV with header `id,title,done`.
Traces: D1, D2

#### Scenario: Two todos
- **WHEN** the user runs `todo export --csv`
- **THEN** stdout has the header and two rows

## REMOVED Requirements

### Requirement: Legacy JSON export
**Reason**: Replaced by CSV export
**Migration**: Use `todo export --csv`
Traces: D3
"""


class TraceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.change = Path(tmp.name)
        self.write("grill.md", GRILL)
        self.write("specs/export/spec.md", SPEC)

    def write(self, name, text):
        path = self.change / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def problems(self, spec=None):
        if spec is not None:
            self.write("specs/export/spec.md", spec)
        return trace.check(self.change).problems


class Check(TraceTest):
    def test_fully_traced_change_passes(self):
        report = trace.check(self.change)
        self.assertEqual(report.problems, [])
        self.assertEqual(
            report.links,
            {
                "specs/export/spec.md: ADDED Requirement 'Export to CSV'": ["D1", "D2"],
                "specs/export/spec.md: REMOVED Requirement 'Legacy JSON export'": ["D3"],
            },
        )

    def test_requirement_without_traces(self):
        problems = self.problems(SPEC.replace("Traces: D1, D2\n", ""))
        self.assertIn("specs/export/spec.md: ADDED Requirement 'Export to CSV' has no `Traces:` line", problems)

    def test_removed_requirement_without_traces(self):
        problems = self.problems(SPEC.replace("Traces: D3\n", ""))
        self.assertIn("specs/export/spec.md: REMOVED Requirement 'Legacy JSON export' has no `Traces:` line", problems)

    def test_decision_not_traced(self):
        problems = self.problems(SPEC.replace("Traces: D1, D2", "Traces: D1"))
        self.assertEqual(problems, ["D2 from grill.md is not traced by any Requirement"])

    def test_unknown_decision(self):
        problems = self.problems(SPEC.replace("Traces: D3", "Traces: D3, D9"))
        self.assertEqual(
            problems,
            ["specs/export/spec.md: REMOVED Requirement 'Legacy JSON export' cites D9, which is not a decision in grill.md"],
        )

    def test_malformed_traces_line(self):
        problems = self.problems(SPEC.replace("Traces: D1, D2", "Traces: D1 and D2"))
        self.assertIn("expected `Traces: D<n>[, D<n>...]`", problems[0])

    def test_traces_after_scenario(self):
        spec = SPEC.replace("Traces: D1, D2\n", "").replace(
            "two rows\n", "two rows\nTraces: D1, D2\n"
        )
        self.assertIn("must be the last line before the first scenario", self.problems(spec)[0])

    def test_two_traces_lines(self):
        problems = self.problems(SPEC.replace("Traces: D1, D2", "Traces: D1\nTraces: D2"))
        self.assertIn("has 2 `Traces:` lines, expected one", problems[0])

    def test_renamed_section_is_not_traced(self):
        spec = SPEC + "\n## RENAMED Requirements\n\n- FROM: `### Requirement: Old`\n- TO: `### Requirement: New`\n"
        self.assertEqual(self.problems(spec), [])

    def test_headings_inside_code_fences_are_ignored(self):
        spec = SPEC.replace("two rows\n", "two rows\n\n```\n### Requirement: Not real\n```\n")
        self.assertEqual(self.problems(spec), [])

    def test_requirements_across_several_spec_files(self):
        self.write("specs/export/spec.md", SPEC.replace("Traces: D1, D2", "Traces: D1"))
        self.write("specs/header/spec.md", "## ADDED Requirements\n\n### Requirement: Header\nIt SHALL.\nTraces: D2\n")
        self.assertEqual(trace.check(self.change).problems, [])

    def test_missing_grill(self):
        (self.change / "grill.md").unlink()
        self.assertIn("grill.md not found", self.problems()[0])

    def test_invalid_grill_is_reported_first(self):
        self.write("grill.md", GRILL.replace("- D2: Header", "- Header"))
        self.assertTrue(self.problems()[0].startswith("grill.md: `## Decisions`: expected"))

    def test_no_specs(self):
        shutil.rmtree(self.change / "specs")
        self.assertIn("no spec files under", self.problems()[0])


@unittest.skipUnless(shutil.which("openspec"), "openspec is not installed")
class TraceWithRealOpenspec(unittest.TestCase):
    """A change that passes the trace check must also pass `openspec validate`."""

    def test_traced_change_is_valid_openspec(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            schema.generate(project)
            (project / "openspec" / "config.yaml").write_text("schema: spec-driven\n")
            subprocess.run(
                ["openspec", "new", "change", "demo", "--schema", "openpowers"], cwd=project, capture_output=True, check=True
            )
            change = project / "openspec" / "changes" / "demo"
            (change / "grill.md").write_text(GRILL)
            (change / "proposal.md").write_text("## Why\n\nUsers need CSV.\n\n## What Changes\n\n- Add CSV export.\n")
            (change / "specs" / "export").mkdir(parents=True)
            (change / "specs" / "export" / "spec.md").write_text(SPEC.split("## REMOVED")[0])
            (change / "grill.md").write_text(GRILL.replace("- D3: Drop the legacy JSON export.\n", ""))

            self.assertEqual(trace.check(change).problems, [])
            out = subprocess.run(
                ["openspec", "validate", "demo", "--json"], cwd=project, capture_output=True, text=True
            )
            self.assertTrue(json.loads(out.stdout)["items"][0]["valid"], out.stdout)


MAIN = """\
### Requirement: Export to CSV
The CLI SHALL print CSV.

Traces: D1, D2

#### Scenario: Two todos
- **WHEN** export runs
- **THEN** CSV is printed

### Requirement: Legacy
Removed text.
Traces: D3
"""

STRIPPED = """\
### Requirement: Export to CSV
The CLI SHALL print CSV.

#### Scenario: Two todos
- **WHEN** export runs
- **THEN** CSV is printed

### Requirement: Legacy
Removed text.
"""


class Strip(unittest.TestCase):
    def test_deletes_traces_and_the_doubled_blank_line(self):
        self.assertEqual(trace.strip(MAIN), (STRIPPED, 2))

    def test_leaves_other_text_alone(self):
        text = "Traces: see D1\n  Traces: D1\nTraces: D1 and more\n"
        self.assertEqual(trace.strip(text), (text, 0))

    def test_skips_fenced_code(self):
        text = "```\nTraces: D1\n```\n"
        self.assertEqual(trace.strip(text), (text, 0))

    def test_second_run_changes_nothing(self):
        self.assertEqual(trace.strip(STRIPPED), (STRIPPED, 0))

    def test_main_specs(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            specs = project / "openspec" / "specs"
            (specs / "a").mkdir(parents=True)
            (specs / "b").mkdir()
            (specs / "a" / "spec.md").write_text(MAIN)
            (specs / "b" / "spec.md").write_text(STRIPPED)
            self.assertEqual(trace.strip_main_specs(project), {"openspec/specs/a/spec.md": 2})
            self.assertEqual((specs / "a" / "spec.md").read_text(), STRIPPED)
            self.assertEqual(trace.strip_main_specs(project), {})


if __name__ == "__main__":
    unittest.main()
