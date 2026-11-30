import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "bin" / "openpowers"


def run_init(path_dirs):
    env = {**os.environ, "PATH": os.pathsep.join(map(str, path_dirs))}
    return subprocess.run([sys.executable, BIN, "init"], env=env, capture_output=True, text=True)


class InitChecksOpenspec(unittest.TestCase):
    def test_fails_when_openspec_missing(self):
        with tempfile.TemporaryDirectory() as empty:
            result = run_init([empty])
        self.assertEqual(result.returncode, 1)
        self.assertIn("openspec not found", result.stderr)

    def test_passes_when_openspec_on_path(self):
        with tempfile.TemporaryDirectory() as bindir:
            fake = Path(bindir) / "openspec"
            fake.write_text("#!/bin/sh\n")
            fake.chmod(0o755)
            result = run_init([bindir])
        self.assertEqual(result.returncode, 0)
        self.assertIn(f"ok: openspec {fake}", result.stdout)


if __name__ == "__main__":
    unittest.main()
