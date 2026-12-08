#!/usr/bin/env python3
"""Live HTTP probe of MCP remote endpoints (curl-based, zero dependencies).

For every `remotes[].url` in data/servers.json, issue a GET and record:
  UP            endpoint answered (2xx, or a 4xx that is not an auth error: 400/404/405/406/415
                are the normal answers to a GET on a streamable-HTTP MCP endpoint)
  AUTH_REQUIRED 401/403, a templated URL ({api_key}), or an HTML sign-in page
  DOWN          timeout, DNS/connection failure or 5xx

Latency = curl's time_starttransfer in milliseconds. Results land in data/probe.json so
build.py can render status and latency without touching the network.

Usage:
  python3 scripts/probe.py                     # probe every remote
  python3 scripts/probe.py --only new          # only servers with no previous result
  python3 scripts/probe.py --recheck-down      # second, low-concurrency pass over DOWN results
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
UA = "MCP-Index-Probe/1.0 (+weekly reachability check)"
TIMEOUT = 6
WORKERS = 16
ALIVE_4XX = {400, 404, 405, 406, 409, 411, 413, 415, 422, 426, 429, 530}
AUTH_MARKERS = (b"authentication required", b'"unauthorized"', b"invalid api key", b"missing api key",
                b"please sign in", b"access denied", b"requires an api key")


def looks_templated(url: str) -> bool:
    return "{" in url and "}" in url


def classify(code: int, ctype: str, body: bytes) -> tuple[str, str]:
    ctype = (ctype or "").lower()
    if code in (401, 403, 407):
        return "AUTH_REQUIRED", f"HTTP {code}"
    if 200 <= code < 300:
        low = body[:1200].lower()
        if any(m in low for m in AUTH_MARKERS):
            return "AUTH_REQUIRED", "auth error in body"
        if "html" in ctype:
            return "AUTH_REQUIRED", "sign-in page"
        return "UP", f"HTTP {code}"
    if code in ALIVE_4XX:
        return "UP", f"HTTP {code}"
    return "DOWN", f"HTTP {code}"


def probe(url: str, timeout: int = TIMEOUT) -> dict:
    out = {"url": url, "status": "DOWN", "http": None, "latency_ms": None, "detail": "", "server": ""}
    if looks_templated(url):
        return {**out, "status": "AUTH_REQUIRED", "detail": "URL template needs a key"}
    fd, body_path = tempfile.mkstemp(prefix="probe-", suffix=".bin")
    os.close(fd)
    try:
        cmd = [
            "curl", "-sS", "-o", body_path, "-L", "--max-redirs", "3",
            "-m", str(timeout), "--connect-timeout", str(max(3, timeout - 1)),
            "-A", UA, "-H", "Accept: application/json, text/event-stream",
            "-H", "MCP-Protocol-Version: 2025-06-18",
            "-w", "%{http_code}\\t%{time_starttransfer}\\t%{content_type}\\t%{size_download}",
            url,
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 6)
        parts = (r.stdout or "").strip().split("\t")
        try:
            code = int(parts[0])
        except (ValueError, IndexError):
            code = 0
        latency = None
        ctype = ""
        if len(parts) >= 3:
            try:
                latency = int(float(parts[1]) * 1000)
            except ValueError:
                latency = None
            ctype = parts[2]
        if code == 0:
            err = (r.stderr or "").strip().splitlines()
            msg = err[-1] if err else "no response"
            msg = msg.replace("curl: ", "")[:110]
            out.update(status="DOWN", detail=f"no response ({msg})", http=None)
            return out
        body = b""
        try:
            with open(body_path, "rb") as f:
                body = f.read(1200)
        except OSError:
            pass
        status, detail = classify(code, ctype, body)
        out.update(status=status, http=code, latency_ms=latency, detail=detail)
    except subprocess.TimeoutExpired:
        out.update(detail=f"timeout >{timeout}s", latency_ms=timeout * 1000)
    except FileNotFoundError:
        raise SystemExit("curl is required for probing")
    finally:
        try:
            os.unlink(body_path)
        except OSError:
            pass
    return out


def main() -> int:
    global TIMEOUT, WORKERS
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="max URLs to probe (0 = all)")
    ap.add_argument("--only", choices=["all", "new", "down"], default="all")
    ap.add_argument("--recheck-down", action="store_true")
    ap.add_argument("--timeout", type=int, default=TIMEOUT)
    ap.add_argument("--workers", type=int, default=WORKERS)
    args = ap.parse_args()
    TIMEOUT, WORKERS = args.timeout, args.workers

    with open(os.path.join(DATA, "servers.json"), encoding="utf-8") as f:
        servers = json.load(f)["servers"]
    curated_path = os.path.join(DATA, "curated.json")
    if os.path.exists(curated_path):
        servers = json.load(open(curated_path, encoding="utf-8")) + servers
    prev_path = os.path.join(DATA, "probe.json")
    prev = {}
    if os.path.exists(prev_path):
        try:
            prev = json.load(open(prev_path, encoding="utf-8")).get("urls", {})
        except Exception:  # noqa: BLE001
            prev = {}

    urls: list[str] = []
    for s in servers:
        for r in s.get("remotes") or []:
            u = (r.get("url") or "").strip()
            if u and u not in urls:
                urls.append(u)
    if args.only == "new":
        urls = [u for u in urls if u not in prev]
    if args.recheck_down or args.only == "down":
        urls = [u for u in urls if (prev.get(u) or {}).get("status") == "DOWN"]
        WORKERS = min(WORKERS, 8)
    if args.limit:
        urls = urls[: args.limit]
    print(f"[probe] {len(urls)} endpoints, {args.workers} workers, timeout {TIMEOUT}s", flush=True)

    results: dict[str, dict] = dict(prev)
    started = time.time()
    done = 0

    def snapshot() -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        tally: dict[str, int] = {}
        for r in results.values():
            tally[r["status"]] = tally.get(r["status"], 0) + 1
        lat = sorted(r["latency_ms"] for r in results.values() if r.get("latency_ms"))
        stats = {
            "checked_at": now,
            "urls_total": len(results),
            "urls_probed_this_run": done,
            "status": tally,
            "latency_ms": {
                "p50": lat[len(lat) // 2] if lat else None,
                "p90": lat[int(len(lat) * 0.9)] if lat else None,
                "max": lat[-1] if lat else None,
            },
            "duration_s": round(time.time() - started, 1),
        }
        with open(prev_path, "w", encoding="utf-8") as f:
            json.dump({"stats": stats, "urls": results}, f, ensure_ascii=False, indent=1)
        return stats

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futs = [pool.submit(probe, u, args.timeout) for u in urls]
        for i, fut in enumerate(as_completed(futs), 1):
            r = fut.result()
            results[r["url"]] = r
            done = i
            if i % 50 == 0:
                snapshot()
                print(f"  {i}/{len(urls)} ({time.time() - started:.0f}s)", flush=True)

    stats = snapshot()
    print(f"[probe] {json.dumps(stats)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
