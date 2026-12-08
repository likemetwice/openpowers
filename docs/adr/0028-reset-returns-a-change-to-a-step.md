# reset returns a change to the state after a step

**Status**: accepted

With every passed step a commit (0027), going back to a step is a `git reset --hard` to that step's commit. `openpowers reset` does it, with the checks that keep the user's own work safe, so the user and tools built on the CLI (0026) do not have to work out the target and the risks themselves.

```bash
openpowers reset --change <change> --to <target>
```

**The target.**

- `<step>`: the state right after that step, at its latest commit in the history of `HEAD` (the `commit` that `status` reports). A step that ran more than once, like spec-review in the review loop (0005), goes to its last run.
- `<commit>`: a given run of a step; it must be a step commit of this change (its `Openpowers-Change` trailer) in the history of `HEAD`. Tools use this for an earlier run.
- `start`: the state before the change's first step commit, its parent: the change folder and its evidence are gone.

A step with no commit, a commit of another change, or a commit outside the history of `HEAD` fails with an error and changes nothing.

**What is reset.** Everything after the target: the later step commits, and with them the code commits apply made (0018), so the project is the way it was right after that step. Then the CLI removes what is left of the change that git does not track: files a started but unfinished step wrote, such as a `spec-review.md` the review wrote before `--post` ran, and its untracked evidence. A step that never passed has no result to keep, and the agent redoes it after the reset. The CLI prints every step commit it reset and every file it removed.

**What it refuses.** reset changes nothing and names the reason when:

- step commits are off (0027): there is nothing to go back to;
- the current branch is `main` or `master`;
- a tracked file outside the change's paths has uncommitted changes: they are the user's own work, and `git reset --hard` would lose them; the user commits or stashes them first. Untracked files outside the change are never touched;
- the branch has an upstream that contains commits after the target: those commits are pushed, and resetting would rewrite shared history. The user decides that with git.

**Undo.** Before it resets, the CLI points `refs/openpowers/backup/<change>/<UTC time>` at the old `HEAD` and prints the command that undoes the reset, `git reset --hard <that ref>`. Files of an unfinished step are not in that commit and do not come back. Old backups are left for the user to delete.

Reason: going back is the reason step commits exist (0027). The checks in the CLI make it safe to offer as one button; the files of an unfinished step are dropped on purpose, so that after a reset the change is exactly the state of a passed step.
