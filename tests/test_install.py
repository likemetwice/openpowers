"""install.sh (ADR-0021), run for real against a temporary HOME, the local repo and stub npm/npx/opencode."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "install.sh"
SPEC = "superpowers@git+https://github.com/obra/superpowers.git"

# Stubs log their arguments and do what the real command would leave behind.
NPM = """#!/bin/sh
echo "npm $*" >> "$HOME/calls"
printf '#!/bin/sh\\n' > "$STUBS/openspec" && chmod +x "$STUBS/openspec"
"""
# Like the real npx, it reads stdin: under `curl | bash` that would swallow the rest of the script.
NPX = """#!/bin/sh
echo "npx $*" >> "$HOME/calls"
cat > /dev/null
mkdir -p "$HOME/.config/opencode/skills/grilling" && echo skill > "$HOME/.config/opencode/skills/grilling/SKILL.md"
"""


class Install(unittest.TestCase):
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
        self.config = self.home / ".config" / "opencode" / "opencode.json"

    def stub(self, name, body):
        path = self.stubs / name
        path.write_text(body)
        path.chmod(0o755)

    def run_install(self, *args, on_path=True, piped=False):
        env = {
            "HOME": str(self.home),
            "STUBS": str(self.stubs),
            "PATH": f"{self.home / '.local' / 'bin'}:{self.stubs}" if on_path else str(self.stubs),
            "OPENPOWERS_REPO": str(REPO),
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
            "npx skills@latest add mattpocock/skills --skill grilling -a opencode -g -y",
        ])
        self.assertEqual(json.loads(self.config.read_text()), {"plugins": [SPEC]})
        self.assertIn("ok: openpowers is ready", result.stdout)
        self.assertIn("next: cd <your project> && openpowers init", result.stdout)

    def test_piped_like_curl_runs_to_the_end(self):
        result = self.run_install("--yes", piped=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok: installed superpowers", result.stdout)
        self.assertIn("ok: openpowers is ready", result.stdout)

    def test_keeps_the_existing_config_and_its_key(self):
        self.config.parent.mkdir(parents=True)
        self.config.write_text(json.dumps({"model": "x", "plugin": ["other"]}))
        result = self.run_install("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.config.read_text()), {"model": "x", "plugin": ["other", SPEC]})

    def test_opencode_1_gets_the_plugin_key(self):
        self.stub("opencode", "#!/bin/sh\necho 1.14.0\n")
        result = self.run_install("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.config.read_text()), {"plugin": [SPEC]})

    def test_without_a_terminal_it_installs_nothing(self):
        result = self.run_install()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.calls(), [])
        self.assertFalse(self.config.exists())
        for line in ("  openspec: npm install -g @fission-ai/openspec@latest",
                     "  grilling: npx skills@latest add mattpocock/skills --skill grilling -a opencode -g -y",
                     f'  superpowers: add "{SPEC}" to the plugin list in {self.config}',
                     "Nothing installed."):
            self.assertIn(line, result.stdout)
        self.assertIn("error: some dependencies are still missing", result.stderr)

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
