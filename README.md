# openpowers ⚡

**Your coding agent says "done". openpowers makes it prove it.**

openpowers is a harness around your intent: what you decide at the start reaches the merged code intact, and every step has to prove it.

It invents no new method. It builds on approaches and skills the community already uses: the [`grilling`](https://github.com/mattpocock/skills) skill interviews you, [OpenSpec](https://github.com/Fission-AI/OpenSpec) decides **what** to build, and [superpowers](https://github.com/obra/superpowers) decides **how**. All of them run untouched. openpowers sits between them and blocks each step until the previous one has actually delivered.

📖 **[Guide](https://likemetwice.github.io/openpowers/)** · 🎮 **[Interactive walkthrough](https://likemetwice.github.io/openpowers/walkthrough.html)**

> 🚧 **Early days:** openpowers works end to end on opencode, and it will keep growing.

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
  review -- pass --> plan --> apply --> archive
```

| Step | What happens | You get |
|---|---|---|
| **grill** | The agent interviews you before any spec exists | `grill.md` with decisions `D1`, `D2`… |
| **propose** | OpenSpec writes the change, tracing each requirement to a decision | proposal, specs, design |
| **spec-review** | A script checks coverage, and a fresh subagent checks meaning | `spec-review.md` |
| **update-change** | You accept findings, OpenSpec applies them | updated specs |
| **plan** | superpowers writes a test-first plan | `plan.md` |
| **apply** | superpowers builds it task by task, each task reviewed | commits |
| **archive** | OpenSpec archives the change, and you open the PR | 🎉 |

Every step stops for your review. Nothing runs on autopilot.

👉 **[Play the walkthrough](https://likemetwice.github.io/openpowers/walkthrough.html)**: build one real feature yourself, step by step. You send the prompts, answer the agent and check every file it writes and every gate it runs.

## 🚀 Quick start

You need [opencode](https://opencode.ai), git, Python 3 and Node.js. Install openpowers:

```bash
curl -fsSL https://raw.githubusercontent.com/likemetwice/openpowers/main/install.sh | bash
```

It also offers to install what openpowers builds on: the [OpenSpec](https://github.com/Fission-AI/OpenSpec) CLI, the [superpowers](https://github.com/obra/superpowers) plugin and the `grilling` skill from [mattpocock/skills](https://github.com/mattpocock/skills). Run it again to update.

Then set up your project:

```bash
cd my-project && openpowers init
```

Then ask your agent: `use openpowers-grill for add-csv-export`.
