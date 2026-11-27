#!/usr/bin/env bash
# PreToolUse hook (matcher: Bash). Blocks AI-attribution text in commits, tags, PRs and releases:
# co-author trailers that credit an AI tool, and "Generated with ..." footers.
#
# Why: tools add these lines by default, and a rule written only in CLAUDE.md gets broken anyway.
# A hook checks every command, every time.
#
# Contract:
#   - Reads the hook JSON on stdin and inspects .tool_input.command.
#   - Exit 2 blocks the tool call; stderr is shown to Claude as the reason. Any other exit allows it.
#   - Writes nothing to stdout.
# Also reads message files passed with -F, --file, --body-file or --notes-file.
# Requires: jq. Without jq the hook allows everything (fails open).
set -uo pipefail

command -v jq >/dev/null || exit 0

input="$(cat)"
cmd="$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null || true)"
[ -z "$cmd" ] && exit 0

# Only inspect commands that write commit messages, tag messages, PR bodies or release notes.
# `git -C <dir>` and `git -c <key=value>` may sit between `git` and the subcommand.
if ! printf '%s' "$cmd" | grep -Eq 'git([[:space:]]+-[Cc][[:space:]]+[^[:space:]]+)*[[:space:]]+(commit|tag|notes|merge)|gh[[:space:]]+(pr|release|issue)[[:space:]]+(create|edit|comment)'; then
  exit 0
fi

text="$cmd"
files="$(printf '%s' "$cmd" | grep -oE '(-F|--file|--body-file|--notes-file)[ =]+[^ ;&|]+' \
  | sed -E 's/^(-F|--file|--body-file|--notes-file)[ =]+//' | tr -d "\"'")"
while IFS= read -r f; do
  f="${f/#\~/$HOME}"
  if [ -n "$f" ] && [ -f "$f" ]; then text="$text
$(cat "$f")"; fi
done <<< "$files"

# Case-insensitive. "Anthropic" also matches the vendor's noreply address in a trailer.
pattern='Co-Authored-By:.*(Claude|Anthropic|OpenAI|Codex|Copilot|Gemini)|Generated with \[?Claude|🤖 Generated with|Generated (by|with) (AI|ChatGPT|Codex|Copilot|Gemini)'
if printf '%s' "$text" | grep -Eiq "$pattern"; then
  echo "Blocked by the block-ai-attribution hook: this command adds AI attribution (a co-author trailer or a 'Generated with ...' line)." >&2
  echo "Remove that line and run the command again." >&2
  exit 2
fi
exit 0
