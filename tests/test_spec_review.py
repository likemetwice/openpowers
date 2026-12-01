import unittest

from openpowers import grill, spec_review
from tests.test_grill import VALID as GRILL

GRILL_IDS = grill.ids(GRILL)  # D1, D2, X1, C1

CHANGES = """\
## Verdict

CHANGES_REQUIRED

## Findings

- F1: [D1] Requirement "Export to file" contradicts D1 (stdout only); remove it.
- F2: [design] Escaping of commas in titles is undefined; specify RFC 4180.

## Questions

- Q1: Should done todos be exported? A wrong guess changes the CSV.
"""

PASS = "## Verdict\n\nPASS\n\n## Findings\n\n## Questions\n"


class Check(unittest.TestCase):
    def test_changes_required_report_is_valid(self):
        self.assertEqual(spec_review.check(CHANGES, GRILL_IDS), [])
        self.assertEqual(spec_review.verdict(CHANGES), "CHANGES_REQUIRED")

    def test_clean_pass_is_valid(self):
        self.assertEqual(spec_review.check(PASS, GRILL_IDS), [])
        self.assertEqual(spec_review.verdict(PASS), "PASS")

    def test_questions_only_is_valid(self):
        text = CHANGES.replace("- F1: [D1] Requirement \"Export to file\" contradicts D1 (stdout only); remove it.\n", "")
        text = text.replace("- F2: [design] Escaping of commas in titles is undefined; specify RFC 4180.\n", "")
        self.assertEqual(spec_review.check(text, GRILL_IDS), [])

    def test_missing_section(self):
        self.assertEqual(
            spec_review.check(PASS.replace("## Questions\n", ""), GRILL_IDS), ["missing section `## Questions`"]
        )

    def test_unknown_verdict(self):
        problems = spec_review.check(PASS.replace("PASS", "LGTM"), GRILL_IDS)
        self.assertIn("`## Verdict` must be one line, PASS or CHANGES_REQUIRED, got ['LGTM']", problems)
        self.assertIsNone(spec_review.verdict(PASS.replace("PASS", "LGTM")))

    def test_pass_with_findings(self):
        problems = spec_review.check(CHANGES.replace("CHANGES_REQUIRED", "PASS"), GRILL_IDS)
        self.assertEqual(problems, ["verdict PASS with findings or questions; use CHANGES_REQUIRED"])

    def test_changes_required_without_items(self):
        problems = spec_review.check(PASS.replace("PASS", "CHANGES_REQUIRED"), GRILL_IDS)
        self.assertEqual(problems, ["verdict CHANGES_REQUIRED without findings or questions"])

    def test_finding_without_target(self):
        problems = spec_review.check(CHANGES.replace("- F2: [design] ", "- F2: "), GRILL_IDS)
        self.assertIn("expected `- F<n>: [D<n>|X<n>|C<n>|design|spec] <text>`", problems[0])

    def test_finding_points_at_unknown_decision(self):
        problems = spec_review.check(CHANGES.replace("[D1]", "[D9]"), GRILL_IDS)
        self.assertEqual(problems, ["F1 points at D9, which is not in grill.md"])

    def test_finding_can_point_at_out_of_scope_and_constraints(self):
        text = CHANGES.replace("[D1]", "[X1]").replace("[design]", "[C1]")
        self.assertEqual(spec_review.check(text, GRILL_IDS), [])

    def test_malformed_question(self):
        problems = spec_review.check(CHANGES.replace("- Q1: ", "- "), GRILL_IDS)
        self.assertIn("expected `- Q<n>: <text>`", problems[0])

    def test_duplicate_id(self):
        problems = spec_review.check(CHANGES.replace("- F2:", "- F1:"), GRILL_IDS)
        self.assertEqual(problems, ["duplicate ID F1"])


class ItemIds(unittest.TestCase):
    def test_lists_findings_then_questions(self):
        self.assertEqual(spec_review.item_ids(CHANGES), ["F1", "F2", "Q1"])


class GrillIds(unittest.TestCase):
    def test_all_ids_in_file_order(self):
        self.assertEqual(GRILL_IDS, ["D1", "D2", "X1", "C1"])


if __name__ == "__main__":
    unittest.main()
