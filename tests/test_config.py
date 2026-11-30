import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from openpowers import config, schema


class Configure(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        (self.project / "openspec").mkdir()
        self.path = self.project / "openspec" / "config.yaml"

    def configure(self, text):
        self.path.write_text(text)
        config.configure(self.project)
        return self.path.read_text()

    def test_replaces_schema_and_keeps_comments(self):
        text = self.configure("schema: spec-driven\n\n# context: |\n#   keep me\n")
        self.assertTrue(text.startswith("schema: openpowers\n"))
        self.assertIn("#   keep me", text)
        self.assertNotIn("spec-driven", text)

    def test_adds_schema_when_missing(self):
        self.assertTrue(self.configure("").startswith("schema: openpowers\n"))

    def test_adds_traces_rule(self):
        text = self.configure("schema: spec-driven\n")
        self.assertIn(config.RULES_BLOCK, text)

    def test_second_run_changes_nothing(self):
        once = self.configure("schema: spec-driven\n")
        self.assertEqual(self.configure(once), once)

    def test_keeps_user_context(self):
        text = self.configure("schema: spec-driven\ncontext: |\n  Use Spanish.\n")
        self.assertIn("context: |\n  Use Spanish.\n", text)

    def test_refuses_to_merge_into_existing_rules(self):
        self.path.write_text("schema: spec-driven\nrules:\n  proposal:\n    - Be short\n")
        with self.assertRaisesRegex(config.ConfigError, "already has its own `rules:`"):
            config.configure(self.project)
        self.assertIn("schema: spec-driven", self.path.read_text())


@unittest.skipUnless(shutil.which("openspec"), "openspec is not installed")
class ConfigureWithRealOpenspec(unittest.TestCase):
    """The rule must reach the instructions openspec hands to propose."""

    def test_rule_reaches_specs_instructions(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            schema.generate(project)
            (project / "openspec" / "config.yaml").write_text("schema: spec-driven\n")
            config.configure(project)
            subprocess.run(["openspec", "new", "change", "demo"], cwd=project, capture_output=True, check=True)
            out = subprocess.run(
                ["openspec", "instructions", "specs", "--change", "demo", "--json"],
                cwd=project, capture_output=True, text=True, check=True,
            )
            data = json.loads(out.stdout)
            self.assertEqual(data["schemaName"], "openpowers")
            self.assertEqual(data["rules"], [config.TRACES_RULE])


if __name__ == "__main__":
    unittest.main()
