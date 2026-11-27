#!/usr/bin/env python3
"""PreToolUse hook (matcher: Bash), run through git-safety.sh. Enforces the git rules in CLAUDE.md.

Why: "never force-push / reset --hard / git add -A unless I ask" written only as prose gets forgotten
under pressure. Two tiers:
  block  exit 2, the reason goes to Claude. For things no request makes right (bulk staging, rm -rf ~).
  ask    a forced permission prompt, so the user approves in the moment. For things the rules allow
         "when I ask". Modes that can't show a prompt (bypassPermissions, dontAsk) turn it into a block.

Only the command words are inspected: quoted strings, heredoc bodies and comments are data, so a commit
message that mentions `git add -A` never trips it. Commands inside $(...), backticks, `bash -c` and
`eval` are parsed as commands. Variables other than $HOME are not expanded; `xargs` and `find -exec`
are not parsed.

Config (key = value, `#` comments, lists split on spaces or commas):
  ~/.claude/git-safety.conf       the user's defaults
  <repo>/.claude/git-safety.conf  one repository's departures, read from the repo the command runs in
    protected_branches = main master production prod   replaces the list (repo beats user)
    allow_branches     = main        commit and push to these without a prompt, here only
    allow              = bulk-add    rule ids switched off here (a repo can't switch off rm-* rules)
"""
import json
import os
import subprocess
import sys

