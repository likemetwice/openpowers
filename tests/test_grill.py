import unittest

from openpowers import grill
from openpowers.schema import TEMPLATES

VALID = """\
## Method

grilling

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

    def test_every_method_is_accepted(self):
        for method in grill.METHODS:
            self.assertEqual(grill.check(VALID.replace("grilling\n", f"{method}\n", 1)), [])

    def test_unknown_method(self):
        problems = grill.check(VALID.replace("grilling\n", "brainstorm\n", 1))
        self.assertEqual(problems, ["`## Method` must be one line: `grilling`, `brainstorming`, `explore`"])

    def test_empty_method(self):
        problems = grill.check(VALID.replace("grilling\n", "", 1))
        self.assertEqual(problems, ["`## Method` must be one line: `grilling`, `brainstorming`, `explore`"])

    def test_missing_method_section(self):
        self.assertEqual(grill.check(VALID.replace("## Method\n\ngrilling\n\n", "")), ["missing section `## Method`"])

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



class Method(unittest.TestCase):
    def test_reads_the_method(self):
        self.assertEqual(grill.method(VALID), "grilling")

    def test_none_when_unknown_or_missing(self):
        self.assertIsNone(grill.method(VALID.replace("grilling\n", "other\n", 1)))
        self.assertIsNone(grill.method(VALID.replace("## Method\n\ngrilling\n\n", "")))


class QuoteProblems(unittest.TestCase):
    SOURCE = "We export to CSV.\nNo import,\n  ever."

    def grill(self, *entries):
        return "## Decisions\n\n" + "\n".join(entries) + "\n"

    def test_quote_found(self):
        text = self.grill('- D1: CSV export. (source: "We export to CSV.")')
        self.assertEqual(grill.quote_problems(text, self.SOURCE), [])

    def test_quote_across_line_wraps(self):
        text = self.grill('- D1: No import. (source: "No import, ever.")')
        self.assertEqual(grill.quote_problems(text, self.SOURCE), [])

    def test_missing_quote(self):
        problems = grill.quote_problems(self.grill("- D1: CSV export."), self.SOURCE)
        self.assertEqual(problems, ['D1 has no source quote; end it with (source: "<quote from brainstorm.md>")'])

    def test_quote_not_in_source(self):
        problems = grill.quote_problems(self.grill('- D1: JSON. (source: "We export to JSON.")'), self.SOURCE)
        self.assertEqual(problems, ["D1: source quote not found in brainstorm.md: 'We export to JSON.'"])


if __name__ == "__main__":
    unittest.main()
