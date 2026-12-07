# No automatic spec-review fix loop

**Status**: accepted (amended by 0013, 0023)

There is no automatic cycle of "spec-review → spec edit → spec-review": the `spec-reviewer` cannot change specs. It writes `openspec/changes/<name>/spec-review.md`:

```markdown
## Verdict

CHANGES_REQUIRED

## Findings

- F1: [D1] Requirement "Export to file" contradicts D1 (stdout only); remove it.

## Questions

- Q1: Should done todos be exported? A wrong guess changes the CSV.
```

A finding is a defect with an obvious fix and points at a grill.md ID (`D<n>`, `X<n>`, `C<n>`), `design` or `spec`. A question is a gap only the user can close: the spec is silent and a builder would have to guess. The verdict is `PASS` only with no findings and no questions, and `CHANGES_REQUIRED` only with at least one. The format is checked by a script (0017).

`openpowers update-change` refuses to run without a `CHANGES_REQUIRED` review and passes the file path to the original `openspec-update-change`, which asks for user confirmation before each write; the user's answers to questions become new decisions appended to `grill.md`. `spec-review --post` records in its evidence the sha256 of `grill.md`, the specs and `design.md` (the reviewer cannot hash files reliably, the CLI can). `openpowers plan` requires a `PASS` review whose recorded hashes match the current files, so any edit after a review forces the user to run spec-review again. Each round is started by the user.
