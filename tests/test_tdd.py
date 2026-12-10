import tempfile
import unittest
from pathlib import Path

from openpowers import tdd

REPORT = """\
# Task 1 report

## TDD Evidence
- RED: `npm run test:unit` — TS2307 Cannot find module '../../src/emptyTree', expected before the provider exists
- GREEN: `npm run test:unit` — pass 2, fail 0
"""


class Evidence(unittest.TestCase):
    def test_reads_list_items_and_plain_lines(self):
        found = tdd.evidence(REPORT + "No test: none\n")
        self.assertEqual(set(found), {"RED", "GREEN", "No test"})
        self.assertTrue(found["RED"].startswith("`npm run test:unit`"))

    def test_ignores_empty_lines_and_other_labels(self):
        self.assertEqual(tdd.evidence("RED:\nGREEN:   \nRuling: x\nred: lower case\n"), {})


class Check(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())

    def write(self, task, text):
        (self.directory / tdd.report_name(task)).write_text(text)

    def test_passes_with_red_and_green_or_no_test(self):
        self.write("1", REPORT)
        self.write("2", "No test: editor configuration, checked by hand\n")
        self.assertEqual(tdd.check(self.directory, ["1", "2"]), [])

    def test_missing_report(self):
        self.assertEqual(
            tdd.check(self.directory, ["3"]),
            ["apply-reports/task-3-report.md not found; copy the SDD implementer report there"],
        )

    def test_green_without_red(self):
        self.write("1", "GREEN: npm test — ok\n")
        [problem] = tdd.check(self.directory, ["1"])
        self.assertIn("has no `RED:` line;", problem)

    def test_report_without_evidence(self):
        self.write("1", "Status: complete.\n")
        [problem] = tdd.check(self.directory, ["1"])
        self.assertIn("has no `RED:` line and no `GREEN:` line;", problem)


if __name__ == "__main__":
    unittest.main()