DEFAULT_PROTECTED = ["main", "master", "production", "prod"]
BULK_SPECS = {".", "./", ":/", ":", "*", ":/*", "-A"}
WRAPPERS = {"command", "builtin", "exec", "time", "nohup", "sudo", "env", "nice"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
HOME = os.path.realpath(os.path.expanduser("~"))


# ---------------------------------------------------------------- shell tokenizer
class Parser:
    """Splits a shell string into simple commands (lists of words, quotes removed).

    Deliberately small: enough of POSIX sh to find command words, never to execute anything."""

    def __init__(self, s):
        self.s, self.n, self.cmds = s, len(s), []

    def parse(self, i=0, close=None):
        """Parse from i until end, or until an unmatched `close` char. Returns the index after it."""
        words, w, in_word, redirect_next, heredocs = [], [], False, False, []
        s, n = self.s, self.n

        def end_word():
            nonlocal w, in_word, redirect_next
            if in_word:
                if redirect_next:
                    redirect_next = False
                else:
                    words.append("".join(w))
            w, in_word = [], False

        def end_cmd():
            nonlocal words
            end_word()
            if words:
                self.cmds.append(words)
            words = []

        while i < n:
            c = s[i]
            if close and c == close:
                end_cmd()
                return i + 1
            if c in " \t":
                end_word(); i += 1
            elif c == "\n":
                end_cmd(); i += 1
                for delim, strip_tabs in heredocs:
                    i = self.skip_heredoc(i, delim, strip_tabs)
                heredocs = []
            elif c == "#" and not in_word:
                while i < n and s[i] != "\n":
                    i += 1
            elif c == "\\":
                if i + 1 < n and s[i + 1] == "\n":
                    i += 2
                else:
                    w.append(s[i + 1] if i + 1 < n else ""); in_word = True; i += 2
            elif c == "'":
                j = s.find("'", i + 1)
                j = n if j < 0 else j
                w.append(s[i + 1:j]); in_word = True; i = j + 1
            elif c == '"':
                i = self.double_quoted(i + 1, w); in_word = True
            elif c == "`":
                i = self.backtick(i + 1); w.append("`...`"); in_word = True
            elif c == "$" and s.startswith("$(", i):
                i = self.parse(i + 2, ")"); w.append("$(...)"); in_word = True
            elif c == "$" and s.startswith("${", i):
                j = s.find("}", i)
                j = n - 1 if j < 0 else j
                w.append(s[i:j + 1]); in_word = True; i = j + 1
            elif c in ";&|":
                end_cmd(); i += 1
            elif c == "(":
                end_cmd(); i = self.parse(i + 1, ")")
            elif c == ")":
                end_cmd(); i += 1
            elif c in "<>":
                if in_word and "".join(w).isdigit():
                    w, in_word = [], False      # the fd number of `2>`
                else:
                    end_word()
                if s.startswith("<(", i) or s.startswith(">(", i):
                    i = self.parse(i + 2, ")"); continue
                if s.startswith("<<<", i):
                    i += 3; redirect_next = True; continue
                if s.startswith("<<", i):
                    i += 2
                    strip_tabs = i < n and s[i] == "-"
                    i += 1 if strip_tabs else 0
                    while i < n and s[i] in " \t":
                        i += 1
                    j = i
                    while j < n and s[j] not in " \t\n;&|<>()":
                        j += 1
                    heredocs.append((s[i:j].replace("'", "").replace('"', "").replace("\\", ""), strip_tabs))
                    i = j; continue
                i += 1
                while i < n and s[i] in "<>&|":
                    i += 1
                redirect_next = True
            else:
                w.append(c); in_word = True; i += 1
        end_cmd()
        return i

    def double_quoted(self, i, w):
        s, n = self.s, self.n
        while i < n and s[i] != '"':
            if s[i] == "\\" and i + 1 < n:
                w.append(s[i + 1]); i += 2
            elif s.startswith("$(", i):
                i = self.parse(i + 2, ")"); w.append("$(...)")
            elif s[i] == "`":
                i = self.backtick(i + 1); w.append("`...`")
            else:
                w.append(s[i]); i += 1
        return i + 1

    def backtick(self, i):
        j = i
        while j < self.n and self.s[j] != "`":
            j += 2 if self.s[j] == "\\" else 1
        sub = Parser(self.s[i:j]); sub.parse(); self.cmds.extend(sub.cmds)
        return j + 1

    def skip_heredoc(self, i, delim, strip_tabs):
        while i < self.n:
            j = self.s.find("\n", i)
            j = self.n if j < 0 else j
            line = self.s[i:j]
            if (line.lstrip("\t") if strip_tabs else line) == delim:
                return j + 1
            i = j + 1
        return i


def commands(s, depth=0):
    """Every simple command in s, with `bash -c` / `eval` payloads expanded into commands too."""
    p = Parser(s); p.parse()
    out = []
    for words in p.cmds:
        out.append(words)
        body = strip_prefix(words)
        if depth < 3 and body:
            name = os.path.basename(body[0])
            if name in SHELLS:
                for k, a in enumerate(body[1:-1], 1):
                    if a.startswith("-") and "c" in a.lstrip("-") and not a.startswith("--"):
                        out.extend(commands(body[k + 1], depth + 1)); break
            elif name == "eval":
                out.extend(commands(" ".join(body[1:]), depth + 1))
    return out


def strip_prefix(words):
    """Drop `FOO=bar` assignments and wrappers such as `env`, `command`, `sudo`."""
    i = 0
    while i < len(words):
        a = words[i]
        if "=" in a and not a.startswith("-") and a.split("=", 1)[0].replace("_", "").isalnum():
            i += 1
        elif a in WRAPPERS:
            i += 1
            while i < len(words) and words[i].startswith("-"):
                i += 1
        else:
            break
    return words[i:]


# ---------------------------------------------------------------- git helpers
# Repository-locating variables (git rev-parse --local-env-vars) would override -C, so drop them.
GIT_ENV = {k: v for k, v in os.environ.items() if k not in {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_PREFIX",
    "GIT_IMPLICIT_WORK_TREE", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT", "GIT_GRAFT_FILE", "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE", "GIT_SHALLOW_FILE"}}


def git(cwd, *args):
    try:
        r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=5, env=GIT_ENV)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def expand(p, cwd):
    for h in ("$HOME", "${HOME}"):
        if p == h or p.startswith(h + "/"):
            p = "~" + p[len(h):]
    p = os.path.expanduser(p)
    return os.path.normpath(os.path.join(cwd, p))


def read_conf(path):
    conf = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.split("#", 1)[0]
                if "=" in line:
                    k, v = line.split("=", 1)
                    conf[k.strip()] = v.replace(",", " ").split()
    except OSError:
        pass
    return conf


class Repo:
    def __init__(self, cwd):
        self.cwd = cwd if os.path.isdir(cwd) else os.getcwd()
        self.root = git(self.cwd, "rev-parse", "--show-toplevel")
        user = read_conf(os.path.join(HOME, ".claude", "git-safety.conf"))
        repo = read_conf(os.path.join(self.root, ".claude", "git-safety.conf")) if self.root else {}
        self.protected = set(repo.get("protected_branches", user.get("protected_branches", DEFAULT_PROTECTED)))
        self.protected -= set(user.get("allow_branches", []) + repo.get("allow_branches", []))
        self.allow = set(user.get("allow", [])) | {r for r in repo.get("allow", []) if not r.startswith("rm-")}
        self._branch = None

    def branch(self):
        if self._branch is None:
            self._branch = git(self.cwd, "symbolic-ref", "--short", "-q", "HEAD")
        return self._branch

    def upstream(self):
        b = self.branch()
        m = git(self.cwd, "config", "--get", f"branch.{b}.merge") if b else ""
        return m[len("refs/heads/"):] if m.startswith("refs/heads/") else ""


# ---------------------------------------------------------------- rules
def split_opts(args, takes_arg, long_takes_arg=(), attached=""):
    """Separate options from positionals. Short clusters (-am) are expanded to single letters.

    takes_arg: short options whose value is attached or the next word (-m msg, -mmsg).
    attached: short options with an optional value that can only be attached (-uno, -Skey)."""
    flags, pos, i = [], [], 0
    while i < len(args):
        a = args[i]
        if a == "--":
            pos.extend(args[i + 1:]); break
        if a.startswith("--"):
            flags.append(a.split("=", 1)[0])
            if a in long_takes_arg:
                i += 1
        elif a.startswith("-") and len(a) > 1:
            for k, ch in enumerate(a[1:]):
                flags.append("-" + ch)
                if ch in attached:
                    break
                if ch in takes_arg:
                    if k == len(a) - 2:
                        i += 1          # value is the next word
                    break               # value is attached (-mmsg)
        else:
            pos.append(a)
        i += 1
    return flags, pos


def git_rules(args, repo, hooks_off):
    """args: everything after the git subcommand's global options. Yields (rule, tier, reason)."""
    sub, rest = args[0], args[1:]
    if (sub != "commit" and "--no-verify" in rest) or (hooks_off and sub in ("commit", "push", "merge", "rebase", "am")):
        yield "no-verify", "ask", f"git {sub} skipping hooks (--no-verify or core.hooksPath)"

    if sub == "push":
        flags, pos = split_opts(rest, "o", ("--repo", "--push-option", "--receive-pack", "--exec"))
        refspecs = pos[1:]
        if {"-f", "--force", "--force-with-lease", "--mirror"} & set(flags) or any(r.startswith("+") for r in refspecs):
            yield "force-push", "ask", "force push"
        if {"--all", "--branches", "--mirror"} & set(flags):
            yield "protected-push", "ask", "push of every branch, including protected ones"
        dsts = set()
        if not refspecs:
            dsts = {repo.branch(), repo.upstream()} - {""}
        for r in refspecs:
            r = r.lstrip("+")
            dst = r.split(":", 1)[1] if ":" in r else r
            if dst == "HEAD":
                dst = repo.branch()
            dsts.add(dst[len("refs/heads/"):] if dst.startswith("refs/heads/") else dst)
        hit = sorted(dsts & repo.protected)
        if hit:
            yield "protected-push", "ask", f"push to protected branch {', '.join(hit)}" + (
                "" if refspecs else " (no refspec given; name one explicitly, e.g. git push origin HEAD:refs/heads/<branch>)")

    elif sub == "commit":
        flags, pos = split_opts(rest, "mFCct", ("--message", "--file", "--reuse-message", "--reedit-message",
                                                "--template", "--author", "--date", "--fixup", "--squash",
                                                "--cleanup", "--trailer"), attached="uS")
        if "-a" in flags or "--all" in flags or BULK_SPECS & set(pos):
            yield "bulk-add", "block", "git commit -a / --all / '.' commits every change; stage explicit paths with `git add <file>…` instead"
        if "-n" in flags or "--no-verify" in flags:
            yield "no-verify", "ask", "git commit -n / --no-verify skips hooks"
        if "--amend" in flags:
            yield "amend", "ask", "git commit --amend rewrites the last commit"
        if repo.branch() in repo.protected:
            yield "protected-commit", "ask", f"commit directly on protected branch {repo.branch()}"

    elif sub == "add":
        flags, pos = split_opts(rest, "")
        if ("-A" in flags or "--all" in flags or "-u" in flags or "--update" in flags or BULK_SPECS & set(pos)) \
                and not ({"-n", "--dry-run"} & set(flags)):
            yield "bulk-add", "block", "bulk staging (git add -A / --all / -u / .); stage explicit paths: git add <file>…"

    elif sub == "reset" and "--hard" in rest:
        yield "reset-hard", "ask", "git reset --hard discards uncommitted work"

    elif sub == "clean":
        flags, _ = split_opts(rest, "e", ("--exclude",))
        if {"-f", "--force"} & set(flags) and not {"-n", "--dry-run"} & set(flags):
            yield "clean", "ask", "git clean -f deletes untracked files"

    elif sub in ("checkout", "restore", "switch"):
        flags, pos = split_opts(rest, {"checkout": "bB", "restore": "s", "switch": "cC"}[sub],
                                 ("--source", "--orphan", "--conflict", "--create", "--force-create"))
        f = set(flags)
        discard = bool({"-f", "--force", "--discard-changes"} & f)
        if sub != "switch" and BULK_SPECS & set(pos):
            staged_only = sub == "restore" and {"-S", "--staged"} & f and not {"-W", "--worktree"} & f
            discard = discard or not staged_only
        if discard:
            yield "bulk-discard", "ask", f"git {sub} would discard uncommitted changes across the tree"

    elif sub == "branch":
        flags, _ = split_opts(rest, "")
        f = set(flags)
        if "-D" in f or ({"-d", "--delete"} & f and {"-f", "--force"} & f):
            yield "branch-delete", "ask", "git branch -D force-deletes a branch, merged or not"

    elif sub == "stash" and rest[:1] in (["drop"], ["clear"]):
        yield "stash-drop", "ask", f"git stash {rest[0]} deletes stashed work"

    elif sub == "config":
        flags, pos = split_opts(rest, "f", ("--file", "--blob", "--type", "--default", "--comment"))
        f = set(flags)
        reads = {"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--get-color", "--get-colorbool",
                 "-l", "--list", "--show-origin", "--show-scope"}
        writes = {"--add", "--unset", "--unset-all", "--replace-all", "--rename-section", "--remove-section",
                  "-e", "--edit"}
        if pos[:1] in (["get"], ["list"]):
            write = False
        elif pos[:1] in (["set"], ["unset"], ["rename-section"], ["remove-section"], ["edit"]):
            write = True
        else:
            write = bool(writes & f) or (not (reads & f) and len(pos) >= 2)
        if write:
            yield "config-write", "ask", "git config write"


def git_command(body, cwd):
    """Returns (findings, effective dir) for one `git …` simple command."""
    i, hooks_off = 1, False
    while i < len(body) and body[i].startswith("-"):
        a = body[i]
        if a == "-C" and i + 1 < len(body):
            cwd = expand(body[i + 1], cwd); i += 2
        elif a == "-c" and i + 1 < len(body):
            hooks_off |= body[i + 1].lower().startswith("core.hookspath="); i += 2
        elif a in ("--git-dir", "--work-tree", "--namespace", "--exec-path") and i + 1 < len(body):
            i += 2
        else:
            i += 1
    if i >= len(body):
        return [], cwd
    repo = Repo(cwd)
    return [(r, t, m) for r, t, m in git_rules(body[i:], repo, hooks_off) if r not in repo.allow], cwd


def rm_command(body, cwd):
    flags, pos = split_opts(body[1:], "")
    if not ({"-r", "-R", "--recursive"} & set(flags)):
        return []
    repo = Repo(cwd)
    root = os.path.realpath(repo.root or repo.cwd)
    temps = [os.path.realpath(t) for t in ("/tmp", os.environ.get("TMPDIR") or "/tmp")]  # macOS mktemp uses $TMPDIR
    out = []
    for t in pos:
        if "$" in t.replace("$HOME", "").replace("${HOME}", "") or "`" in t:
            continue                     # unexpanded variable: can't know the target
        p = os.path.realpath(expand(t.rstrip("/") or "/", cwd))
        name = os.path.basename(p)
        if p == "/" or p == root or p == HOME or HOME.startswith(p + "/") or name == ".git" \
                or (t.rstrip("/").endswith("*") and os.path.dirname(p) in ("/", HOME)):
            out.append(("rm-critical", "block", f"rm -r on {t} (a filesystem root, the home folder, a repository or a .git folder)"))
        elif not (p.startswith(root + "/") or any(p == x or p.startswith(x + "/") for x in temps)):
            out.append(("rm-outside", "ask", f"rm -r on {t}, outside this repository ({root})"))
    return [f for f in out if f[0] not in repo.allow]


def check(cmd, cwd):
    findings = []
    for words in commands(cmd):
        body = strip_prefix(words)
        if not body:
            continue
        name = os.path.basename(body[0])
        if name in ("cd", "pushd") and len(body) > 1:
            cwd = expand(body[1], cwd)
        elif name == "git":
            f, _ = git_command(body, cwd); findings += f
        elif name == "rm":
            findings += rm_command(body, cwd)
    return findings


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    cmd = (data.get("tool_input") or {}).get("command") or ""
    if not cmd or ("git" not in cmd and "rm" not in cmd):
        return 0
    findings = check(cmd, data.get("cwd") or os.getcwd())
    if not findings:
        return 0
    reasons = "; ".join(sorted({m for _, _, m in findings}))
    ids = ", ".join(sorted({r for r, _, _ in findings}))
    blocked = [m for _, t, m in findings if t == "block"]
    cannot_prompt = data.get("permission_mode") in ("bypassPermissions", "dontAsk")
    if blocked or cannot_prompt:
        why = "; ".join(blocked) if blocked else reasons
        print(f"Blocked by the git-safety hook [{ids}]: {why}.", file=sys.stderr)
        if not blocked:
            print("The git rules allow this only when the user asked for it in this message, and this session "
                  "can't show an approval prompt. If they did ask, ask them to run it themselves by typing "
                  "`! <command>` at the prompt.", file=sys.stderr)
        return 2
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": f"git-safety [{ids}]: {reasons}. The git rules allow this only when the "
                                    "user asked for it in this message. Approve only if you did.",
    }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
