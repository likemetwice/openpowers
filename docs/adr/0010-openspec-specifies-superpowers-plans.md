# openspec specifies, superpowers plans and implements

**Status**: accepted (supersedes 0006)

openspec produces only `grill`, `proposal`, `specs` and `design`; it does not generate `tasks.md`, and `openspec-apply-change` is not used. After the spec review passes, `openpowers plan` runs superpowers `writing-plans` against the change and saves the plan to `openspec/changes/<name>/plan.md`, so it is archived together with the change. `openpowers apply` executes that plan with superpowers `subagent-driven-development` (TDD per task, task review, final whole-branch review) and stops after the final review: `finishing-a-development-branch` is never invoked (see 0008). Reason: both frameworks run their original flows unchanged; openpowers only joins openspec's "what" to superpowers' "how" instead of forcing one plan format to serve both.
