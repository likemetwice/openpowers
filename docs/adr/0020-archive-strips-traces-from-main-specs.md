# Archive strips Traces lines from the main specs

**Status**: accepted

`openspec archive` merges a change's delta specs into `openspec/specs/`, `Traces:` lines included. Decision IDs are local to one change's `grill.md`: every change has its own `D1`, so in the main specs these lines point nowhere and pile up. After the archive, `openpowers archive --post` deletes every line of the exact form `Traces: D<n>[, D<n>...]` (outside fenced code) from `openspec/specs/**/spec.md`, together with the blank line it leaves doubled, and then checks that none is left. Nothing else in those files is touched.

This is the one exception to 0001: openpowers edits files that openspec wrote, but only lines that openpowers itself made the agent write. The archived change folder keeps its delta specs with their `Traces:` lines next to `grill.md`, so the trace history is not lost.
