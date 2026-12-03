#!/usr/bin/env bash
# Install openpowers and its dependencies (ADR-0021).
#   curl -fsSL https://raw.githubusercontent.com/likemetwice/openpowers/main/install.sh | bash
#   ... | bash -s -- --yes      install missing dependencies without asking
#
# Under `curl | bash` this script arrives on stdin, so it only defines functions until the last line
# calls main: bash has read all of it before anything runs. Child commands get </dev/null.
set -euo pipefail

REPO="${OPENPOWERS_REPO:-https://github.com/likemetwice/openpowers.git}"
DIR="${OPENPOWERS_HOME:-$HOME/.openpowers}"
BIN="${OPENPOWERS_BIN:-$HOME/.local/bin}"
CONFIG="$HOME/.config/opencode/opencode.json"
SUPERPOWERS="superpowers@git+https://github.com/obra/superpowers.git"

say() { printf '%s\n' "$*"; }
fail() { printf 'error: %s\n' "$*" >&2; exit 1; }

# The global dependencies still missing, one name per line, found the way `openpowers init` finds them.
missing() {
  python3 -c '
import sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from openpowers import cli
home, none = Path.home(), Path(tempfile.mkdtemp())
if cli.shutil.which("openspec") is None:
    print("openspec")
if cli.find_skill("grilling", none, home) is None:
    print("grilling")
if cli.find_superpowers(none, home) is None:
    print("superpowers")
' "$DIR" </dev/null
}

command_for() {
  case "$1" in
    openspec) say "npm install -g @fission-ai/openspec@latest" ;;
    grilling) say "npx skills@latest add mattpocock/skills --skill grilling -a opencode -g -y" ;;
    superpowers) say "add \"$SUPERPOWERS\" to the plugin list in $CONFIG" ;;
  esac
}

# Add superpowers to the global opencode config, keeping every other key.
add_superpowers() {
  python3 -c '
import json, re, shutil, subprocess, sys
from pathlib import Path
config, spec = Path(sys.argv[1]), sys.argv[2]
data = json.loads(config.read_text()) if config.is_file() else {}
if not isinstance(data, dict):
    sys.exit(f"error: {config} is not a JSON object")
key = next((k for k in ("plugins", "plugin") if k in data), None)
if key is None:
    key = "plugins"
    if shutil.which("opencode"):
        version = subprocess.run(["opencode", "--version"], capture_output=True, text=True).stdout
        if re.search(r"\b1\.\d", version):
            key = "plugin"
if not isinstance(data.get(key, []), list):
    sys.exit(f"error: {key!r} in {config} is not a list")
data[key] = data.get(key, []) + [spec]
config.parent.mkdir(parents=True, exist_ok=True)
config.write_text(json.dumps(data, indent=2) + "\n")
' "$CONFIG" "$SUPERPOWERS" </dev/null
}

install_one() {
  case "$1" in
    openspec) npm install -g @fission-ai/openspec@latest </dev/null ;;
    grilling) npx skills@latest add mattpocock/skills --skill grilling -a opencode -g -y </dev/null ;;
    superpowers) add_superpowers ;;
  esac
}

main() {
  local yes=0 arg tool todo dep answer
  for arg in "$@"; do
    case "$arg" in
      -y|--yes) yes=1 ;;
      *) echo "error: unknown option $arg" >&2; exit 2 ;;
    esac
  done

  # 1. System tools: named, never installed.
  for tool in git python3 npm; do
    if ! command -v "$tool" >/dev/null 2>&1; then
      case "$tool" in
        git) fail "git not found; install it from https://git-scm.com" ;;
        python3) fail "python3 not found; install Python 3 from https://www.python.org" ;;
        npm) fail "npm not found; install Node.js from https://nodejs.org" ;;
      esac
    fi
  done

  # 2. openpowers itself.
  if [ -d "$DIR/.git" ]; then
    git -C "$DIR" pull --ff-only --quiet </dev/null || fail "git pull in $DIR failed"
    say "ok: openpowers updated in $DIR"
  else
    git clone --quiet "$REPO" "$DIR" </dev/null || fail "git clone $REPO failed"
    say "ok: openpowers cloned to $DIR"
  fi
  mkdir -p "$BIN"
  ln -sf "$DIR/bin/openpowers" "$BIN/openpowers"
  say "ok: linked $BIN/openpowers"
  case ":$PATH:" in
    *":$BIN:"*) ;;
    *) say "note: $BIN is not on PATH; add this line to your shell profile:"
       say "  export PATH=\"$BIN:\$PATH\"" ;;
  esac

  # 3. Missing dependencies: list, ask once, install.
  todo="$(missing)"
  if [ -n "$todo" ]; then
    say "Missing dependencies:"
    for dep in $todo; do say "  $dep: $(command_for "$dep")"; done
    answer=n
    if [ "$yes" = 1 ]; then
      answer=y
    elif { exec 3</dev/tty; } 2>/dev/null; then
      printf 'Install them? [Y/n] ' >/dev/tty
      read -r answer <&3 || answer=n
      exec 3<&-
      answer="${answer:-y}"
    else
      say "No terminal to ask; run the commands above, or rerun with: bash -s -- --yes"
    fi
    case "$answer" in
      y|Y|yes|YES)
        for dep in $todo; do
          install_one "$dep" || fail "installing $dep failed"
          say "ok: installed $dep"
        done ;;
      *) say "Nothing installed." ;;
    esac
  fi

  # 4. The same checks as `openpowers init`.
  if [ -n "$(missing)" ]; then
    fail "some dependencies are still missing; see above"
  fi
  say "ok: openpowers is ready"
  say "next: cd <your project> && openpowers init"
}

main "$@"
