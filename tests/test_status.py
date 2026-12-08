import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from openpowers import evidence, status

BIN = Path(__file__).resolve().parent.parent / "bin" / "openpowers"
CHANGE = "add-csv-export"


class StatusTest(unittest.TestCase):
    """An initialized project with one openpowers change whose evidence each test writes."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve()
        (self.project / "openspec" / "schemas" / "openpowers").mkdir(parents=True)
        (self.project / "openspec" / "schemas" / "openpowers" / "schema.yaml").write_text("name: openpowers\n")
        (self.project / "openspec" / "config.yaml").write_text("schema: spec-driven\n")
        self.change = self.project / "openspec" / "changes" / CHANGE
        self.make_change(self.change)
        self.clock = 0

    def make_change(self, directory, schema="openpowers"):
        directory.mkdir(parents=True)
        (directory / ".openspec.yaml").write_text(f"schema: {schema}\n")

    def write(self, name, text="x\n"):
        path = self.change / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def record(self, step, passed=True, files=(), **extra):
        """Write an evidence record, each one a second later than the last."""
        problems = [] if passed else [f"{step} is broken"]
        path = evidence.write(self.project, CHANGE, step, problems, list(files), **extra)
        data = json.loads(path.read_text())
        self.clock += 1
        data["checked_at"] = f"2026-12-08T10:00:{self.clock:02d}+00:00"
        path.write_text(json.dumps(data))

    def status(self):
        return status.status(self.project, CHANGE)

    def step(self, name):
        return next(s for s in self.status()["steps"] if s["step"] == name)

    def reach_review(self, verdict):
        """grill and propose passed, then a spec review with `verdict`."""
        self.record("grill-pre", method="grilling")
        self.record("grill", files=[self.write("grill.md")])
        self.record("propose", files=[self.write("proposal.md")])
        self.record("spec-review-pre")
        self.record("spec-review", files=[self.write("spec-review.md")], verdict=verdict)


class Document(StatusTest):
    def test_new_change(self):
        self.assertEqual(self.status(), {
            "version": 1,
            "change": CHANGE,
            "path": f"openspec/changes/{CHANGE}",
            "archived": False,
            "method": None,
            "steps": [
                {"step": s, "state": "pending", "checked_at": None, "commit": None, **({"verdict": None} if s == "spec-review" else {}),
                 "problems": [], "changed": [], "artifacts": []}
                for s in status.STEPS
            ],
            "next": "grill",
        })

    def test_grill_started(self):
        self.record("grill-pre", method="brainstorming")
        document = self.status()
        self.assertEqual(document["method"], "brainstorming")
        self.assertEqual(document["steps"][0]["state"], "started")
        self.assertEqual(document["next"], "grill")

    def test_grill_passed(self):
        self.record("grill-pre", method="grilling")
        self.record("grill", files=[self.write("grill.md")])
        grill = self.step("grill")
        self.assertEqual(grill["state"], "passed")
        self.assertEqual(grill["checked_at"], "2026-12-08T10:00:02+00:00")
        self.assertEqual(grill["artifacts"], [f"openspec/changes/{CHANGE}/grill.md"])
        self.assertEqual(self.status()["next"], "propose")

    def test_failed_step_keeps_its_problems_and_is_next(self):
        self.record("grill", files=[self.write("grill.md")])
        self.record("propose", passed=False)
        propose = self.step("propose")
        self.assertEqual((propose["state"], propose["problems"]), ("failed", ["propose is broken"]))
        self.assertEqual(self.status()["next"], "propose")

    def test_changed_lists_files_edited_after_the_gate(self):
        grill = self.write("grill.md")
        self.record("grill", files=[grill])
        grill.write_text("edited\n")
        self.assertEqual(self.step("grill")["changed"], [f"openspec/changes/{CHANGE}/grill.md"])

    def test_artifacts_of_propose(self):
        for name in ("proposal.md", "design.md", "specs/b/spec.md", "specs/a/spec.md"):
            self.write(name)
        base = f"openspec/changes/{CHANGE}"
        self.assertEqual(self.step("propose")["artifacts"],
                         [f"{base}/proposal.md", f"{base}/design.md", f"{base}/specs/a/spec.md", f"{base}/specs/b/spec.md"])


class ReviewLoop(StatusTest):
    def test_review_started_again_after_a_review(self):
        self.reach_review("CHANGES_REQUIRED")
        self.record("spec-review-pre")
        self.assertEqual(self.step("spec-review")["state"], "started")
        self.assertEqual(self.status()["next"], "spec-review")

    def test_changes_required_leads_to_update_change(self):
        self.reach_review("CHANGES_REQUIRED")
        self.assertEqual(self.step("spec-review")["verdict"], "CHANGES_REQUIRED")
        self.assertEqual(self.status()["next"], "update-change")

    def test_passed_update_change_leads_back_to_review(self):
        self.reach_review("CHANGES_REQUIRED")
        self.record("update-change")
        self.assertEqual(self.status()["next"], "spec-review")

    def test_failed_update_change_is_next_again(self):
        self.reach_review("CHANGES_REQUIRED")
        self.record("update-change", passed=False)
        self.assertEqual(self.status()["next"], "update-change")

    def test_update_change_before_the_latest_review_does_not_count(self):
        self.reach_review("CHANGES_REQUIRED")
        self.record("update-change")
        self.record("spec-review-pre")
        self.record("spec-review", verdict="CHANGES_REQUIRED")
        self.assertEqual(self.status()["next"], "update-change")

    def test_pass_leads_to_plan_then_apply_then_archive(self):
        self.reach_review("PASS")
        self.assertEqual(self.status()["next"], "plan")
        self.record("plan")
        self.assertEqual(self.status()["next"], "apply")
        self.record("apply")
        self.assertEqual(self.status()["next"], "archive")


class Archived(StatusTest):
    def setUp(self):
        super().setUp()
        self.reach_review("PASS")
        self.record("plan")
        self.record("apply")
        self.archived = self.project / "openspec" / "changes" / "archive" / f"2026-12-08-{CHANGE}"
        self.archived.parent.mkdir()
        self.change.rename(self.archived)

    def test_archived_before_archive_post(self):
        document = self.status()
        self.assertTrue(document["archived"])
        self.assertEqual(document["path"], f"openspec/changes/archive/2026-12-08-{CHANGE}")
        self.assertEqual(document["next"], "archive")
        self.assertEqual(self.step("grill")["artifacts"], [f"openspec/changes/archive/2026-12-08-{CHANGE}/grill.md"])
        self.assertTrue(all(s["changed"] == [] for s in document["steps"]))

    def test_archived_after_archive_post(self):
        self.record("archive")
        self.assertIsNone(self.status()["next"])
        self.assertEqual(self.step("archive")["artifacts"], [f"openspec/changes/archive/2026-12-08-{CHANGE}"])


class Errors(StatusTest):
    def assertError(self, message, change=CHANGE):
        with self.assertRaises(status.StatusError) as raised:
            status.status(self.project, change)
        self.assertIn(message, str(raised.exception))

    def test_unknown_change(self):
        self.assertError("change 'other' not found at openspec/changes/other or in the archive", "other")

    def test_change_on_other_schema(self):
        self.make_change(self.project / "openspec" / "changes" / "plain", "spec-driven")
        self.assertError("uses schema 'spec-driven', not 'openpowers'", "plain")

    def test_project_not_initialized(self):
        (self.project / "openspec" / "config.yaml").unlink()
        self.assertError("run `openpowers init`")


class Changes(StatusTest):
    def test_active_then_archived_and_only_openpowers(self):
        self.record("grill", files=[self.write("grill.md")])
        changes = self.project / "openspec" / "changes"
        self.make_change(changes / "a-first")
        self.make_change(changes / "plain", "spec-driven")
        self.make_change(changes / "archive" / "2026-12-01-old-one")
        self.make_change(changes / "archive" / "2026-12-02-old-plain", "spec-driven")
        (changes / "archive" / "not-dated").mkdir()
        self.assertEqual(status.changes(self.project), {"version": 1, "changes": [
            {"change": "a-first", "path": "openspec/changes/a-first", "archived": False, "next": "grill"},
            {"change": CHANGE, "path": f"openspec/changes/{CHANGE}", "archived": False, "next": "propose"},
            {"change": "old-one", "path": "openspec/changes/archive/2026-12-01-old-one", "archived": True,
             "next": "grill"},
        ]})

    def test_no_changes(self):
        (self.change / ".openspec.yaml").unlink()
        self.change.rmdir()
        self.assertEqual(status.changes(self.project), {"version": 1, "changes": []})

    def test_project_not_initialized(self):
        (self.project / "openspec" / "config.yaml").unlink()
        with self.assertRaises(status.StatusError):
            status.changes(self.project)


GRILL = """## Method

