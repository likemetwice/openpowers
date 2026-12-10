import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from openpowers import evidence, gates, schema
from tests.test_grill import VALID
from tests.test_spec_review import CHANGES, PASS
from tests.test_trace import GRILL, SPEC

BIN = Path(__file__).resolve().parent.parent / "bin" / "openpowers"
CHANGE = "add-csv-export"
# Commits made by the gates (ADR-0027) need an identity where git has none configured.
GIT_IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}



def turn_off_step_commits(project):
    """Gate tests run outside a git repository; tests/test_history.py covers step commits (ADR-0027)."""
    config = project / ".openpowers" / "config.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text('{"commit_steps": false}\n')


class GateTest(unittest.TestCase):
    """A project that went through `openpowers init`, with one openpowers change."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.project = root / "project"
        (self.project / "openspec" / "schemas" / "openpowers").mkdir(parents=True)
        (self.project / "openspec" / "schemas" / "openpowers" / "schema.yaml").write_text("name: openpowers\n")
        (self.project / "openspec" / "config.yaml").write_text("schema: spec-driven\n")
        self.change = self.project / "openspec" / "changes" / CHANGE
        # Fake openspec: `new change <name> --schema <s>` creates the change like the real one.
        self.bin = root / "bin"
        self.bin.mkdir()
        self.log = root / "openspec.log"
        fake = self.bin / "openspec"
        fake.write_text(
            f'#!/bin/sh\necho "$@" >> "{self.log}"\n'
            'd="openspec/changes/$3"; /bin/mkdir -p "$d" && echo "schema: $5" > "$d/.openspec.yaml"\n'
        )
        fake.chmod(0o755)
        self.home = root / "home"
        self.home.mkdir()
        turn_off_step_commits(self.project)

    def make_change(self, schema="openpowers", method="grilling"):
        """A change that went through `grill --pre --method <method>`."""
        self.change.mkdir(parents=True)
        (self.change / ".openspec.yaml").write_text(f"schema: {schema}\ncreated: 2026-11-30\n")
        evidence.write(self.project, CHANGE, "grill-pre", [], [], method=method)

    def add_skill(self, name, skills_dir=None):
        skill = (skills_dir or self.home / ".agents" / "skills") / name / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(f"---\nname: {name}\n---\n")

    def gate(self, step, *args, change=CHANGE):
        return subprocess.run(
            [sys.executable, BIN, step, "--change", change, *args],
            cwd=self.project, env={"PATH": str(self.bin), "HOME": str(self.home)}, capture_output=True, text=True,
        )

    def evidence(self, step):
        return json.loads((self.project / ".openpowers" / "evidence" / CHANGE / f"{step}.json").read_text())


class GrillPre(GateTest):
    def setUp(self):
        super().setUp()
        self.add_skill("grilling")

    def pre(self, method="grilling"):
        return self.gate("grill", "--pre", "--method", method)

    def test_creates_change_on_openpowers_schema(self):
        result = self.pre()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.log.read_text(), f"new change {CHANGE} --schema openpowers\n")
        self.assertIn(f"ok: created change {CHANGE}\ngrill --pre passed; evidence", result.stdout)
        self.assertIn(f"next: interview the user with the grilling skill, then write openspec/changes/{CHANGE}/grill.md",
                      result.stdout)

    def test_records_the_method(self):
        self.assertEqual(self.pre().returncode, 0)
        self.assertEqual(self.evidence("grill-pre")["method"], "grilling")

    def test_existing_openpowers_change_is_reused(self):
        self.make_change()
        result = self.pre()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.log.exists())

    def test_existing_change_on_other_schema_fails(self):
        self.make_change("spec-driven")
        result = self.pre()
        self.assertEqual(result.returncode, 1)
        self.assertIn("uses schema 'spec-driven', not 'openpowers'", result.stderr)

    def test_fails_when_openspec_not_initialized(self):
        (self.project / "openspec" / "config.yaml").unlink()
        result = self.pre()
        self.assertEqual(result.returncode, 1)
        self.assertIn("openspec/config.yaml not found; run `openpowers init`", result.stderr)
        self.assertFalse(self.log.exists())

    def test_fails_without_generated_schema(self):
        (self.project / "openspec" / "schemas" / "openpowers" / "schema.yaml").unlink()
        result = self.pre()
        self.assertEqual(result.returncode, 1)
        self.assertIn("schema openpowers not found", result.stderr)

    def test_needs_a_method(self):
        result = self.gate("grill", "--pre")
        self.assertEqual(result.returncode, 2)
        self.assertIn("grill --pre needs --method: grilling, brainstorming, explore", result.stderr)
        self.assertFalse(self.log.exists())

    def test_rejects_an_unknown_method(self):
        self.assertEqual(self.pre("brainstorm").returncode, 2)

    def test_method_is_only_for_pre(self):
        result = self.gate("grill", "--post", "--method", "grilling")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--method is only for grill --pre", result.stderr)

    def test_fails_when_grilling_is_not_installed(self):
        shutil.rmtree(self.home / ".agents")
        result = self.pre()
        self.assertEqual(result.returncode, 1)
        self.assertIn("skill grilling for method grilling not found; install it: npx skills@latest add", result.stderr)
        self.assertFalse(self.log.exists())

    def test_brainstorming_needs_the_generated_skill(self):
        self.add_skill("brainstorming")  # the original does not count
        result = self.pre("brainstorming")
        self.assertEqual(result.returncode, 1)
        self.assertIn("skill openpowers-brainstorming for method brainstorming not found; run `openpowers init`",
                      result.stderr)
        self.add_skill("openpowers-brainstorming", self.project / ".agents" / "skills")
        result = self.pre("brainstorming")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("with the openpowers-brainstorming skill and write the design doc to brainstorm.md", result.stdout)

    def test_explore_needs_openspec_explore(self):
        self.assertEqual(self.pre("explore").returncode, 1)
        self.add_skill("openspec-explore", self.project / ".agents" / "skills")
        self.assertEqual(self.pre("explore").returncode, 0)


class GrillPost(GateTest):
    def setUp(self):
        super().setUp()
        self.make_change()

    def test_valid_grill_passes_and_records_hash(self):
        (self.change / "grill.md").write_text(VALID)
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("grill --post passed; evidence", result.stdout)
        record = self.evidence("grill")
        self.assertEqual(record["pass"], True)
        self.assertEqual(record["problems"], [])
        self.assertEqual(list(record["files"]), [f"openspec/changes/{CHANGE}/grill.md"])
        self.assertEqual(len(record["files"][f"openspec/changes/{CHANGE}/grill.md"]), 64)

    def test_bad_format_fails_and_records_problems(self):
        (self.change / "grill.md").write_text(VALID.replace("- D2: Columns", "- Columns"))
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: grill.md: `## Decisions`: expected", result.stderr)
        self.assertEqual(self.evidence("grill")["pass"], False)

    def test_missing_grill_fails(self):
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/grill.md not found", result.stderr)
        self.assertEqual(self.evidence("grill")["files"], {})

    def test_fails_without_pre(self):
        evidence.path(self.project, CHANGE, "grill-pre").unlink()
        (self.change / "grill.md").write_text(VALID)
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"no evidence for grill --pre; run `openpowers grill --change {CHANGE} --pre --method <method>`",
                      result.stderr)

    def test_bad_method_fails(self):
        (self.change / "grill.md").write_text(VALID.replace("grilling\n", "grilling\nexplore\n", 1))
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("`## Method` must be one line: `grilling`, `brainstorming`, `explore`", result.stderr)

    def test_method_must_match_pre(self):
        (self.change / "grill.md").write_text(VALID.replace("grilling\n", "explore\n", 1))
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("`## Method` is explore, but grill --pre was run with --method grilling", result.stderr)

    def test_unknown_change_fails_without_evidence(self):
        result = self.gate("grill", "--post", change="nope")
        self.assertEqual(result.returncode, 1)
        self.assertIn("change 'nope' not found", result.stderr)
        self.assertFalse((self.project / ".openpowers" / "evidence" / "nope").exists())


BRAINSTORM = """\
# CSV export design

