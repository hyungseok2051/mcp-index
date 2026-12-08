#!/usr/bin/env python3
"""Ingest the official MCP registry into data/servers.json.

Free, keyless: GET https://registry.modelcontextprotocol.io/v0/servers?version=latest
Pagination via metadata.nextCursor. No LLM calls, no tokens spent.

Usage:
  python3 scripts/ingest.py --pages 6 --limit 800
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import taxonomy  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
BASE = "https://registry.modelcontextprotocol.io/v0/servers"
UA = "MCP-Index-Directory/1.0 (+static directory; weekly health probe)"

# Targeted queries so the batch is not just the alphabetical head of the registry.
SEARCHES = [
    "github", "figma", "notion", "postgres", "playwright", "slack", "korea", "database",
    "browser", "finance", "search", "memory", "docker", "kubernetes", "supabase", "stripe",
    "youtube", "shopify", "aws", "filesystem",
]


def get_json(url: str, retries: int = 3) -> dict:
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"registry fetch failed: {url}: {last}")


def fetch_pages(pages: int, limit: int) -> list[dict]:
    out, cursor = [], None
    for i in range(pages):
        q = {"version": "latest", "limit": str(limit)}
        if cursor:
            q["cursor"] = cursor
        url = BASE + "?" + urllib.parse.urlencode(q)
        d = get_json(url)
        batch = d.get("servers") or []
        out.extend(batch)
        cursor = (d.get("metadata") or {}).get("nextCursor")
        print(f"  page {i + 1}: +{len(batch)} (total {len(out)})", flush=True)
        if not cursor or not batch:
            break
        time.sleep(0.3)
    return out


def fetch_search(term: str, limit: int = 100) -> list[dict]:
    url = BASE + "?" + urllib.parse.urlencode({"version": "latest", "limit": str(limit), "search": term})
    try:
        d = get_json(url, retries=2)
        return d.get("servers") or []
    except Exception as e:  # noqa: BLE001
        print(f"  search '{term}' failed: {e}", file=sys.stderr)
        return []


def slugify(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return re.sub(r"-{2,}", "-", s).strip("-")


def split_name(name: str) -> tuple[str, str]:
    if "/" in name:
        ns, rest = name.split("/", 1)
    else:
        ns, rest = "registry", name
    return ns, rest


def classify(text: str) -> tuple[str, list[str]]:
    """Score keyword rules, return (category_slug, all matched categories)."""
    t = " " + text.lower() + " "
    scores: dict[str, int] = {}
    for slug, _label, words in taxonomy.CATEGORIES:
        score = 0
        for w in words:
            if w in t:
                score += 2 if len(w) > 6 else 1
        if score:
            scores[slug] = score
    if not scores:
        return "other", []
    best = max(scores.items(), key=lambda kv: (kv[1], -[c[0] for c in taxonomy.CATEGORIES].index(kv[0])))
    hits = [k for k, v in sorted(scores.items(), key=lambda kv: -kv[1]) if v >= 2]
    return best[0], hits[:4]


KOREA_HINTS = ["korea", "korean", "한국", "kosis", "data.go.kr", "dart", "kakao", "naver",
               "coupang", "toss", "upstage", "kr-", "kospi", "kosdaq", "seoul", "hangeul", "hangul"]


def tags_for(server: dict, category: str, hits: list[str]) -> list[str]:
    blob = " ".join(str(server.get(k) or "") for k in ("name", "title", "description")).lower()
    tags = list(dict.fromkeys(hits))
    if any(h in blob for h in KOREA_HINTS):
        tags.append("korea")
    if server.get("remotes"):
        tags.append("remote")
    if server.get("packages"):
        tags.append("installable")
    return list(dict.fromkeys(tags))


def normalize(entry: dict) -> dict | None:
    s = entry.get("server") or {}
    meta = ((entry.get("_meta") or {}).get("io.modelcontextprotocol.registry/official") or {})
    name = (s.get("name") or "").strip()
    if not name:
        return None
    ns, short = split_name(name)
    title = (s.get("title") or "").strip()
    desc = (s.get("description") or "").strip()
    cat, hits = classify(" ".join([title, short, desc, ns.replace(".", " ")]))
    repo = s.get("repository") or {}
    repo_url = (repo.get("url") or "").strip() if isinstance(repo, dict) else ""
    gh = ""
    if "github.com" in repo_url:
        m = re.search(r"github\.com/([^/]+)/([^/#?]+)", repo_url)
        if m:
            gh = f"{m.group(1)}/{m.group(2).removesuffix('.git')}"
    packages = []
    for p in s.get("packages") or []:
        packages.append({
            "type": p.get("registryType"),
            "identifier": p.get("identifier"),
            "version": p.get("version"),
            "transport": ((p.get("transport") or {}).get("type")),
            "runtime": p.get("runtimeHint"),
        })
    remotes = []
    for r in s.get("remotes") or []:
        remotes.append({
            "type": r.get("type"),
            "url": r.get("url"),
            "headers": [h.get("name") for h in (r.get("headers") or []) if isinstance(h, dict)],
            "has_secret": any(bool(h.get("isSecret")) for h in (r.get("headers") or []) if isinstance(h, dict)),
        })
    publisher_meta = ((entry.get("_meta") or {}).get("io.modelcontextprotocol.registry/publisher-provided") or {})
    pricing = None
    for v in publisher_meta.values():
        if isinstance(v, dict) and isinstance(v.get("pricing"), dict):
            pricing = v["pricing"]
            break
    ns_slug, short_slug = slugify(ns), slugify(short)
    return {
        "id": f"{ns_slug}/{short_slug}",
        "name": name,
        "namespace": ns,
        "namespace_slug": ns_slug,
        "short": short,
        "short_slug": short_slug,
        "title": title or short.replace("-", " ").title(),
        "description": desc,
        "version": s.get("version") or "",
        "website": s.get("websiteUrl") or "",
        "remotes": remotes,
        "packages": packages,
        "repository": repo_url,
        "github": gh,
        "category": cat,
        "tags": tags_for(s, cat, hits),
        "published": meta.get("publishedAt") or "",
        "updated": meta.get("updatedAt") or meta.get("publishedAt") or "",
        "status": meta.get("status") or "",
        "pricing": pricing,
    }


def age_days(iso: str) -> float | None:
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (datetime.now(timezone.utc) - dt).total_seconds() / 86400


def quality_gate(s: dict) -> tuple[bool, list[str]]:
    """Design doc gate: indexable only when every check passes."""
    reasons = []
    if len(s["description"]) < 80:
        reasons.append("short-description")
    if not s["remotes"] and not s["packages"]:
        reasons.append("no-install-path")
    title_l = s["title"].lower().strip()
    if title_l in {"", "mcp server", "server", "mcp", "tools", "api", "docs"} or len(title_l) < 3:
        reasons.append("generic-title")
    if not s["remotes"] and not s["github"] and not s["website"]:
        reasons.append("no-source-link")
    return (len(reasons) == 0), reasons


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=6)
    ap.add_argument("--limit", type=int, default=800, help="max servers kept after de-duplication")
    args = ap.parse_args()

    os.makedirs(DATA, exist_ok=True)
    print(f"[ingest] registry pages={args.pages}", flush=True)
    raw = fetch_pages(args.pages, 100)

    print(f"[ingest] targeted searches ({len(SEARCHES)})", flush=True)
    for term in SEARCHES:
        got = fetch_search(term)
        raw.extend(got)
        print(f"  search '{term}': +{len(got)}", flush=True)
        time.sleep(0.2 if term != SEARCHES[-1] else 0)

    # de-duplicate by registry name, keeping the newest version record
    by_name: dict[str, dict] = {}
    for entry in raw:
        nm = ((entry.get("server") or {}).get("name") or "").strip()
        if not nm:
            continue
        prev = by_name.get(nm)
        if prev is None:
            by_name[nm] = entry
            continue
        a = ((entry.get("_meta") or {}).get("io.modelcontextprotocol.registry/official") or {}).get("updatedAt") or ""
        b = ((prev.get("_meta") or {}).get("io.modelcontextprotocol.registry/official") or {}).get("updatedAt") or ""
        if a > b:
            by_name[nm] = entry

    servers = []
    for entry in by_name.values():
        n = normalize(entry)
        if not n:
            continue
        ok, reasons = quality_gate(n)
        n["quality"] = {"indexable": ok, "reasons": reasons}
        n["age_days"] = age_days(n["updated"])
        servers.append(n)

    # de-duplicate identical title+description (registry re-publishes the same server
    # under several namespaces; keep the one with a remote endpoint, else the newest)
    seen: dict[str, dict] = {}
    for s in servers:
        key = re.sub(r"[^a-z0-9]+", " ", (s["title"] + " " + s["description"][:70]).lower()).strip()
        prev = seen.get(key)
        if prev is None:
            seen[key] = s
            continue
        better = (bool(s["remotes"]), s["updated"]) > (bool(prev["remotes"]), prev["updated"])
        if better:
            seen[key] = s
    servers = list(seen.values())

    # rank: has remote endpoint, then recency, then description depth
    servers.sort(key=lambda s: (not bool(s["remotes"]), -(s["age_days"] or 9999), -len(s["description"])))
    if len(servers) > args.limit:
        servers = servers[: args.limit]

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    payload = {
        "generated_at": now,
        "source": "registry.modelcontextprotocol.io/v0/servers",
        "fetched_entries": len(raw),
        "unique_servers": len(servers),
        "servers": servers,
    }
    with open(os.path.join(DATA, "servers.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    idx = sum(1 for s in servers if s["quality"]["indexable"])
    print(f"[ingest] kept {len(servers)} servers, indexable {idx}, "
          f"remote {sum(1 for s in servers if s['remotes'])} -> data/servers.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
