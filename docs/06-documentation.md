# Documentation standards

Agents write a lot of documentation, and most of it drifts: counts that were true once, links to files that moved, a "recent changes" section nobody updates. These rules aim for docs that stay true and are quick to read.

> [!NOTE]
> Heading icons, header blocks, frontmatter, time estimates and file naming are per-project conventions. Each project's `CLAUDE.md` sets them. The rules below are the ones every project shares.

## Accuracy

### Verify every claim against the code

Cite `path:line` from the committed revision, using full repository-relative paths. Mark what is planned versus implemented, and what is inferred.

**Why:** a doc that describes code wrongly is worse than no doc, because people act on it.

### Label snippets honestly

A copied snippet names its source path. An invented example is labelled as illustrative.

**Why:** readers assume a snippet is real code they can search for.

### Don't restate numbers that drift

Counts of tests, endpoints or files stay out of a doc unless that doc is where the number is measured. Use a range, or link to the source.

**Why:** a count is right on the day it's written and wrong a week later, and nobody notices.

### A wrong doc is a doc bug

If a doc describes correct code wrongly, fix the doc in place.

**Why:** only running code has bugs. "The docs say X" is never a reason to change working code.

## Shape

### No walls of prose

- Enumerations become bullets.
- Parallel items become tables.
- Sequences become numbered steps.
- A buried rule becomes a callout.

**Why:** people scan docs. A rule hidden in the middle of a paragraph gets missed.

### Lead with the artifact

Show the log line, command or error first, then explain it.

**Why:** readers usually arrive holding that exact text and want to match it.

### Give every related link a reason

`- [Title](link) — why you'd go there`.

**Why:** a bare list of links makes the reader open each one to find out.

### Open unfamiliar topics with a short vocabulary

A guide to a new technology starts by defining its new terms in plain words.

**Why:** the reader can't follow the steps if they're still decoding the words.

## Maintenance

### Documents describe the present

No changelog sections, "updated on" notes or history narratives inside a doc. Git is the history.

**Why:** history inside a doc grows forever and pushes the current facts down.

### One home per fact

State a fact in one place and link to it elsewhere. When correcting a fact, search the repository and fix every copy.

**Why:** a fact written in three places is eventually three different facts.

### Never invent a link target

Use relative links within a repository, count `../` from the file that holds the link, and check that anchors resolve. The [dead-links skill](../examples/skills/dead-links/SKILL.md) does this.

**Why:** an agent will write a plausible link to a file that doesn't exist.

### Use plain single-codepoint emoji in headings

If headings carry icons at all, avoid emoji that include a variation selector (such as the warning sign).

**Why:** the invisible variation selector ends up in GitHub's heading anchor, so links to that heading quietly break.

### Run the repo's validators and report the numbers

Run the repository's own doc checkers before committing, and report what they print.

**Why:** "links look fine" is a claim. "0 broken of N links", printed by a checker, is a measurement.

### Ask before creating a new doc file

Updating an existing doc is fine. A new file needs a short proposal first: its purpose, three or four candidate names, the folder and why, and whether an existing doc could take the content instead.

**Why:** agents create files freely, and a docs folder fills up with near-duplicates. Most new content belongs in a doc that already exists.

## Diagrams

Pick the type that fits: numbered or ASCII step flows for sequences, tables for comparisons. In Mermaid, quote every node label, use `<br/>` for line breaks, never put `|` inside an edge label, and validate by rendering.

**Why:** those are the Mermaid mistakes that break rendering on GitHub, and they look fine as source.

## Copy-ready snippet

```markdown
## Documentation

- Documents describe the present. Git is the history: no changelog sections or "updated on" notes inside a doc.
- No walls of prose: enumerations become bullets, parallel items become tables, sequences become numbered steps, a buried rule becomes a callout.
- One home per fact; elsewhere, link to it. When correcting a fact, fix every document that repeats it.
- Never invent a link target. Use relative links within a repo, and check that anchors resolve.
- Run the repo's own validators before committing docs, and report the numbers they print.
- Never create a new documentation file without asking. Updating existing ones is fine.
```
