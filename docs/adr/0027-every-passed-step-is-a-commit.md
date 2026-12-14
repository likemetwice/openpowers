# Every passed step is a commit on the change's branch

**Status**: accepted (amends 0018 and 0026, amended by 0028)

A user who goes back to a step, say to redo grill because something was forgotten, needs the project as it was right after that step: its artifacts and its evidence, nothing later. Git already keeps such states, if each step leaves one. So the CLI commits after every step that passes, and the change lives on its own branch from the start.

**The branch.** `grill --pre` checks out `openpowers/<change>` when the current branch is `main` or `master`: it creates the branch from `HEAD`, or switches to it if it exists. On any other branch it stays there, since the user already chose where to work. A detached `HEAD` fails the gate. So apply, which refuses `main` and `master` (0018), finds the change on a feature branch already.

**The commit.** When a step's `--post` passes, the CLI commits that step's paths and nothing else:

| Step | Paths |
|---|---|
| grill, propose, spec-review, update-change, plan, apply | `openspec/changes/<change>/`, `.openpowers/evidence/<change>/` |
| archive | `openspec/changes/<change>/` (now gone), `openspec/changes/archive/<date>-<change>/`, `openspec/specs/`, `.openpowers/evidence/<change>/` |

It runs `git add --all --force -- <paths>` and `git commit -- <paths>`, so files the user changed or staged elsewhere stay out of the commit and stay as they were. `--force` adds the evidence even where `.openpowers/` is ignored: without it, going back would restore the artifacts but not the gate results that belong to them. apply commits only the ledger and the evidence: subagent-driven development has already committed the code (0018).

The message is fixed, so that tools find a step's commit by its trailers:

```
openpowers(add-csv-export): spec-review

Openpowers-Change: add-csv-export
Openpowers-Step: spec-review
```

A step that runs more than once, like spec-review in the review loop (0005), leaves one commit per run. `status` (0026) reports each step's latest commit as `commit` (its full hash, or `null`).

**Failure.** A failed gate commits nothing. If the gate passed but `git commit` fails, for example because the user's pre-commit hook rejects it, `--post` prints git's output, records the step as failed with the problem `commit failed: <git output>`, and exits with 1. The next step's `--pre` then refuses to start, and running `--post` again retries the commit.

**No repository.** Step commits need git. `openpowers init` creates a repository on `main` with an empty initial commit when the project is not already in a repository. Git author and committer identity must be configured; failures are reported. Existing repositories are left unchanged. If init was not run and no repository exists, `grill --pre` and every `--post` fail.

**Turning it off.** `.openpowers/config.json` with `{"commit_steps": false}` turns off both the branch and the commits. Without that file, or that key, they are on. Going back to a step needs the commits, so it is not available when they are off.

Reason: going back to a step is the one way to redo a decision without carrying its consequences forward by hand, and commits are the state git already knows how to restore. Fixed paths keep the user's own work out of openpowers commits; trailers let a script find each step without parsing messages.

Accepted cost: the history of a change gets one commit per step on top of the code commits; the user squashes them when merging if they want.
