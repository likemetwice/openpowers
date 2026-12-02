# No verify step for now

**Status**: accepted

The flow goes from apply straight to archive; `openspec-verify-change` is not used. It is not part of openspec's default `core` profile: enabling it means switching the user's global openspec profile to `custom` (`openspec config set profile custom` and `openspec config set workflows '[..., "verify"]'`), which changes every project on the machine, and openpowers does not make that choice for the user (0009). Until then, `apply --post` (the SDD ledger plus the plan's test command, 0018) and SDD's own task and whole-branch reviews are the evidence that the code is done.

What this leaves open: every SDD review compares the code with the plan, not with the specs directly, so a plan that restated a Requirement inaccurately would be implemented and reviewed against the inaccurate version. A verify step that checks the code against the specs closes that gap; it returns when real changes show plans drifting from specs.
