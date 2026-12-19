import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from openpowers import skills

BIN = Path(__file__).resolve().parent.parent / "bin" / "openpowers"
REQUIRED = ["openspec", "npx", "python3"]
SUPERPOWERS = "superpowers@git+https://github.com/obra/superpowers.git"

# A trimmed spec-driven schema: enough structure for the generator to edit.
SPEC_DRIVEN = """\
name: spec-driven
artifacts:
  - id: proposal
    generates: proposal.md
    requires: []
  - id: specs
    instruction: |
      Write specs.
    requires:
      - proposal
  - id: tasks
    generates: tasks.md
    requires:
      - proposal

apply:
  requires: [tasks]
  tracks: tasks.md
"""

# Fake openspec: logs every call; `init`, `schema fork` and `schema validate` act like the real ones.
# Absolute paths: the sandbox PATH holds only the fake commands.
FAKE_OPENSPEC = """\
echo "$@" >> "{log}"
case "$1 $2" in
  "init "*) /bin/mkdir -p openspec && /usr/bin/touch openspec/config.yaml ;;
  "schema fork")
    d="$PWD/openspec/schemas/$4"
    /bin/mkdir -p "$d/templates" && /bin/cp "{fixture}" "$d/schema.yaml" && /usr/bin/touch "$d/templates/tasks.md"
    echo "{{\\"destinationPath\\": \\"$d\\"}}" ;;
esac
"""


class Sandbox:
    """A throwaway PATH, project directory and HOME for one init run."""

    def __init__(self, root):
        root = Path(root).resolve()  # macOS: /var is a symlink to /private/var, and cwd is reported resolved
        self.bin = root / "bin"
        self.project = root / "project"
        self.home = root / "home"
        for d in (self.bin, self.project, self.home):
            d.mkdir()
        self.openspec_log = self.home / "openspec.log"
        (self.bin / "git").symlink_to(shutil.which("git"))

    def add_commands(self, names):
        for name in names:
            if name == "openspec":
                self.add_fake_openspec()
            else:
                self.add_command(name, "")

    def add_fake_openspec(self):
        fixture = self.home / "spec-driven.yaml"
        fixture.write_text(SPEC_DRIVEN)
        self.add_command("openspec", FAKE_OPENSPEC.format(log=self.openspec_log, fixture=fixture))

    def openspec_calls(self):
        return self.openspec_log.read_text().splitlines() if self.openspec_log.exists() else []

    def add_command(self, name, body):
        fake = self.bin / name
        fake.write_text(f"#!/bin/sh\n{body}\n")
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

    def add_plugin_cache(self):
        """A cached Superpowers brainstorming skill, needed for dependency discovery."""
        skill = self.home / ".cache/opencode/npm/git-superpowers-abc/1/node_modules/superpowers/skills/brainstorming"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: brainstorming\n---\n")
        return skill

    def run_init(self):
        env = {**os.environ, "PATH": str(self.bin), "HOME": str(self.home),
               "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.com",
               "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.com"}
        return subprocess.run(
            [sys.executable, BIN, "init"], cwd=self.project, env=env, capture_output=True, text=True
        )


class InitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.box = Sandbox(tmp.name)
        self.brainstorming = self.box.add_plugin_cache()


