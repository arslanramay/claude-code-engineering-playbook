# Git and commit discipline

Git is where an agent's mistakes become permanent. A pushed commit message can't be fixed, a force push can erase someone's work, and `git add -A` can commit a `.env` file. These rules keep the agent away from the irreversible parts unless I'm in the loop.

> [!IMPORTANT]
> Rules written in `CLAUDE.md` get forgotten under pressure. The ones a script can check are also enforced by hooks: see [examples/hooks/](../examples/hooks/).

## When to commit

### Never commit or push until I ask

"Go ahead" with the work is not "commit". A project's own `CLAUDE.md` may opt in; documentation-only repositories usually do.

**Why:** I review the diff before it becomes history. Committing is also the point where a change becomes visible to others and harder to undo.

### Never commit to or push a production branch unless asked in that message

Permission given earlier in the session doesn't carry over.

**Why:** "yes, push to main" for one hotfix is not a standing permission. Production branches usually deploy.

## Staging and history

### Stage explicit paths

Never `git add -A`, `git add .` or `git commit -a`.

**Why:** bulk staging is how scratch files, local config and secrets end up in a commit. Naming each path forces a look at what is going in.

### No history rewriting or check-skipping unless asked

Never `--no-verify`, `--amend`, force-push, `reset --hard`, or a change to git config, unless I ask.

**Why:** each one either destroys work or skips a check that exists for a reason. If a pre-commit hook fails, fix the cause and make a new commit.

### Take a safety tag before a risky change

Before a large or risky change, create an annotated tag such as `backup-<branch>-pre-<topic>-<date>` and push it.

**Why:** a tag on the remote is a restore point that survives a broken local clone. It costs one command.

### Never commit secrets or data

No secrets, `.env` files, database dumps or exports. Only an `.env.example` with placeholders.

**Why:** once pushed, a secret has to be rotated, not just deleted. Git history keeps it.

## Messages and pull requests

### Conventional Commits

`type(scope): imperative summary`, at most 72 characters before any ticket or phase suffix, no trailing period. The body explains why, then lists the changes. A title names its ticket when it has one: `feat(PROJ-123): add photo requests`.

**Why:** the summary is what shows up in `git log --oneline` and release notes. The "why" is the one thing the diff can't tell a future reader.

### Separate deliverables get separate commits

Code, tests and docs go in separate commits when they are separate deliverables.

**Why:** each can be reviewed, reverted or cherry-picked on its own.

### No hard-wrapped lines in PR descriptions

Each paragraph and bullet sits on one line.

**Why:** GitHub renders every newline in a PR body as a line break, so a body wrapped at 72 characters looks broken.

### No AI attribution

Never add a co-author trailer, a "generated with" footer, or any AI or vendor credit to a commit, PR, release note, document or code comment.

**Why:** this is a personal preference: I'm the author and I'm accountable for what I commit. Tools add these lines by default, so the rule is enforced by a hook rather than left to memory.

### Reference GitHub objects as links

In chat and reports, a PR, commit, file or branch is a markdown link with a clean label, for example `[#115](<pr url>)`, or a short SHA as the label of a full-SHA link. Inside a GitHub body, a bare `#N` is fine for the same repository. When two or more PRs are involved, give the merge order and why.

**Why:** a bare `#123` or short SHA in chat can't be clicked, and a short SHA can become ambiguous. The merge order is the thing most often missing when several PRs land together.

## Worktrees and pushes

### Push with an explicit refspec

Use `git push -u origin HEAD:refs/heads/<branch>`.

**Why:** a worktree created with `git worktree add -b X origin/dev` tracks `origin/dev`. A bare `git push` from it pushes straight to `dev`.

## Copy-ready snippet

```markdown
## Git

- Never commit or push code until I ask ("go ahead" with the work is not "commit").
- Stage explicit paths. Never `git add -A`, `git add .` or `git commit -a`.
- Never `--no-verify`, `--amend`, force-push, `reset --hard`, or change git config unless I ask.
- Never commit to or push a production branch unless I ask in that message.
- Conventional Commits: `type(scope): imperative summary`, at most 72 characters, no trailing period. The body explains why, then lists the changes.
- Keep code, tests and docs in separate commits when they are separate deliverables.
- Before a risky or large change, take an annotated safety tag and push it.
- PR descriptions: no hard-wrapped lines.
- A worktree created from a remote branch tracks it, so push with an explicit refspec.
- Never commit secrets, `.env` files, database dumps or exports.
- Never add AI or vendor attribution to commits, PRs, release notes, docs or comments.
```
