# The spec-reviewer runs in a fresh context

**Status**: accepted (amended by 0012, 0013)

The agent that reviews the spec (`spec-reviewer`) is a subagent started by the harness inside the current session, not by the openpowers CLI. It gets a fresh context and receives only the prompt file built by `openpowers spec-review --pre` (`grill.md`, the change's spec artifacts and the traceability table), never the propose transcript. Otherwise it confirms the proposal's reasoning instead of attacking it. It writes `spec-review.md` and returns only the file path and the verdict, so the orchestrator's context barely grows.
