# Every step can start in a fresh session

**Status**: accepted (amends 0012, amended by 0023)

Every step reads what it needs from `openspec/changes/<change>/`, not from the conversation: propose reads grill.md, spec-review reviews the change from its files alone (0023), update-change reads spec-review.md, plan reads the specs, apply reads plan.md, and archive reads the change. So each skill that hands off to another openpowers step ends by suggesting the user start that step in a fresh session, as grill already did (0012). Archive hands off to the user, so it suggests nothing.

Reason: a fresh session keeps the context small, which saves tokens and avoids compaction, where a long session can lose details the user decided.

This is a suggestion to the user, not an instruction that produces an artifact, so it has no format check (0017): the user may stay in one session.
