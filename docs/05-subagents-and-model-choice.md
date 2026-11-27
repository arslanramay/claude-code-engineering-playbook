# Subagents and model choice

Claude Code can hand work to subagents: separate sessions that get a prompt, do the work and send back a summary. They help with parallel work and keep long tool output out of the main conversation. They also cost tokens, and every hand-off loses detail. These rules are how I keep that trade worth it.

## When to delegate

### Delegate independent or bulky work, not quick lookups

Use a subagent for independent work that can run in parallel, a side task that shouldn't block the main thread, or a job that means reading across many files. Do a handful of tool calls yourself.

**Why:** a subagent knows only what its prompt says, and you see only its summary. For a quick lookup, the brief and the review cost more than the work.

### Long documentation work runs in a background agent

New docs, rewrites and work-log entries go to a background agent. The main chat gets a short summary and the validator results.

**Why:** a long doc diff buries the analysis I actually want to read in the main conversation.

## Writing the brief

### Give every subagent a meaningful title

Format: `<Project> · <task or PR> · <outcome>`, for example `Billing · PR 3 · Add invoice repository`.

**Why:** someone scanning a list of sessions should know what each agent did without opening it. "general task" says nothing.

### Structure every prompt the same way

A brief is structured Markdown, never one dense paragraph. Sections, in this order (skip one only if it's empty):

1. **Goal:** the outcome in one or two sentences.
2. **Read first:** files and links, in reading order.
3. **Scope** and **out of scope**.
4. **Deliverables:** a numbered list, one item per commit or step.
5. **Hard rules:** for example git limits, privacy, no new documents.
6. **Definition of done:** a checklist with the commands to run.
7. **Report format:** what to return, including what was not verified.

**Why:** the brief is the agent's only context and also the audit trail. A reader should see exactly what was asked and how success is judged. A fixed order also makes a missing section obvious.

### Brief it like a peer

State what you have already ruled out, point at files rather than pasting them, and keep the scope narrow. Don't hand it your conclusion when you want an independent check.

**Why:** an agent given a hypothesis tends to confirm it. An agent given a vague goal does something nearby.

## Model choice

This is my current default, not a settled rule. I'm still measuring it, and my own words in a conversation always override it.

| Tier | Use it for |
| --- | --- |
| Most capable (Opus) | Coding, difficult analysis, architecture and trade-offs, ambiguous or high-stakes changes, the final check of delegated work |
| Middle (Sonnet) | Documentation and ticket writing, summaries, bounded edits or reviews of one area |
| Fastest (Haiku) | Mechanical work: lookups, link and SHA checks, counts, grep sweeps, template-driven bulk edits, running checkers |

### Split a job by stage

The small model gathers and verifies facts, the middle model writes from them, and the main model reviews.

**Why:** subagents that inherit the main model spend top-tier tokens on counting and searching that a smaller model does reliably.

### Set the model explicitly

Every subagent call names its model instead of inheriting one. Agent definitions in `.claude/agents/` can pin a model in their frontmatter, which also makes the model visible in the agent list.

**Why:** inherited choices are invisible, so you can't tell later which model did what.

### Escalate after two failures

If a cheaper model's output fails a check or needs rework twice, move that task to the next model up instead of retrying.

**Why:** a model that lacks the reasoning for a task will keep failing it. Each retry costs more than moving up a tier once.

### Record how delegated work went

After checking a subagent's work, note whether it was clean, needed rework, or failed.

**Why:** without a record, "the small model is good enough for docs" stays a feeling. A simple log lets you review the default with evidence.

## Copy-ready snippet

```markdown
## Subagents

- Every subagent gets a meaningful title: `<Project> · <task> · <outcome>`.
- Every subagent prompt is structured Markdown with these sections, in order: Goal, Read first, Scope and out of scope, Deliverables, Hard rules, Definition of done, Report format.
- Documentation updates and long doc writes run in a background agent; the main chat gets a short summary and the validator results.

## Model choice (default, not a rule)

- Most capable model for coding, analysis, architecture, high-stakes changes and the final check of delegated work.
- Middle model for documentation, summaries and bounded edits of one area.
- Fastest model for mechanical work: lookups, counts, grep sweeps, running checkers.
- Set `model` explicitly on every subagent call. If a cheaper model's output fails a check twice, escalate.
```
