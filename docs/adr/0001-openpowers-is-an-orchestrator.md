# openpowers is an orchestrator, not a fork

**Status**: accepted

openpowers does not fork or replace openspec or superpowers: both are supplied and updated independently, and the adapter only connects them into one process. The frameworks write their own artifacts at their standard paths (delta specs, `tasks.md`, etc.); openpowers never rewrites them (one narrow exception: 0020). openpowers itself is a CLI script with flags plus thin commands/skills that invoke that script. The harness (opencode) orchestrates the flow: the agent explicitly invokes an openpowers skill for each step, and the skill calls the CLI with flags.
