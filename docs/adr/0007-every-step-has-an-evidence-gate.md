# Every step has an evidence gate

**Status**: accepted

Before a step may start, a deterministic check confirms that the previous step produced everything it was supposed to; the flow does not advance on an unverified step. Reason: the adapter must make the agent follow the process, not merely claim to.

Every thin skill `openpowers-<step>` runs the same sequence: `openpowers <step> --change <id> --pre`, then the original openspec/superpowers skill, then `openpowers <step> --change <id> --post`. The agent invokes both CLI calls because the skill says so, but pass/fail is decided by the script, not the agent. `--post` writes `.openpowers/evidence/<change>/<step>.json`; the next step's `--pre` requires that file with `pass: true` and re-runs its checks, so a skipped `--post` blocks the flow. The checker reads `openspec status --change <id> --json` for the expected artifact manifest and `openspec validate <change> --json` for validity; spec-producing steps also run the traceability check (0013). Completeness is required; extra files are not treated as a failure. OpenCode and superpowers provide no ready-made post-step shell hook, so the checker is called explicitly. There is no end-to-end automatic pipeline: every step is invoked explicitly from the harness, and the agent stops afterwards so the user can review before the next step.
