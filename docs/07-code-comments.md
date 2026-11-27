# Code comments

Agents over-comment. They narrate each line (`// increment the counter`) and leave comments that go stale the moment the code changes. These rules keep comments few and useful.

## The rules

### Comments explain why

A comment gives the reason, the constraint or the trap. It never narrates what the next line does.

**Why:** the code already says what it does. The reason behind it is the one thing a future reader can't recover from the code.

Example:

```ts
// Bad: narrates the code
// Retry the request three times
await withRetry(fetchInvoice, 3)

// Good: explains the constraint
// The billing API returns 503 for a few seconds after a deploy; retries cover that window.
await withRetry(fetchInvoice, 3)
```

### Long comments become structure

A comment longer than about three lines becomes a list or a table.

**Why:** a paragraph inside code is hard to scan, and its key point gets lost.

### No changing figures in comments

Never put counts or figures that will change (tests, endpoints, files) in a comment.

**Why:** nothing checks a comment, so a number in one goes stale silently.

### Fix comments your change made wrong

When editing a file, update any existing comment that your change makes untrue.

**Why:** a wrong comment is worse than none. The reader trusts it over the code.

### Don't comment code you didn't change

Don't add comments to untouched code while doing something else.

**Why:** it bloats the diff and mixes unrelated changes into one review.

## Explaining new things

When the agent explains an unfamiliar concept, in a comment or in chat, it defines new terms in plain words and draws comparisons from the stacks I already know. My own `CLAUDE.md` names those stacks; yours should name yours.

**Why:** "this is like middleware in Express" lands faster than an abstract definition, but only if the reader knows Express.

## Copy-ready snippet

```markdown
## Code comments

- Comments explain why: the reason, the constraint, the trap. Never narrate what the next line does.
- A comment longer than about three lines becomes a list or a table.
- Never put counts or figures that will change (tests, endpoints, files) in comments.
- When editing a file, fix comments it already contains that your change made wrong. Don't add comments to code you didn't change.
```
