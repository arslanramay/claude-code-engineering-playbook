# Read first, build only what was asked

Agents like to be helpful. Left alone, that turns a one-line fix into a refactor, a new config option and a helper nobody asked for. These rules keep the diff the size of the request.

## The rules

### Read the whole file before changing it

Read it end to end, then match its existing style and patterns.

**Why:** an edit made from a fragment breaks things the fragment didn't show: an import further down, a pattern the rest of the file follows, a comment the change makes wrong.

### Don't add what wasn't requested

No extra features, refactors, configuration or abstractions. Three similar lines beat a premature abstraction.

**Why:** every unrequested change is something I have to review, test and own. An abstraction built for one caller usually guesses the second caller wrong.

### Validate at system boundaries only

Check input where it enters the system: requests, files, environment, other services. Don't add error handling for cases that cannot happen.

**Why:** boundary checks stop bad data once. Defensive checks scattered inside trusted code add noise and hide the real error paths.

### Prefer what's already there

Use built-ins and existing dependencies before adding new ones. Check that a dependency is actually imported before trusting that it's in use.

**Why:** a package listed in a manifest may be dead weight that nothing imports. Each new dependency is something to update and audit.

### Ask when ambiguity changes the outcome

If a request can be read two ways that lead to different results, ask. Otherwise pick the conventional option and say which one you picked.

**Why:** asking about everything is tiring, and guessing silently is risky. Saying which option was chosen gives me the chance to correct it cheaply.

### Defaults yield to the codebase

I label each stack rule **Always** (an invariant) or **Default** (what new code uses). In an existing codebase, a Default gives way to the established local choice unless I ask for a change.

**Why:** a new rule applied half-way through an old codebase leaves two styles side by side, which is worse than either one.

## Copy-ready snippet

```markdown
## Read first, build only what was asked

- Read the whole file before changing it, and match its existing style and patterns.
- Don't add features, refactors, configuration or abstractions that weren't requested. Three similar lines beat a premature abstraction.
- Validate input at system boundaries; don't add error handling for impossible cases.
- Prefer built-ins and existing dependencies over new ones. Check that a dependency is actually imported before trusting it.
- If a request is ambiguous in a way that changes the outcome, ask; otherwise pick the conventional option and say which.
- Rules marked *Default* are for new code; in an existing codebase follow the established local choice unless asked to change it.
```
