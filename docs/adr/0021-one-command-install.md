# openpowers installs with one command

**Status**: accepted (amends 0009 and 0015, amended by 0024 and 0025)

openpowers is a framework for opencode, and opencode is the user's tool: openpowers assumes it is installed and never installs it. Everything else is installed by one command:

```bash
curl -fsSL https://raw.githubusercontent.com/likemetwice/openpowers/main/install.sh | bash
```

`install.sh` in the repo root does this, in order:

1. It checks `git`, `python3` and `npm`. If one is missing it names it with a link and stops, changing nothing. It never installs system tools.
2. It clones the repo to `~/.openpowers`, or runs `git pull` there if the clone exists, and links `~/.local/bin/openpowers` to `~/.openpowers/bin/openpowers` (0015). If `~/.local/bin` is not on `PATH`, it prints the line to add to the shell profile.
3. It lists the missing dependencies with the exact command for each, asks once (`Install them? [Y/n]`, read from `/dev/tty`, so it works under `curl | bash`), and on yes runs:
   - openspec: `npm install -g @fission-ai/openspec@latest`
   - grilling: `npx skills@latest add mattpocock/skills --skill grilling -a opencode -g -y`, which installs it to `~/.agents/skills`, where opencode and `openpowers init` find it
   - superpowers: adds `superpowers@git+https://github.com/obra/superpowers.git` to the plugin list in the global `~/.config/opencode/opencode.json`. It keeps every other key and creates the file if needed. The list key follows the file (`plugins` or `plugin`). In a new file it is `plugins` (opencode 2.0.4 and later), or `plugin` if `opencode --version` reports 1.x.

   On no, it installs nothing and the commands stay printed. `--yes` (`curl … | bash -s -- --yes`) skips the question.
4. It runs the same checks as `openpowers init` and prints the next step: `cd <project> && openpowers init`.

Under `curl | bash` the script itself arrives on stdin, so it only defines functions until its last line calls `main`, and child commands run with `</dev/null`; otherwise `npx` would read the rest of the script and the install would stop silently.

The installer is idempotent: running it again updates openpowers and installs only what is still missing. Dependencies are global, so they are installed once per machine.

`openpowers init` stays check-only (0009): in a project it never installs anything, and when a check fails it points to `install.sh`. Updating means running the install command again.