class InitChecksCommands(InitTest):
    def setUp(self):
        super().setUp()
        self.box.write_config(self.box.project / ".opencode" / "opencode.json", {"plugins": [SUPERPOWERS]})
        self.box.add_skill(self.box.home / ".agents" / "skills", "grilling")

    def test_creates_empty_initial_commit_and_preserves_files(self):
        self.box.add_commands(REQUIRED)
        (self.box.project / "user-file").write_text("untouched")
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        files = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=self.box.project, text=True)
        self.assertEqual(files, "")
        self.assertEqual((self.box.project / "user-file").read_text(), "untouched")
        self.assertEqual(self.box.run_init().returncode, 0)
        count = subprocess.check_output(["git", "rev-list", "--count", "HEAD"], cwd=self.box.project, text=True)
        self.assertEqual(count.strip(), "1")

    def test_existing_repository_is_unchanged(self):
        self.box.add_commands(REQUIRED)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.box.project, check=True)
        self.assertEqual(self.box.run_init().returncode, 0)
        result = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=self.box.project, capture_output=True)
        self.assertNotEqual(result.returncode, 0)

    def test_missing_git_identity_fails_before_creating_repository(self):
        self.box.add_commands(REQUIRED)
        env = {**os.environ, "PATH": str(self.box.bin), "HOME": str(self.box.home),
               "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
               "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "user.useConfigOnly", "GIT_CONFIG_VALUE_0": "true"}
        for key in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"):
            env.pop(key, None)
        result = subprocess.run([sys.executable, BIN, "init"], cwd=self.box.project, env=env,
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GIT_AUTHOR_IDENT failed", result.stderr)
        self.assertFalse((self.box.project / ".git").exists())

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
        self.assertIn("installer: curl -fsSL https://raw.githubusercontent.com/likemetwice/openpowers/main/install.sh | bash", result.stderr)

    def test_no_installer_hint_when_nothing_is_missing(self):
        self.box.add_commands(REQUIRED)
        self.assertNotIn("installer:", self.box.run_init().stderr)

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
        self.assertIn("error: superpowers not found", result.stderr)
        self.assertIn("npx skills@latest add obra/superpowers -a universal -g -y", result.stderr)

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

    def test_skills_installed_for_codex(self):
        self.assert_found_in(self.box.add_skill(self.box.home / ".agents" / "skills", "brainstorming"))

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
        self.assertIn("error: grilling skill not found; run "
                      "`npx skills@latest add mattpocock/skills --skill grilling -a universal -g -y`", result.stderr)
        self.assertIn("installer:", result.stderr)
        self.assertFalse((self.box.project / ".git").exists())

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


class InitSetsUpOpenspec(InitTest):
    OPENSPEC_INIT_ARGS = "init --tools agents --scope project --no-animation --no-copilot-cloud"

    def setUp(self):
        super().setUp()
        self.box.add_commands(REQUIRED)
        self.box.write_config(self.box.project / ".opencode" / "opencode.json", {"plugins": [SUPERPOWERS]})
        self.box.add_skill(self.box.home / ".agents" / "skills", "grilling")

    def init_calls(self):
        return [c for c in self.box.openspec_calls() if c.startswith("init")]

    def test_runs_openspec_init_when_not_initialized(self):
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.init_calls(), [self.OPENSPEC_INIT_ARGS])
        self.assertTrue((self.box.project / "openspec" / "config.yaml").is_file())
        self.assertIn("ok: openspec initialized", result.stdout)

    def test_skips_openspec_init_when_already_initialized(self):
        self.box.write_config(self.box.project / "openspec" / "config.yaml", "schema: spec-driven\n")
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.init_calls(), [])
        self.assertIn("ok: openspec already initialized", result.stdout)

    def test_does_not_touch_project_when_a_dependency_is_missing(self):
        (self.box.bin / "npx").unlink()
        result = self.box.run_init()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.box.openspec_calls(), [])
        self.assertFalse((self.box.project / "openspec").exists())

    def test_reports_failure_of_openspec_init(self):
        self.box.add_command("openspec", 'echo "boom" >&2\nexit 3')
        result = self.box.run_init()
        self.assertEqual(result.returncode, 1)
        self.assertIn("openspec init --tools agents", result.stderr)
        self.assertIn("failed: boom", result.stderr)

    def test_retries_incomplete_openspec_init_and_reports_stdout(self):
        self.box.add_command("openspec", '/bin/mkdir -p openspec\n/usr/bin/touch openspec/config.yaml\necho "clone failed"\necho "setup failed" >&2\nexit 1')
        result = self.box.run_init()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("clone failed", result.stderr)
        self.assertIn("setup failed", result.stderr)
        self.box.add_fake_openspec()
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.init_calls(), [self.OPENSPEC_INIT_ARGS])
        self.assertFalse((self.box.project / ".openpowers" / "openspec-init-pending").exists())


