---
name: openpowers-plan
description: Write the test-first implementation plan of an openpowers change with superpowers writing-plans, after its spec review passed. Use when the user runs openpowers plan for a change.
---

You run the plan step of openpowers for one change. The reviewed specs are the authority; the plan
argues from them.

1. Run `openpowers plan --change <change> --pre`. If it fails, show the user its errors and stop.
2. Use the superpowers `writing-plans` skill. The spec is the change in `openspec/changes/<change>/`:
   proposal.md, specs and design.md, with grill.md as the user's decisions. Three additions:
   - Save the plan to `openspec/changes/<change>/plan.md`, and point its `**Spec:**` line there.
   - Add one line under it, `**Test command:** <command>`: the single command that runs the
     project's whole test suite from the project root.
   - Give every task exactly one line `**Requirements:** <name>; <name>`, listing the
     `### Requirement:` names from the specs that the task implements. Every Requirement must be
     in at least one task.
   Never edit grill.md, proposal, specs or design in this step.
3. Run `openpowers plan --change <change> --post`. If it reports errors, fix plan.md and run it again.
4. Show the user a short summary of the plan and the next step, `openpowers-apply` for this change,
   which runs the plan with subagent-driven development. Do not start implementing.
   Suggest starting it in a fresh session: everything it needs is in `openspec/changes/<change>/`.
   Stop there.
