#!/usr/bin/env python3
"""Site checks for eDocs.

Guards the published site (GitHub Pages serves this repo's main branch):

1. Every internal link in *.html and *.md resolves to a real file
   (directory links must contain index.html).
2. No link targets to the old output.html naming (prose may mention it).
3. Every guide directory that ships an index.html also has its md source.

Exit code 1 on any failure. Stdlib only.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git"}
HTML_LINK = re.compile(r'(?:href|src)\s*=\s*["\']([^"\']+)["\']', re.I)
MD_LINK = re.compile(r'\[[^\]]*\]\(([^)\s]+)')


def iter_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            yield os.path.join(dirpath, name)


def resolve(ref, base_dir):
    """Return the resolved path for a link, or None if not a local file ref."""
    ref = ref.strip()
    if not ref or ref.startswith(("#", "http://", "https://", "//", "mailto:", "data:")):
        return None
    ref = ref.split("#", 1)[0].split("?", 1)[0]
    if not ref:
        return None
    return os.path.normpath(os.path.join(base_dir, ref))


def check_link(target, source_rel):
    if target is None:
        return True, ""
    if os.path.commonpath([ROOT, target]) != ROOT:
        return False, f"{source_rel}: link escapes the repo root: {target}"
    if os.path.isdir(target):
        if not os.path.isfile(os.path.join(target, "index.html")):
            return False, f"{source_rel}: link points at directory without index.html: {target}"
        return True, ""
    if not os.path.isfile(target):
        return False, f"{source_rel}: link target does not exist: {target}"
    return True, ""


def main():
    errors = []
    checked = 0
    for path in iter_files():
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        base_dir = os.path.dirname(path)
        if rel.endswith(".html"):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            for i, ref in enumerate(HTML_LINK.findall(text)):
                target = resolve(ref, base_dir)
                if target is None:
                    continue
                checked += 1
                ok, msg = check_link(target, rel)
                if not ok and msg:
                    errors.append(msg)
        elif rel.endswith(".md"):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            for ref in MD_LINK.findall(text):
                target = resolve(ref, base_dir)
                if target is None:
                    continue
                checked += 1
                ok, msg = check_link(target, rel)
                if not ok and msg:
                    errors.append(msg)

    # naming guard: output.html is gone; pages are index.html.
    # Only link targets count — prose may mention the old name.
    stale = re.compile(r'(?:href|src)\s*=\s*["\'][^"\']*output\.html|\]\([^)]*output\.html')
    for path in iter_files():
        if not path.endswith((".html", ".md")):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        with open(path, encoding="utf-8") as fh:
            if stale.search(fh.read()):
                errors.append(f"{rel}: link still targets output.html (pages are index.html)")

    # guide shape guard: html page without its md source next to it
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "guides")):
        if "index.html" in filenames:
            md = [f for f in filenames if f.endswith(".md")]
            if not md:
                errors.append(f"{os.path.relpath(dirpath, ROOT)}: index.html without a markdown source")

    if errors:
        print("SITE CHECKS FAILED:")
        for e in errors:
            print("  -", e)
        return 1
    print(f"SITE CHECKS OK ({checked} internal links checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())