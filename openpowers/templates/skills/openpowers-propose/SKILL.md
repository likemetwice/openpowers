---
name: openpowers-propose
description: Write the proposal, specs and design of an openpowers change from the user's decisions in grill.md. Use when the user runs openpowers propose for a change that has passed grill.
---

You run the propose step of openpowers for one change. grill.md holds what the user decided;
the specs must implement exactly that.

1. Run `openpowers propose --change <change> --pre`. If it fails, show the user its errors and stop.
2. Use the `openspec-propose` skill for this change. The change already exists and its grill
   artifact is done: when the skill asks whether to continue the existing change, continue it.
   Create proposal, specs and design. Every Requirement cites the decisions it implements in a
   `Traces:` line, as the specs instruction says. Never edit grill.md in this step.
3. Run `openpowers propose --change <change> --post`. If it reports errors, fix proposal, specs
   or design and run it again. If a decision cannot be traced without changing grill.md, stop
   and tell the user.
4. Show the user a short summary of the change and the next step, `openpowers-spec-review` for
   this change. Suggest starting it in a fresh session: everything it needs is in
   `openspec/changes/<change>/`. Stop there.
