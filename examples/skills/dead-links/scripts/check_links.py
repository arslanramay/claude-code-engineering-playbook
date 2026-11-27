#!/usr/bin/env python3
"""Find broken relative links and #anchors in Markdown files. Standard library only.

Usage: check_links.py [--root DIR] [PATH ...]     (PATH = file or folder; default ".")
Exit:  0 = no broken links, 1 = broken links found, 2 = usage error.

Checked: inline links and images, reference definitions, relative and root-relative (/x) targets,
and #fragments into Markdown files. Anchors follow GitHub's slugger: lowercase, punctuation and
symbols dropped, letters/numbers/marks/_/- kept, spaces -> '-', duplicates get -1, -2 ...
Explicit <a id="x"> / <a name="x"> / id="x" anchors count too.
Skipped: external URLs (any scheme), fenced code blocks, inline code, HTML comments.
Not handled: setext (underlined) headings and raw HTML href attributes.
"""
import os
import re
import sys
import unicodedata
from urllib.parse import unquote

SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", ".venv", "venv", "__pycache__", ".next"}
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
HTML_ID = re.compile(r"""<[^>]*\s(?:id|name)\s*=\s*["']([^"']+)["']""", re.I)
INLINE_CODE = re.compile(r"(`+)(.+?)\1")
# [text](target "title") and ![alt](target); text may hold one level of nested brackets (image links).
INLINE_LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+[\"'(][^)]*)?\s*\)")
REF_DEF = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(<[^>]*>|\S+)")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def rendered(seg):
    """Markdown outside code spans -> the text GitHub renders."""
    seg = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", seg)  # links and images -> their text
    seg = re.sub(r"(?<!\\)<[^>]+>", "", seg)              # HTML tags, but not an escaped \<
    seg = re.sub(r"\\([^\w\s])", r"\1", seg)              # backslash escapes
    return seg.replace("**", "").replace("__", "")


def slug(text):
    # Code spans are literal: `<type>` is text there, not a tag.
    parts, pos = [], 0
    for m in INLINE_CODE.finditer(text):
        parts += [rendered(text[pos:m.start()]), m.group(2)]
        pos = m.end()
    text = "".join(parts) + rendered(text[pos:])
    out = []
    for ch in text.lower():
        cat = unicodedata.category(ch)
        if ch == " ":
            out.append("-")
        elif ch == "-" or cat[0] in "LNM" or cat == "Pc":
            out.append(ch)  # marks are kept, so a variation selector (U+FE0F) survives, as on GitHub
    return "".join(out)


def scan(path):
    """Return (anchors, links) for one Markdown file; links are (line number, target)."""
    anchors, links, seen = set(), [], {}
    fence, in_comment = None, False
    with open(path, encoding="utf-8", errors="replace") as fh:
        for n, line in enumerate(fh, 1):
            m = FENCE.match(line)
            if fence:
                if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not line.strip().strip(fence[0]):
                    fence = None
                continue
            if m:
                fence = m.group(1)
                continue
            if in_comment:
                if "-->" not in line:
                    continue
                line, in_comment = line.split("-->", 1)[1], False
            line = re.sub(r"<!--.*?-->", "", line)
            if "<!--" in line:
                line, in_comment = line.split("<!--", 1)[0], True
            anchors.update(HTML_ID.findall(line))
            h = HEADING.match(line)
            if h:
                base = slug(h.group(2))
                k = seen.get(base, 0)
                anchors.add(base if k == 0 else "%s-%d" % (base, k))
                seen[base] = k + 1
            plain = INLINE_CODE.sub("", line)
            targets = INLINE_LINK.findall(plain)
            r = REF_DEF.match(plain)
            if r:
                targets.append(r.group(1))
            links.extend((n, t.strip("<>")) for t in targets)
    return anchors, links


def markdown_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
        for d, dirs, files in os.walk(p):
            dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
            for f in sorted(files):
                if f.lower().endswith((".md", ".markdown")):
                    yield os.path.join(d, f)


def main(argv):
    root, paths = ".", []
    while argv:
        a = argv.pop(0)
        if a == "--root" and argv:
            root = argv.pop(0)
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        elif a.startswith("-"):
            print("unknown option: %s" % a, file=sys.stderr)
            return 2
        else:
            paths.append(a)
    paths = paths or ["."]
    root = os.path.abspath(root)
    cache = {}

    def anchors_of(f):
        if f not in cache:
            cache[f] = scan(f)[0]
        return cache[f]

    files, total, broken = 0, 0, 0
    for f in markdown_files(paths):
        files += 1
        for n, target in scan(f)[1]:
            if not target or SCHEME.match(target) or target.startswith("//"):
                continue
            total += 1
            file_part, _, frag = target.partition("#")
            file_part = unquote(file_part.split("?", 1)[0])
            if not file_part:
                dest = f
            elif file_part.startswith("/"):
                dest = os.path.join(root, file_part.lstrip("/"))
            else:
                dest = os.path.normpath(os.path.join(os.path.dirname(f), file_part))
            reason = None
            if not os.path.exists(dest):
                reason = "file not found"
            elif frag and os.path.isfile(dest) and dest.lower().endswith((".md", ".markdown")):
                if unquote(frag) not in anchors_of(dest):
                    reason = "anchor not found"
            if reason:
                broken += 1
                print("%s:%d: %s (%s)" % (f, n, target, reason))
    print("%d broken of %d relative links in %d Markdown files" % (broken, total, files))
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
