---
name: openpowers-spec-review
description: Review the specs of an openpowers change against the user's decisions in grill.md, in a fresh session, and write spec-review.md. Use when the user runs openpowers spec-review or asks to review the specs of an openpowers change.
---

You run the spec-review step of openpowers for one change. The review needs a fresh context: if
this session already worked on this change, tell the user to start this step in a fresh session,
and stop.

1. Run `openpowers spec-review --change <change> --pre`.
   If it fails, show the user its errors and stop.
2. Read the file named after `write spec-review.md by following` in the output of step 1, and follow
   it. Do not ask the user anything and do not edit any file but `spec-review.md`.
3. Run `openpowers spec-review --change <change> --post`. If it reports format errors in
   spec-review.md, fix its format (never its content) and run it again. If it reports that a file
   of the change changed, show the user its errors and stop.
4. Show the user the verdict, then the findings and questions from
   `openspec/changes/<change>/spec-review.md`, and the `next:` command from step 3.
   Suggest starting it in a fresh session: everything it needs is in `openspec/changes/<change>/`.
   Stop there: the next step is the user's call.
