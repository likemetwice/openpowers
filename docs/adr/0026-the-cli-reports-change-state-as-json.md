# The CLI reports the state of changes as JSON

**Status**: accepted (amended by 0027)

Tools built on openpowers, such as an editor extension, need to know where a change is in the flow and how its IDs link up: which step is next, what a step produced, which Requirement cites `D7` and on which line. The CLI already parses every file involved for its gates. So it reports that state as JSON, and a client never parses `grill.md`, specs, `plan.md` or `spec-review.md` itself: one parser, tested once.

Three read-only commands. They write nothing, run no gate and never call `openspec`. Each needs `--json`, so a text format can be added later without changing what clients read. Every document has `"version": 1`; a change that breaks clients raises it. Paths are relative to the project root, lines count from 1. A command fails with exit code 1 and an `error:` line on stderr when the project is not initialized or the change does not exist or does not use the openpowers schema.

## `openpowers status --change <change> --json`

```json
{
  "version": 1,
  "change": "add-csv-export",
  "path": "openspec/changes/add-csv-export",
  "archived": false,
  "method": "grilling",
  "steps": [
    {"step": "grill", "state": "passed", "checked_at": "2026-12-08T10:00:00+00:00",
     "problems": [], "changed": [], "artifacts": ["openspec/changes/add-csv-export/grill.md"]},
    {"step": "spec-review", "state": "passed", "verdict": "CHANGES_REQUIRED", "...": "..."},
    {"step": "plan", "state": "pending", "problems": [], "changed": [], "artifacts": []}
  ],
  "next": "update-change"
}
```

- `steps` lists the seven steps in flow order: grill, propose, spec-review, update-change, plan, apply, archive.
- `state` comes from the step's evidence (0007): `pending` without a record, `passed` or `failed` from its `pass`, and `started` when `--pre` recorded a run after the last `--post` (grill and spec-review are the steps whose `--pre` records one).
- `problems` are the ones the last `--post` recorded. `changed` lists the files that `--post` hashed and that changed since, so a client can show that a passed step is out of date. `verdict` is given for spec-review only.
- `artifacts` are the files the step produces that exist now: grill `grill.md` and `brainstorm.md`; propose and update-change `proposal.md`, `design.md` and the specs; spec-review `spec-review.md`; plan `plan.md`; apply `apply-ledger.md`; archive the archived folder.
- `method` is the grill method `grill --pre` recorded (0025), or `null`.
- `next` is the step to run now: the first step that has not passed, with the review loop (0005) applied. After a `CHANGES_REQUIRED` review it is update-change, then spec-review again once update-change passed after that review; after a `PASS` it is plan. It is `null` once archive passed. `next` is a hint for the user; the step's `--pre` gate still decides.
- An archived change is found under `openspec/changes/archive/<date>-<change>`. It reports `"archived": true` and an empty `changed` for every step: its files moved, so their hashes no longer apply.

## `openpowers changes --json`

```json
{
  "version": 1,
  "changes": [
    {"change": "add-csv-export", "path": "openspec/changes/add-csv-export", "archived": false, "next": "plan"}
  ]
}
```

Every change on the openpowers schema: active ones by name, then archived ones by folder name. Changes on other schemas are left out (0011).

## `openpowers trace --change <change> --json`

```json
{
  "version": 1,
  "change": "add-csv-export",
  "entries": [
    {"id": "D1", "kind": "decision", "text": "Export to stdout only", "file": "openspec/changes/add-csv-export/grill.md", "line": 9}
  ],
  "requirements": [
    {"name": "Export CSV", "section": "ADDED", "traces": ["D1"], "file": "openspec/changes/add-csv-export/specs/export/spec.md", "line": 3}
  ],
  "tasks": [
    {"id": "1", "requirements": ["Export CSV"], "commits": {"base": "a1b2c3d", "head": "e4f5a6b"}, "file": "openspec/changes/add-csv-export/plan.md", "line": 12}
  ],
  "review": {
    "verdict": "CHANGES_REQUIRED",
    "file": "openspec/changes/add-csv-export/spec-review.md",
    "items": [
      {"id": "F1", "kind": "finding", "target": "D1", "text": "...", "line": 7}
    ]
  }
}
```

- `entries` are the `D<n>`, `X<n>` and `C<n>` of `grill.md`, with `kind` `decision`, `out-of-scope` or `constraint`.
- `requirements` are the traced Requirements of the specs (0013), with the IDs of their `Traces:` line.
- `tasks` are the tasks of `plan.md` with the names of their `**Requirements:**` line (0018), and `commits` from the line `apply-ledger.md` holds for the task, or `null`.
- `review` holds the items of `spec-review.md`, with `kind` `finding` (and its `target`) or `question`, or is `null` when there is no review.

The trace works at every point of the flow: a file that does not exist yet gives an empty list or `null`, and a line in the wrong format is skipped. Reporting format errors is the job of the gates. The files a task's commits touched are left to the client, which has git.
