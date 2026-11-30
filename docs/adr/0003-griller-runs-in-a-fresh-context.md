# The spec-reviewer runs in a fresh context

**Status**: accepted (amended by 0012, 0013)

The agent that reviews the spec (`spec-reviewer`) is started by the openpowers CLI with a fresh context (`opencode-cli run --agent spec-reviewer --archived`) and receives only `grill.md`, the change's spec artifacts and the traceability table, never the propose agent's transcript. Otherwise it confirms the proposal's reasoning instead of attacking it. Its report reaches the orchestrator only as a file path and a verdict, so the orchestrator's context stays small.

The `griller` is a different role: it interviews the user before propose (see 0012) in its own session, not in the orchestrator's.
