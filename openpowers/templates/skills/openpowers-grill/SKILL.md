---
name: openpowers-grill
description: Start an openpowers change by interviewing the user about what they want and recording their decisions in grill.md. Use when the user runs openpowers grill or wants to start a new openpowers change.
---

You run the grill step of openpowers: turn the user's request into decisions they agreed to.

1. Choose a short kebab-case change name from the request, like `add-csv-export`, and tell the user.
2. Run `openpowers grill --change <change> --pre`. If it fails, show the user its
   errors and stop.
3. Interview the user with the `grilling` skill until every decision is settled and the user
   confirms you understand each other.
4. Run `openspec instructions grill --change <change> --json` and follow its `instruction` and
   `template` to write `openspec/changes/<change>/grill.md`. Record only what the user decided,
   in their words where you can: `grilling` as the method, the request, every decision as `D<n>`,
   what is out of scope as `X<n>`, constraints as `C<n>`.
5. Run `openpowers grill --change <change> --post`. If it reports format errors, fix the format
   of grill.md (never its content) and run it again.
6. Show the user grill.md and the next step, `openpowers-propose` for this change. Suggest
   starting it in a fresh session: everything it needs is in grill.md. Stop there.
