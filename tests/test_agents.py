import json
import tempfile
import unittest
from pathlib import Path

from openpowers import agents
from openpowers.schema import TEMPLATES

SUPERPOWERS = "superpowers@git+https://github.com/obra/superpowers.git"


class Install(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.dot_config = self.project / ".opencode" / "opencode.json"

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data))

    def installed(self):
        return json.loads(agents.install(self.project).read_text())

    def test_creates_config_and_prompt(self):
        data = self.installed()
        entry = data["agent"]["spec-reviewer"]
        self.assertEqual(entry["mode"], "subagent")
        self.assertEqual(entry["prompt"], "{file:./prompts/spec-reviewer.md}")
        self.assertEqual(entry["permission"]["edit"], {"*": "deny", "**/spec-review.md": "allow"})
        prompt = self.project / ".opencode" / "prompts" / "spec-reviewer.md"
        self.assertEqual(prompt.read_text(), (TEMPLATES / "prompts" / "spec-reviewer.md").read_text())

    def test_keeps_plugins_and_the_users_model(self):
        self.write(self.dot_config, {"plugins": [SUPERPOWERS], "agent": {"spec-reviewer": {"model": "a/strong"}}})
        data = self.installed()
        self.assertEqual(data["plugins"], [SUPERPOWERS])
        self.assertEqual(data["agent"]["spec-reviewer"]["model"], "a/strong")
        self.assertEqual(data["agent"]["spec-reviewer"]["mode"], "subagent")

    def test_root_config_wins_and_prompt_path_is_relative_to_it(self):
        self.write(self.project / "opencode.json", {"plugin": [SUPERPOWERS]})
        data = self.installed()
        self.assertEqual(data["agent"]["spec-reviewer"]["prompt"], "{file:./.opencode/prompts/spec-reviewer.md}")
        self.assertFalse(self.dot_config.exists())

    def test_second_run_changes_nothing(self):
        once = agents.install(self.project).read_text()
        self.assertEqual(agents.install(self.project).read_text(), once)

    def test_refuses_jsonc(self):
        self.write(self.project / ".opencode" / "opencode.jsonc", "{ // comment\n}")
        with self.assertRaisesRegex(agents.AgentsError, "is JSONC"):
            agents.install(self.project)

    def test_refuses_invalid_json(self):
        self.write(self.dot_config, "{not json")
        with self.assertRaisesRegex(agents.AgentsError, "is not valid JSON"):
            agents.install(self.project)


class InstallSkills(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.skill = self.project / ".opencode" / "skills" / "openpowers-spec-review" / "SKILL.md"

    def test_copies_skills(self):
        self.assertEqual(agents.install_skills(self.project), ["openpowers-apply", "openpowers-archive", "openpowers-grill", "openpowers-plan", "openpowers-propose", "openpowers-spec-review", "openpowers-update-change"])
        self.assertTrue(self.skill.read_text().startswith("---\nname: openpowers-spec-review\n"))

    def test_replaces_an_older_copy(self):
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text("old")
        (self.skill.parent / "stale.md").write_text("stale")
        agents.install_skills(self.project)
        self.assertNotEqual(self.skill.read_text(), "old")
        self.assertFalse((self.skill.parent / "stale.md").exists())


class SpecReviewSkill(unittest.TestCase):
    """The skill follows the CLI's own words, so both must stay in sync."""

    def test_quotes_the_marker_that_spec_review_pre_prints(self):
        import inspect

        from openpowers import gates

        skill = (TEMPLATES / "skills" / "openpowers-spec-review" / "SKILL.md").read_text()
        marker = "start the spec-reviewer subagent with:"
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


class RolePrompt(unittest.TestCase):
    """The prompt's example of spec-review.md must pass the script that checks real reports (rule 8)."""

    def test_example_report_passes_the_format_check(self):
        from openpowers import spec_review

        text = (TEMPLATES / "prompts" / "spec-reviewer.md").read_text()
        example = text.split("```markdown\n")[1].split("```")[0]
        self.assertEqual(spec_review.check(example, ["D1"]), [])


if __name__ == "__main__":
    unittest.main()
