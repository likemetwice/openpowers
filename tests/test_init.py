import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "bin" / "openpowers"
REQUIRED = ["openspec", "npx", "python3"]
SUPERPOWERS = "superpowers@git+https://github.com/obra/superpowers.git"


class Sandbox:
    """A throwaway PATH, project directory and HOME for one init run."""

    def __init__(self, root):
        root = Path(root).resolve()  # macOS: /var is a symlink to /private/var, and cwd is reported resolved
        self.bin = root / "bin"
        self.project = root / "project"
        self.home = root / "home"
        for d in (self.bin, self.project, self.home):
            d.mkdir()

    def add_commands(self, names):
        for name in names:
            fake = self.bin / name
            fake.write_text("#!/bin/sh\n")
            fake.chmod(0o755)

    def write_config(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data))
        return path

    def add_skill(self, skills_dir, name):
        skill = skills_dir / name / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(f"---\nname: {name}\n---\n")
        return skill

    def run_init(self):
        env = {**os.environ, "PATH": str(self.bin), "HOME": str(self.home)}
        return subprocess.run(
            [sys.executable, BIN, "init"], cwd=self.project, env=env, capture_output=True, text=True
        )


class InitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.box = Sandbox(tmp.name)


class InitChecksCommands(InitTest):
    def setUp(self):
        super().setUp()
        self.box.write_config(self.box.project / ".opencode" / "opencode.json", {"plugins": [SUPERPOWERS]})
        self.box.add_skill(self.box.home / ".agents" / "skills", "grilling")

    def test_passes_when_all_commands_on_path(self):
        self.box.add_commands(REQUIRED)
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in REQUIRED:
            self.assertIn(f"ok: {name} {self.box.bin / name}", result.stdout)

    def test_reports_every_missing_command(self):
        result = self.box.run_init()
        self.assertEqual(result.returncode, 1)
        for name in REQUIRED:
            self.assertIn(f"error: {name} not found", result.stderr)

    def test_fails_when_one_command_missing(self):
        self.box.add_commands(["openspec", "python3"])
        result = self.box.run_init()
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: npx not found", result.stderr)
        self.assertIn("ok: openspec", result.stdout)


class InitChecksSuperpowers(InitTest):
    def setUp(self):
        super().setUp()
        self.box.add_commands(REQUIRED)
        self.box.add_skill(self.box.home / ".agents" / "skills", "grilling")

    def assert_found_in(self, config):
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"ok: superpowers {config}", result.stdout)

    def assert_missing(self):
        result = self.box.run_init()
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: superpowers plugin not configured", result.stderr)

    def test_v2_plugins_key_in_project_dot_opencode(self):
        self.assert_found_in(
            self.box.write_config(self.box.project / ".opencode" / "opencode.json", {"plugins": [SUPERPOWERS]})
        )

    def test_v1_plugin_key_in_project_root(self):
        self.assert_found_in(self.box.write_config(self.box.project / "opencode.json", {"plugin": [SUPERPOWERS]}))

    def test_global_config(self):
        self.assert_found_in(
            self.box.write_config(self.box.home / ".config" / "opencode" / "opencode.json", {"plugins": [SUPERPOWERS]})
        )

    def test_missing_when_no_config(self):
        self.assert_missing()

    def test_missing_when_other_plugins_only(self):
        self.box.write_config(self.box.project / "opencode.json", {"plugins": ["some-other-plugin"]})
        self.assert_missing()

    def test_invalid_json_is_skipped(self):
        self.box.write_config(self.box.project / "opencode.json", "{not json")
        self.assert_missing()


class InitChecksGrilling(InitTest):
    def setUp(self):
        super().setUp()
        self.box.add_commands(REQUIRED)
        self.box.write_config(self.box.project / ".opencode" / "opencode.json", {"plugins": [SUPERPOWERS]})

    def assert_found(self, skill):
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"ok: grilling {skill}", result.stdout)

    def assert_missing(self):
        result = self.box.run_init()
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: grilling skill not found", result.stderr)

    def test_project_skill(self):
        self.assert_found(self.box.add_skill(self.box.project / ".opencode" / "skills", "grilling"))

    def test_global_agents_skill(self):
        self.assert_found(self.box.add_skill(self.box.home / ".agents" / "skills", "grilling"))

    def test_global_opencode_config_skill(self):
        self.assert_found(self.box.add_skill(self.box.home / ".config" / "opencode" / "skills", "grilling"))

    def test_project_skill_wins_over_global(self):
        self.box.add_skill(self.box.home / ".agents" / "skills", "grilling")
        self.assert_found(self.box.add_skill(self.box.project / ".claude" / "skills", "grilling"))

    def test_missing_when_absent(self):
        self.assert_missing()

    def test_directory_without_skill_md_does_not_count(self):
        (self.box.home / ".agents" / "skills" / "grilling").mkdir(parents=True)
        self.assert_missing()


if __name__ == "__main__":
    unittest.main()
