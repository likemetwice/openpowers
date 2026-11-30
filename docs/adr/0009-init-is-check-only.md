# init checks dependencies and generates the openpowers schema

**Status**: accepted (amended by 0011)

`openpowers init` does not install anything yet: it checks that `openspec`, the `superpowers` plugin, `npx`, `python3` and the `grilling` skill are available, and fails with an error if any is missing. The `grilling` skill may be installed globally or in the project, so its path is resolved rather than hardcoded. The opencode binary is not checked: openpowers runs inside the harness and never starts it (0003). Automatic installation is deliberately deferred.

The only thing init writes is the project-local `openpowers` openspec schema (see 0011); it never installs or modifies dependencies.
