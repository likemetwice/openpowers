# openpowers ⚡

**Your coding agent says "done". openpowers makes it prove it.**

A spec-first, test-driven flow for coding agents. [OpenSpec](https://github.com/Fission-AI/OpenSpec) decides **what** to build, [superpowers](https://github.com/obra/superpowers) decides **how**. Both run untouched. openpowers sits between them and blocks each step until the previous one has actually delivered.

> 🚧 **Early days:** the design is locked ([ADRs](docs/adr)) and the CLI is under construction.

## ✨ Highlights

- 🔥 **Grilled requirements.** An agent interviews you before any spec is written, and every decision gets an ID.
- 🔗 **Traceable specs.** Each requirement cites the decision it came from. A script checks that nothing got lost or invented.
- 👀 **Fresh-eyes review.** A clean-context subagent checks the specs against your decisions. You read a short report, not the whole spec.
- 🧪 **TDD by default.** superpowers plans and builds task by task, starting each with a failing test.
- 🚦 **Evidence gates.** A deterministic check runs after every step before the next one can start.
- 🧩 **Zero forks.** OpenSpec and superpowers stay stock and update on their own.

## 🔄 The flow

```mermaid
flowchart LR
  grill --> propose --> review[spec-review]
  review -- changes --> update[update-change] --> review
  review -- pass --> plan --> apply --> verify --> archive
```

| Step | What happens | You get |
|---|---|---|
| **grill** | The agent interviews you before any spec exists | `grill.md` with decisions `D1`, `D2`… |
| **propose** | OpenSpec writes the change, tracing each requirement to a decision | proposal, specs, design |
| **spec-review** | A script checks coverage, and a fresh subagent checks meaning | `spec-review.md` |
| **update-change** | You accept findings, OpenSpec applies them | updated specs |
| **plan** | superpowers writes a test-first plan | `plan.md` |
| **apply** | superpowers builds it task by task, each task reviewed | commits |
| **verify** | OpenSpec checks the code against the specs | report |
| **archive** | OpenSpec archives the change, and you open the PR | 🎉 |

Every step stops for your review. Nothing runs on autopilot.