We print todos to stdout as CSV, with a header
row `id,title,done`. Importing is not part of this.
"""

BRAINSTORMED = VALID.replace("grilling\n", "brainstorming\n", 1).replace(
    "prints to stdout.", 'prints to stdout. (source: "We print todos to stdout as CSV")').replace(
    "with a header row.", 'with a header row. (source: "with a header row `id,title,done`")').replace(
    "Importing CSV.", 'Importing CSV. (source: "Importing is not part of this.")').replace(
    "Standard library only.", 'Standard library only. (source: "We print todos")')


class GrillPostBrainstorming(GateTest):
    def setUp(self):
        super().setUp()
        self.make_change(method="brainstorming")
        (self.change / "brainstorm.md").write_text(BRAINSTORM)

    def test_quotes_found_across_line_wraps_pass(self):
        (self.change / "grill.md").write_text(BRAINSTORMED)
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"openspec/changes/{CHANGE}/brainstorm.md", self.evidence("grill")["files"])

    def test_entry_without_quote_fails(self):
        (self.change / "grill.md").write_text(BRAINSTORMED.replace(' (source: "Importing is not part of this.")', ""))
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn('grill.md: X1 has no source quote; end it with (source: "<quote from brainstorm.md>")',
                      result.stderr)

    def test_quote_not_in_brainstorm_fails(self):
        (self.change / "grill.md").write_text(BRAINSTORMED.replace("Importing is not part", "Importing is part"))
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("grill.md: X1: source quote not found in brainstorm.md: 'Importing is part of this.'",
                      result.stderr)

    def test_missing_brainstorm_fails(self):
        (self.change / "brainstorm.md").unlink()
        (self.change / "grill.md").write_text(BRAINSTORMED)
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/brainstorm.md not found", result.stderr)


class ProposePre(GateTest):
    def setUp(self):
        super().setUp()
        self.make_change()
        (self.change / "grill.md").write_text(VALID)

    def test_passes_after_grill_passed(self):
        self.assertEqual(self.gate("grill", "--post").returncode, 0)
        result = self.gate("propose", "--pre")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"propose --pre passed\nnext: run openspec-propose for change {CHANGE}", result.stdout)

    def test_fails_without_grill_evidence(self):
        result = self.gate("propose", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"no evidence for step grill; run `openpowers grill --change {CHANGE} --post`", result.stderr)

    def test_fails_when_grill_did_not_pass(self):
        (self.change / "grill.md").write_text(VALID.replace("- D1:", "- D2:"))
        self.gate("grill", "--post")
        result = self.gate("propose", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("step grill did not pass", result.stderr)

    def test_grill_edited_after_post_is_rechecked(self):
        self.gate("grill", "--post")
        (self.change / "grill.md").write_text(VALID.replace("- D2: Columns", "- Columns"))
        result = self.gate("propose", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: grill.md: `## Decisions`: expected", result.stderr)

    def test_fails_for_change_on_other_schema(self):
        (self.change / ".openspec.yaml").write_text("schema: spec-driven\n")
        result = self.gate("propose", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("uses schema 'spec-driven'", result.stderr)


class Arguments(GateTest):
    def test_change_name_must_be_kebab_case(self):
        result = self.gate("grill", "--post", change="../etc")
        self.assertEqual(result.returncode, 2)
        self.assertIn("use kebab-case", result.stderr)

    def test_pre_or_post_is_required(self):
        self.assertEqual(self.gate("grill").returncode, 2)

    def test_pre_and_post_together_are_rejected(self):
        self.assertEqual(self.gate("grill", "--pre", "--post").returncode, 2)


class SpecReviewPost(GateTest):
    def setUp(self):
        super().setUp()
        self.make_change()
        (self.change / "grill.md").write_text(VALID)
        (self.change / "specs" / "export").mkdir(parents=True)
        (self.change / "specs" / "export" / "spec.md").write_text("## ADDED Requirements\n")
        gates.snapshot_review(self.project, CHANGE)

    def post(self, report):
        if report is not None:
            (self.change / "spec-review.md").write_text(report)
        return self.gate("spec-review", "--post")

    def test_pass_points_to_plan_and_records_hashes(self):
        result = self.post(PASS)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"verdict: PASS\nnext: openpowers plan --change {CHANGE} --pre", result.stdout)
        record = self.evidence("spec-review")
        self.assertEqual((record["pass"], record["verdict"]), (True, "PASS"))
        self.assertEqual(
            sorted(record["files"]),
            [f"openspec/changes/{CHANGE}/{n}" for n in ("grill.md", "spec-review.md", "specs/export/spec.md")],
        )

    def test_changes_required_is_a_passing_gate_that_points_to_update_change(self):
        result = self.post(CHANGES)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"verdict: CHANGES_REQUIRED\nnext: openpowers update-change --change {CHANGE} --pre", result.stdout)
        self.assertEqual(self.evidence("spec-review")["verdict"], "CHANGES_REQUIRED")

    def test_bad_format_fails(self):
        result = self.post(PASS.replace("PASS", "LGTM"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: spec-review.md: `## Verdict` must be one line", result.stderr)
        record = self.evidence("spec-review")
        self.assertEqual((record["pass"], record["verdict"]), (False, None))

    def test_finding_must_point_at_a_grill_id(self):
        result = self.post(CHANGES.replace("[D1]", "[D9]"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("F1 points at D9, which is not in grill.md", result.stderr)

    def test_missing_report_fails(self):
        result = self.post(None)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/spec-review.md not found", result.stderr)

    def test_fails_when_no_review_was_started(self):
        (self.project / ".openpowers" / "evidence" / CHANGE / "spec-review-pre.json").unlink()
        result = self.post(PASS)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"no review started; run `openpowers spec-review --change {CHANGE} --pre` first", result.stderr)

    def test_fails_when_the_review_edited_a_spec(self):
        (self.change / "specs" / "export" / "spec.md").write_text("## ADDED Requirements\n\nedited\n")
        result = self.post(PASS)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/specs/export/spec.md changed since `openpowers spec-review --pre`", result.stderr)

    def test_fails_when_the_review_added_a_spec(self):
        (self.change / "specs" / "import").mkdir()
        (self.change / "specs" / "import" / "spec.md").write_text("## ADDED Requirements\n")
        result = self.post(PASS)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/specs/import/spec.md changed since", result.stderr)

    def test_starting_a_review_removes_the_last_report(self):
        (self.change / "spec-review.md").write_text(CHANGES)
        gates.snapshot_review(self.project, CHANGE)
        result = self.post(None)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/spec-review.md not found", result.stderr)

    def test_broken_grill_fails(self):
        (self.change / "grill.md").write_text(VALID.replace("- D1:", "- D2:"))
        result = self.post(PASS)
        self.assertEqual(result.returncode, 1)
        self.assertIn("duplicate ID D2", result.stderr)


class UpdateChangePre(SpecReviewPost):
    def test_passes_after_changes_required(self):
        self.post(CHANGES)
        result = self.gate("update-change", "--pre")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"next: run openspec-update-change for change {CHANGE} to apply {self.change / 'spec-review.md'}", result.stdout)

    def test_fails_without_a_review(self):
        result = self.gate("update-change", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no evidence for step spec-review", result.stderr)

    def test_fails_when_review_passed(self):
        self.post(PASS)
        result = self.gate("update-change", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("spec-review verdict is PASS, this step needs CHANGES_REQUIRED", result.stderr)

    def test_fails_when_review_report_was_malformed(self):
        self.post(CHANGES.replace("CHANGES_REQUIRED", "LGTM"))
        result = self.gate("update-change", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("step spec-review did not pass", result.stderr)

    def test_fails_when_a_reviewed_file_changed(self):
        self.post(CHANGES)
        (self.change / "specs" / "export" / "spec.md").write_text("## ADDED Requirements\n\nedited\n")
        result = self.gate("update-change", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/specs/export/spec.md changed after spec-review", result.stderr)


PROPOSAL = "## Why\n\nUsers need CSV.\n\n## What Changes\n\n- Add CSV export.\n"


class RealChange(unittest.TestCase):
    """A complete, traced openpowers change in a project set up with the installed openspec."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve() / "project"
        self.home = Path(tmp.name).resolve() / "home"
        self.project.mkdir()
        self.home.mkdir()
        turn_off_step_commits(self.project)
        schema.generate(self.project)
        (self.project / "openspec" / "config.yaml").write_text("schema: spec-driven\n")
        subprocess.run(
            ["openspec", "new", "change", CHANGE, "--schema", "openpowers"],
            cwd=self.project, capture_output=True, check=True,
        )
        self.change = self.project / "openspec" / "changes" / CHANGE
        self.write("grill.md", GRILL)
        self.write("proposal.md", PROPOSAL)
        self.write("design.md", "## Context\n\nStdlib csv module.\n")
        self.write("specs/export/spec.md", SPEC)

    def write(self, name, text):
        path = self.change / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def write_apply_reports(self):
        self.write("apply-reports/task-1-report.md", "RED: npm test — failed\nGREEN: npm test — passed\n")
        self.write("apply-reports/task-2-report.md", "No test: documentation only\n")

    def gate(self, step, when):
        env = {**os.environ, "HOME": str(self.home), **GIT_IDENTITY}
        return subprocess.run(
            [sys.executable, BIN, step, "--change", CHANGE, when],
            cwd=self.project, env=env, capture_output=True, text=True,
        )

    def evidence(self, step):
        return json.loads((self.project / ".openpowers" / "evidence" / CHANGE / f"{step}.json").read_text())


