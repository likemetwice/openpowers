# Grill interviews the user before propose

**Status**: accepted

`openpowers grill` runs before any spec exists. It creates the change and prints a command to open a separate session, `opencode -s op-grill-<change> --agent griller`, where the `griller` runs the installed `grilling` skill with the user; the interview never runs in the orchestrator's session, so its context does not grow. At the end the griller writes `openspec/changes/<name>/grill.md` from the schema's `grill` template: Request, Decisions `D<n>`, Out of scope `X<n>`, Constraints `C<n>`. The gate checks that the `grill` artifact is done, all sections are present and IDs are unique. `openpowers propose` then runs the original `openspec-propose`, which reads `grill.md` as a dependency. Reason: matching the user's intent is an interactive job and belongs before the spec; checking the written spec is a non-interactive job (0013).
