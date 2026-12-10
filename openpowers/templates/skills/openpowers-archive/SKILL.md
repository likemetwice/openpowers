---
name: openpowers-archive
description: Archive an implemented openpowers change with openspec and clean its Traces lines out of the main specs. Use when the user runs openpowers archive for a change whose apply passed.
---

You run the archive step of openpowers for one change.

1. Run `openpowers archive --change <change> --pre`. If it fails, show the user its errors and stop.
2. Use the openspec `openspec-archive-change` skill for this change. It moves the change, with
   grill.md, spec-review.md, plan.md, apply-ledger.md and any apply-reports/, to
   `openspec/changes/archive/` and merges
   its delta specs into `openspec/specs/`. Leave the `Traces:` lines in place: the next command
   removes them from the main specs.
3. Run `openpowers archive --change <change> --post`. If it reports errors, show them to the user
   and stop. Never edit the main specs or the archived change by hand.
4. Show the user the archive path, the `Traces:` lines removed, and the next step: review the main
   specs, then commit and open the pull request. Do not commit, push or open the pull request, and
   do not use `finishing-a-development-branch`: that is the user's. Stop there.
