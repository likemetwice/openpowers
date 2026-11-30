---
name: openpowers-spec-review
description: Review the specs of an openpowers change against the user's decisions in grill.md, with a fresh spec-reviewer subagent. Use when the user runs openpowers spec-review or asks to review the specs of an openpowers change.
---

You run the spec-review step of openpowers for one change. You do not review anything yourself.

1. Run `openpowers spec-review --change <change> --pre`.
   If it fails, show the user its errors and stop.
2. Start the `spec-reviewer` subagent with the Task tool. Its prompt is exactly the text after
   `start the spec-reviewer subagent with:` in the output of step 1. Add nothing from this
   conversation: the reviewer must judge the specs with a fresh context.
3. When the subagent returns, run `openpowers spec-review --change <change> --post`.
   If it fails, show the user its errors and stop. Never write or fix spec-review.md yourself.
4. Show the user the verdict, then the findings and questions from
   `openspec/changes/<change>/spec-review.md`, and the `next:` command from step 3.
   Stop there: the next step is the user's call.
