# The CLI ships from its repo via a symlink on PATH

**Status**: accepted (amended by 0021 and 0024)

openpowers is installed like openspec: its repository is cloned once and `openpowers` is symlinked onto `PATH`; it is updated with `git pull`, independently of any project. Nothing of the CLI is copied into a target project. `openpowers init` generates the project-side files from templates in the repo: the thin skills `.opencode/skills/openpowers-*`, the role prompts `.opencode/prompts/<role>.md`, the `agent` section in `opencode.json`, and the `openpowers` schema (0011).