@unittest.skipUnless(shutil.which("openspec"), "openspec is not installed")
class ProposePostWithRealOpenspec(RealChange):
    """propose --post runs the installed openspec, so it is tested against it."""

    def post(self):
        return self.gate("propose", "--post")

    def evidence(self):
        return super().evidence("propose")

    def test_complete_traced_change_passes(self):
        result = self.post()
        self.assertEqual(result.returncode, 0, result.stderr)
        record = self.evidence()
        self.assertTrue(record["pass"])
        self.assertEqual(
            sorted(record["files"]),
            [f"openspec/changes/{CHANGE}/{name}" for name in ("design.md", "grill.md", "proposal.md", "specs/export/spec.md")],
        )

    def test_missing_design_fails(self):
        (self.change / "design.md").unlink()
        result = self.post()
        self.assertEqual(result.returncode, 1)
        self.assertIn("artifact design is ready, not done", result.stderr)
        self.assertFalse(self.evidence()["pass"])

    def test_untraced_requirement_fails(self):
        self.write("specs/export/spec.md", SPEC.replace("Traces: D3\n", ""))
        result = self.post()
        self.assertEqual(result.returncode, 1)
        self.assertIn("REMOVED Requirement 'Legacy JSON export' has no `Traces:` line", result.stderr)
        self.assertIn("D3 from grill.md is not traced by any Requirement", result.stderr)

    def test_openspec_validate_errors_fail(self):
        # A requirement without a scenario is an openspec error, independent of tracing.
        spec = SPEC.replace(
            "#### Scenario: Two todos\n- **WHEN** the user runs `todo export --csv`\n- **THEN** stdout has the header and two rows\n",
            "",
        )
        self.write("specs/export/spec.md", spec)
        result = self.post()
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: openspec validate:", result.stderr)


