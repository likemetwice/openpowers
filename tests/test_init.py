import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "bin" / "openpowers"
REQUIRED = ["openspec", "npx", "python3"]


def run_init(bindir):
    env = {**os.environ, "PATH": str(bindir)}
    return subprocess.run([sys.executable, BIN, "init"], env=env, capture_output=True, text=True)


def fake_commands(bindir, names):
    for name in names:
        fake = Path(bindir) / name
        fake.write_text("#!/bin/sh\n")
        fake.chmod(0o755)


class InitChecksCommands(unittest.TestCase):
    def test_passes_when_all_commands_on_path(self):
        with tempfile.TemporaryDirectory() as bindir:
            fake_commands(bindir, REQUIRED)
            result = run_init(bindir)
        self.assertEqual(result.returncode, 0)
        for name in REQUIRED:
            self.assertIn(f"ok: {name} {Path(bindir) / name}", result.stdout)

    def test_reports_every_missing_command(self):
        with tempfile.TemporaryDirectory() as bindir:
            result = run_init(bindir)
        self.assertEqual(result.returncode, 1)
        for name in REQUIRED:
            self.assertIn(f"error: {name} not found", result.stderr)

    def test_fails_when_one_command_missing(self):
        with tempfile.TemporaryDirectory() as bindir:
            fake_commands(bindir, ["openspec", "python3"])
            result = run_init(bindir)
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: npx not found", result.stderr)
        self.assertIn("ok: openspec", result.stdout)


if __name__ == "__main__":
    unittest.main()
