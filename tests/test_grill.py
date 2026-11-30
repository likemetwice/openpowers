import unittest

from openpowers import grill
from openpowers.schema import TEMPLATES

VALID = """\
## Request

Export todos to CSV.

## Decisions

- D1: Command `todo export --csv` prints to stdout.
- D2: Columns are `id,title,done` with a header row.

## Out of scope

- X1: Importing CSV.

## Constraints

- C1: Standard library only.
"""


class Check(unittest.TestCase):
    def test_valid_file_has_no_problems(self):
        self.assertEqual(grill.check(VALID), [])

    def test_empty_out_of_scope_and_constraints_are_allowed(self):
        text = VALID.split("## Out of scope")[0] + "## Out of scope\n\n## Constraints\n"
        self.assertEqual(grill.check(text), [])

    def test_unfilled_template_fails(self):
        problems = grill.check((TEMPLATES / "grill.md").read_text())
        self.assertIn("`## Request` is empty", problems)
        self.assertIn("`## Decisions` has no decisions", problems)

    def test_missing_section(self):
        text = VALID.replace("## Constraints\n\n- C1: Standard library only.\n", "")
        self.assertEqual(grill.check(text), ["missing section `## Constraints`"])

    def test_decision_without_id(self):
        text = VALID.replace("- D2: Columns", "- Columns")
        self.assertEqual(len(grill.check(text)), 1)
        self.assertIn("expected `- D<n>: <text>`", grill.check(text)[0])

    def test_prose_in_an_id_section(self):
        text = VALID.replace("- X1: Importing CSV.", "We will not import CSV.")
        self.assertIn("expected `- X<n>: <text>`", grill.check(text)[0])

    def test_id_with_wrong_prefix(self):
        text = VALID.replace("- C1:", "- D3:")
        self.assertIn("expected `- C<n>: <text>`", grill.check(text)[0])

    def test_duplicate_id(self):
        text = VALID.replace("- D2:", "- D1:")
        self.assertEqual(grill.check(text), ["duplicate ID D1"])

    def test_id_without_text(self):
        text = VALID.replace("- D2: Columns are `id,title,done` with a header row.", "- D2:")
        self.assertEqual(len(grill.check(text)), 1)


class DecisionIds(unittest.TestCase):
    def test_lists_decisions_in_order(self):
        self.assertEqual(grill.decision_ids(VALID), ["D1", "D2"])


if __name__ == "__main__":
    unittest.main()
