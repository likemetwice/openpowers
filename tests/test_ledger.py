import unittest

from openpowers import ledger

LEDGER = """\
# SDD ledger — plan: openspec/changes/add-csv-export/plan.md

Ruling: header row always written — D4 — cheap to revert
Task 1: complete (commits 1a2b3c4..5d6e7f8, review clean)
Task 2: complete (commits 5d6e7f8..9abcdef, 1 parked)
"""


class Completed(unittest.TestCase):
    def test_reads_both_completion_forms(self):
        self.assertEqual(
            ledger.completed(LEDGER),
            {"1": ("1a2b3c4", "5d6e7f8"), "2": ("5d6e7f8", "9abcdef")},
        )

    def test_ignores_other_lines(self):
        self.assertEqual(ledger.completed("Task 3: started\nRuling: x\n"), {})


if __name__ == "__main__":
    unittest.main()
