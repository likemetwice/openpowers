# Every agent instruction has a deterministic format check

**Status**: accepted

Whenever openpowers asks an agent to do something through an instruction (a schema instruction, an artifact template, a role prompt), it also ships a script check that the agent did it, by format: the required lines, sections and IDs exist in every place they must. A script cannot judge meaning, but it can prove the structure was produced everywhere it was asked for. An instruction without its check is not added. Example: the Traces rule in the `specs` instruction (0011) is enforced by the traceability check (0013), which runs as part of the step's evidence gate (0007).
