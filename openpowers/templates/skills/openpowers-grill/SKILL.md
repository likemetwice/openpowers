---
name: openpowers-grill
description: Start an openpowers change by interviewing the user about what they want and recording their decisions in grill.md. Use when the user runs openpowers grill or wants to start a new openpowers change.
---

You run the grill step of openpowers: turn the user's request into decisions they agreed to.

1. Choose a short kebab-case change name from the request, like `add-csv-export`, and tell the user.
2. Ask the user which method to interview them with. If your harness has a tool for multiple-choice
   questions, use it; otherwise ask in plain text with the three options as a list:
   - `grilling`: a relentless interview, one question at a time, until every decision is settled;
   - `brainstorming`: superpowers brainstorming; ends in a design doc the user approves;
   - `explore`: openspec explore; an open conversation about the idea and the codebase.
   Wait for their answer.
3. Run `openpowers grill --change <change> --pre --method <method>`. If it fails, show the user its
   errors and stop.
4. Interview the user with the skill for the method, until every decision is settled and the user
   confirms you understand each other:
   - `grilling`: the `grilling` skill.
   - `brainstorming`: the `openpowers-brainstorming` skill. It writes the approved design doc to
     `openspec/changes/<change>/brainstorm.md` and returns here; invoke no other skill from it.
   - `explore`: the `openspec-explore` skill. Capture nothing into change artifacts: grill.md is the
     only output of this step.
5. Run `openspec instructions grill --change <change> --json` and follow its `instruction` and
   `template` to write `openspec/changes/<change>/grill.md`. Record only what the user decided,
   in their words where you can: the method, the request, every decision as `D<n>`, what is out of
   scope as `X<n>`, constraints as `C<n>`. With `brainstorming`, take every entry from brainstorm.md
   and end it with a verbatim quote from it: `(source: "<quote>")`.
6. Run `openpowers grill --change <change> --post`. If it reports format errors, fix the format
   of grill.md (never its content) and run it again. If a source quote is not found, quote
   brainstorm.md exactly; if brainstorm.md does not say it, ask the user and update brainstorm.md first.
7. Show the user grill.md and the next step, `openpowers-propose` for this change. Suggest
   starting it in a fresh session: everything it needs is in grill.md. Stop there.
