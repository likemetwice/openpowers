import json
import tempfile
import unittest
from pathlib import Path

from openpowers import evidence


class ChangedFiles(unittest.TestCase):
    def test_reports_edited_and_deleted_files_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            for name in ("same.md", "edited.md", "deleted.md"):
                (project / name).write_text(name)
            record_path = evidence.write(project, "c", "s", [], [project / n for n in ("same.md", "edited.md", "deleted.md")])
            (project / "edited.md").write_text("new")
            (project / "deleted.md").unlink()
            record = json.loads(record_path.read_text())
            self.assertEqual(evidence.changed_files(project, record), ["edited.md", "deleted.md"])


if __name__ == "__main__":
    unittest.main()