@unittest.skipUnless(shutil.which("openspec"), "openspec is not installed")
class UpdateChangePostWithRealOpenspec(RealChange):
    REVIEW = CHANGES  # F1, F2 and Q1

    def setUp(self):
        super().setUp()
        gates.snapshot_review(self.project, CHANGE)
        self.write("spec-review.md", self.REVIEW)
        self.assertEqual(self.gate("spec-review", "--post").returncode, 0)

    def add_decision(self, entry, trace=True):
        self.write("grill.md", GRILL.replace("## Out of scope", f"{entry}\n\n## Out of scope"))
        if trace:
            self.write("specs/export/spec.md", SPEC.replace("Traces: D1, D2", "Traces: D1, D2, D4"))

    def test_traced_update_passes_and_points_back_to_spec_review(self):
        result = self.gate("update-change", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"next: openpowers spec-review --change {CHANGE} --pre", result.stdout)
        self.assertTrue(self.evidence("update-change")["pass"])

    def test_new_decision_answering_a_question_passes(self):
        self.add_decision("- D4: Done todos are exported. (Q1)")
        result = self.gate("update-change", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_new_decision_not_yet_traced_fails(self):
        self.add_decision("- D4: Done todos are exported. (Q1)", trace=False)
        result = self.gate("update-change", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("D4 from grill.md is not traced by any Requirement", result.stderr)

    def test_new_decision_without_review_item_fails(self):
        self.add_decision("- D4: Done todos are exported.")
        result = self.gate("update-change", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("new entry D4 must end with the review item it answers, like (F1) or (Q1)", result.stderr)

    def test_new_decision_answering_an_unknown_item_fails(self):
        self.add_decision("- D4: Done todos are exported. (Q9)")
        result = self.gate("update-change", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("D4 answers Q9, which is not in spec-review.md", result.stderr)

    def test_removed_decision_fails(self):
        self.write("grill.md", GRILL.replace("- D3: Drop the legacy JSON export.\n", ""))
        self.write("specs/export/spec.md", SPEC.replace("Traces: D3", "Traces: D1"))
        result = self.gate("update-change", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("grill.md: D3 was removed; never remove or renumber entries", result.stderr)


@unittest.skipUnless(shutil.which("openspec"), "openspec is not installed")
class PlanPreWithRealOpenspec(RealChange):
    def review(self, report):
        gates.snapshot_review(self.project, CHANGE)
        self.write("spec-review.md", report)
        self.assertEqual(self.gate("spec-review", "--post").returncode, 0)

    def test_passes_after_a_passing_review(self):
        self.review(PASS)
        result = self.gate("plan", "--pre")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"next: run superpowers writing-plans for the spec in {self.change}", result.stdout)
        self.assertIn(f"save the plan to {self.change / 'plan.md'}", result.stdout)

    def test_fails_after_changes_required(self):
        self.review(CHANGES)
        result = self.gate("plan", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("spec-review verdict is CHANGES_REQUIRED, this step needs PASS", result.stderr)

    def test_fails_when_spec_changed_after_review(self):
        self.review(PASS)
        self.write("design.md", "## Context\n\nChanged after the review.\n")
        result = self.gate("plan", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/design.md changed after spec-review", result.stderr)

    def test_verdict_comes_from_the_report_not_the_evidence(self):
        self.review(CHANGES)
        record = self.project / ".openpowers" / "evidence" / CHANGE / "spec-review.json"
        record.write_text(record.read_text().replace('"CHANGES_REQUIRED"', '"PASS"'))
        result = self.gate("plan", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("spec-review verdict is CHANGES_REQUIRED, this step needs PASS", result.stderr)

    def test_fails_without_a_review(self):
        result = self.gate("plan", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no evidence for step spec-review", result.stderr)


@unittest.skipUnless(shutil.which("openspec"), "openspec is not installed")
class PlanPostWithRealOpenspec(RealChange):
    def setUp(self):
        super().setUp()
        gates.snapshot_review(self.project, CHANGE)
        self.write("spec-review.md", PASS)
        self.assertEqual(self.gate("spec-review", "--post").returncode, 0)

    def test_plan_covering_every_requirement_passes(self):
        from tests.test_plan import PLAN

        self.write("plan.md", PLAN)
        result = self.gate("plan", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"next: openpowers apply --change {CHANGE} --pre", result.stdout)
        self.assertIn(f"openspec/changes/{CHANGE}/plan.md", self.evidence("plan")["files"])

    def test_uncovered_requirement_fails(self):
        from tests.test_plan import PLAN

        self.write("plan.md", PLAN.replace("Legacy JSON export; ", ""))
        result = self.gate("plan", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("plan.md: requirement 'Legacy JSON export' is not implemented by any task", result.stderr)

    def test_missing_plan_fails(self):
        result = self.gate("plan", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/plan.md not found", result.stderr)

    def test_spec_edited_while_planning_fails(self):
        from tests.test_plan import PLAN

        self.write("plan.md", PLAN)
        self.write("specs/export/spec.md", SPEC + "\n")
        result = self.gate("plan", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("spec.md changed after spec-review", result.stderr)


@unittest.skipUnless(shutil.which("openspec") and shutil.which("git"), "openspec or git is not installed")
class ApplyPreWithRealOpenspec(RealChange):
    def setUp(self):
        super().setUp()
        from tests.test_plan import PLAN

        gates.snapshot_review(self.project, CHANGE)
        self.write("spec-review.md", PASS)
        self.assertEqual(self.gate("spec-review", "--post").returncode, 0)
        self.write("plan.md", PLAN)
        self.assertEqual(self.gate("plan", "--post").returncode, 0)

    def git(self, *args):
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=self.project, capture_output=True, check=True
        )

    def test_passes_on_a_feature_branch(self):
        self.git("init", "-q", "-b", CHANGE)
        result = self.gate("apply", "--pre")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"next: run superpowers subagent-driven-development on {self.change / 'plan.md'}", result.stdout)
        self.assertIn(f"copy progress.md to {self.change / 'apply-ledger.md'}", result.stdout)

    def test_refuses_main(self):
        self.git("init", "-q", "-b", "main")
        result = self.gate("apply", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("on branch main; create a feature branch first", result.stderr)

    def test_refuses_detached_head(self):
        self.git("init", "-q", "-b", CHANGE)
        self.git("commit", "-q", "--allow-empty", "-m", "start")
        self.git("checkout", "-q", "--detach")
        result = self.gate("apply", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("HEAD is detached", result.stderr)

    def test_refuses_without_git(self):
        result = self.gate("apply", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("not a git repository", result.stderr)

    def test_refuses_plan_edited_after_plan_post(self):
        self.git("init", "-q", "-b", CHANGE)
        self.write("plan.md", (self.change / "plan.md").read_text() + "\nEdited.\n")
        result = self.gate("apply", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/plan.md changed after plan", result.stderr)


@unittest.skipUnless(shutil.which("openspec") and shutil.which("git"), "openspec or git is not installed")
class ApplyPostWithRealOpenspec(RealChange):
    def setUp(self):
        super().setUp()
        gates.snapshot_review(self.project, CHANGE)
        self.write("spec-review.md", PASS)
        self.assertEqual(self.gate("spec-review", "--post").returncode, 0)
        self.use_test_command("true")
        self.git("init", "-q", "-b", CHANGE)
        self.commits = []
        for task in ("1", "2"):
            self.git("commit", "-q", "--allow-empty", "-m", f"task {task}")
            self.commits.append(self.git("rev-parse", "--short", "HEAD"))
        self.write_apply_reports()

    def use_test_command(self, command):
        from tests.test_plan import PLAN

        self.write("plan.md", PLAN.replace("`python3 -m unittest`", f"`{command}`"))
        self.assertEqual(self.gate("plan", "--post").returncode, 0)

    def git(self, *args):
        result = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=self.project, capture_output=True, text=True, check=True,
        )
        return result.stdout.strip()

    def ledger(self, *lines):
        self.write("apply-ledger.md", "# SDD ledger — plan: plan.md\n\n" + "\n".join(lines) + "\n")

    def complete(self, task, base, head):
        return f"Task {task}: complete (commits {base}..{head}, review clean)"

    def test_complete_ledger_and_green_tests_pass(self):
        first, second = self.commits
        self.ledger(self.complete("1", first, first), self.complete("2", first, second))
        result = self.gate("apply", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"next: openpowers archive --change {CHANGE} --pre", result.stdout)
        self.assertEqual(self.evidence("apply")["tests"], {"command": "true", "exit": 0})
        for task in ("1", "2"):
            self.assertIn(f"openspec/changes/{CHANGE}/apply-reports/task-{task}-report.md",
                          self.evidence("apply")["files"])

    def test_refuses_missing_and_incomplete_reports_even_when_tests_pass(self):
        first, second = self.commits
        self.ledger(self.complete("1", first, first), self.complete("2", first, second))
        (self.change / "apply-reports/task-1-report.md").unlink()
        self.write("apply-reports/task-2-report.md", "GREEN: npm test — passed\n")
        result = self.gate("apply", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("apply-reports/task-1-report.md not found", result.stderr)
        self.assertIn("apply-reports/task-2-report.md has no `RED:` line", result.stderr)
        self.assertEqual(self.evidence("apply")["tests"]["exit"], 0)
        self.write_apply_reports()
        result = self.gate("apply", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_task_missing_from_ledger_fails(self):
        first, _ = self.commits
        self.ledger(self.complete("1", first, first))
        result = self.gate("apply", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("apply-ledger.md: Task 2 has no `Task 2: complete (commits ...)` line", result.stderr)

    def test_commit_outside_history_fails(self):
        first, _ = self.commits
        self.ledger(self.complete("1", first, first), self.complete("2", first, "deadbee"))
        result = self.gate("apply", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Task 2: commit deadbee is not in the history of HEAD", result.stderr)

    def test_missing_ledger_fails(self):
        result = self.gate("apply", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("apply-ledger.md not found; copy the SDD progress.md there", result.stderr)

    def test_failing_tests_fail_with_their_output(self):
        self.use_test_command("echo boom; false")
        first, second = self.commits
        self.ledger(self.complete("1", first, first), self.complete("2", first, second))
        result = self.gate("apply", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("test command `echo boom; false` failed (1):\nboom", result.stderr)
        self.assertEqual(self.evidence("apply")["tests"]["exit"], 1)


@unittest.skipUnless(shutil.which("openspec") and shutil.which("git"), "openspec or git is not installed")
class ArchiveWithRealOpenspec(RealChange):
    """A change that passed apply, on a feature branch."""

    def setUp(self):
        super().setUp()
        from tests.test_plan import PLAN

        gates.snapshot_review(self.project, CHANGE)
        self.write("spec-review.md", PASS)
        self.assertEqual(self.gate("spec-review", "--post").returncode, 0)
        self.write("plan.md", PLAN.replace("`python3 -m unittest`", "`true`"))
        self.assertEqual(self.gate("plan", "--post").returncode, 0)
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run([*git, "init", "-q", "-b", CHANGE], cwd=self.project, check=True)
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "task"], cwd=self.project, check=True)
        head = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=self.project, capture_output=True, text=True, check=True
        ).stdout.strip()
        self.write("apply-ledger.md", "".join(f"Task {t}: complete (commits {head}..{head}, review clean)\n" for t in "12"))
        self.write_apply_reports()
        self.assertEqual(self.gate("apply", "--post").returncode, 0)

    def archive(self):
        subprocess.run(["openspec", "archive", CHANGE, "--yes", "--json"], cwd=self.project, capture_output=True, check=True)
        return next((self.project / "openspec" / "changes" / "archive").iterdir())

    def test_pre_passes_after_apply(self):
        result = self.gate("archive", "--pre")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"next: run openspec-archive-change for {CHANGE}", result.stdout)

    def test_pre_refuses_ledger_edited_after_apply(self):
        self.write("apply-ledger.md", (self.change / "apply-ledger.md").read_text() + "edited\n")
        result = self.gate("archive", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/apply-ledger.md changed after apply", result.stderr)

    def test_pre_refuses_without_apply(self):
        (self.project / ".openpowers" / "evidence" / CHANGE / "apply.json").unlink()
        result = self.gate("archive", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no evidence for step apply", result.stderr)

    def test_pre_refuses_report_edited_after_apply(self):
        self.write("apply-reports/task-2-report.md", "No test: a different reason\n")
        result = self.gate("archive", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("apply-reports/task-2-report.md changed after apply", result.stderr)

    def test_post_refuses_missing_archived_report(self):
        archived = self.archive()
        (archived / "apply-reports/task-1-report.md").unlink()
        result = self.gate("archive", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("apply-reports/task-1-report.md missing or changed since apply", result.stderr)

    def test_post_strips_traces_from_main_specs(self):
        archived = self.archive()
        main = self.project / "openspec" / "specs" / "export" / "spec.md"
        self.assertIn("Traces: D1, D2", main.read_text())
        result = self.gate("archive", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok: removed 1 `Traces:` lines from openspec/specs/export/spec.md", result.stdout)
        self.assertNotIn("Traces:", main.read_text())
        self.assertIn("Traces: D1, D2", (archived / "specs" / "export" / "spec.md").read_text())
        record = self.evidence("archive")
        self.assertEqual(record["archived"], str(archived.relative_to(self.project)))
        self.assertEqual(record["stripped"], {"openspec/specs/export/spec.md": 1})
        self.assertEqual(self.gate("archive", "--post").returncode, 0)

    def test_post_refuses_a_change_not_archived(self):
        result = self.gate("archive", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"change {CHANGE!r} is not archived yet", result.stderr)

    def test_post_refuses_an_archive_missing_the_ledger(self):
        archived = self.archive()
        (archived / "apply-ledger.md").unlink()
        result = self.gate("archive", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"{archived.relative_to(self.project)}/apply-ledger.md not found", result.stderr)


BUILDER_CHECK = """# Builder Check Prompt

```
You are a talented [DOMAIN, e.g. "software engineer"]. Read [DOCUMENT_PATH].
Report only the questions you'd still need answered.
```
"""


@unittest.skipUnless(shutil.which("openspec"), "openspec is not installed")
class SpecReviewPreWithRealOpenspec(RealChange):
    def setUp(self):
        super().setUp()
        plugin = self.home / ".cache/opencode/npm/git-superpowers-abc/123/node_modules/superpowers"
        (plugin / "skills/brainstorming").mkdir(parents=True)
        (plugin / "skills/brainstorming/builder-check-prompt.md").write_text(BUILDER_CHECK)
        self.prompt = self.project / ".openpowers" / "prompts" / CHANGE / "spec-review.md"

    def test_writes_prompt_after_propose_passed(self):
        self.assertEqual(self.gate("propose", "--post").returncode, 0)
        result = self.gate("spec-review", "--pre")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"next: write spec-review.md by following {self.prompt}", result.stdout)
        text = self.prompt.read_text()
        self.assertIn("never from anything said earlier in your conversation", text)
        self.assertIn("## Format of spec-review.md", text)
        self.assertNotIn("subagent", text)
        self.assertIn(f"- {self.change / 'grill.md'}", text)
        self.assertIn(f"- {self.change / 'specs/export/spec.md'}", text)
        self.assertIn("| specs/export/spec.md: ADDED Requirement 'Export to CSV' | D1, D2 |", text)
        self.assertIn("You are a talented software engineer. Read these files of the openspec change", text)
        self.assertNotIn("[DOMAIN", text)
        self.assertIn(f"Write {self.change / 'spec-review.md'}. Do not edit any other file.", text)

    def test_a_report_left_from_the_last_review_cannot_pass(self):
        self.gate("propose", "--post")
        self.write("spec-review.md", PASS)
        self.assertEqual(self.gate("spec-review", "--pre").returncode, 0)
        result = self.gate("spec-review", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"openspec/changes/{CHANGE}/spec-review.md not found", result.stderr)

    def test_a_report_written_after_pre_passes(self):
        self.gate("propose", "--post")
        self.assertEqual(self.gate("spec-review", "--pre").returncode, 0)
        self.write("spec-review.md", PASS)
        result = self.gate("spec-review", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"next: openpowers plan --change {CHANGE} --pre", result.stdout)

    def test_fails_without_propose_evidence(self):
        result = self.gate("spec-review", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no evidence for step propose", result.stderr)
        self.assertFalse(self.prompt.exists())

    def test_spec_broken_after_propose_is_caught(self):
        self.gate("propose", "--post")
        self.write("specs/export/spec.md", SPEC.replace("Traces: D3\n", ""))
        result = self.gate("spec-review", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("has no `Traces:` line", result.stderr)

    def test_fails_when_superpowers_is_not_installed(self):
        self.gate("propose", "--post")
        shutil.rmtree(self.home / ".cache")
        result = self.gate("spec-review", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("superpowers not found", result.stderr)

    def test_reads_builder_check_from_skills_installed_for_codex(self):
        shutil.rmtree(self.home / ".cache")
        brainstorming = self.home / ".agents/skills/brainstorming"
        brainstorming.mkdir(parents=True)
        (brainstorming / "SKILL.md").write_text("---\nname: brainstorming\n---\n")
        (brainstorming / "builder-check-prompt.md").write_text(BUILDER_CHECK)
        self.gate("propose", "--post")
        result = self.gate("spec-review", "--pre")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("You are a talented software engineer.", self.prompt.read_text())


if __name__ == "__main__":
    unittest.main()
