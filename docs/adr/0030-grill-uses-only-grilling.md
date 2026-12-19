# Grill uses only grilling

**Status**: accepted (supersedes 0025; amends 0021 and 0026)

`openpowers-grill` runs the `grilling` skill directly. It does not offer a choice of interview methods. The CLI command is `openpowers grill --change <change> --pre`; `--method` is removed. `--pre` checks that `grilling` is installed and records `method: grilling` in its evidence. The generated OpenSpec schema still requires `## Method` in `grill.md`, with the single value `grilling`; `--post` checks that format. The status JSON keeps its `method` field for compatibility, but a new run can only report `grilling` or `null`.

`openpowers init` no longer creates `openpowers-brainstorming`. When rerun, it removes an older generated copy if its `SKILL.md` contains the openpowers generation marker; a custom skill at the same path is left alone. The grill gate no longer reads `brainstorm.md` or checks source quotes. The `grilling` skill is required by both the installer and `init`.

Superpowers remains a dependency for planning, implementation and spec review. Spec review still reads `brainstorming/builder-check-prompt.md` from the installed Superpowers package (0013); the brainstorming interview skill itself is not used by the grill step. OpenSpec `explore` is likewise not used by the grill step.

Reason: choosing among three interview methods added setup and checks to the first step. Generating a copy of Superpowers brainstorming also depended on exact prose in its `SKILL.md`, so a wording change could prevent `init` from finishing. A single interview path keeps the grill artifact and its evidence gate while removing that coupling.

An existing change whose `grill.md` says `brainstorming` or `explore` will fail the current grill format check. It needs a new grill interview through `grilling`; the gate does not silently relabel prior decisions.
