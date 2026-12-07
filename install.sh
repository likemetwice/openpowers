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

say() { printf '%s\n' "$*"; }
fail() { printf 'error: %s\n' "$*" >&2; exit 1; }

# The global dependencies still missing, one name per line, found the way `openpowers init` finds them.
# Optional ones (only the grilling grill method needs grilling, ADR-0025) are listed by `missing all`.
missing() {
  python3 -c '
import sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from openpowers import cli
home, none = Path.home(), Path(tempfile.mkdtemp())
if cli.shutil.which("openspec") is None:
    print("openspec")
if cli.find_superpowers(none, home) is None:
    print("superpowers")
if sys.argv[2] == "all" and cli.find_skill("grilling", none, home) is None:
    print("grilling")
' "$DIR" "${1:-required}" </dev/null
}

command_for() {
  case "$1" in
    openspec) say "npm install -g @fission-ai/openspec@latest" ;;
    grilling) say "npx skills@latest add mattpocock/skills --skill grilling -a universal -g -y (optional, for the grilling method)" ;;
    superpowers) say "npx skills@latest add obra/superpowers -a universal -g -y" ;;
  esac
}

install_one() {
  case "$1" in
    openspec) npm install -g @fission-ai/openspec@latest </dev/null ;;
    grilling) npx skills@latest add mattpocock/skills --skill grilling -a universal -g -y </dev/null ;;
    superpowers) npx skills@latest add obra/superpowers -a universal -g -y </dev/null ;;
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
  todo="$(missing all)"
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
          if install_one "$dep"; then
            say "ok: installed $dep"
          elif [ "$dep" = grilling ]; then
            say "note: installing grilling failed; it is optional, pick another grill method"
          else
            fail "installing $dep failed"
          fi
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
