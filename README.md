# openpowers ⚡

**100% of your requirements written down. 100% of them built.**

openpowers connects [OpenSpec](https://github.com/Fission-AI/OpenSpec) and [superpowers](https://github.com/obra/superpowers) into one flow. 📐 OpenSpec decides **what** to build, 🦸 superpowers decides **how**. Both run untouched.

🚦 Every step gets deterministic gates and evidence, so your agent can't make things up, decide for you or skip a requirement.

📖 **[Guide](https://likemetwice.github.io/openpowers/)** · 🎮 **[Interactive walkthrough](https://likemetwice.github.io/openpowers/walkthrough.html)**

## 📦 Install

```bash
curl -fsSL https://raw.githubusercontent.com/likemetwice/openpowers/main/install.sh | bash
```

Then, in your project: `openpowers init`

## 🧩 Compatibility

✅ [opencode](https://opencode.ai) · 🔜 more harnesses are on the way

## 🔄 Workflow

Ask your agent to use each skill in turn, like `use openpowers-grill for add-csv-export`.

| | Skill | What it does |
|---|---|---|
| 🔥 | `openpowers-grill` | interviews you and writes down your decisions |
| 📝 | `openpowers-propose` | drafts the specs, each requirement traced to a decision |
| 👀 | `openpowers-spec-review` | a fresh reviewer checks the specs against your decisions |
| 🛠️ | `openpowers-update-change` | applies your answers to the review |
| 🗺️ | `openpowers-plan` | writes a test-first plan that covers every requirement |
| 🧪 | `openpowers-apply` | builds it task by task and proves the tests pass |
| 📦 | `openpowers-archive` | merges the specs and archives the change |
