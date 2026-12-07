# The openpowers schema is generated at init

**Status**: accepted (amended by 0025)

`openpowers init` builds the project-local schema `openpowers` from the installed openspec: `openspec schema fork spec-driven openpowers --force`, then removes the `tasks` artifact, the `apply` block and `templates/tasks.md`, adds a first artifact `grill` (`generates: grill.md`, template with Decisions `D<n>`, Out of scope `X<n>`, Constraints `C<n>`), sets `proposal.requires: [grill]`, appends the Traces rule to the `specs` instruction and adds `grill` to `specs.requires`, and finally runs `openspec schema validate openpowers`. The Traces rule:

> Every Requirement, including REMOVED ones, MUST have exactly one line `Traces: D<n>[, D<n>...]` listing the grill.md decision IDs it implements, as the last line before its first scenario (for REMOVED: the last line of the block, after Reason and Migration).

`openspec/config.yaml` is not modified: its default stays `spec-driven`, and openpowers creates its changes explicitly with `openspec new change <id> --schema openpowers`. So plain OpenSpec changes and openpowers changes live side by side in one project, and the Traces rule reaches only openpowers changes. (A `rules.specs` entry in `config.yaml` was rejected: it applies to the `specs` artifact of every schema.)

Verified on openspec 2.1.0: the schema validates, `openspec instructions proposal` lists `grill.md` in `dependencies`, the `specs` instruction of an openpowers change carries the rule while a `spec-driven` change's does not, and a `Traces:` line inside a Requirement passes `openspec validate`. The openspec version the schema was built from is recorded in `.openpowers/`; every evidence gate compares it with `openspec --version` and fails on mismatch, asking to re-run init. Reason: no hand-maintained fork, so upstream instruction changes arrive by re-running init. Accepted risks: the project is pinned to one openspec schema version until init is re-run, `openspec schema` is experimental, and a change to `schema.yaml` structure can break the generator (caught by `validate`).
