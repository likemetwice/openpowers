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


if __name__ == "__main__":
    unittest.main()
