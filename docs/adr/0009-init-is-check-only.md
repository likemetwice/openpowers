# init checks dependencies and generates the openpowers schema

**Status**: accepted (amended by 0011, 0021 and 0024)

`openpowers init` does not install anything yet: it checks that `openspec`, the `superpowers` plugin, `npx`, `python3` and the `grilling` skill are available, and fails with an error if any is missing. The `grilling` skill may be installed globally or in the project, so its path is resolved rather than hardcoded. The opencode binary is not checked: openpowers runs inside the harness and never starts it (0003). Automatic installation is deliberately deferred.

Once every check passes, init sets up the project: if `openspec/config.yaml` is missing it runs `openspec init --tools opencode --scope project --no-animation --no-copilot-cloud` (a project that already uses OpenSpec is left as is), then generates the project-local `openpowers` schema (see 0011). It does not edit `openspec/config.yaml`. If any check fails, the project is not touched. init never installs or modifies dependencies.
