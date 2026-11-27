#!/usr/bin/env bash
# PreToolUse hook (matcher: Bash). Guards git and rm commands in two tiers:
#   - Blocks outright: bulk staging (git add -A / . / -u, git commit -a), and rm -r on /, ~, a repo root or .git.
#   - Forces a permission prompt: force push, commits and pushes to protected branches, --no-verify, --amend,
#     reset --hard, clean -f, bulk discards, branch -D, stash drop/clear, git config writes, rm -r outside the repo.
#
# Why: these are the commands that lose work or publish it. CLAUDE.md allows some of them "when I ask",
# and a script can't reliably tell whether the user asked, so a prompt puts the user's yes at the moment of the action.
#
# Contract: exit 2 = block (stderr goes to Claude). JSON "ask" on stdout = the user approves at a prompt.
# The parser lives in git_safety.py beside this file, because quoting and heredocs are beyond a safe grep.
# Per-repo departures: <repo>/.claude/git-safety.conf (see the header of git_safety.py).
# Requires: python3. Without it the hook prints a warning and allows the command (fails open).
set -uo pipefail
if ! command -v python3 >/dev/null; then
  echo "git-safety hook inactive: python3 not found" >&2
  exit 1  # non-blocking: a missing interpreter must not stop every Bash call
fi
exec python3 "$(dirname "$0")/git_safety.py"
