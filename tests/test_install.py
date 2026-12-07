"""install.sh (ADR-0021, ADR-0024), run for real against a temporary HOME, the local repo and stub npm/npx."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "install.sh"
GRILLING = "npx skills@latest add mattpocock/skills --skill grilling -a universal -g -y"
SUPERPOWERS = "npx skills@latest add obra/superpowers -a universal -g -y"

# Stubs log their arguments and do what the real command would leave behind.
NPM = """#!/bin/sh
echo "npm $*" >> "$HOME/calls"
printf '#!/bin/sh\\n' > "$STUBS/openspec" && chmod +x "$STUBS/openspec"
"""
# Like the real npx, it reads stdin: under `curl | bash` that would swallow the rest of the script.
NPX = """#!/bin/sh
echo "npx $*" >> "$HOME/calls"
cat > /dev/null
case "$*" in
  *"--skill grilling"*) skill=grilling ;;
  *obra/superpowers*) skill=brainstorming ;;
esac
mkdir -p "$HOME/.agents/skills/$skill" && echo skill > "$HOME/.agents/skills/$skill/SKILL.md"
"""


def snapshot_repo(root):
    """A git repo holding the working tree as it is, so the installer clones the code under test, not HEAD."""
    run = lambda *args, cwd=root: subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)
    run("git", "clone", "-q", str(REPO), str(root), cwd=REPO)
    files = run("git", "ls-files", "-co", "--exclude-standard", "-z", cwd=REPO).stdout.split("\0")
    for name in filter(None, files):
        source, target = REPO / name, root / name
        if source.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        elif target.exists():
            target.unlink()
    run("git", "add", "-A")
    run("git", "-c", "user.name=test", "-c", "user.email=test@example.com", "commit", "-q", "--allow-empty", "-m", "snapshot")


class Install(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Path(tempfile.mkdtemp())
        shutil.rmtree(cls.repo)
        snapshot_repo(cls.repo)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.repo)

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.home = self.root / "home"
        self.home.mkdir()
        self.stubs = self.root / "stubs"
        self.stubs.mkdir()
        for tool in ("git", "python3", "mkdir", "ln", "chmod", "cat", "sh"):
            (self.stubs / tool).symlink_to(shutil.which(tool))
        self.stub("npm", NPM)
        self.stub("npx", NPX)

    def stub(self, name, body):
        path = self.stubs / name
        path.write_text(body)
        path.chmod(0o755)

    def run_install(self, *args, on_path=True, piped=False):
        env = {
            "HOME": str(self.home),
            "STUBS": str(self.stubs),
            "PATH": f"{self.home / '.local' / 'bin'}:{self.stubs}" if on_path else str(self.stubs),
            "OPENPOWERS_REPO": str(self.repo),
        }
        # A new session has no controlling terminal, as under CI: /dev/tty cannot be opened.
        command = ["/bin/bash", "-s", "--", *args] if piped else ["/bin/bash", str(SCRIPT), *args]
        return subprocess.run(
            command, input=SCRIPT.read_text() if piped else None, env=env, capture_output=True, text=True,
            start_new_session=True,
        )

    def calls(self):
        path = self.home / "calls"
        return path.read_text().splitlines() if path.is_file() else []

    def test_fresh_install_with_yes(self):
        result = self.run_install("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        link = self.home / ".local" / "bin" / "openpowers"
        self.assertEqual(link.resolve(), (self.home / ".openpowers" / "bin" / "openpowers").resolve())
        self.assertIn("ok: openpowers cloned to", result.stdout)
        self.assertEqual(self.calls(), [
            "npm install -g @fission-ai/openspec@latest",
            SUPERPOWERS,
            GRILLING,
        ])
        self.assertTrue((self.home / ".agents/skills/brainstorming/SKILL.md").is_file())
        self.assertFalse((self.home / ".config").exists())
        self.assertIn("ok: openpowers is ready", result.stdout)
        self.assertIn("next: cd <your project> && openpowers init", result.stdout)

    def test_piped_like_curl_runs_to_the_end(self):
        result = self.run_install("--yes", piped=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok: installed superpowers", result.stdout)
        self.assertIn("ok: openpowers is ready", result.stdout)

    def test_an_existing_opencode_plugin_counts_as_superpowers(self):
        config = self.home / ".config" / "opencode" / "opencode.json"
        config.parent.mkdir(parents=True)
        config.write_text('{"plugins": ["superpowers@git+https://github.com/obra/superpowers.git"]}')
        result = self.run_install("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(SUPERPOWERS, self.calls())
        self.assertNotIn("installed superpowers", result.stdout)

    def test_without_a_terminal_it_installs_nothing(self):
        result = self.run_install()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.calls(), [])
        for line in ("  openspec: npm install -g @fission-ai/openspec@latest",
                     f"  superpowers: {SUPERPOWERS}",
                     f"  grilling: {GRILLING} (optional, for the grilling method)",
                     "Nothing installed."):
            self.assertIn(line, result.stdout)
        self.assertIn("error: some dependencies are still missing", result.stderr)

    def test_missing_grilling_alone_is_ready(self):
        """grilling is optional (ADR-0025): without it the install still succeeds."""
        self.run_install("--yes")
        shutil.rmtree(self.home / ".agents/skills/grilling")
        os.remove(self.home / "calls")
        result = self.run_install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"  grilling: {GRILLING} (optional, for the grilling method)", result.stdout)
        self.assertEqual(self.calls(), [])
        self.assertIn("ok: openpowers is ready", result.stdout)

    def test_failed_grilling_install_is_only_a_note(self):
        self.stub("npx", NPX.replace('cat > /dev/null\n', 'cat > /dev/null\ncase "$*" in *grilling*) exit 1 ;; esac\n'))
        result = self.run_install("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok: installed superpowers", result.stdout)
        self.assertIn("note: installing grilling failed; it is optional, pick another grill method", result.stdout)
        self.assertIn("ok: openpowers is ready", result.stdout)

    def test_second_run_updates_and_installs_nothing(self):
        self.run_install("--yes")
        os.remove(self.home / "calls")
        result = self.run_install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok: openpowers updated in", result.stdout)
        self.assertNotIn("Missing dependencies", result.stdout)
        self.assertEqual(self.calls(), [])

    def test_missing_npm_stops_before_cloning(self):
        (self.stubs / "npm").unlink()
        result = self.run_install("--yes")
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: npm not found; install Node.js from https://nodejs.org", result.stderr)
        self.assertFalse((self.home / ".openpowers").exists())

    def test_tells_how_to_put_the_bin_dir_on_path(self):
        result = self.run_install("--yes", on_path=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f'export PATH="{self.home / ".local" / "bin"}:$PATH"', result.stdout)


if __name__ == "__main__":
    unittest.main()
