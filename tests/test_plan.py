import unittest

from openpowers import plan

CHANGE = "openspec/changes/add-csv-export"
NAMES = ["Export to CSV", "Legacy JSON export"]

PLAN = """\
# CSV Export Implementation Plan

**Goal:** Export todos as CSV.

**Spec:** openspec/changes/add-csv-export/
**Test command:** `python3 -m unittest`

---

### Task 1: CSV serializer

**Requirements:** Export to CSV

**Files:**
- Create: `todo/export.py`

- [ ] **Step 1: Write the failing test**

```python
### Task 9: not a real heading inside a fence
```

### Task 2: Remove JSON export

**Requirements:** Legacy JSON export; Export to CSV
"""


class Check(unittest.TestCase):
    def test_valid_plan(self):
        self.assertEqual(plan.check(PLAN, CHANGE, NAMES), [])

    def test_tasks_ignore_fenced_headings(self):
        self.assertEqual(list(plan.tasks(PLAN)), ["1", "2"])

    def test_missing_spec_line(self):
        self.assertEqual(plan.check(PLAN.replace("**Spec:**", "Spec:"), CHANGE, NAMES), ["no `**Spec:**` line"])

    def test_spec_line_for_another_change(self):
        problems = plan.check(PLAN.replace("add-csv-export/", "other/"), CHANGE, NAMES)
        self.assertIn("`**Spec:**` must point at openspec/changes/add-csv-export", problems[0])

    def test_no_tasks(self):
        self.assertIn("no `### Task <n>` headings", plan.check("**Spec:** openspec/changes/add-csv-export\n", CHANGE, NAMES))

    def test_missing_test_command(self):
        problems = plan.check(PLAN.replace("**Test command:** `python3 -m unittest`\n", ""), CHANGE, NAMES)
        self.assertEqual(problems, ["no `**Test command:** <command>` line"])

    def test_empty_test_command(self):
        problems = plan.check(PLAN.replace("`python3 -m unittest`", "``"), CHANGE, NAMES)
        self.assertEqual(problems, ["no `**Test command:** <command>` line"])

    def test_test_command_drops_backticks(self):
        self.assertEqual(plan.test_command(PLAN), "python3 -m unittest")

    def test_task_without_requirements_line(self):
        problems = plan.check(PLAN.replace("**Requirements:** Export to CSV\n", ""), CHANGE, NAMES)
        self.assertEqual(problems, ["Task 1 must have exactly one `**Requirements:**` line, found 0"])

    def test_unknown_requirement(self):
        problems = plan.check(PLAN.replace("**Requirements:** Export to CSV\n", "**Requirements:** Export to XML\n"), CHANGE, NAMES)
        self.assertEqual(problems, ["Task 1 cites requirement 'Export to XML', which is not in the specs"])

    def test_requirement_without_task(self):
        problems = plan.check(PLAN.replace("Legacy JSON export; ", ""), CHANGE, NAMES)
        self.assertEqual(problems, ["requirement 'Legacy JSON export' is not implemented by any task"])


if __name__ == "__main__":
    unittest.main()
