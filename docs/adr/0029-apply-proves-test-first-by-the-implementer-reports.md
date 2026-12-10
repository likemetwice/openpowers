# apply proves test-first by the implementer reports

**Status**: accepted (amends 0018)

The ledger (0018) proves each task was completed and committed, not that its test was written first. That evidence exists already: SDD asks each implementer to write a report, `task-<N>-report.md` in the SDD workspace, with a TDD Evidence section, RED (the failing run before the implementation) and GREEN (the passing run after it). SDD deletes those reports with its workspace, so nothing a script can check survives.

**The reports.** The apply skill tells the agent to require, in every implementer dispatch, the TDD evidence as lines of this form in the report:

```
RED: <command> — <the failing output, and why the failure was expected>
GREEN: <command> — <the passing output>
```

A task with nothing to test first, such as editor configuration or documentation, writes one line instead:

```
No test: <reason>
```

Before running `apply --post`, the agent copies every `task-<N>-report.md` to `openspec/changes/<name>/apply-reports/`, together with the ledger, and never writes or edits those copies any other way. The SDD workspace stays available until the gate passes so the agent can retry with the original artifacts.

**The check.** `apply --post` requires, for every task in `plan.md`, `apply-reports/task-<N>-report.md` with either a non-empty `RED:` line and a non-empty `GREEN:` line, or a non-empty `No test:` line. A line may start with a list marker (`- ` or `* `). The reports are hashed in the apply evidence and archived with the change. The skill shows the user every `No test:` line, as it shows the `Ruling:` lines.

Reason: test-first is an instruction openpowers gives the agent, so it needs a format check (0017). A script cannot tell whether the RED output is real, but it can prove the implementer recorded a failing run before a passing one, or said why there was none, for every task.
