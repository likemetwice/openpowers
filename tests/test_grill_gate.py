import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_grill import VALID

BIN = Path(__file__).resolve().parent.parent / "bin" / "openpowers"


class GrillPost(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve()
        self.change = self.project / "openspec" / "changes" / "add-csv-export"
        self.change.mkdir(parents=True)
        self.record = self.project / ".openpowers" / "evidence" / "add-csv-export" / "grill.json"

    def run_gate(self, *args):
        return subprocess.run(
            [sys.executable, BIN, "grill", *args], cwd=self.project, capture_output=True, text=True
        )

    def evidence(self):
        return json.loads(self.record.read_text())

    def test_valid_grill_passes_and_records_hash(self):
        (self.change / "grill.md").write_text(VALID)
        result = self.run_gate("--change", "add-csv-export", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("grill --post passed", result.stdout)
        record = self.evidence()
        self.assertEqual(record["pass"], True)
        self.assertEqual(record["problems"], [])
        self.assertEqual(list(record["files"]), ["openspec/changes/add-csv-export/grill.md"])
        self.assertEqual(len(record["files"]["openspec/changes/add-csv-export/grill.md"]), 64)

    def test_bad_format_fails_and_records_problems(self):
        (self.change / "grill.md").write_text(VALID.replace("- D2: Columns", "- Columns"))
        result = self.run_gate("--change", "add-csv-export", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: grill.md: `## Decisions`: expected", result.stderr)
        self.assertEqual(self.evidence()["pass"], False)

    def test_missing_grill_fails(self):
        result = self.run_gate("--change", "add-csv-export", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("openspec/changes/add-csv-export/grill.md not found", result.stderr)
        self.assertEqual(self.evidence()["files"], {})

    def test_unknown_change_fails_without_evidence(self):
        result = self.run_gate("--change", "nope", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("change 'nope' not found", result.stderr)
        self.assertFalse((self.project / ".openpowers").exists())

    def test_change_name_must_be_kebab_case(self):
        result = self.run_gate("--change", "../etc", "--post")
        self.assertEqual(result.returncode, 2)
        self.assertIn("use kebab-case", result.stderr)

    def test_post_flag_is_required(self):
        self.assertEqual(self.run_gate("--change", "add-csv-export").returncode, 2)


class GrillPre(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.project = root / "project"
        self.change = self.project / "openspec" / "changes" / "add-csv-export"
        (self.project / "openspec" / "schemas" / "openpowers").mkdir(parents=True)
        (self.project / "openspec" / "schemas" / "openpowers" / "schema.yaml").write_text("name: openpowers\n")
        (self.project / "openspec" / "config.yaml").write_text("schema: spec-driven\n")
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

    def run_pre(self):
        env = {"PATH": str(self.bin)}
        return subprocess.run(
            [sys.executable, BIN, "grill", "--change", "add-csv-export", "--pre"],
            cwd=self.project, env=env, capture_output=True, text=True,
        )

    def test_creates_change_on_openpowers_schema(self):
        result = self.run_pre()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.log.read_text(), "new change add-csv-export --schema openpowers\n")
        self.assertIn("ok: created change add-csv-export", result.stdout)
        self.assertIn("grill --pre passed; write openspec/changes/add-csv-export/grill.md", result.stdout)

    def test_existing_openpowers_change_is_reused(self):
        self.change.mkdir(parents=True)
        (self.change / ".openspec.yaml").write_text("schema: openpowers\ncreated: 2026-11-30\n")
        result = self.run_pre()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.log.exists())

    def test_existing_change_on_other_schema_fails(self):
        self.change.mkdir(parents=True)
        (self.change / ".openspec.yaml").write_text("schema: spec-driven\n")
        result = self.run_pre()
        self.assertEqual(result.returncode, 1)
        self.assertIn("uses schema 'spec-driven', not 'openpowers'", result.stderr)

    def test_fails_when_project_not_initialized(self):
        (self.project / "openspec" / "config.yaml").unlink()
        result = self.run_pre()
        self.assertEqual(result.returncode, 1)
        self.assertIn("openspec/config.yaml not found; run `openpowers init`", result.stderr)
        self.assertFalse(self.log.exists())

    def test_fails_without_generated_schema(self):
        (self.project / "openspec" / "schemas" / "openpowers" / "schema.yaml").unlink()
        result = self.run_pre()
        self.assertEqual(result.returncode, 1)
        self.assertIn("schema openpowers not found", result.stderr)

    def test_pre_and_post_together_are_rejected(self):
        result = subprocess.run(
            [sys.executable, BIN, "grill", "--change", "add-csv-export", "--pre", "--post"],
            cwd=self.project, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
