# Claude Code Engineering Playbook: CLAUDE.md Rules, Hooks and Skills, with the Reason for Each

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

Claude Code best practices from daily use on real projects: the rules in my global `CLAUDE.md`, the hooks that enforce some of them, and reusable skills, each with the reason behind it. Most shared `CLAUDE.md` files are instructions with no explanation, so you can't tell which ones solve a problem you have. Every rule here comes with a **Why**. Take the rules whose reason matches a problem you've had, and skip the rest.

These are my preferences, built from my own projects. They're not universal truths, and they change as the tools change.

## Who it's for

- Engineers who use Claude Code (or a similar coding agent) every day and want it to behave more predictably.
- People writing their first global `CLAUDE.md` who want a starting point with reasons attached.
- Teams deciding which agent rules to standardise, and which to enforce with hooks instead of prose.

## Contents

| Doc | What it covers |
| --- | --- |
| [Verify before claiming](docs/01-verify-before-claiming.md) | Checking claims against the code, measured numbers, treating other agents' findings as leads, prompt injection |
| [Build only what was asked](docs/02-build-only-what-was-asked.md) | Reading before editing, no unrequested features, Always versus Default rules |
| [Git and commit discipline](docs/03-git-and-commits.md) | When to commit, explicit staging, no history rewriting, Conventional Commits, no AI attribution, GitHub links |
| [Working on a shared machine](docs/04-shared-machine.md) | Ports, dev servers, databases, containers, backups, credential deny rules |
| [Subagents and model choice](docs/05-subagents-and-model-choice.md) | When to delegate, how to brief a subagent, which model tier for which job |
| [Documentation standards](docs/06-documentation.md) | Accurate, present-tense docs; shape; links and anchors; asking before new files |
| [Code comments](docs/07-code-comments.md) | Comments that explain why, and nothing that goes stale |
| [LLM-app and testing standards](docs/08-llm-apps-and-testing.md) | Path-scoped stack rules for LLM apps and tests |

| Example | What it is |
| --- | --- |
| [examples/CLAUDE.md](examples/CLAUDE.md) | A copy-ready global `CLAUDE.md` with placeholders for your own details |
| [examples/hooks/block-ai-attribution.sh](examples/hooks/block-ai-attribution.sh) | A `PreToolUse` hook that blocks AI attribution in commits and PRs |
| [examples/hooks/git-safety.sh](examples/hooks/git-safety.sh) | A `PreToolUse` hook that guards destructive git and `rm` commands |
| [Example skills](examples/skills/commit-pr/SKILL.md) | Three skills: [commit-pr](examples/skills/commit-pr/SKILL.md), [doc-review](examples/skills/doc-review/SKILL.md) and [dead-links](examples/skills/dead-links/SKILL.md) |

## How to structure CLAUDE.md, rules, hooks and skills

| Layer | Lives in | Loads | Holds |
| --- | --- | --- | --- |
| Enforcement | `~/.claude/hooks/`, `~/.claude/settings.json` | Always, at no context cost | Anything a script can check: attribution, destructive git commands, credential paths |
| Global rules | `~/.claude/CLAUDE.md` | Every session | Behaviour that holds in every project |
| Stack rules | `~/.claude/rules/*.md` with `paths:` frontmatter | Only when Claude touches a matching file | React, Node, Python, testing, docs, LLM apps |
| Skills | `~/.claude/skills/<name>/SKILL.md` | The description always, the body when invoked | Repeatable procedures: commit, doc review, link checks |
| Project | Each repo's `CLAUDE.md` | That project | Commands, domain facts, and an "Overrides of global standards" section |

Three habits keep the layers from fighting:

1. **Preferences that differ between projects never go in the global file.** Push rules, branch names and doc conventions belong to the project. Claude Code loads every instruction file together, so a direct contradiction between two of them can go either way.
2. **Every stack rule is labelled Always or Default.** A Default gives way to a project's established choice without an explicit override.
3. **A project lists its departures** in an "Overrides of global standards" section of its own `CLAUDE.md`.

Before adding a rule, I ask:

- Does it hold in **every** project? If not, it belongs in a project's `CLAUDE.md`.
- Can a tool check it? Then it belongs in a lint config or a hook.
- Is it about one stack? Then it goes in that stack's rules file.

## How to use these rules in your own setup

1. **Pick rules, not the whole file.** Read a doc, and copy the rules whose "Why" matches a problem you've had. Each doc ends with a copy-ready snippet.
2. **Paste them into your own `CLAUDE.md`.** `~/.claude/CLAUDE.md` applies to every project; a repo's `CLAUDE.md` applies to that repo only.
3. **Or start from the example.** Copy [examples/CLAUDE.md](examples/CLAUDE.md) to `~/.claude/CLAUDE.md`, fill in the placeholders, and delete what you don't want.
4. **Keep it short.** In my experience, the longer the file, the less reliably each rule is followed. Move stack-specific rules into path-scoped files under `~/.claude/rules/`.
5. **Enforce what you can.** If a rule keeps getting broken and a script can check it, turn it into a hook.

