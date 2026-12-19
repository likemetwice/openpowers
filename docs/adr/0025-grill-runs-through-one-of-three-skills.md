# Grill runs through one of three skills and always ends in grill.md

**Status**: superseded by 0030 (amended 0011, 0012, 0021 and 0024)

Users already have a habit for thinking an idea through: some use `grilling`, some superpowers `brainstorming`, some openspec `explore`. The grill step lets them keep it. Whatever skill runs the interview, the step ends in the same `grill.md`, so every later step stays unchanged. `grill.md` is the only place where the user states what they want; the skill only helps them test it.

**The choice.** The list is fixed to three methods, so the path from each one to `grill.md` is known and checked:

| Method | Skill the agent uses | What it leaves |
|---|---|---|
| `grilling` | `grilling` | the conversation |
| `brainstorming` | `openpowers-brainstorming` (generated, below) | `openspec/changes/<change>/brainstorm.md` |
| `explore` | `openspec-explore` | the conversation |

The `openpowers-grill` skill first asks the user which method to use. It asks with the harness's choice tool when there is one (opencode `question`, Codex `request_user_input`), otherwise as a plain question listing the three. It then runs `openpowers grill --change <change> --pre --method <method>`, which fails, with the install command, if that method's skill is not installed. During `explore` the agent captures nothing into change artifacts: `grill.md` is the only output of the step.

**`openpowers-brainstorming`.** `brainstorming` ends by committing a design doc to `docs/superpowers/specs/` and invoking `writing-plans`, and it allows building a spike before the design is approved. In openpowers that would be a second source of requirements outside the change, and a plan or code before any spec. So `openpowers init` generates `.agents/skills/openpowers-brainstorming/` from the installed `brainstorming` skill, the way it generates the schema (0011): it copies the whole skill directory and makes exact text replacements in `SKILL.md`:

1. frontmatter `name: brainstorming` becomes `name: openpowers-brainstorming`, and the description says to use it only when `openpowers-grill` asks for it, so it never triggers on ordinary work;
2. the design doc goes to `openspec/changes/<change>/brainstorm.md` and is not committed;
3. the three places that hand off to the plan (the last of the ordered steps, "go on to the plan" after a short design approved in the first message, and the end of the hard gate) say to return to `openpowers-grill` instead;
4. the two exceptions that allow building during the interview are removed: a spike the user agreed to, and doing what they asked once they opt out of the questions. Their text in the steps, the spike paragraph, the hard gate and the red-flag table says that nothing is built before the spec; a mockup in the visual companion replaces the spike, and a user who skips the questions is sent back to `openpowers-grill`.

If any replaced text is not found, init fails and names it: superpowers changed, and the generator must be updated. The original `brainstorming` stays untouched and keeps working outside openpowers. Upstream changes arrive by re-running init.

**One format.** The `grill` template gets a first section `## Method` with exactly one line: `grilling`, `brainstorming` or `explore`. The agent always writes `grill.md` itself; a script cannot turn free prose into decisions. For `brainstorming`, every `D<n>`, `X<n>` and `C<n>` entry ends with `(source: "<quote>")`, a verbatim quote from `brainstorm.md`.

`openpowers grill --post` checks, in addition to the existing format check (0012):

- `## Method` holds one of the three methods and matches the `--method` recorded by `--pre`;
- for `brainstorming`: `brainstorm.md` exists, every entry has a source quote, and every quote occurs in `brainstorm.md` (whitespace runs compared as one space).

So the agent may reword what the design doc says, but cannot add a decision the doc does not contain. Entries added later by update-change cite a review item (`(F<n>)` or `(Q<n>)`), not a source quote.

**Human approval.** `brainstorming` already requires the user to approve the design doc. For `grilling` and `explore` the user confirms in the conversation that the agent understood them; no script checks that confirmation.

**Install.** `grilling` stops being a required dependency: `install.sh` and `openpowers init` list it as optional. `brainstorming` and `openspec-explore` come with superpowers and openspec, which stay required.

Reason: the interview method is a matter of habit, but the spec pipeline needs one format. A fixed list keeps every path to `grill.md` known and checked. A generated copy is used instead of instructions around the original skill, because the original's hard gate tells the agent to invoke `writing-plans`, and an instruction from another skill does not reliably override it.

Accepted risks: the generator depends on exact text in superpowers' `brainstorming`, so an upstream rewrite fails init until the generator is updated; the quote check proves that each entry comes from the design doc, not that the doc's every decision made it into `grill.md`.
