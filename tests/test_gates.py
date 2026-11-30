import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_grill import VALID

BIN = Path(__file__).resolve().parent.parent / "bin" / "openpowers"
CHANGE = "add-csv-export"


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

    def make_change(self, schema="openpowers"):
        self.change.mkdir(parents=True)
        (self.change / ".openspec.yaml").write_text(f"schema: {schema}\ncreated: 2026-11-30\n")

    def gate(self, step, *args, change=CHANGE):
        return subprocess.run(
            [sys.executable, BIN, step, "--change", change, *args],
            cwd=self.project, env={"PATH": str(self.bin)}, capture_output=True, text=True,
        )

    def evidence(self, step):
        return json.loads((self.project / ".openpowers" / "evidence" / CHANGE / f"{step}.json").read_text())


class GrillPre(GateTest):
    def test_creates_change_on_openpowers_schema(self):
        result = self.gate("grill", "--pre")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.log.read_text(), f"new change {CHANGE} --schema openpowers\n")
        self.assertIn(f"ok: created change {CHANGE}\ngrill --pre passed\n", result.stdout)
        self.assertIn(f"next: write openspec/changes/{CHANGE}/grill.md", result.stdout)

    def test_existing_openpowers_change_is_reused(self):
        self.make_change()
        result = self.gate("grill", "--pre")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.log.exists())

    def test_existing_change_on_other_schema_fails(self):
        self.make_change("spec-driven")
        result = self.gate("grill", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("uses schema 'spec-driven', not 'openpowers'", result.stderr)

    def test_fails_when_openspec_not_initialized(self):
        (self.project / "openspec" / "config.yaml").unlink()
        result = self.gate("grill", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("openspec/config.yaml not found; run `openpowers init`", result.stderr)
        self.assertFalse(self.log.exists())

    def test_fails_without_generated_schema(self):
        (self.project / "openspec" / "schemas" / "openpowers" / "schema.yaml").unlink()
        result = self.gate("grill", "--pre")
        self.assertEqual(result.returncode, 1)
        self.assertIn("schema openpowers not found", result.stderr)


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

    def test_unknown_change_fails_without_evidence(self):
        result = self.gate("grill", "--post", change="nope")
        self.assertEqual(result.returncode, 1)
        self.assertIn("change 'nope' not found", result.stderr)
        self.assertFalse((self.project / ".openpowers").exists())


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

    def test_unimplemented_gate_says_so(self):
        result = self.gate("propose", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("propose --post is not implemented yet", result.stderr)


if __name__ == "__main__":
    unittest.main()