### Installing the example hooks

Copy the scripts and make them executable:

```bash
mkdir -p ~/.claude/hooks
cp examples/hooks/*.sh examples/hooks/*.py ~/.claude/hooks/
chmod +x ~/.claude/hooks/*.sh ~/.claude/hooks/*.py
```

Then register them in `~/.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          { "type": "command", "command": "$HOME/.claude/hooks/block-ai-attribution.sh" },
          { "type": "command", "command": "$HOME/.claude/hooks/git-safety.sh" }
        ]
      }
    ]
  }
}
```

| Hook | Needs | Without it |
| --- | --- | --- |
| `block-ai-attribution.sh` | `jq` | Allows everything |
| `git-safety.sh` | `python3` | Prints a warning and allows everything |

Both read the command Claude is about to run. Exit code 2 blocks the command and shows Claude the reason. `git-safety.sh` can also return an "ask" decision, which forces a permission prompt so you approve the action yourself. Each script's header explains what it checks.

### Installing the example skills

Copy a skill folder into `~/.claude/skills/`:

```bash
mkdir -p ~/.claude/skills
cp -R examples/skills/dead-links ~/.claude/skills/
```

Start a new session and the skill is available as `/dead-links`. `commit-pr` sets `disable-model-invocation: true`, so it runs only when you type `/commit-pr`, never on Claude's own initiative.

## The principles in short

- **Verify, then claim.** Read the code before describing it, report measured numbers, and say what wasn't checked.
- **Build only what was asked.** Small diffs, no unrequested abstractions, ask when ambiguity changes the outcome.
- **Nothing irreversible without me.** No commits, pushes, force pushes, history rewrites or database wipes until I ask.
- **Stay in your lane.** One project's session never touches another project's processes, data or files.
- **Brief subagents like peers.** A structured prompt, an explicit model, and a check of what comes back.
- **Docs describe the present.** One home per fact, no invented links, numbers from validators.
- **Comments explain why.** Never what, and never a number that will drift.
- **Enforce what a script can check.** Prose rules get forgotten; hooks don't.

## FAQ

### What should go in a global CLAUDE.md?

Only behaviour that holds in every project. Preferences that differ between projects belong in that repo's `CLAUDE.md`, and stack-specific rules go in path-scoped files under `~/.claude/rules/`. See [how the layers fit together](#how-to-structure-claudemd-rules-hooks-and-skills).

### When should a rule be a hook instead of a line in CLAUDE.md?

When a script can check it. Prose rules get forgotten; a `PreToolUse` hook runs every time at no context cost. See [Installing the example hooks](#installing-the-example-hooks).

### How long should a CLAUDE.md file be?

As short as you can make it. In my experience, the longer the file, the less reliably each rule is followed. Move stack-specific rules into path-scoped files under `~/.claude/rules/`.

## Contributing

Suggestions are welcome, especially rules with a clear reason behind them. Read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## Related repositories

- [AI Engineering Toolkit](https://github.com/arslanramay/ai-engineering-toolkit) — the wider list of tools for agents, MCP, RAG, local models and evaluation.
- [Awesome AWS AI Engineering](https://github.com/arslanramay/awesome-aws-ai-engineering) — the same kind of list for AWS: Bedrock, AgentCore, Strands, SageMaker and CDK.
- [Awesome GCP AI Engineering](https://github.com/arslanramay/awesome-gcp-ai-engineering) — the same kind of list for Google Cloud: ADK, A2A, Gemini, Vertex AI and Cloud Run.
- [Awesome TypeScript AI Agents](https://github.com/arslanramay/awesome-typescript-ai-agents) — the same kind of list for agents built in TypeScript and Node.js.
- [Production AI Backend](https://github.com/arslanramay/production-ai-backend) — a tested FastAPI reference service for putting an LLM behind an API: API keys, rate limits, idempotency, retries, streaming and evals.
- [AI Agent Frameworks Compared](https://github.com/arslanramay/ai-agent-frameworks-compared) — one research-assistant agent built eight ways, with measured results and a decision guide.
- [RAG Pipeline Cookbook](https://github.com/arslanramay/rag-pipeline-cookbook) — a RAG pipeline built from scratch in plain Python, from chunking to retrieval evals.
- [MCP Server Cookbook](https://github.com/arslanramay/mcp-server-cookbook) — runnable lessons for building, securing, testing and deploying MCP servers in Python and TypeScript.
- [LLM Evals and Guardrails Guide](https://github.com/arslanramay/llm-evals-and-guardrails-guide) — tested Python code for evals on LLM apps, RAG and agents, and guardrails against prompt injection.

## License

[MIT](LICENSE).
