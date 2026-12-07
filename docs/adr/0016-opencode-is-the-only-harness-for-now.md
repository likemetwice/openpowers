# opencode is the only supported harness for now

**Status**: accepted (amended by 0023)

openpowers targets opencode only: roles, role prompts and thin skills are generated in opencode's format (`opencode.json` `agent` key, `.opencode/prompts/`, `.opencode/skills/`). Other harnesses such as Codex are a later extension; the CLI and its gates stay harness-neutral so that adding one means adding a generator for its config, not changing the flow.
