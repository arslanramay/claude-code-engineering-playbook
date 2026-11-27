# Working on a shared machine

I usually have several projects running at once: dev servers, databases, containers, local models. An agent working on one of them can easily break another. It sees a busy port and kills the process, or it reseeds the wrong database. These rules keep each session inside its own project.

## Processes and ports

### Never touch another project's processes

Never stop, restart or inspect another project's processes, ports or containers. Check who owns a port first:

```bash
lsof -nP -iTCP:<port> -sTCP:LISTEN
```

**Why:** "port 3000 is in use, so I killed it" is a common agent move. The process it killed may be another project's server, with unsaved state.

### Leave running dev servers alone

Don't stop a running dev server unless I ask, or unless a restart is the only way to pick up a change. If you restart it, bring it straight back up, detached from the session.

**Why:** I may be using that server in a browser while the agent works. A server tied to the agent's session dies when the session ends.

### Throwaway containers clean up after themselves

Use `--rm`, a name prefixed with the project, and the next free port.

**Why:** the prefix shows whose container it is, `--rm` stops leftovers from piling up, and a free port avoids colliding with something already running.

## Data

### Never destroy a database without permission

Never delete, truncate, reseed or migrate down a database without explicit permission. Read a test suite's fixtures before running a suite you didn't write.

**Why:** some test suites wipe the database they connect to. If the environment points at a dev database with weeks of hand-made data, that data is gone.

### Back up beside the project

Backups go in a dated folder beside the project. Never in the home directory, never inside a repository checkout.

**Why:** a backup inside the checkout can be committed by accident. Backups in the home directory pile up with no owner.

### Shared local models are shared

Don't pull, delete or replace local models (for example in Ollama), or change the model server's settings, without asking.

**Why:** other projects use the same models and the same server. A changed default context length changes every project's results.

## Paths and boundaries

### Never hardcode a machine's absolute path

Use paths relative to the repository, `~/`, or an environment variable.

**Why:** another machine, a CI runner or a colleague mounts the code somewhere else.

### Ask before reaching outside the repository

Ask before changing files outside the current repository, and before any action that is hard to reverse or visible to other people (emails, comments, deploys).

**Why:** the session's scope is the repository. Anything outside it belongs to something else.

### Test emails go only to an address you own

Send test emails only to an address the owner of the session controls, and only after asking.

**Why:** a test email to a real customer can't be unsent.

### Deny reads of credential folders

Block the agent from reading credential stores in user settings (`~/.claude/settings.json`):

```json
{
  "permissions": {
    "deny": [
      "Read(~/.ssh/**)",
      "Read(~/.aws/**)",
      "Read(~/.gnupg/**)"
    ]
  }
}
```

**Why:** the agent never needs to read a private key to do its job, while `ssh` and `git` can still use the keys. Deny rules don't stop every path to a file (a script can still read it), so treat this as one layer, not a sandbox.

## Copy-ready snippet

```markdown
## A shared machine

- Many projects run here at once. Never stop, restart or inspect another project's processes, ports or containers. Check ownership with `lsof -nP -iTCP:<port> -sTCP:LISTEN` first.
- Never stop a running dev server unless I ask, or a restart is unavoidable to pick up a change; then bring it straight back up, detached from the session.
- Never delete, truncate, reseed or migrate down a database without explicit permission. Read a test suite's fixtures before running a suite you didn't write.
- Throwaway containers use `--rm`, a project-prefixed name, and the next free port.
- Never hardcode a machine's absolute path in code or shared config.
- Backups go beside the project in a dated folder, never in the home directory or inside a repo checkout.
- Ask before changing files outside the current repository, and before any action that is hard to reverse or visible to other people.
```
