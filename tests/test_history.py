import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from openpowers import history
from tests.test_gates import BIN, CHANGE, GIT_IDENTITY, GateTest
from tests.test_grill import VALID


def git(project, *args):
    result = subprocess.run(["git", *args], cwd=project, capture_output=True, text=True,
                            env={**os.environ, **GIT_IDENTITY})
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    return result.stdout.rstrip("\n")


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class HistoryTest(unittest.TestCase):
    """A git repository on main with one commit."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve() / "project"
        self.project.mkdir()
        patch = unittest.mock.patch.dict(os.environ, GIT_IDENTITY)
        patch.start()
        self.addCleanup(patch.stop)
        git(self.project, "init", "-q", "-b", "main")
        (self.project / "README.md").write_text("hello\n")
        git(self.project, "add", "README.md")
        git(self.project, "commit", "-q", "-m", "start")

    def current(self):
        return git(self.project, "branch", "--show-current")

    def write(self, name, text="x\n"):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def commit(self, step, *names):
        return history.commit(self.project, CHANGE, step, [self.project / n for n in names])


class EnterBranch(HistoryTest):
    def test_creates_the_branch_from_main(self):
        self.assertEqual(history.enter_branch(self.project, CHANGE), ([], [f"ok: created branch openpowers/{CHANGE}"]))
        self.assertEqual(self.current(), f"openpowers/{CHANGE}")

    def test_switches_to_an_existing_branch(self):
        git(self.project, "branch", f"openpowers/{CHANGE}")
        self.assertEqual(history.enter_branch(self.project, CHANGE), ([], [f"ok: switched to branch openpowers/{CHANGE}"]))
        self.assertEqual(self.current(), f"openpowers/{CHANGE}")

    def test_master_counts_as_main(self):
        git(self.project, "branch", "-m", "master")
        history.enter_branch(self.project, CHANGE)
        self.assertEqual(self.current(), f"openpowers/{CHANGE}")

    def test_stays_on_another_branch(self):
        git(self.project, "switch", "-q", "-c", "feature")
        self.assertEqual(history.enter_branch(self.project, CHANGE), ([], []))
        self.assertEqual(self.current(), "feature")

    def test_detached_head_is_a_problem(self):
        git(self.project, "switch", "-q", "--detach")
        self.assertEqual(history.enter_branch(self.project, CHANGE), (["HEAD is detached; check out a branch first"], []))

    def test_repository_without_commits(self):
        shutil.rmtree(self.project / ".git")
        git(self.project, "init", "-q", "-b", "main")
        self.assertEqual(history.enter_branch(self.project, CHANGE)[0], [])
        self.assertEqual(self.current(), f"openpowers/{CHANGE}")

    def test_turned_off(self):
        self.write(".openpowers/config.json", '{"commit_steps": false}')
        self.assertEqual(history.enter_branch(self.project, CHANGE), ([], []))
        self.assertEqual(self.current(), "main")

    def test_not_a_repository(self):
        shutil.rmtree(self.project / ".git")
        self.assertEqual(history.enter_branch(self.project, CHANGE), ([history.NO_REPO], []))


class Commit(HistoryTest):
    def test_commits_only_the_step_paths_with_trailers(self):
        self.write(f"openspec/changes/{CHANGE}/grill.md")
        self.write(f".openpowers/evidence/{CHANGE}/grill.json")
        self.write("staged.txt")
        git(self.project, "add", "staged.txt")
        self.write("README.md", "edited\n")
        problem, lines = self.commit("grill", f"openspec/changes/{CHANGE}", f".openpowers/evidence/{CHANGE}")
        self.assertIsNone(problem)
        self.assertRegex(lines[0], rf"^ok: committed [0-9a-f]+ openpowers\({CHANGE}\): grill$")
        self.assertEqual(git(self.project, "log", "-1", "--format=%B"),
                         f"openpowers({CHANGE}): grill\n\nOpenpowers-Change: {CHANGE}\nOpenpowers-Step: grill")
        self.assertEqual(git(self.project, "show", "--name-only", "--format=", "HEAD").splitlines(),
                         [f".openpowers/evidence/{CHANGE}/grill.json", f"openspec/changes/{CHANGE}/grill.md"])
        status = git(self.project, "status", "--porcelain").splitlines()
        self.assertEqual(sorted(status), [" M README.md", "A  staged.txt"])

    def test_evidence_is_committed_even_when_ignored(self):
        self.write(".gitignore", ".openpowers/\n")
        self.write(f".openpowers/evidence/{CHANGE}/grill.json")
        self.commit("grill", f".openpowers/evidence/{CHANGE}")
        self.assertEqual(git(self.project, "show", "--name-only", "--format=", "HEAD"), f".openpowers/evidence/{CHANGE}/grill.json")

    def test_a_tracked_path_that_is_gone_is_committed_as_deleted(self):
        self.write(f"openspec/changes/{CHANGE}/grill.md")
        self.commit("grill", f"openspec/changes/{CHANGE}")
        shutil.rmtree(self.project / "openspec" / "changes" / CHANGE)
        self.write(f"openspec/changes/archive/2026-12-08-{CHANGE}/grill.md")
        self.commit("archive", f"openspec/changes/{CHANGE}", f"openspec/changes/archive/2026-12-08-{CHANGE}", "openspec/specs")
        self.assertEqual(sorted(git(self.project, "show", "--name-status", "--no-renames", "--format=", "HEAD").splitlines()), [
            f"A\topenspec/changes/archive/2026-12-08-{CHANGE}/grill.md", f"D\topenspec/changes/{CHANGE}/grill.md"])

    def test_nothing_to_commit(self):
        self.assertEqual(self.commit("grill", "missing"), (None, ["note: nothing to commit"]))
        self.write("a.txt")
        self.commit("grill", "a.txt")
        self.assertEqual(self.commit("grill", "a.txt"), (None, ["note: nothing to commit"]))

    def test_a_rejected_commit_is_a_problem(self):
        hook = self.write(".git/hooks/pre-commit", "#!/bin/sh\necho rejected by hook\nexit 1\n")
        hook.chmod(0o755)
        self.write("a.txt")
        problem, lines = self.commit("grill", "a.txt")
        self.assertEqual((problem, lines), ("commit failed: rejected by hook", []))

    def test_not_a_repository(self):
        shutil.rmtree(self.project / ".git")
        self.write("a.txt")
        self.assertEqual(self.commit("grill", "a.txt"), (history.NO_REPO, []))

    def test_turned_off(self):
        self.write(".openpowers/config.json", '{"commit_steps": false}')
        self.write("a.txt")
        self.assertEqual(self.commit("grill", "a.txt"), (None, []))
        self.assertEqual(git(self.project, "rev-list", "--count", "HEAD"), "1")

    def test_bad_config(self):
        for text in ("{", '{"commit_steps": "no"}'):
            self.write(".openpowers/config.json", text)
            with self.assertRaises(history.HistoryError):
                self.commit("grill", "a.txt")


class StepCommits(HistoryTest):
    def test_latest_commit_of_each_step_of_this_change_only(self):
        for step, change in (("grill", CHANGE), ("spec-review", CHANGE), ("grill", "other"), ("spec-review", CHANGE)):
            self.write(f"{change}-{step}.txt", git(self.project, "rev-parse", "HEAD"))
            history.commit(self.project, change, step, [self.project / f"{change}-{step}.txt"])
        log = git(self.project, "log", "--format=%H %s").splitlines()
        self.assertEqual(history.step_commits(self.project, CHANGE), {
            "spec-review": log[0].split()[0], "grill": log[3].split()[0]})

    def test_none_outside_a_repository(self):
        shutil.rmtree(self.project / ".git")
        self.assertEqual(history.step_commits(self.project, CHANGE), {})


class Reset(HistoryTest):
    """A change on its branch: grill, propose, a code commit, then two spec-review runs."""

    def setUp(self):
        super().setUp()
        self.start = git(self.project, "rev-parse", "HEAD")
        history.enter_branch(self.project, CHANGE)
        self.sha = {}
        for step, name, text in (("grill", "grill.md", "g"), ("propose", "spec.md", "p"),
                                 (None, "src.py", "code"), ("spec-review", "spec-review.md", "r1"),
                                 ("spec-review", "spec-review.md", "r2")):
            if step is None:
                self.write(name, text)
                git(self.project, "add", name)
                git(self.project, "commit", "-q", "-m", "task 1")
                continue
            self.write(f"openspec/changes/{CHANGE}/{name}", text)
            self.write(f".openpowers/evidence/{CHANGE}/{step}.json", text)
            history.commit(self.project, CHANGE, step, [self.project / "openspec" / "changes" / CHANGE,
                                                        self.project / ".openpowers" / "evidence" / CHANGE])
            self.sha.setdefault(step, []).append(git(self.project, "rev-parse", "HEAD"))
        self.head = git(self.project, "rev-parse", "HEAD")

    def reset(self, target):
        return history.reset(self.project, CHANGE, target)

    def change_file(self, name):
        path = self.project / "openspec" / "changes" / CHANGE / name
        return path.read_text() if path.exists() else None

    def assertRefused(self, message, target="grill"):
        with self.assertRaises(history.HistoryError) as raised:
            self.reset(target)
        self.assertIn(message, str(raised.exception))
        self.assertEqual(git(self.project, "rev-parse", "HEAD"), self.head)

    def test_to_a_step(self):
        lines = self.reset("propose")
        self.assertEqual(git(self.project, "rev-parse", "HEAD"), self.sha["propose"][0])
        self.assertEqual((self.change_file("spec.md"), self.change_file("spec-review.md")), ("p", None))
        self.assertFalse((self.project / "src.py").exists())
        self.assertRegex(lines[0], rf"^ok: backup refs/openpowers/backup/{CHANGE}/\d{{8}}T\d{{6}}Z$")
        self.assertEqual([line.split(" ", 2)[2] for line in lines[1:4]],
                         [f"openpowers({CHANGE}): spec-review", f"openpowers({CHANGE}): spec-review", "task 1"])
        self.assertEqual(lines[-2], f"ok: change {CHANGE} is after propose ({self.sha['propose'][0][:7]})")
        ref = lines[0].removeprefix("ok: backup ")
        self.assertEqual(lines[-1], f"undo: git reset --hard {ref}")
        self.assertEqual(git(self.project, "rev-parse", ref), self.head)

    def test_undo(self):
        ref = self.reset("grill")[0].removeprefix("ok: backup ")
        git(self.project, "reset", "-q", "--hard", ref)
        self.assertEqual(self.change_file("spec-review.md"), "r2")

    def test_a_step_that_ran_twice_goes_to_its_last_run(self):
        self.reset("spec-review")
        self.assertEqual(git(self.project, "rev-parse", "HEAD"), self.sha["spec-review"][1])

    def test_a_given_run_by_its_commit(self):
        self.reset(self.sha["spec-review"][0][:7])
        self.assertEqual(self.change_file("spec-review.md"), "r1")

    def test_to_start(self):
        lines = self.reset("start")
        self.assertEqual(git(self.project, "rev-parse", "HEAD"), self.start)
        self.assertFalse((self.project / "openspec" / "changes" / CHANGE).exists())
        self.assertEqual(lines[-2], f"ok: change {CHANGE} is before its first step ({self.start[:7]})")

    def test_files_of_an_unfinished_step_are_removed(self):
        self.write(f"openspec/changes/{CHANGE}/grill.md", "edited")
        self.write(f"openspec/changes/{CHANGE}/plan.md", "unfinished")
        self.write(".gitignore", ".openpowers/\n")
        self.write(f".openpowers/evidence/{CHANGE}/spec-review-pre.json")
        self.write(f".openpowers/prompts/{CHANGE}/spec-review.md")
        self.write("notes.txt", "mine")
        lines = self.reset("propose")
        self.assertIn(f"discarded: openspec/changes/{CHANGE}/grill.md", lines)
        self.assertIn(f"removed: openspec/changes/{CHANGE}/plan.md", lines)
        self.assertIn(f"removed: .openpowers/evidence/{CHANGE}/spec-review-pre.json", lines)
        self.assertIn(f"removed: .openpowers/prompts/{CHANGE}/", lines)
        self.assertEqual(self.change_file("grill.md"), "g")
        self.assertIsNone(self.change_file("plan.md"))
        self.assertEqual((self.project / "notes.txt").read_text(), "mine")

    def test_refuses_uncommitted_work_outside_the_change(self):
        self.write("README.md", "edited\n")
        self.assertRefused("uncommitted changes outside the change would be lost; commit or stash them: README.md")

    def test_refuses_on_main(self):
        git(self.project, "switch", "-q", "main")
        self.head = git(self.project, "rev-parse", "HEAD")
        self.assertRefused("on branch main")

    def test_refuses_when_commits_are_off(self):
        self.write(".openpowers/config.json", '{"commit_steps": false}')
        self.assertRefused("step commits are off")

    def test_refuses_targets_without_a_step_commit(self):
        self.assertRefused("step plan of 'add-csv-export' has no commit", "plan")
        self.assertRefused("is not a step, `start`, or a step commit", self.start)
        self.assertRefused("is not a step, `start`, or a step commit", "nonsense")
        with self.assertRaises(history.HistoryError) as raised:
            history.reset(self.project, "other", "grill")
        self.assertIn("change 'other' has no step commits", str(raised.exception))

    def test_command(self):
        run = lambda *args: subprocess.run([sys.executable, BIN, "reset", "--change", CHANGE, *args],
                                           cwd=self.project, capture_output=True, text=True)
        result = run("--to", "propose")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"ok: change {CHANGE} is after propose", result.stdout)
        result = run("--to", "plan")
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertIn("error: step plan of 'add-csv-export' has no commit", result.stderr)

    def test_refuses_to_rewrite_pushed_commits(self):
        remote = self.project.parent / "remote.git"
        git(self.project.parent, "init", "-q", "--bare", str(remote))
        git(self.project, "remote", "add", "origin", str(remote))
        git(self.project, "push", "-q", "-u", "origin", f"openpowers/{CHANGE}")
        self.assertRefused("the upstream branch has commits after the target")
        self.assertEqual(self.reset("spec-review")[-2][-8:-1], self.head[:7])


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class Gates(GateTest):
    """grill --pre and --post in a git repository on main."""

    def setUp(self):
        super().setUp()
        self.add_skill("grilling")
        (self.project / ".openpowers" / "config.json").unlink()

    def init_repository(self):
        git(self.project, "init", "-q", "-b", "main")
        git(self.project, "add", "openspec")
        git(self.project, "commit", "-q", "-m", "init")

    def test_grill_refuses_a_project_without_git(self):
        result = self.gate("grill", "--pre", "--method", "grilling")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"error: {history.NO_REPO}", result.stderr)
        self.assertFalse(self.change.exists())

    def test_post_refuses_a_project_without_git(self):
        self.make_change()
        (self.change / "grill.md").write_text(VALID)
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"error: {history.NO_REPO}", result.stderr)
        self.assertFalse(self.evidence("grill")["pass"])

    def gate(self, step, *args, change=CHANGE):
        path = f"{self.bin}{os.pathsep}{Path(shutil.which('git')).parent}"
        return subprocess.run(
            [sys.executable, BIN, step, "--change", change, *args], cwd=self.project,
            env={"PATH": path, "HOME": str(self.home), **GIT_IDENTITY}, capture_output=True, text=True,
        )

    def test_grill_creates_the_branch_and_commits(self):
        self.init_repository()
        result = self.gate("grill", "--pre", "--method", "grilling")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"ok: created branch openpowers/{CHANGE}", result.stdout)
        (self.change / "grill.md").write_text(VALID)
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"openpowers({CHANGE}): grill", result.stdout)
        self.assertEqual(git(self.project, "branch", "--show-current"), f"openpowers/{CHANGE}")
        self.assertEqual(git(self.project, "status", "--porcelain"), "")
        status = json.loads(subprocess.run([sys.executable, BIN, "status", "--change", CHANGE, "--json"],
                                           cwd=self.project, capture_output=True, text=True).stdout)
        self.assertEqual(status["steps"][0]["commit"], git(self.project, "rev-parse", "HEAD"))

    def test_failed_gate_commits_nothing(self):
        self.init_repository()
        self.gate("grill", "--pre", "--method", "grilling")
        (self.change / "grill.md").write_text("broken\n")
        self.assertEqual(self.gate("grill", "--post").returncode, 1)
        self.assertEqual(git(self.project, "rev-list", "--count", "HEAD"), "1")

    def test_rejected_commit_fails_the_step(self):
        self.init_repository()
        self.gate("grill", "--pre", "--method", "grilling")
        hook = self.project / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\necho no\nexit 1\n")
        hook.chmod(0o755)
        (self.change / "grill.md").write_text(VALID)
        result = self.gate("grill", "--post")
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: commit failed:", result.stderr)
        self.assertTrue(result.stderr.rstrip().endswith("no"))
        self.assertTrue(self.evidence("grill")["problems"][0].endswith("no"))
        self.assertFalse(self.evidence("grill")["pass"])
        self.assertEqual(self.gate("propose", "--pre").returncode, 1)


if __name__ == "__main__":
    unittest.main()
