# The openpowers schema is generated at init

**Status**: accepted

`openpowers init` builds the project-local schema `openpowers` from the installed openspec: `openspec schema fork spec-driven openpowers --force`, then removes the `tasks` artifact, the `apply` block and `templates/tasks.md`, adds a first artifact `grill` (`generates: grill.md`, template with Decisions `D<n>`, Out of scope `X<n>`, Constraints `C<n>`), sets `proposal.requires: [grill]`, runs `openspec schema validate openpowers`, and writes to `openspec/config.yaml`:

```yaml
schema: openpowers
rules:
  specs:
    - "Every Requirement, including REMOVED ones, MUST have exactly one line `Traces: D<n>[, D<n>...]` listing the grill.md decision IDs it implements, as the last line before its first scenario (for REMOVED: the last line of the block, after Reason and Migration)"
```

Verified on openspec 2.1.0: the schema validates, `openspec instructions proposal` lists `grill.md` in `dependencies`, `rules.specs` is returned by `openspec instructions specs`, and a `Traces:` line inside a Requirement passes `openspec validate`. The openspec version the schema was built from is recorded in `.openpowers/`; every evidence gate compares it with `openspec --version` and fails on mismatch, asking to re-run init. Reason: no hand-maintained fork, so upstream instruction changes arrive by re-running init. Accepted risks: the project is pinned to one openspec schema version until init is re-run, `openspec schema` is experimental, and a change to `schema.yaml` structure can break the generator (caught by `validate`).
