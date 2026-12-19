import tempfile
import unittest
from pathlib import Path

from openpowers import skills
from openpowers.schema import TEMPLATES


class InstallSkills(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.skill = self.project / ".agents" / "skills" / "openpowers-spec-review" / "SKILL.md"

    def test_copies_skills(self):
        self.assertEqual(skills.install(self.project), ["openpowers-apply", "openpowers-archive", "openpowers-grill", "openpowers-plan", "openpowers-propose", "openpowers-spec-review", "openpowers-update-change"])
        self.assertTrue(self.skill.read_text().startswith("---\nname: openpowers-spec-review\n"))

    def test_replaces_an_older_copy(self):
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text("old")
        (self.skill.parent / "stale.md").write_text("stale")
        skills.install(self.project)
        self.assertNotEqual(self.skill.read_text(), "old")
        self.assertFalse((self.skill.parent / "stale.md").exists())


class RemoveOldCopies(unittest.TestCase):
    """Skills an init before ADR-0024 put in .opencode/skills would show twice in opencode."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.old = self.project / ".opencode" / "skills"

    def test_removes_only_openpowers_skills(self):
        for name in ("openpowers-grill", "openpowers-plan", "my-skill"):
            (self.old / name).mkdir(parents=True)
            (self.old / name / "SKILL.md").write_text("x")
        self.assertEqual(skills.remove_old_copies(self.project), ["openpowers-grill", "openpowers-plan"])
        self.assertEqual([p.name for p in self.old.iterdir()], ["my-skill"])

    def test_nothing_to_remove(self):
        self.assertEqual(skills.remove_old_copies(self.project), [])


class RemoveRetiredBrainstorming(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.skill = self.project / ".agents/skills/openpowers-brainstorming/SKILL.md"
        self.skill.parent.mkdir(parents=True)

    def test_removes_generated_copy(self):
        self.skill.write_text(f"<!-- {skills.GENERATED_BRAINSTORMING_MARKER} -->\n")
        self.assertTrue(skills.remove_retired_brainstorming(self.project))
        self.assertFalse(self.skill.parent.exists())

    def test_preserves_custom_skill(self):
        self.skill.write_text("---\nname: openpowers-brainstorming\n---\n")
        self.assertFalse(skills.remove_retired_brainstorming(self.project))
        self.assertTrue(self.skill.is_file())


class SpecReviewSkill(unittest.TestCase):
    """The skill follows the CLI's own words, so both must stay in sync."""

    def test_quotes_the_marker_that_spec_review_pre_prints(self):
        import inspect

        from openpowers import gates

        skill = (TEMPLATES / "skills" / "openpowers-spec-review" / "SKILL.md").read_text()
        marker = "write spec-review.md by following"
        self.assertIn(marker, skill)
        self.assertIn(marker, inspect.getsource(gates.spec_review_pre))


class SkillsCallRealGates(unittest.TestCase):
    """Every `openpowers <step> --change <change> --pre|--post` a skill tells the agent to run must exist."""

    def test_every_gate_a_skill_names_exists(self):
        import re

        from openpowers import gates

        for skill in sorted((TEMPLATES / "skills").glob("*/SKILL.md")):
            text = skill.read_text()
            named = set(re.findall(r"openpowers ([a-z-]+) --change <change> --(pre|post)", text))
            self.assertTrue(named, f"{skill.parent.name} names no gate")
            self.assertLessEqual(named, set(gates.GATES), f"{skill.parent.name} names a gate that does not exist")


class GrillSkill(unittest.TestCase):
    """The grill skill invokes the sole accepted interview method."""

    def test_invokes_grilling_without_asking_for_a_method(self):
        from openpowers import gates, grill

        skill = (TEMPLATES / "skills" / "openpowers-grill" / "SKILL.md").read_text()
        self.assertEqual(grill.METHODS, ("grilling",))
        self.assertEqual(gates.GRILL_SKILL, "grilling")
        self.assertIn("openpowers grill --change <change> --pre`", skill)
        self.assertNotIn("--method", skill)
        self.assertIn("the `grilling` skill", skill)
        self.assertNotIn("Ask the user which method", skill)
        self.assertNotIn("brainstorming", skill)
        self.assertNotIn("explore", skill)


class ReviewPrompt(unittest.TestCase):
    """The prompt's example of spec-review.md must pass the script that checks real reports (rule 8)."""

    def test_example_report_passes_the_format_check(self):
        from openpowers import spec_review

        text = (TEMPLATES / "prompts" / "spec-review.md").read_text()
        example = text.split("```markdown\n")[1].split("```")[0]
        self.assertEqual(spec_review.check(example, ["D1"]), [])


if __name__ == "__main__":
    unittest.main()
