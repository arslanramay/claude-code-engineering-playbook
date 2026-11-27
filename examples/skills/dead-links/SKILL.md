---
name: dead-links
description: Find broken relative links and heading anchors in Markdown files, using the repository's own link checker when it has one and a bundled GitHub-slug-aware checker otherwise. Use when asked to find, check or fix broken or dead links or anchors in docs, or after renaming or moving Markdown files or headings.
argument-hint: "[file or folder]"
allowed-tools: Bash(${CLAUDE_SKILL_DIR}/scripts/check_links.py *)
---

# Find broken links and anchors

## 1. Prefer the repository's own checker

Look for `check-*links*.sh`, `check-anchors.sh`, `scripts/*link*`, a `package.json` script such as `docs:links`, or a `lychee` / `markdown-link-check` config. If one exists, run it and use its numbers: it knows the repo's exclusions. Project rules in `CLAUDE.md` / `AGENTS.md` say which checkers must print zero.

## 2. Otherwise run the bundled checker

```bash
${CLAUDE_SKILL_DIR}/scripts/check_links.py --root <repo root> $ARGUMENTS
```

- Paths default to `.`. Output is `file:line: target (reason)`, then a summary line. Exit 1 means something is broken.
- **Checks:** inline links and images, reference definitions, relative and root-relative targets, and `#anchors` into Markdown files.
- **Anchors follow GitHub's slugger:** lowercase, punctuation and symbols dropped, `-1`, `-2` for duplicate headings, plus explicit `<a id>` / `<a name>` anchors.
  - A heading icon with a variation selector (⚠️, 🛠️) keeps an invisible `U+FE0F` in its anchor, so `#-warn` will not match it. Report that as the cause; don't strip the icon.
- **Skips:** external URLs, fenced code, inline code, HTML comments. Fences are parsed the CommonMark way, so a badly nested fence can hide a heading, exactly as it does on GitHub.
- **Not handled:** setext (underlined) headings and raw HTML `href`. Say so if the repo uses them.

## 3. Propose a fix for each break

- **Moved or renamed file:** `git log --oneline --name-status -M --diff-filter=R -- '*<old name>*'` finds where it went.
- **Wrong anchor:** read the target's headings and give the exact slug.
- **Template placeholder** such as `(<url>)`: list it separately as intentional; don't count it as a break.

## 4. Report, then ask

- Give the count (`N broken of M links`) and a table: source `file:line`, target, reason, proposed fix.
- Fix only after the user agrees.
- Re-run the checker afterwards and report the new count; the goal is 0.
