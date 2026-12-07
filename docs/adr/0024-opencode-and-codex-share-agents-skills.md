# opencode and Codex are both supported and share .agents/skills

**Status**: accepted (supersedes 0016, amends 0009, 0015 and 0021, amended by 0025)

openpowers supports two harnesses: opencode and OpenAI Codex CLI. The flow, the skills and the gates are the same for both (0023 left nothing harness-specific in them). Both harnesses load skills from `.agents/skills` in the project and from `~/.agents/skills` globally, so neither `openpowers init` nor `install.sh` asks which harness the user has.

`openpowers init`:

- copies the openpowers skills to `<project>/.agents/skills`, next to the OpenSpec skills. It deletes `.opencode/skills/openpowers-*` left by earlier versions, so opencode does not show each skill twice. Nothing else in `.opencode/skills` is touched.
- runs `openspec init --tools agents --scope project --no-animation --no-copilot-cloud`. The `agents` tool writes the same skills to `.agents/skills` as `opencode` and `codex` do; only the marker `.agents/skills/.openspec-target` differs.
- accepts superpowers in either form: the superpowers skills in a skill directory, found by `brainstorming/SKILL.md`, or the opencode plugin in an `opencode.json`, which earlier versions installed. The spec-review gate reads `brainstorming/builder-check-prompt.md` from opencode's plugin cache first, then from the skill directories.

`install.sh` installs every dependency for any harness; the harness itself is the user's tool and is never installed:

| Dependency | Command |
|---|---|
| openspec | `npm install -g @fission-ai/openspec@latest` |
| grilling | `npx skills@latest add mattpocock/skills --skill grilling -a universal -g -y` |
| superpowers | `npx skills@latest add obra/superpowers -a universal -g -y` |

`-a universal` installs only to `~/.agents/skills`. The installer no longer edits `opencode.json`. A machine that already has the superpowers plugin in opencode passes the check and gets nothing new.

superpowers is installed as skills, not as a plugin:

- The superpowers plugin for opencode also injects the `using-superpowers` skill into every request, so the agent reaches for superpowers on its own. openpowers does not need that: its skills and gates name each superpowers skill they use. Without the plugin, opencode loses that injection and works like Codex.
- The Codex plugin marketplace (`openai/plugins`) carries an older copy of superpowers without `brainstorming/builder-check-prompt.md`, which the spec-review gate needs (0013). The Codex plugin of `obra/superpowers` itself declares no hooks, so it adds nothing beyond the skills, and Codex installs plugins only interactively (`/plugins`).

A user who also installs a superpowers plugin sees its skills twice; that is harmless.
