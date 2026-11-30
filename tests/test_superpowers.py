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
        self.home = Path(tmp.name)

    def install(self, version, text=BUILDER_CHECK):
        root = self.home / f".cache/opencode/npm/git-superpowers-abc/{version}/node_modules/superpowers"
        (root / "skills/brainstorming").mkdir(parents=True)
        (root / superpowers.BUILDER_CHECK).write_text(text)
        return root

    def test_fills_placeholders_from_the_prompt_block(self):
        self.install("1")
        text = superpowers.builder_check_prompt(self.home, "software engineer", "spec.md")
        self.assertEqual(
            text,
            "You are a talented software engineer. Read spec.md.\nReport only the questions you'd still need answered.\n",
        )

    def test_newest_install_wins(self):
        old = self.install("1", BUILDER_CHECK.replace("Report only", "OLD"))
        new = self.install("2")
        os.utime(old, (time.time() - 100, time.time() - 100))
        self.assertEqual(superpowers.find_root(self.home), new)

    def test_not_installed(self):
        with self.assertRaisesRegex(superpowers.SuperpowersError, "installed superpowers plugin not found"):
            superpowers.builder_check_prompt(self.home, "x", "y")

    def test_changed_format_is_reported(self):
        self.install("1", "no fenced prompt here\n")
        with self.assertRaisesRegex(superpowers.SuperpowersError, "format may have changed"):
            superpowers.builder_check_prompt(self.home, "x", "y")


if __name__ == "__main__":
    unittest.main()
