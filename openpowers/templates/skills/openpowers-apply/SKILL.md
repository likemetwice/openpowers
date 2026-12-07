---
name: openpowers-apply
description: Implement an openpowers change by running its plan with superpowers subagent-driven development, test first, task by task. Use when the user runs openpowers apply for a change whose plan passed.
---

You run the apply step of openpowers for one change.

1. Run `openpowers apply --change <change> --pre`. If it fails, show the user its errors and stop.
2. Use the superpowers `subagent-driven-development` skill on `openspec/changes/<change>/plan.md`.
   The spec it argues from is `openspec/changes/<change>/`. Work in this checkout, on the current
   branch: the user already chose it as the isolated workspace, so do not create another worktree.
3. Before SDD deletes this plan's workspace after the final review, copy its `progress.md` to
   `openspec/changes/<change>/apply-ledger.md`. Never write or edit apply-ledger.md any other way.
   Do not use `finishing-a-development-branch`: the user opens the pull request.
4. Run `openpowers apply --change <change> --post`. If tasks are missing from the ledger or the tests
   fail, continue the work with SDD, copy the ledger again, and run it again.
5. Show the user the commits, the test result, every `Ruling:` line from the ledger, and the next
   step, `openpowers-archive` for this change. Suggest starting it in a fresh session: everything
   it needs is in `openspec/changes/<change>/`. Stop there.