grilling

## Request

Export todos to CSV.

## Decisions

- D1: Export writes to stdout only.
- D2: Columns are title and done.
- not an entry

## Out of scope

- X1: Import from CSV.

## Constraints

- C1: Standard library only.
"""

SPEC = """## ADDED Requirements

### Requirement: Export CSV
The CLI SHALL print todos as CSV.
Traces: D1, D2

#### Scenario: Export
- **WHEN** the user exports
- **THEN** CSV is printed

### Requirement: Untraced
No traces here.
"""

PLAN = """# Plan

**Spec:** openspec/changes/add-csv-export
**Test command:** python3 -m unittest

### Task 1: Export
**Requirements:** Export CSV; Untraced

```markdown
### Task 9: inside a fence
```

### Task 2: Docs
"""

LEDGER = "Task 1: complete (commits a1b2c3d..e4f5a6b, 2 files)\n"

REVIEW = """## Verdict

CHANGES_REQUIRED

## Findings

- F1: [D1] Stdout only, but the spec writes a file.
- F2: [nowhere] malformed

## Questions

- Q1: Should done todos be exported?
"""


class Trace(StatusTest):
    def trace(self):
        return status.trace(self.project, CHANGE)

    def test_new_change_is_empty(self):
        self.assertEqual(self.trace(), {"version": 1, "change": CHANGE, "entries": [], "requirements": [],
                                        "tasks": [], "review": None})

    def test_whole_change(self):
        base = f"openspec/changes/{CHANGE}"
        for name, text in (("grill.md", GRILL), ("specs/export/spec.md", SPEC), ("plan.md", PLAN),
                           ("apply-ledger.md", LEDGER), ("spec-review.md", REVIEW)):
            self.write(name, text)
        document = self.trace()
        self.assertEqual(document["entries"], [
            {"id": "D1", "kind": "decision", "text": "Export writes to stdout only.", "file": f"{base}/grill.md", "line": 11},
            {"id": "D2", "kind": "decision", "text": "Columns are title and done.", "file": f"{base}/grill.md", "line": 12},
            {"id": "X1", "kind": "out-of-scope", "text": "Import from CSV.", "file": f"{base}/grill.md", "line": 17},
            {"id": "C1", "kind": "constraint", "text": "Standard library only.", "file": f"{base}/grill.md", "line": 21},
        ])
        spec = f"{base}/specs/export/spec.md"
        self.assertEqual(document["requirements"], [
            {"name": "Export CSV", "section": "ADDED", "traces": ["D1", "D2"], "file": spec, "line": 3},
            {"name": "Untraced", "section": "ADDED", "traces": [], "file": spec, "line": 11},
        ])
        self.assertEqual(document["tasks"], [
            {"id": "1", "requirements": ["Export CSV", "Untraced"], "commits": {"base": "a1b2c3d", "head": "e4f5a6b"},
             "file": f"{base}/plan.md", "line": 6},
            {"id": "2", "requirements": [], "commits": None, "file": f"{base}/plan.md", "line": 13},
        ])
        self.assertEqual(document["review"], {"verdict": "CHANGES_REQUIRED", "file": f"{base}/spec-review.md", "items": [
            {"id": "F1", "kind": "finding", "target": "D1", "text": "Stdout only, but the spec writes a file.", "line": 7},
            {"id": "Q1", "kind": "question", "text": "Should done todos be exported?", "line": 12},
        ]})

    def test_archived_change(self):
        self.write("grill.md", GRILL)
        archived = self.project / "openspec" / "changes" / "archive" / f"2026-12-08-{CHANGE}"
        archived.parent.mkdir()
        self.change.rename(archived)
        self.assertEqual(self.trace()["entries"][0]["file"], f"openspec/changes/archive/2026-12-08-{CHANGE}/grill.md")


class Command(StatusTest):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, BIN, *args], cwd=self.project, capture_output=True, text=True)

    def test_prints_the_document(self):
        self.record("grill-pre", method="grilling")
        result = self.run_cli("status", "--change", CHANGE, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), self.status())

    def test_lists_the_changes(self):
        result = self.run_cli("changes", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), status.changes(self.project))

    def test_prints_the_trace(self):
        self.write("grill.md", GRILL)
        result = self.run_cli("trace", "--change", CHANGE, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), status.trace(self.project, CHANGE))

    def test_error_goes_to_stderr(self):
        result = self.run_cli("status", "--change", "other", "--json")
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertIn("error: change 'other' not found", result.stderr)

    def test_needs_json(self):
        result = self.run_cli("status", "--change", CHANGE)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--json", result.stderr)


if __name__ == "__main__":
    unittest.main()
