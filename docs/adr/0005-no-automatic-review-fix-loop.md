# No automatic review-to-spec fix loop

**Status**: accepted (amended by 0013)

There is no automatic cycle of "spec-review → spec edit → spec-review": the `spec-reviewer` cannot change specs. It writes `openspec/changes/<name>/review.md` with fixed sections (traceability, findings, verdict `PASS` | `CHANGES_REQUIRED`) and the sha256 of the `grill.md`, `specs/**` and `design.md` it reviewed. `openpowers update-change` refuses to run without a `CHANGES_REQUIRED` review and passes the file path to the original `openspec-update-change`, which asks for user confirmation before each write; new decisions the user makes are appended to `grill.md`. `openpowers plan` requires a `PASS` review whose hashes match the current files, so any edit after a review forces the user to run spec-review again. Each round is started by the user.
