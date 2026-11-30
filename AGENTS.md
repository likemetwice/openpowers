# AGENTS.md

1. Do not look at any other projects on this laptop to see how something was implemented.
2. If you have any doubts, ask me. Never make decisions on my behalf unless you are certain.
3. Communicate briefly and to the point: no filler, only what is needed to implement the project.
4. If you don't know something, check docs/adr and GLOSSARY.md first. If the information isn't there, ask me.
5. Write code in small chunks. After each chunk, prove it works: run the tests (`python3 -m unittest`) and run the feature for real, then show me the output.
6. Stop after each chunk for my review. Do not start the next one until I approve.
7. This is a public open-source project, not a pet project: code, docs and README must be of that quality. The README is for GitHub users only; development rules live here.
8. Every instruction openpowers gives an agent (a rule, a template, a prompt) must have a deterministic evidence check: a script verifies the agent actually did it, by format. Meaning can't be checked by a script; that the required structure is there, in every place it must be, can. No instruction ships without its check.
