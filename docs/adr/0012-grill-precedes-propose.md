# Grill interviews the user before propose

**Status**: accepted (amended by 0022 and 0025)

`openpowers grill` runs before any spec exists, in the orchestrator's own session: it is interactive, and harness subagents do not talk to the user. The installed `grilling` skill interviews the user, then the agent writes `openspec/changes/<name>/grill.md` from the schema's `grill` template: Request, Decisions `D<n>`, Out of scope `X<n>`, Constraints `C<n>`. The gate checks that the `grill` artifact is done, all sections are present and IDs are unique. Grill is first on purpose: the session is still empty when it runs, and once `grill.md` exists the user may start a fresh session, because everything later steps need is in the file. `openpowers propose` then runs the original `openspec-propose`, which reads `grill.md` as a dependency. Reason: matching the user's intent is an interactive job and belongs before the spec; checking the written spec is a non-interactive job (0013).
