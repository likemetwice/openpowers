<div align="center">
  <h1>openpowers ⚡</h1>
  <p><strong>100% of your requirements written down. 100% of them built.</strong></p>
  <p>
    <img src="https://img.shields.io/badge/works%20with-opencode%20%C2%B7%20Codex-black" alt="Works with opencode and Codex">
    <img src="https://img.shields.io/badge/built%20on-OpenSpec%20%2B%20superpowers-6f42c1" alt="Built on OpenSpec + superpowers">
    <img src="https://img.shields.io/badge/python-3%20·%20stdlib%20only-3776ab" alt="Python 3, standard library only">
  </p>
  <p>
    <a href="https://likemetwice.github.io/openpowers/"><strong>📖 Guide</strong></a> ·
    <a href="#-quick-start">Quick start</a> ·
    <a href="https://likemetwice.github.io/openpowers/walkthrough.html">🎮 Play the walkthrough</a>
  </p>
</div>

<p align="center">
  <a href="https://likemetwice.github.io/openpowers/walkthrough.html">
    <img src="docs/assets/walkthrough.png" width="800" alt="The walkthrough: a gate fails because decision D5 has no requirement in the spec">
  </a>
  <br>
  <sub>The agent dropped decision D5 from the spec. The gate caught it.</sub>
</p>

## 🤔 Why

📐 [OpenSpec](https://github.com/Fission-AI/OpenSpec) decides **what** to build. 🦸 [superpowers](https://github.com/obra/superpowers) decides **how**. openpowers joins them into one flow, and both stay untouched.

Then it adds a script-checked gate to every step. Your agent can't make things up, decide for you or quietly skip a requirement: the next step won't start until the last one really delivered.

## ✨ Features

- 🔥 **Your decisions first.** The agent interviews you before any spec exists, your way: `grilling`, superpowers brainstorming or OpenSpec explore. Every decision gets an ID.
- 🔗 **Nothing lost.** Every requirement cites your decision, and a script catches the ones left out.
- 👀 **Fresh-eyes review.** A fresh session that never saw the spec being written checks it against what you decided.
- 🧪 **Proven, not promised.** openpowers checks the commits and runs your tests itself.
- 🧩 **Zero forks.** OpenSpec, superpowers and `grilling` stay stock and update on their own.

## 🚀 Quick start

**1. Install** (you need [opencode](https://opencode.ai) or [Codex](https://github.com/openai/codex), git, Python 3 and Node.js):

```bash
curl -fsSL https://raw.githubusercontent.com/likemetwice/openpowers/main/install.sh | bash
```

It offers to install OpenSpec, superpowers and the optional `grilling` skill too, then says `ok: openpowers is ready`.

**2. Set up your project:**

```bash
openpowers init
```

If the directory is not already in a Git repository, init creates one on `main` with an empty initial commit. Configure Git's `user.name` and `user.email` first; existing files are not included in that commit. An existing repository is left unchanged.

**3. Ask your agent** in opencode or Codex: `use openpowers-grill for add-csv-export`

## 🔄 Workflow

| | Skill | What it does |
|---|---|---|
| 🔥 | `openpowers-grill` | interviews you with the method you pick and writes down your decisions |
| 📝 | `openpowers-propose` | drafts the specs, each requirement traced to a decision |
| 👀 | `openpowers-spec-review` | checks the specs against your decisions, with fresh eyes |
| 🛠️ | `openpowers-update-change` | applies your answers to the review |
| 🗺️ | `openpowers-plan` | writes a test-first plan that covers every requirement |
| 🧪 | `openpowers-apply` | builds it task by task and proves the tests pass |
| 📦 | `openpowers-archive` | merges the specs and archives the change |

💡 Start each step in a fresh session: everything it needs is already in the change's files.

## 🧩 Compatibility

✅ [opencode](https://opencode.ai) · ✅ [Codex CLI](https://github.com/openai/codex) · 🔜 more harnesses are on the way

Both load skills from `.agents/skills`, so one install serves both. If you also install the superpowers plugin, its skills show up twice; that is harmless.

> **Want to see it in action?** Build one feature yourself in the browser, gates and all: **[🎮 play the walkthrough →](https://likemetwice.github.io/openpowers/walkthrough.html)** or read the **[📖 guide →](https://likemetwice.github.io/openpowers/)**

---

<div align="center">
  If openpowers helps you, give it a ⭐
</div>
