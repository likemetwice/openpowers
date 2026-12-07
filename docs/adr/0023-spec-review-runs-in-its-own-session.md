# Spec review runs in its own session, not in a subagent

**Status**: accepted (supersedes 0003 and 0004, amends 0005, 0013, 0016 and 0022)

The `openpowers-spec-review` skill no longer starts a `spec-reviewer` subagent. The agent of the session that runs the step writes `spec-review.md` itself, and the user starts that session fresh (0022). A fresh session gives the review the same clean context a subagent did: it knows only the files of the change, never the propose transcript. The skill tells the agent to stop if its session already worked on the change.

`openpowers spec-review --pre` writes one prompt file with everything the review needs: the rubric and the format of `spec-review.md` (`templates/prompts/spec-review.md`, formerly the subagent's system prompt), the files to read, the traceability table and the builder check (0013). It prints `next: write spec-review.md by following <prompt>`.

Two script checks replace what the subagent's sandbox and its wait used to guarantee:

1. `--pre` deletes the previous `spec-review.md`, so `--post` can only accept a review written after `--pre`. With a subagent, opencode ran it in the background and the agent could run `--post` before it finished, which accepted the last round's report.
2. `--pre` records the sha256 of `grill.md`, `proposal.md`, `design.md` and every spec in `.openpowers/evidence/<change>/spec-review-pre.json`. `--post` fails if any of them changed or a spec was added: the review may write only `spec-review.md`.

Roles go away with the subagent (0004): `openpowers init` no longer writes an `agent` entry to `opencode.json` or role prompts to `.opencode/prompts/`, and installs only the skills. The user picks the model and reasoning level for each session.

Reason: a subagent added a harness feature, a role config and a race between the review and its gate, and gave nothing a fresh session does not. Running every step in its own session keeps one simple model: one step, one session, its inputs in files.
