# Contributing

Thanks for taking the time. This is a personal playbook, so not every suggestion will fit, but rules with a clear reason behind them are always worth discussing.

## What makes a good suggestion

- **One rule or one fix per pull request.**
- **A reason.** Every rule here has a "Why" line. A new rule needs one too: the problem it prevents, ideally from something that actually went wrong.
- **General, not personal.** A rule that only makes sense for one project, company or setup belongs in that project's `CLAUDE.md`, not here.
- **Honest.** Describe a rule as a preference with a reason. Don't claim results you haven't measured.

## Hooks and skills

- Hooks must be safe by default: no network calls, no writes outside what they check, and a clear failure mode when a dependency is missing.
- Add a header comment that says what the hook does, why, and what it needs.
- Run `bash -n` on any shell script, and show a dry run (sample hook input and the exit code you got) in the pull request.
- No absolute paths, usernames or machine-specific settings in any file.

## Writing style

- Short sentences, plain words.
- Bullets for lists, tables for parallel items, numbered steps for sequences.
- Relative links within the repository, and check that they resolve.

## Reporting a problem

Open an issue with what you expected, what happened, and, for a hook, the command that triggered it.
