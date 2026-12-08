#!/usr/bin/env python3
"""Enrich servers with GitHub repository metadata (stars, licence, last push, archived).

Free: GitHub REST v3, `GET /repos/{owner}/{repo}`.
  - With a token (GITHUB_TOKEN, present in GitHub Actions): 5,000 requests/hour.
  - Without one: 60 requests/hour, so the script stops at --max-unauth (default 55) and keeps
    whatever it already cached in data/github.json.

Results are cached for CACHE_DAYS so weekly runs slowly widen coverage at zero cost.

Usage:
  python3 scripts/enrich_github.py
  GITHUB_TOKEN=... python3 scripts/enrich_github.py --max 400
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import subprocess
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
CACHE_DAYS = 7
UA = "MCP-Index-Directory/1.0"


def load(path: str, default):
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return default
    return default


def fetch(repo: str, token: str | None) -> dict | None:
    """curl-based so the sandbox egress proxy cannot rewrite our headers (urllib gets 401)."""
    cmd = ["curl", "-sS", "-m", "18", "-L",
           "-H", "Accept: application/vnd.github+json",
           "-H", "X-GitHub-Api-Version: 2022-11-28",
           "-H", f"User-Agent: {UA}",
           "-w", "\\n%{http_code}", f"https://api.github.com/repos/{repo}"]
    if token:
        cmd[4:4] = ["-H", f"Authorization: Bearer {token}"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    except subprocess.TimeoutExpired:
        print(f"  {repo}: timeout", file=sys.stderr)
        return None
    out = r.stdout or ""
    body, _, code = out.rpartition("\n")
    try:
        status = int(code.strip())
    except ValueError:
        status = 0
    if status == 401 and token:
        return fetch(repo, None)  # bad token: fall back to anonymous rather than lose the repo
    if status in (403, 429):
        raise RuntimeError(f"rate limited ({status})")
    if status == 404:
        return {"full_name": repo, "missing": True,
                "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    if status != 200:
        print(f"  {repo}: HTTP {status}", file=sys.stderr)
        return None
    try:
        d = json.loads(body)
    except json.JSONDecodeError:
        return None
    return {
        "full_name": d.get("full_name"),
        "stars": d.get("stargazers_count"),
        "forks": d.get("forks_count"),
        "open_issues": d.get("open_issues_count"),
        "license": ((d.get("license") or {}).get("spdx_id") or ""),
        "pushed_at": d.get("pushed_at"),
        "created_at": d.get("created_at"),
        "archived": d.get("archived"),
        "language": d.get("language"),
        "description": d.get("description"),
        "topics": (d.get("topics") or [])[:8],
        "html_url": d.get("html_url"),
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=0, help="max live requests (0 = token limit)")
    ap.add_argument("--max-unauth", type=int, default=55)
    args = ap.parse_args()

    token = (os.environ.get("GITHUB_TOKEN") or "").strip() or None
    servers = load(os.path.join(DATA, "servers.json"), {}).get("servers", [])
    cache_path = os.path.join(DATA, "github.json")
    cache = load(cache_path, {"repos": {}})
    repos = cache.setdefault("repos", {})

    wanted = []
    for s in servers:
        gh = s.get("github")
        if gh and gh.lower() not in {w.lower() for w in wanted}:
            wanted.append(gh)

    now = datetime.now(timezone.utc)
    todo = []
    for repo in wanted:
        entry = repos.get(repo)
        if entry:
            try:
                age = (now - datetime.fromisoformat(entry["fetched_at"])).days
            except Exception:  # noqa: BLE001
                age = 99
            if age < CACHE_DAYS:
                continue
        todo.append(repo)

    budget = args.max or (5000 if token else args.max_unauth)
    print(f"[github] {len(wanted)} repos referenced, {len(todo)} due, budget {budget}, "
          f"auth={'token' if token else 'anonymous'}", flush=True)

    done = 0
    for repo in todo[:budget]:
        d = fetch(repo, token)
        if d:
            repos[repo] = d
            done += 1
            if done % 10 == 0:
                print(f"  {done} fetched ({repo})", flush=True)
        time.sleep(0.15 if token else 1.0)
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=1)

    cache["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=1)
    covered = sum(1 for r in wanted if r in repos)
    print(f"[github] fetched {done}, cache now covers {covered}/{len(wanted)} repos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
