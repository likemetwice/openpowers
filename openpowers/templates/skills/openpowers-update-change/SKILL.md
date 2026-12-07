---
name: openpowers-update-change
description: Apply a spec review to an openpowers change - the user decides on each finding and answers each question, then the specs are updated. Use when the user runs openpowers update-change after a spec review returned CHANGES_REQUIRED.
---

You run the update-change step of openpowers for one change. The user decides; you record and apply.

1. Run `openpowers update-change --change <change> --pre`. If it fails, show the user its errors
   and stop.
2. Read `openspec/changes/<change>/spec-review.md`. Go through it with the user: for each finding,
   ask whether to accept it; for each question, ask for the answer. Do not decide for the user.
   If you get no answer from the user, write nothing and stop.
3. Append each answer to `openspec/changes/<change>/grill.md` with the next free ID, ending with the
   review item it answers: a decision as `- D<n>: <text> (F<n>)` or `(Q<n>)`, an exclusion as
   `X<n>`, a constraint as `C<n>`, in the same form. Never renumber, reword or remove existing entries.
4. Use the `openspec-update-change` skill for this change. The request: apply the accepted findings
   and the new grill.md entries to proposal, specs and design; every Requirement cites the decisions
   it implements in a `Traces:` line.
5. Run `openpowers update-change --change <change> --post`. If it reports errors, fix proposal,
   specs or design and run it again.
6. Show the user what changed and the next step, `openpowers-spec-review` for this change. Suggest
   starting it in a fresh session: everything it needs is in `openspec/changes/<change>/`. Stop there.
