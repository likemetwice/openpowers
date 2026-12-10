# apply is proven by the SDD ledger and the test command

**Status**: accepted (amended by 0027 and 0029)

`openpowers apply` runs superpowers `subagent-driven-development` on `plan.md` in the current checkout, on a feature branch: `apply --pre` refuses `main` and `master`, and the skill tells SDD not to create another worktree, so the change artifacts, `.openpowers/` evidence and the code stay in one directory.

Two pieces of evidence prove the work, both checked by `apply --post`:

- **The SDD ledger.** SDD records `Task <N>: complete (commits <base7>..<head7>, ...)` in its workspace `progress.md` and deletes the workspace after the final review. The skill tells the agent to copy the ledger to `openspec/changes/<name>/apply-ledger.md` before that deletion, so it is archived with the change. The gate requires a `complete` line for every task in `plan.md` and checks that the commits it names exist in git.
- **The test command.** The plan step adds one line to `plan.md`, `**Test command:** <command>`, checked by `plan --post`. `apply --post` runs that command itself and requires exit code 0.

Reason: SDD's own reports and reviews are the agent's word; the ledger and a test run the CLI performs itself are evidence a script can check (0017).
