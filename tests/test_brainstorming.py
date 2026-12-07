import tempfile
import unittest
from pathlib import Path

from openpowers import brainstorming

# A trimmed superpowers brainstorming/SKILL.md: every text the generator replaces, plus filler.
SKILL = """\
---
name: brainstorming
description: "You MUST use this before any creative work."
---

Before you start implementing, you must, in order:

1. Lay out the approaches.
2. Write the design doc, short or full (see Size the Work).
3. Get their approval of that doc.
4. Invoke the superpowers:writing-plans skill.

Two things aren't implementing: a spike they said yes to (see Spike to
feel things out), and doing what they asked once they've opted out of
the questions.

**Spike to feel things out.** Agentic work is waterfall, but very, very
fast. A quick throwaway build is often the cheapest way to learn what
they want or whether something works. Offer one when it would help.
When they just want to spike, get out of the way. Spikes get no tests
or minimal ones, aren't bulletproof, and skip the plan, implementation,
and review process. Bring what the spike taught you back into the
conversation.

  Their approval covers the approach and the design: write
  the short design doc as approved and go on to the plan.

**Where it goes:** in a software repo,
`docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`, committed.
Otherwise, pick a sensible place and say where. Your human partner's
preferences override both.

<HARD-GATE>
Nothing gets built until your human partner approves the design doc.

Two exceptions. If they opted out of the questions, the skill is done
and the gate goes with it. A spike they said yes to may be built; it
stays labeled throwaway, and keeping what it produced is a new request
that comes back through this gate.

After the design doc is approved, the next step is the plan: invoke
superpowers:writing-plans and no other skill.
</HARD-GATE>

| Thought | Reality |
|---------|---------|
| "The spike works, I'll keep building on it" | Keeping it is a new request. Back through the gate. |
"""


def install_brainstorming(skills_dir, text=SKILL):
    """superpowers brainstorming installed as a skill, with one supporting file."""
    skill = skills_dir / "brainstorming"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(text)
    (skill / "builder-check-prompt.md").write_text("prompt\n")
    return skill


class Patch(unittest.TestCase):
    def test_renames_the_skill_and_limits_it_to_openpowers_grill(self):
        text = brainstorming.patch(SKILL)
        self.assertTrue(text.startswith("---\nname: openpowers-brainstorming\ndescription: "))
        self.assertIn("Use only when the openpowers-grill skill tells you to", text)
        self.assertNotIn("You MUST use this before any creative work", text)

    def test_never_hands_off_to_writing_plans(self):
        text = brainstorming.patch(SKILL)
        self.assertNotIn("writing-plans", text)
        self.assertNotIn("go on to the plan", text)
        self.assertIn("4. Return to the openpowers-grill skill.", text)
        self.assertIn("After the design doc is approved, return to the openpowers-grill skill", text)

    def test_design_doc_goes_to_the_change_uncommitted(self):
        text = brainstorming.patch(SKILL)
        self.assertNotIn("docs/superpowers/specs", text)
        self.assertNotIn("committed", text)
        self.assertIn("**Where it goes:** `openspec/changes/<change>/brainstorm.md`", text)
        self.assertIn("Do not commit it.", text)

    def test_nothing_is_built_before_the_spec(self):
        text = brainstorming.patch(SKILL)
        self.assertNotIn("opted out", text)
        self.assertNotIn("Spike to feel things out", text)
        self.assertNotIn("may be built", text)
        self.assertNotIn("The spike works", text)
        self.assertIn("**No spikes.**", text)
        self.assertIn("No exceptions: no spikes, and skipping the questions does not lift the gate.", text)
        self.assertIn("If they don't, say that openpowers needs\ntheir decisions before any spec", text)

    def test_keeps_the_rest_of_the_skill(self):
        text = brainstorming.patch(SKILL)
        self.assertIn("3. Get their approval of that doc.", text)
        self.assertIn("<HARD-GATE>\nNothing gets built until your human partner approves", text)

    def test_fails_when_a_replaced_text_is_missing(self):
        changed = SKILL.replace("go on to the plan.", "move on to the plan.")
        with self.assertRaisesRegex(brainstorming.BrainstormingError, "go on to the plan.*found 0"):
            brainstorming.patch(changed)

    def test_fails_when_a_replaced_text_repeats(self):
        doubled = SKILL + "4. Invoke the superpowers:writing-plans skill.\n"
        with self.assertRaisesRegex(brainstorming.BrainstormingError, "found 2"):
            brainstorming.patch(doubled)

    def test_fails_on_other_frontmatter(self):
        with self.assertRaisesRegex(brainstorming.BrainstormingError, "frontmatter"):
            brainstorming.patch(SKILL.replace("name: brainstorming", "name: other"))


class Generate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "project"
        self.home = Path(tmp.name) / "home"
        self.project.mkdir()
        self.source = install_brainstorming(self.home / ".agents/skills")
        self.target = self.project / ".agents/skills/openpowers-brainstorming"

    def test_copies_the_whole_skill_and_patches_skill_md(self):
        self.assertEqual(brainstorming.generate(self.project, self.home), self.target)
        self.assertEqual((self.target / "SKILL.md").read_text(), brainstorming.patch(SKILL))
        self.assertEqual((self.target / "builder-check-prompt.md").read_text(), "prompt\n")
        self.assertEqual((self.source / "SKILL.md").read_text(), SKILL)

    def test_replaces_an_older_copy(self):
        (self.target).mkdir(parents=True)
        (self.target / "stale.md").write_text("old\n")
        brainstorming.generate(self.project, self.home)
        self.assertFalse((self.target / "stale.md").exists())

    def test_failure_leaves_the_existing_copy(self):
        self.target.mkdir(parents=True)
        (self.target / "SKILL.md").write_text("previous\n")
        (self.source / "SKILL.md").write_text(SKILL.replace("committed.", "saved."))
        with self.assertRaises(brainstorming.BrainstormingError):
            brainstorming.generate(self.project, self.home)
        self.assertEqual((self.target / "SKILL.md").read_text(), "previous\n")


if __name__ == "__main__":
    unittest.main()
