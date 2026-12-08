#!/usr/bin/env python3
"""Post-build checks: internal links, HTML structure, SEO basics, page counts.

Usage:  python3 scripts/check.py [dist_dir]
Exit code 1 on a hard failure (broken internal link, missing canonical, unparsable JSON-LD).
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist")

# A project site is served under /<repo>/, so internal links carry that prefix. Strip it before
# resolving against files on disk (dist/ holds the pages without the prefix).
BASE_PATH = ""
try:
    with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as _f:
        BASE_PATH = (json.load(_f).get("base_path") or "").rstrip("/")
except (OSError, ValueError):
    pass
BASE_PATH = os.environ.get("BASE_PATH", BASE_PATH).rstrip("/")

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
        "track", "wbr", "path", "circle", "rect", "text"}


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.ids: list[str] = []
        self.stack: list[str] = []
        self.errors: list[str] = []
        self.title = ""
        self._in_title = False
        self.meta: dict[str, str] = {}
        self.canonical = ""
        self.ldjson: list[str] = []
        self._in_ld = False
        self.h1 = 0
        self.imgs_without_alt = 0
        self.text_len = 0
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            k = a.get("name") or a.get("property")
            if k:
                self.meta[k] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in_ld = True
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "h1":
            self.h1 += 1
        if tag == "img" and "alt" not in a:
            self.imgs_without_alt += 1
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        if tag == "script" and self._in_ld:
            self._in_ld = False
        if tag == "title":
            self._in_title = False
        if tag in VOID:
            return
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.errors.append(f"unclosed <{self.stack.pop()}> before </{tag}>")
            if self.stack:
                self.stack.pop()
        else:
            self.errors.append(f"stray </{tag}>")

    def handle_data(self, data):
        if self._in_title:
            self.title += data.strip()
        if self._in_ld:
            self.ldjson.append(data)
        if not self._skip:
            self.text_len += len(data.strip())


def resolve(href: str, page_path: str) -> str | None:
    if not href or href.startswith(("mailto:", "tel:", "#", "javascript:", "data:")):
        return None
    p = urlparse(href)
    if p.scheme in ("http", "https"):
        return None  # external
    path = p.path
    if BASE_PATH and (path == BASE_PATH or path.startswith(BASE_PATH + "/")):
        path = path[len(BASE_PATH):] or "/"
    if not path.startswith("/"):
        base = os.path.dirname(page_path)
        path = os.path.normpath(os.path.join(base, path)).replace("\\", "/")
    return path


def main() -> int:
    if not os.path.isdir(DIST):
        print(f"dist not found: {DIST}")
        return 1
    pages = []
    for dirpath, _dirs, files in os.walk(DIST):
        for f in files:
            if f.endswith(".html"):
                pages.append(os.path.join(dirpath, f))
    pages.sort()

    resolvable = set()
    for dirpath, _dirs, files in os.walk(DIST):
        reldir = os.path.relpath(dirpath, DIST).replace("\\", "/")
        for f in files:
            resolvable.add(("/" + ("" if reldir == "." else reldir + "/") + f))
        if "index.html" in files:
            resolvable.add("/" if reldir == "." else "/" + reldir + "/")

    broken: list[tuple[str, str]] = []
    errors: list[tuple[str, str]] = []
    titles: Counter = Counter()
    descs: Counter = Counter()
    noindex = 0
    noh1 = 0
    thin = 0
    ld_bad = 0
    total_links = 0

    for page in pages:
        rel = "/" + os.path.relpath(page, DIST).replace("\\", "/")
        html_text = open(page, encoding="utf-8").read()
        p = Page()
        p.feed(html_text)
        p.close()
        if p.stack:
            errors.append((rel, f"unclosed at EOF: {p.stack[:3]}"))
        for err in p.errors[:3]:
            errors.append((rel, err))
        titles[p.title] += 1
        descs[p.meta.get("description", "")] += 1
        if "noindex" in p.meta.get("robots", ""):
            noindex += 1
        if p.h1 == 0:
            noh1 += 1
        if p.text_len < 450:
            thin += 1
        if not p.canonical:
            errors.append((rel, "missing canonical"))
        for blocktext in p.ldjson:
            try:
                json.loads(blocktext)
            except json.JSONDecodeError:
                ld_bad += 1
                errors.append((rel, "invalid JSON-LD"))
        for href in p.links:
            path = resolve(href, rel)
            if path is None:
                continue
            total_links += 1
            if path in resolvable or os.path.isfile(os.path.join(DIST, path.lstrip("/"))):
                continue
            broken.append((rel, href))

    # sitemap coverage
    sitemap_urls = set()
    for f in os.listdir(DIST):
        if f.startswith("sitemap-") and f.endswith(".xml"):
            txt = open(os.path.join(DIST, f), encoding="utf-8").read()
            sitemap_urls.update(re.findall(r"<loc>([^<]+)</loc>", txt))

    dup_titles = [(t, c) for t, c in titles.items() if c > 1 and t]
    dup_descs = [(d, c) for d, c in descs.items() if c > 1 and d]

    # ---------------------------------------------------------------- policy audit (informational)
    required = ["/about/index.html", "/privacy/index.html", "/methodology/index.html",
                "/submit/index.html", "/terms/index.html", "/ads.txt"]
    missing_policy = [p for p in required if not os.path.isfile(os.path.join(DIST, p.lstrip("/")))]
    indexable_thin = []
    for page in pages:
        rel = "/" + os.path.relpath(page, DIST).replace("\\", "/")
        html_text = open(page, encoding="utf-8").read()
        p = Page()
        p.feed(html_text)
        p.close()
        if p.text_len < 900 and "noindex" not in p.meta.get("robots", ""):
            indexable_thin.append(rel)

    print("=" * 62)
    print(f"pages            {len(pages):,} html files")
    print(f"internal links   {total_links:,} checked, {len(broken)} broken")
    print(f"noindex pages    {noindex}")
    print(f"pages without h1 {noh1}")
    print(f"thin pages       {thin} (<450 chars of text)")
    print(f"duplicate titles {len(dup_titles)}")
    print(f"duplicate descr  {len(dup_descs)}")
    print(f"invalid JSON-LD  {ld_bad}")
    print(f"sitemap urls     {len(sitemap_urls)}")
    print(f"html structure   {len(errors)} issues")
    print(f"policy files     {len(required) - len(missing_policy)}/{len(required)} present"
          + (f" (missing: {', '.join(missing_policy)})" if missing_policy else ""))
    print(f"indexed + thin   {len(indexable_thin)}"
          + (f" (first: {', '.join(indexable_thin[:3])})" if indexable_thin else ""))
    if broken:
        print("\nBROKEN LINKS (first 25):")
        for rel, href in broken[:25]:
            print(f"  {rel} -> {href}")
    if errors:
        print("\nSTRUCTURE ISSUES (first 15):")
        for rel, err in errors[:15]:
            print(f"  {rel}: {err}")
    if dup_titles:
        print("\nDUPLICATE TITLES (first 8):")
        for t, c in dup_titles[:8]:
            print(f"  {c}x {t[:80]}")
    if dup_descs:
        print("\nDUPLICATE DESCRIPTIONS (first 5):")
        for d, c in dup_descs[:5]:
            print(f"  {c}x {d[:80]}")
    hard_fail = bool(broken) or ld_bad > 0
    print("\nRESULT:", "FAIL" if hard_fail else "PASS")
    return 1 if hard_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