class InitGeneratesSchema(InitTest):
    def setUp(self):
        super().setUp()
        self.box.add_commands(REQUIRED)
        self.box.write_config(self.box.project / ".opencode" / "opencode.json", {"plugins": [SUPERPOWERS]})
        self.box.add_skill(self.box.home / ".agents" / "skills", "grilling")
        self.schema_dir = self.box.project / "openspec" / "schemas" / "openpowers"

    def test_forks_strips_tasks_and_apply_then_validates(self):
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"ok: schema openpowers {self.schema_dir}", result.stdout)
        text = (self.schema_dir / "schema.yaml").read_text()
        self.assertIn("- id: proposal", text)
        self.assertNotIn("- id: tasks", text)
        self.assertNotIn("apply:", text)
        self.assertFalse((self.schema_dir / "templates" / "tasks.md").exists())
        calls = self.box.openspec_calls()
        self.assertIn("schema fork spec-driven openpowers --force --json", calls)
        self.assertEqual(calls[-1], "schema validate openpowers --json")

    def test_installs_skills_and_leaves_opencode_config_alone(self):
        config = self.box.project / ".opencode" / "opencode.json"
        before = config.read_text()
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok: skills openpowers-apply, ", result.stdout)
        self.assertIn(" in .agents/skills", result.stdout)
        self.assertTrue((self.box.project / ".agents" / "skills" / "openpowers-grill" / "SKILL.md").is_file())
        self.assertNotIn("ok: agents", result.stdout)
        self.assertEqual(config.read_text(), before)
        self.assertFalse((self.box.project / ".opencode" / "prompts").exists())

    def test_removes_old_copies_from_opencode_skills(self):
        old = self.box.project / ".opencode" / "skills"
        self.box.add_skill(old, "openpowers-grill")
        self.box.add_skill(old, "my-skill")
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok: removed old copies openpowers-grill from .opencode/skills", result.stdout)
        self.assertEqual([p.name for p in old.iterdir()], ["my-skill"])

    def test_adds_traces_rule_to_specs_and_leaves_config_alone(self):
        config = self.box.write_config(self.box.project / "openspec" / "config.yaml", "schema: spec-driven\n")
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Traces: D<n>", (self.schema_dir / "schema.yaml").read_text())
        self.assertEqual(config.read_text(), "schema: spec-driven\n")

    def test_does_not_generate_openpowers_brainstorming(self):
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        target = self.box.project / ".agents" / "skills" / "openpowers-brainstorming"
        self.assertFalse(target.exists())

    def test_init_ignores_changed_brainstorming_text(self):
        (self.brainstorming / "SKILL.md").write_text("---\nname: brainstorming\n---\nRun git add and git commit.\n")
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.box.project / ".agents" / "skills" / "openpowers-brainstorming").exists())

    def test_init_removes_generated_brainstorming_copy(self):
        target = self.box.project / ".agents/skills/openpowers-brainstorming/SKILL.md"
        target.parent.mkdir(parents=True)
        target.write_text(f"<!-- {skills.GENERATED_BRAINSTORMING_MARKER} -->\n")
        result = self.box.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(target.parent.exists())
        self.assertIn("ok: removed retired skill openpowers-brainstorming", result.stdout)

    def test_fails_when_validate_rejects_schema(self):
        # Same fake, but `schema validate` reports an invalid schema.
        fake = self.box.bin / "openspec"
        fake.write_text(fake.read_text() + 'if [ "$2" = validate ]; then echo \'{"valid": false}\'; exit 1; fi\n')
        result = self.box.run_init()
        self.assertEqual(result.returncode, 1)
        self.assertIn('error: generated schema is invalid: {"valid": false}', result.stderr)


if __name__ == "__main__":
    unittest.main()
