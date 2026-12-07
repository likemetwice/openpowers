import os
import tempfile
import time
import unittest
from pathlib import Path

from openpowers import superpowers
from tests.test_gates import BUILDER_CHECK


class BuilderCheckPrompt(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "project"
        self.home = Path(tmp.name) / "home"

    def install(self, version, text=BUILDER_CHECK):
        root = self.home / f".cache/opencode/npm/git-superpowers-abc/{version}/node_modules/superpowers"
        (root / "skills/brainstorming").mkdir(parents=True)
        (root / "skills/brainstorming" / superpowers.BUILDER_CHECK).write_text(text)
        return root

    def install_skills(self, skills_dir, text=BUILDER_CHECK):
        """superpowers installed by `npx skills add obra/superpowers` (ADR-0024)."""
        brainstorming = skills_dir / "brainstorming"
        brainstorming.mkdir(parents=True)
        (brainstorming / "SKILL.md").write_text("---\nname: brainstorming\n---\n")
        (brainstorming / superpowers.BUILDER_CHECK).write_text(text)
        return brainstorming

    def test_fills_placeholders_from_the_prompt_block(self):
        self.install("1")
        text = superpowers.builder_check_prompt(self.project, self.home, "software engineer", "spec.md")
        self.assertEqual(
            text,
            "You are a talented software engineer. Read spec.md.\nReport only the questions you'd still need answered.\n",
        )

    def test_newest_install_wins(self):
        old = self.install("1", BUILDER_CHECK.replace("Report only", "OLD"))
        new = self.install("2")
        os.utime(old, (time.time() - 100, time.time() - 100))
        self.assertEqual(superpowers.find_brainstorming(self.project, self.home), new / "skills/brainstorming")

    def test_reads_skills_installed_for_codex(self):
        self.install_skills(self.home / ".agents/skills", BUILDER_CHECK.replace("Report only", "Codex:"))
        text = superpowers.builder_check_prompt(self.project, self.home, "software engineer", "spec.md")
        self.assertIn("Codex: the questions", text)

    def test_project_skills_win_over_global(self):
        self.install_skills(self.home / ".agents/skills")
        project = self.install_skills(self.project / ".agents/skills")
        self.assertEqual(superpowers.find_brainstorming(self.project, self.home), project)

    def test_opencode_plugin_wins_over_skills(self):
        self.install_skills(self.home / ".agents/skills")
        plugin = self.install("1")
        self.assertEqual(superpowers.find_brainstorming(self.project, self.home), plugin / "skills/brainstorming")

    def test_skills_without_builder_check_are_reported(self):
        # The superpowers copy in the Codex plugin marketplace is older and lacks the file.
        (self.install_skills(self.home / ".agents/skills") / superpowers.BUILDER_CHECK).unlink()
        with self.assertRaisesRegex(superpowers.SuperpowersError, "builder-check-prompt.md not found"):
            superpowers.builder_check_prompt(self.project, self.home, "x", "y")

    def test_not_installed(self):
        with self.assertRaisesRegex(superpowers.SuperpowersError, "superpowers not found"):
            superpowers.builder_check_prompt(self.project, self.home, "x", "y")

    def test_changed_format_is_reported(self):
        self.install("1", "no fenced prompt here\n")
        with self.assertRaisesRegex(superpowers.SuperpowersError, "format may have changed"):
            superpowers.builder_check_prompt(self.project, self.home, "x", "y")


if __name__ == "__main__":
    unittest.main()
