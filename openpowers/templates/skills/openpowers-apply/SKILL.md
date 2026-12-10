---
name: openpowers-apply
description: Implement an openpowers change by running its plan with superpowers subagent-driven development, test first, task by task. Use when the user runs openpowers apply for a change whose plan passed.
---

You run the apply step of openpowers for one change.

1. Run `openpowers apply --change <change> --pre`. If it fails, show the user its errors and stop.
2. Use the superpowers `subagent-driven-development` skill on `openspec/changes/<change>/plan.md`.
   The spec it argues from is `openspec/changes/<change>/`. Work in this checkout, on the current
   branch: the user already chose it as the isolated workspace, so do not create another worktree.
   In every implementer dispatch, require the following lines in its `task-<N>-report.md`:
   - `RED: <command> — <failing output and why the failure was expected>`
   - `GREEN: <command> — <passing output>`

   If the task has nothing to test first, require `No test: <reason>` instead.
3. After the final review, copy the SDD workspace's `progress.md` to
   `openspec/changes/<change>/apply-ledger.md` and every `task-<N>-report.md` to
   `openspec/changes/<change>/apply-reports/`. Never write or edit those copies any other way.
   Do not use `finishing-a-development-branch`: the user opens the pull request.
4. Run `openpowers apply --change <change> --post` before deleting the SDD workspace. If the gate
   fails, keep the workspace, resolve the reported problems in SDD, copy the artifacts again and
   retry. Delete the SDD workspace only after the gate passes.
5. Show the user the commits, the test result, every `Ruling:` line from the ledger, every
   `No test:` line from the reports with its task number, and the next step, `openpowers-archive`
   for this change. Suggest starting it in a fresh session: everything
   it needs is in `openspec/changes/<change>/`. Stop there.
