# Models and system prompts are assigned per agent role

**Status**: superseded by 0023

Roles are declared in the project's `opencode.json` under the `agent` key (verified on OpenCode 2.3.2), each with `mode: "subagent"`, a `description`, an optional `model`, optional `permissions` and a system prompt loaded from a file: `"prompt": "{file:./.opencode/prompts/<role>.md}"`. The roles are `architector`, `spec-reviewer`, `developer` and `code-reviewer`. A role prompt describes the role's behaviour and rubric; the step process lives in the thin `openpowers-*` skills. `spec-reviewer` permissions are narrowed so it can write only `spec-review.md`. There is no grill role: grill runs in the orchestrator's session (0012), so it uses the session's model, and the user switches the session to a strong model before grilling. Reason: spec review justifies the strongest model, development belongs to another role, and code review is independent of both. Concrete model IDs are not assigned yet.
