import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from openpowers import schema
from openpowers.trace import TRACES_RULE

SCHEMA = """\
name: spec-driven
artifacts:
  - id: proposal
    requires: []
  - id: tasks
    instruction: |
      Tasks.

      - id: not-an-artifact
    requires:
      - proposal
  - id: design
    requires: []

apply:
  requires: [tasks]
  tracks: tasks.md
"""


class RemoveArtifact(unittest.TestCase):
    def test_removes_only_that_entry(self):
        text = schema.remove_artifact(SCHEMA, "tasks")
        self.assertNotIn("- id: tasks", text)
        self.assertNotIn("Tasks.", text)
        self.assertIn("  - id: proposal\n    requires: []\n  - id: design\n", text)
        self.assertIn("apply:", text)

    def test_unknown_artifact_raises(self):
        with self.assertRaisesRegex(schema.SchemaError, "artifact 'nope' not found"):
            schema.remove_artifact(SCHEMA, "nope")


class RemoveTopLevel(unittest.TestCase):
    def test_removes_block_to_end_of_file(self):
        text = schema.remove_top_level(SCHEMA, "apply")
        self.assertNotIn("apply:", text)
        self.assertNotIn("tracks:", text)
        self.assertIn("  - id: design\n", text)

    def test_missing_key_raises(self):
        with self.assertRaisesRegex(schema.SchemaError, "top-level key 'apply' not found"):
            schema.remove_top_level("name: x\n", "apply")


class AddGrillArtifact(unittest.TestCase):
    def test_inserts_grill_before_proposal_and_makes_proposal_require_it(self):
        text = schema.add_grill_artifact(SCHEMA)
        self.assertLess(text.index("  - id: grill\n"), text.index("  - id: proposal\n"))
        proposal = text[text.index("  - id: proposal\n"):text.index("  - id: tasks\n")]
        self.assertEqual(proposal, "  - id: proposal\n    requires:\n      - grill\n")

    def test_proposal_with_other_requires_raises(self):
        with self.assertRaisesRegex(schema.SchemaError, "requires: \\[\\]"):
            schema.add_grill_artifact(SCHEMA.replace("  - id: proposal\n    requires: []", "  - id: proposal\n    requires: [x]"))


class AddTracesRule(unittest.TestCase):
    SPECS = "artifacts:\n  - id: specs\n    instruction: |\n      Write specs.\n    requires:\n      - proposal\n  - id: design\n"

    def test_appends_rule_to_instruction_and_requires_grill(self):
        text = schema.add_traces_rule(self.SPECS)
        self.assertIn(f"      Write specs.\n\n      Traceability:\n      {TRACES_RULE}.\n    requires:\n", text)
        self.assertIn("    requires:\n      - proposal\n      - grill\n  - id: design\n", text)

    def test_specs_without_requires_raises(self):
        with self.assertRaisesRegex(schema.SchemaError, "`requires:` list of artifact 'specs'"):
            schema.add_traces_rule("artifacts:\n  - id: specs\n    requires: []\n")


@unittest.skipUnless(shutil.which("openspec"), "openspec is not installed")
class GenerateWithRealOpenspec(unittest.TestCase):
    """End to end against the installed openspec: the generated schema must be usable."""

    def test_change_needs_grill_proposal_specs_design(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            path = schema.generate(project)
            self.assertFalse((path / "templates" / "tasks.md").exists())

            (project / "openspec" / "config.yaml").write_text("schema: spec-driven\n")
            subprocess.run(
                ["openspec", "new", "change", "demo", "--schema", "openpowers"], cwd=project, capture_output=True, check=True
            )
            status = subprocess.run(
                ["openspec", "status", "--change", "demo", "--json"],
                cwd=project, capture_output=True, text=True, check=True,
            )
            data = json.loads(status.stdout)
            self.assertEqual(data["schemaName"], "openpowers")
            self.assertEqual([a["id"] for a in data["artifacts"]], ["grill", "proposal", "specs", "design"])

            proposal = subprocess.run(
                ["openspec", "instructions", "proposal", "--change", "demo", "--json"],
                cwd=project, capture_output=True, text=True, check=True,
            )
            self.assertEqual([d["id"] for d in json.loads(proposal.stdout)["dependencies"]], ["grill"])

            grill = subprocess.run(
                ["openspec", "instructions", "grill", "--change", "demo", "--json"],
                cwd=project, capture_output=True, text=True, check=True,
            )
            self.assertEqual(json.loads(grill.stdout)["template"].strip(), (schema.TEMPLATES / "grill.md").read_text().strip())

            specs = json.loads(self.instructions(project, "specs", "demo"))
            self.assertIn(TRACES_RULE, specs["instruction"])
            self.assertEqual([d["id"] for d in specs["dependencies"]], ["proposal", "grill"])

    def test_spec_driven_changes_are_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            schema.generate(project)
            (project / "openspec" / "config.yaml").write_text("schema: spec-driven\n")
            subprocess.run(["openspec", "new", "change", "plain"], cwd=project, capture_output=True, check=True)
            specs = json.loads(self.instructions(project, "specs", "plain"))
            self.assertEqual(specs["schemaName"], "spec-driven")
            self.assertNotIn("Traces:", specs["instruction"])
            self.assertEqual(specs.get("rules") or [], [])

    def instructions(self, project, artifact, change):
        return subprocess.run(
            ["openspec", "instructions", artifact, "--change", change, "--json"],
            cwd=project, capture_output=True, text=True, check=True,
        ).stdout


if __name__ == "__main__":
    unittest.main()
