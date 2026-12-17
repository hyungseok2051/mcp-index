#!/usr/bin/env python3
"""Static site generator for MCP Index.

Reads data/servers.json, data/probe.json, data/github.json, data/curated.json and writes a
complete static site to dist/ with zero runtime dependencies (plain HTML, one CSS file, one JS
file, one JSON search index).

Usage:
  python3 scripts/build.py            # writes dist/
  SITE_URL=https://example.com python3 scripts/build.py
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
DIST = os.path.join(ROOT, "dist")
ASSETS = os.path.join(ROOT, "assets")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content  # noqa: E402
import korea_guides  # noqa: E402
import taxonomy  # noqa: E402

# The hosted server behind the client setup guide set (endpoint, listings). One place, so a URL change
# is a one-line edit rather than ten.
MCP_LINKS = korea_guides.MCP

DEFAULT_CONFIG = {
    "name": "MCP Index",
    "tagline": "Every MCP server, measured weekly.",
    "base_url": "https://mcp-index.pages.dev",
    "base_path": "",
    "repo": "https://github.com/hyungseok2051/mcp-index",
    "contact_email": "hello@example.com",
    "probe_note": "Every remote endpoint is called once a week from a single location. A status is "
                  "a snapshot, not a guarantee.",
}


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


CONFIG = {**DEFAULT_CONFIG, **load_json(os.path.join(ROOT, "config.json"), {})}
CONFIG["base_url"] = os.environ.get("SITE_URL", CONFIG["base_url"]).rstrip("/")
BASE_PATH = os.environ.get("BASE_PATH", CONFIG["base_path"]).rstrip("/")
BUILT_CATS: set[str] = set()   # categories that actually get a page (>= 3 servers)

# ---------------------------------------------------------------- helpers


def e(text) -> str:
    return html.escape(str(text or ""), quote=True)


def A(path: str) -> str:
    """Internal link with the configured base path."""
    if not path.startswith("/"):
        path = "/" + path
    return BASE_PATH + path


def absu(path: str) -> str:
    return CONFIG["base_url"] + A(path)


def truncate(text: str, n: int = 158) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if len(text) <= n:
        return text
    cut = text[: n - 1].rsplit(" ", 1)[0]
    return cut.rstrip(",;:.") + "…"


def fmt_date(iso: str, short: bool = False) -> str:
    if not iso:
        return "—"
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return iso[:10]
    return dt.strftime("%d %b %Y") if not short else dt.strftime("%d %b")


def days_since(iso: str) -> int | None:
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (datetime.now(timezone.utc) - dt).days


GENERIC_TITLES = {
    "site", "app", "tool", "tools", "api", "apis", "docs", "doc", "home", "page", "mcp", "server",
    "chat", "data", "search", "agent", "hub", "cloud", "kit", "bot", "seo", "studio", "portal",
    "dashboard", "assistant", "index", "directory", "platform", "service", "services", "ai", "test",
    "demo", "app mcp", "mcp server", "tools mcp", "default", "main", "core", "base",
}

STATUS_META = {
    "UP": ("b-up", "Live"),
    "AUTH_REQUIRED": ("b-auth", "Key required"),
    "DOWN": ("b-down", "No response"),
    "UNCHECKED": ("b-plain", "Unchecked"),
}


def status_badge(status: str, long_word: bool = False) -> str:
    cls, label = STATUS_META.get(status, STATUS_META["UNCHECKED"])
    return f'<span class="badge {cls}"><span class="dot"></span>{label}</span>'


def latency_badge(ms) -> str:
    return f'<span class="badge b-plain">{ms} ms</span>' if isinstance(ms, int) else \
        '<span class="badge b-plain">— ms</span>'


def write(path: str, body: str) -> None:
    full = os.path.join(DIST, path.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(body)


# ---------------------------------------------------------------- load & derive


def load_data():
    servers = load_json(os.path.join(DATA, "servers.json"), {}).get("servers", [])
    probe = load_json(os.path.join(DATA, "probe.json"), {})
    github = load_json(os.path.join(DATA, "github.json"), {}).get("repos", {})
    curated = load_json(os.path.join(DATA, "curated.json"), [])

    by_url = probe.get("urls", {})
    for s in servers:
        enrich_server(s, by_url, github, curated=False)
    for c in curated:
        c.setdefault("namespace", c["name"].split("/")[0])
        c.setdefault("short", c["name"].split("/")[-1])
        ns_slug = slugify(c["namespace"])
        short_slug = slugify(c["short"])
        c.update({
            "id": f"{ns_slug}/{short_slug}",
            "namespace_slug": ns_slug,
            "short_slug": short_slug,
        })
        c.setdefault("source", "curated")
        enrich_server(c, by_url, github, curated=True)
    servers = [s for s in curated] + servers
    return servers, probe.get("stats", {})


def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower())
    return re.sub(r"-{2,}", "-", s).strip("-") or "x"


def enrich_server(s: dict, by_url: dict, github: dict, curated: bool = False) -> None:
    remotes = s.get("remotes") or []
    statuses = []
    best = None
    for r in remotes:
        p = by_url.get(r.get("url") or "")
        if not p:
            continue
        st = p.get("status") or "UNCHECKED"
        statuses.append(st)
        rank = {"UP": 0, "AUTH_REQUIRED": 1, "DOWN": 2}.get(st, 3)
        if best is None or rank < best[0]:
            best = (rank, p, r)
    if best:
        s["status"] = best[1]["status"]
        s["latency"] = best[1].get("latency_ms")
        s["http"] = best[1].get("http")
        s["detail"] = best[1].get("detail")
        s["endpoint"] = best[2].get("url")
        s["transport"] = best[2].get("type")
    elif remotes:
        s["status"] = "UNCHECKED"
        s["latency"] = None
        s["http"] = None
        s["detail"] = ""
        s["endpoint"] = remotes[0].get("url")
        s["transport"] = remotes[0].get("type")
    else:
        s["status"] = "LOCAL"
        s["latency"] = None
        s["http"] = None
        s["detail"] = ""
        s["endpoint"] = ""
        s["transport"] = (s.get("packages") or [{}])[0].get("transport") or "stdio"
    s["remote"] = bool(remotes)
    s["auth"] = s["status"] == "AUTH_REQUIRED" or any(r.get("has_secret") for r in remotes)
    gh = github.get(s.get("github") or "")
    s["gh"] = None if (not gh or gh.get("missing")) else gh
    s["stars"] = (s["gh"] or {}).get("stars")
    s["license"] = (s["gh"] or {}).get("license") or ""
    s["pushed_at"] = (s["gh"] or {}).get("pushed_at") or ""
    s["archived"] = bool((s["gh"] or {}).get("archived"))
    q = s.get("quality") or {"indexable": True, "reasons": []}
    reasons = list(q.get("reasons") or [])
    if s["title"].strip().lower() in GENERIC_TITLES or len(s["title"].strip()) < 3:
        if "generic-title" not in reasons:
            reasons.append("generic-title")
    age = days_since(s.get("updated"))
    # design-doc gate 4: probe alive OR updated in the last 90 days
    if s["remote"] and s["status"] == "DOWN" and (age is None or age > 120):
        reasons.append("dead-and-stale")
    s["indexable"] = (not reasons) and bool(s.get("description"))
    s["quality"] = {"indexable": s["indexable"], "reasons": reasons}
    s["url"] = f"/servers/{s['namespace_slug']}/{s['short_slug']}/"
    s["cat_label"] = dict((c[0], c[1]) for c in taxonomy.CATEGORIES).get(s.get("category"), "Other")


# ---------------------------------------------------------------- layout

NAV = [
    ("/servers/", "Servers"),
    ("/categories/", "Categories"),
    ("/collections/", "Collections"),
    ("/clients/", "Clients"),
    ("/guides/", "Guides"),
    ("/tools/config-builder/", "Tools"),
]

# A category or collection page below these sizes is a filter view with very little substance; it stays
# reachable but out of the index, per the AdSense quality rule (no thin pages in the index).
CATEGORY_INDEX_MIN = 12
COLLECTION_INDEX_MIN = 8


def layout(title: str, description: str, body: str, path: str, *, noindex: bool = False,
           current: str = "", jsonld: str = "", extra_head: str = "", og_type: str = "website") -> str:
    canonical = absu(path)
    nav_html = "".join(
        f'<a href="{A(href)}"{" aria-current=\"page\"" if current == href else ""}>{label}</a>'
        for href, label in NAV
    )
    robots = '<meta name="robots" content="noindex, follow">' if noindex else \
        '<meta name="robots" content="index, follow, max-image-preview:large">'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(truncate(description))}">
<link rel="canonical" href="{canonical}">
{robots}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{e(CONFIG['name'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(truncate(description))}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(truncate(description))}">
<link rel="stylesheet" href="{A('/assets/style.css')}">
<link rel="alternate" type="application/rss+xml" title="{e(CONFIG['name'])}" href="{A('/feed.xml')}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%232563eb'/%3E%3Ctext x='16' y='22' font-size='16' font-family='sans-serif' font-weight='700' fill='white' text-anchor='middle'%3EM%3C/text%3E%3C/svg%3E">
{extra_head}
<script type="application/ld+json">{jsonld}</script>
<script>window.SITE_BASE="{BASE_PATH}";</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site">
  <div class="wrap bar">
    <a class="logo" href="{A('/')}"><span class="mark">M</span>{e(CONFIG['name'])}</a>
    <nav class="main">{nav_html}</nav>
    <div class="tools">
      <a class="chip" href="{A('/servers/')}" style="text-decoration:none">Search</a>
      <button class="iconbtn" id="theme-toggle" aria-label="Toggle theme">☾</button>
    </div>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site">
  <div class="wrap">
    <div class="cols">
      <div>
        <a class="logo" href="{A('/')}" style="margin-bottom:10px"><span class="mark">M</span>{e(CONFIG['name'])}</a>
        <p style="max-width:330px;line-height:1.6">{e(CONFIG['tagline'])} Built from the official MCP
        Registry and a weekly HTTP probe. No tracking scripts, no external fonts.</p>
      </div>
      <div>
        <h4>Directory</h4>
        <a href="{A('/servers/')}">All servers</a>
        <a href="{A('/categories/')}">Categories</a>
        <a href="{A('/collections/')}">Collections</a>
        <a href="{A('/new/')}">Recently updated</a>
      </div>
      <div>
        <h4>Setup</h4>
        <a href="{A('/clients/claude-code/')}">Claude Code</a>
        <a href="{A('/clients/cursor/')}">Cursor</a>
        <a href="{A('/clients/vscode/')}">VS Code</a>
        <a href="{A('/guides/korea-data-mcp/')}">korea-data-mcp setup</a>
        <a href="{A('/guides/')}">All guides</a>
        <a href="{A('/tools/config-builder/')}">Config builder</a>
      </div>
      <div>
        <h4>Site</h4>
        <a href="{A('/about/')}">About</a>
        <a href="{A('/methodology/')}">How we check</a>
        <a href="{A('/submit/')}">Submit a server</a>
        <a href="{A('/privacy/')}">Privacy</a>
        <a href="{A('/terms/')}">Terms</a>
        <a href="{A('/submit/#contact')}">Contact</a>
      </div>
    </div>
    <div class="fine">
      Data: official MCP Registry (registry.modelcontextprotocol.io) and GitHub public API, enriched with
      our own weekly HTTP probe. Servers are listed because they are public; a listing is not an
      endorsement. Corrections and removal requests:
      <a href="mailto:{e(CONFIG['contact_email'])}">{e(CONFIG['contact_email'])}</a>.
      <span id="foot-updated">Last build {datetime.now(timezone.utc).strftime('%d %b %Y %H:%M UTC')}</span>.
      <a href="{A('/terms/')}">Terms</a>
    </div>
  </div>
</footer>
<script src="{A('/assets/app.js')}" defer></script>
</body>
</html>"""


def search_block(selected_cat="all", cats=None) -> str:
    cat_opts = '<option value="all">All categories</option>' + "".join(
        f'<option value="{slug}">{e(label)}</option>' for slug, label in cats
    )
    return f"""
<div class="searchbar">
  <span class="mag">⌕</span>
  <input id="search-input" type="search" placeholder="Search 900+ servers by name, vendor or task…"
         aria-label="Search servers" autocomplete="off">
  <kbd>/</kbd>
</div>
<div class="chips">
  <button class="chip" data-status="all" aria-pressed="true">All</button>
  <button class="chip" data-status="live" aria-pressed="false">Live now</button>
  <button class="chip" data-status="auth" aria-pressed="false">Key required</button>
  <button class="chip" data-status="down" aria-pressed="false">No response</button>
  <select id="category-select" class="chip" aria-label="Category" style="padding:7px 10px">{cat_opts}</select>
  <select id="sort-select" class="chip" aria-label="Sort" style="padding:7px 10px">
    <option value="relevance">Sort: relevance</option>
    <option value="latency">Sort: fastest</option>
    <option value="stars">Sort: stars</option>
    <option value="updated">Sort: recently updated</option>
    <option value="name">Sort: A–Z</option>
  </select>
</div>
"""


def server_card(s: dict) -> str:
    star = f" · ★ {s['stars']:,}" if s.get("stars") else ""
    ours = '<span class="badge b-feat">Our server</span>' if s.get("operator") else ""
    return f"""<a class="card" href="{A(s['url'])}">
  <h3>{e(s['title'])}</h3>
  <p>{e(truncate(s['description'], 132))}</p>
  <div class="meta">{status_badge(s['status'])}{latency_badge(s['latency'])}
  <span class="badge b-plain">{e(s['cat_label'])}{star}</span>{ours}</div>
</a>"""


def server_row(s: dict, show_cat: bool = True) -> str:
    cat = f"<td>{e(s['cat_label'])}</td>" if show_cat else ""
    return f"""<tr>
  <td><a href="{A(s['url'])}"><strong>{e(s['title'])}</strong></a><br>
      <span style="color:var(--faint);font-size:12px;font-family:var(--mono)">{e(s['name'])}</span></td>
  <td>{status_badge(s['status'])}</td>
  <td class="num">{s['latency'] if s['latency'] is not None else '—'} ms</td>
  {cat}
  <td class="num">{('★ ' + format(s['stars'], ',')) if s.get('stars') else '—'}</td>
  <td>{fmt_date(s['updated'])}</td>
</tr>"""


# ---------------------------------------------------------------- pages


def page_home(servers, stats) -> None:
    total = len(servers)
    up = sum(1 for s in servers if s["status"] == "UP")
    auth = sum(1 for s in servers if s["status"] == "AUTH_REQUIRED")
    down = sum(1 for s in servers if s["status"] == "DOWN")
    lat = sorted(s["latency"] for s in servers if isinstance(s["latency"], int))
    median = lat[len(lat) // 2] if lat else 0
    checked = stats.get("checked_at") or ""

    cats = [(slug, label) for slug, label, _ in taxonomy.CATEGORIES
            if sum(1 for s in servers if s.get("category") == slug) >= 5]
    cat_counts = Counter(s.get("category") for s in servers)

    featured = sorted(
        [s for s in servers if s.get("featured")],
        key=lambda s: (not s.get("operator"), -(s.get("stars") or 0)),
    )[:1]
    pool = [s for s in servers if s["indexable"] and s["status"] == "UP"
            and s["id"] not in {f["id"] for f in featured}]
    pool.sort(key=lambda s: (-(s.get("stars") or 0), s["latency"] if isinstance(s["latency"], int) else 9999))
    used_cats = {f.get("category") for f in featured}
    for s in pool:                      # one per category, so the row shows the breadth of the index
        if s.get("category") in used_cats:
            continue
        featured.append(s)
        used_cats.add(s.get("category"))
        if len(featured) >= 6:
            break
    ids = {f["id"] for f in featured}
    for s in pool:                      # fill up if fewer categories than slots
        if s["id"] in ids or len(featured) >= 6:
            continue
        featured.append(s)
        ids.add(s["id"])
    featured = featured[:6]

    recent = sorted([s for s in servers if s["indexable"]], key=lambda s: s.get("updated") or "", reverse=True)[:12]

    body = f"""
<div class="wrap">
  <section class="hero" style="border:0">
    <p class="eyebrow">Official registry · weekly health probe</p>
    <h1>MCP servers that answer, not just exist.</h1>
    <p class="lede">A directory of {total:,} Model Context Protocol servers pulled from the official
    registry — with the one thing other directories skip: we call every remote endpoint each week and
    publish the result. Live, key required, or no response at all.</p>
    <div class="kpis">
      <div class="kpi"><b>{total:,}</b><span>servers listed</span></div>
      <div class="kpi"><b>{up:,}</b><span>answered last probe</span></div>
      <div class="kpi"><b>{auth:,}</b><span>key required</span></div>
      <div class="kpi"><b>{median} ms</b><span>median latency</span></div>
    </div>
    <p style="font-size:13px;color:var(--faint);margin:10px 0 0">
      Last probe {fmt_date(checked)} {checked[11:16]} UTC · {down} endpoints did not answer ·
      <a href="{A('/methodology/')}">how the check works</a></p>
  </section>

  <section style="border:0;padding-top:6px">
    {search_block(cats=cats)}
    <div id="no-results" class="empty" hidden>No server matches these filters. Try a broader term, or
      <a href="{A('/servers/')}">browse everything</a>.</div>
    <noscript><p class="note">Search needs JavaScript. Without it, browse the
      <a href="{A('/servers/')}">full table</a> or a category page.</p></noscript>
    <div id="results" class="grid three"></div>
    <div style="text-align:center;margin-top:22px">
      <button id="load-more" class="chip" hidden>Show more</button>
    </div>
    <p style="text-align:center;color:var(--faint);font-size:13px;margin-top:14px">
      Showing results for <span id="result-count">{total:,}</span> servers —
      <a href="{A('/servers/')}">table view</a></p>
  </section>

  <section>
    <h2>Featured this week</h2>
    <p class="sub">One live endpoint per category, ranked by GitHub stars where we have them and by
    measured latency everywhere. Not a ranking of quality — the rule is on
    <a href="{A('/methodology/')}">methodology</a>.</p>
    <div class="grid three">
      {"".join(server_card(s) for s in featured)}
    </div>
  </section>

  <section>
    <h2>Browse by category</h2>
    <p class="sub">{len(cats)} categories, ordered by how many servers they hold.</p>
    <div class="grid four">
      {"".join(f'<a class="card" href="{A("/categories/" + slug + "/")}"><h3>{e(label)}</h3><p>{cat_counts[slug]} servers</p></a>' for slug, label in sorted(cats, key=lambda c: -cat_counts[c[0]]))}
    </div>
  </section>

  <section>
    <h2>Recently updated</h2>
    <p class="sub">Servers whose registry entry changed most recently — a rough proxy for who is
    actively working on their server.</p>
    <div class="tablewrap">
      <table class="data">
        <thead><tr><th>Server</th><th>Status</th><th>Latency</th><th>Category</th><th>Stars</th><th>Updated</th></tr></thead>
        <tbody>{"".join(server_row(s) for s in recent)}</tbody>
      </table>
    </div>
  </section>

  <section>
    <h2>Why the status column exists</h2>
    <div class="grid three">
      <div class="card" style="cursor:default">
        <h3>We call, we do not scrape</h3>
        <p>A plain HTTP GET to every advertised endpoint, once a week, from one location. 2xx and the
        normal 4xx answers count as live. 401/403 is "key required", not "broken". Nothing is inferred
        from the registry text.</p>
      </div>
      <div class="card" style="cursor:default">
        <h3>Latency is what you feel</h3>
        <p>Milliseconds to first response byte. An agent that calls a slow server in a loop makes every
        turn slow, so the number is on the card, not buried in a table.</p>
      </div>
      <div class="card" style="cursor:default">
        <h3>Install snippets, per client</h3>
        <p>Each server page carries the exact command or JSON for Claude Code, Cursor, VS Code and the
        desktop app — using the transport the publisher advertises.</p>
      </div>
    </div>
  </section>

  <section>
    <h2>Read before you connect</h2>
    <p class="sub">Editorial guides from the same data we collect, and a free tool that catches the
    mistakes which stop a server from starting.</p>
    <div class="card" style="display:flex;gap:18px;align-items:center;justify-content:space-between;flex-wrap:wrap;cursor:default;margin-bottom:12px">
      <div>
        <h3 style="margin:0 0 4px">MCP config builder &amp; validator</h3>
        <p style="max-width:600px">Paste a <code class="inline">claude_desktop_config.json</code> and get
        the exact line of a JSON error, the client-specific mistakes, and a copy-ready version for
        another client. Runs entirely in your browser.</p>
      </div>
      <a class="chip" href="{A('/tools/config-builder/')}" style="text-decoration:none">Open the tool →</a>
    </div>
    <div class="grid three">
      {''.join(f'<a class="card" href="{A("/guides/" + x["slug"] + "/")}"><h3>{e(x["title"])}</h3><p>{e(truncate(x["description"], 120))}</p><div class="meta"><span class="badge b-plain">{e(x.get("tag", "Guide"))}</span></div></a>' for x in sorted([g for g in content.GUIDES if g.get("kind") != "Setup guide"], key=lambda x: (x["date"], x["slug"]), reverse=True)[:3])}
    </div>
    <p style="margin-top:14px"><a href="{A('/guides/')}">All {len(content.GUIDES)} guides →</a></p>
  </section>

  <section>
    <h2>Start with your client</h2>
    <div class="grid four">
      {''.join(f'<a class="card" href="{A("/clients/" + c["slug"] + "/")}"><h3>{e(c["name"])}</h3><p>{e(truncate(c["tagline"], 80))}</p></a>' for c in content.CLIENTS[:8])}
    </div>
  </section>

  <section>
    <h2>Are you the publisher?</h2>
    <p class="sub">If a server of yours is listed as “no response”, the fix is usually a restart — and
    a re-check. Claiming a listing gets you a verified badge and a spot at the top of its category.</p>
    <p><a class="chip" href="{A('/submit/')}" style="text-decoration:none">See how listing works →</a></p>
  </section>
</div>
"""
    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": CONFIG["name"],
        "url": CONFIG["base_url"] + BASE_PATH + "/",
        "description": CONFIG["tagline"],
        "potentialAction": {
            "@type": "SearchAction",
            "target": absu("/servers/") + "?q={search_term_string}",
            "query-input": "required name=search_term_string",
        },
    }, ensure_ascii=False)
    write("/index.html", layout(
        f"{CONFIG['name']} — {total:,} MCP servers, health-checked weekly",
        f"Directory of {total:,} MCP servers from the official registry with a weekly live probe: "
        f"reachability, latency, install snippets for Claude Code, Cursor and VS Code, plus GitHub "
        f"activity. {up} answered the last check.",
        body, "/", current="/", jsonld=jsonld))


def page_servers_index(servers) -> None:
    cats = [(slug, label) for slug, label, _ in taxonomy.CATEGORIES
            if sum(1 for s in servers if s.get("category") == slug) >= 3]
    ordered = sorted(servers, key=lambda s: (s["status"] != "UP", -(s.get("stars") or 0),
                                             s["latency"] if isinstance(s["latency"], int) else 9999))
    rows = "".join(server_row(s) for s in ordered[:500])
    body = f"""
<div class="wrap">
  <section style="padding-top:26px">
    <p class="eyebrow">All servers</p>
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 8px">The full index</h1>
    <p class="sub">Every server we ingested, with the status we measured. Sort and filter; the search
    box on the home page does the same thing with a card layout.</p>
    {search_block(cats=cats)}
    <div id="no-results" class="empty" hidden>No server matches these filters.</div>
    <div id="results" class="grid three"></div>
    <div style="text-align:center;margin:20px 0 8px"><button id="load-more" class="chip" hidden>Show more</button></div>
  </section>
  <section>
    <h2>Table view</h2>
    <p class="sub">The first 500 of {len(servers):,} entries, live endpoints first — use the search
    boxes above for the rest, or the category pages.</p>
    <div class="tablewrap">
      <table class="data">
        <thead><tr><th>Server</th><th>Status</th><th>Latency</th><th>Category</th><th>Stars</th><th>Updated</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
  </section>
</div>
"""
    write("/servers/index.html", layout(
        f"All MCP servers ({len(servers):,}) — status and latency",
        f"The complete list of {len(servers):,} MCP servers in this index with weekly probe status, "
        f"latency, category and GitHub stars.", body, "/servers/", current="/servers/", noindex=True))


CATEGORY_USE = {
    "databases": "inspecting a schema, running a read query, checking indexes",
    "dev-tools": "reading a repository, triaging an issue, following a CI run",
    "ai-models": "listing models, routing a prompt, generating embeddings",
    "finance": "pulling prices, reading filings, reconciling an invoice",
    "media": "fetching a transcript, generating an image, indexing a playlist",
    "browser-automation": "opening a page, extracting a table, taking a screenshot",
    "ecommerce": "reading a product catalogue, checking stock, pulling orders",
    "productivity": "searching notes, drafting a message, creating a task",
    "docs-knowledge": "looking up a reference page, retrieving a document chunk",
    "marketing-seo": "reading search performance, researching keywords, checking a campaign",
    "maps-travel": "geocoding an address, comparing routes, checking opening hours",
    "legal-gov": "reading a statute, checking a filing, querying public data",
    "web-search": "searching the web, fetching a page, comparing sources",
    "security": "checking a dependency, reading a CVE, auditing a policy",
    "data-analytics": "reading a metric, running a cohort query, checking a dashboard",
    "design": "reading a design file, exporting an asset, generating a variant",
    "health-science": "searching literature, reading a trial record, checking a compound",
    "language": "translating text, checking a term, localising a string",
    "education": "building a study set, explaining a topic, checking an answer",
    "files-storage": "listing files, converting a document, extracting text from a scan",
    "other": "whatever the publisher built it for",
}


def server_prose(s: dict) -> str:
    """Original text about the server: what it is good for, and what to check first."""
    cat_use = CATEGORY_USE.get(s.get("category"), CATEGORY_USE["other"])
    parts = []
    if s["status"] == "UP":
        parts.append(
            f"<p>The endpoint answered our check in {s['latency']} ms with HTTP {s['http']}, so the "
            f"service was up at the time of measurement and needs no credentials for a basic request. "
            f"That makes it the cheapest kind of server to evaluate: point a client at the URL and "
            f"look at the tool list before you build anything around it. Typical work here is "
            f"{cat_use}.</p>")
    elif s["status"] == "AUTH_REQUIRED":
        parts.append(
            f"<p>The endpoint answered with an authentication challenge "
            f"({e(s.get('detail') or 'auth required')}), which is the healthy answer for a server that "
            f"needs a key or an OAuth handshake. The service is up; you need an account before the "
            f"first tool call. Budget that step — most of the time lost with servers in this category "
            f"is spent on sign-up, scopes and key rotation rather than on the config.</p>")
    elif s["status"] == "DOWN":
        parts.append(
            f"<p><strong>Our last check got no usable answer</strong> "
            f"({e(s.get('detail') or 'no response')}). That can mean the server is retired, the host is "
            f"down, or the endpoint moved. Treat it as unavailable until the publisher confirms "
            f"otherwise, and prefer one of the alternatives below rather than debugging a client "
            f"against an endpoint that is not answering.</p>")
    elif s["status"] == "LOCAL":
        parts.append(
            "<p>This is a local package rather than a hosted endpoint: the client starts it on your "
            "machine, so availability depends on your runtime, not on a publisher's uptime.</p>")
    else:
        parts.append(
            "<p>This endpoint has not been reached by our probe yet — the next scheduled run will "
            "publish a status here.</p>")

    if s["auth"] and s["status"] != "AUTH_REQUIRED":
        parts.append(
            "<p>The publisher’s own configuration asks for a header, so expect a key even though the "
            "probe got a plain answer.</p>")

    updated_days = days_since(s.get("updated"))
    if updated_days is not None:
        if updated_days <= 14:
            fresh = "updated in the last two weeks, which usually means the publisher is still working on it"
        elif updated_days <= 90:
            fresh = f"last updated {updated_days} days ago"
        elif updated_days <= 365:
            fresh = f"last updated {updated_days} days ago — check the repository before relying on it"
        else:
            fresh = "more than a year old — treat the feature list as historical"
        stars = f" with {s['stars']:,} GitHub stars" if s.get("stars") else ""
        parts.append(f"<p>Registry entry is {fresh}{stars}. Version {e(s['version'] or 'unknown')}.</p>")

    if s.get("gh") and s["gh"].get("archived"):
        parts.append("<p><strong>The repository is archived.</strong> The code will not receive fixes; "
                     "a hosted endpoint may keep running, but plan a replacement.</p>")
    return "".join(parts)


def code_block(code: str) -> str:
    return ('<div class="code"><button class="copy" type="button">copy</button>'
            f"<pre>{e(code)}</pre></div>")


def snippets(s: dict) -> tuple[str, str]:
    name = s["short_slug"]
    url = s.get("endpoint") or ""
    transport = (s.get("transport") or "streamable-http").lower()
    pkg = (s.get("packages") or [{}])[0]
    if s["remote"]:
        claude = f"claude mcp add --transport {'sse' if transport == 'sse' else 'http'} {name} {url}"
        cursor = json.dumps({"mcpServers": {name: {"url": url}}}, indent=2)
        vscode = json.dumps({"servers": {name: {"type": "http" if transport != "sse" else "sse",
                                               "url": url}}}, indent=2)
        desktop = json.dumps({"mcpServers": {name: {
            "command": "npx", "args": ["-y", "mcp-remote", url]}}}, indent=2)
    else:
        ident = pkg.get("identifier") or name
        runner = "npx -y" if (pkg.get("type") or "").lower() in ("npm", "node") else "uvx"
        claude = f"claude mcp add {name} -- {runner} {ident}"
        cursor = json.dumps({"mcpServers": {name: {"command": runner.split()[0],
                                                   "args": runner.split()[1:] + [ident]}}}, indent=2)
        vscode = json.dumps({"servers": {name: {"type": "stdio", "command": runner.split()[0],
                                               "args": runner.split()[1:] + [ident]}}}, indent=2)
        desktop = json.dumps({"mcpServers": {name: {"command": runner.split()[0],
                                                     "args": runner.split()[1:] + [ident]}}}, indent=2)
    return claude, {"cursor": cursor, "vscode": vscode, "desktop": desktop, "claude": claude}


def page_server(s: dict, alts: list[dict]) -> None:
    claude, blocks = snippets(s)
    install = f"""
<h2>Install</h2>
<div class="tabs" data-group="install">
  <button role="tab" aria-selected="true" data-tab="cc">Claude Code</button>
  <button role="tab" aria-selected="false" data-tab="cur">Cursor</button>
  <button role="tab" aria-selected="false" data-tab="vs">VS Code</button>
  <button role="tab" aria-selected="false" data-tab="cd">Claude Desktop</button>
</div>
<div data-tabgroup="install">
  <div class="tabpanel" data-tab="cc">{code_block(claude)}
    <p class="note">Add <code class="inline">--scope user</code> to keep it across projects, or
    <code class="inline">--scope project</code> to commit it with the repository.</p></div>
  <div class="tabpanel" data-tab="cur" hidden>{code_block(blocks["cursor"])}
    <p class="note">Save as <code class="inline">.cursor/mcp.json</code> in the project or
    <code class="inline">~/.cursor/mcp.json</code> globally, then restart Cursor.</p></div>
  <div class="tabpanel" data-tab="vs" hidden>{code_block(blocks["vscode"])}
    <p class="note">Save as <code class="inline">.vscode/mcp.json</code>, start the server from the MCP
    view, and switch Copilot Chat to Agent mode.</p></div>
  <div class="tabpanel" data-tab="cd" hidden>{code_block(blocks["desktop"])}
    <p class="note">Paste into <code class="inline">claude_desktop_config.json</code> and quit the app
    completely before relaunching. The bridge needs Node.js 18+ installed.</p></div>
</div>
"""

    alt_html = ""
    if alts:
        alt_html = f"""
<h2>Alternatives in {e(s['cat_label'])}</h2>
<div class="grid three">{"".join(server_card(a) for a in alts)}</div>
"""

    cat_link = (f'<a href="{A("/categories/" + s["category"] + "/")}">{e(s["cat_label"])}</a>'
                if s["category"] in BUILT_CATS else e(s["cat_label"]))
    cat_crumb = (f'<a href="{A("/categories/" + s["category"] + "/")}">{e(s["cat_label"])}</a>'
                 if s["category"] in BUILT_CATS else e(s["cat_label"]))
    meta_rows = [
        ("Publisher", e(s["namespace"])),
        ("Version", e(s["version"] or "—")),
        ("Category", cat_link),
        ("Transport", e(s.get("transport") or "—")),
        ("Endpoint", f'<span style="font-family:var(--mono);font-size:12px">{e(s.get("endpoint") or "—")}</span>'),
        ("Registry updated", fmt_date(s.get("updated"))),
        ("Published", fmt_date(s.get("published"))),
    ]
    if s.get("website"):
        meta_rows.append(("Website", f'<a href="{e(s["website"])}" rel="nofollow noopener" target="_blank">visit ↗</a>'))
    if s.get("repository"):
        meta_rows.append(("Repository", f'<a href="{e(s["repository"])}" rel="nofollow noopener" target="_blank">GitHub ↗</a>'))
    if s.get("license"):
        meta_rows.append(("License", e(s["license"])))

    gh_panel = ""
    if s.get("gh"):
        g = s["gh"]
        gh_panel = f"""
<div class="panel" style="margin-top:12px">
  <h3>Repository</h3>
  <dl>
    <dt>Stars</dt><dd class="num">{format(g.get('stars') or 0, ',')}</dd>
    <dt>Forks</dt><dd class="num">{format(g.get('forks') or 0, ',')}</dd>
    <dt>Open issues</dt><dd class="num">{format(g.get('open_issues') or 0, ',')}</dd>
    <dt>Last push</dt><dd>{fmt_date(g.get('pushed_at'))}</dd>
    <dt>License</dt><dd>{e(g.get('license') or '—')}</dd>
    <dt>Language</dt><dd>{e(g.get('language') or '—')}</dd>
  </dl>
</div>"""

    pricing_panel = ""
    pr = s.get("pricing") or {}
    if isinstance(pr, dict) and pr:
        bits = []
        if pr.get("freeTier"):
            bits.append(f"<dt>Free tier</dt><dd>{e(str(pr['freeTier'])[:120])}</dd>")
        if pr.get("model"):
            bits.append(f"<dt>Model</dt><dd>{e(str(pr['model']))}</dd>")
        if pr.get("url"):
            bits.append(f'<dt>Pricing</dt><dd><a href="{e(pr["url"])}" rel="nofollow noopener">page ↗</a></dd>')
        if bits:
            pricing_panel = f'<div class="panel" style="margin-top:12px"><h3>Pricing</h3><dl>{"".join(bits)}</dl></div>'

    oper = ('<span class="badge b-feat">Operator of this site</span>' if s.get("operator") else "")
    feat = ('<span class="badge b-feat">Featured</span>' if s.get("featured") and not s.get("operator") else "")

    body = f"""
<div class="wrap">
  <div class="crumbs"><a href="{A('/')}">Home</a> / <a href="{A('/servers/')}">Servers</a> /
    {cat_crumb}</div>
  <div class="layout">
    <div>
      <div class="head">
        <div>
          <h1>{e(s['title'])}</h1>
          <div class="pub">{e(s['name'])} · v{e(s['version'] or '—')}</div>
        </div>
      </div>
      <div class="statrow">{status_badge(s['status'])}{latency_badge(s['latency'])}
        <span class="badge b-plain">{e(s['cat_label'])}</span>
        <span class="badge b-plain">{'Hosted endpoint' if s['remote'] else 'Local package'}</span>
        {'<span class="badge b-auth">Key required</span>' if s['auth'] else ''}
        {feat}{oper}</div>

      <div class="prose">
        <p style="font-size:17px;color:var(--muted)">{e(s['description'])}</p>
        <h2>What to expect</h2>
        {server_prose(s)}
        {install}
        <h2>Before you connect</h2>
        <ul>
          <li>{'Your queries leave your network and reach <code class="inline">' + e(s.get('endpoint') or s['namespace']) + '</code>; check the publisher’s privacy terms if that matters.' if s['remote'] else 'The package runs locally with your permissions — it can read what your user can read.'}</li>
          <li>{'Authentication is required, so the first call costs an account and a key. Prefer a scoped, revocable key.' if s['auth'] else 'No key is advertised, but a key still limits how much a bad tool call can do.'}</li>
          <li>Read the tool list before granting write access; the argument schema is the real permission surface.</li>
          <li>Status is a weekly snapshot ({fmt_date(CONFIG.get('checked_at') or s.get('updated'))}). If it changes, the next check shows it.</li>
        </ul>
        {alt_html}
        <h2>Details</h2>
        <div class="tablewrap">
          <table class="data"><tbody>
          {"".join(f"<tr><th style='width:180px'>{k}</th><td>{v}</td></tr>" for k, v in meta_rows)}
          </tbody></table>
        </div>
      </div>
    </div>
    <aside>
      <div class="panel">
        <h3>Verification</h3>
        <dl>
          <dt>Status</dt><dd>{status_badge(s['status'])}</dd>
          <dt>HTTP</dt><dd>{s['http'] if s['http'] else '—'}</dd>
          <dt>Latency</dt><dd>{s['latency'] if s['latency'] is not None else '—'} ms</dd>
          <dt>Detail</dt><dd>{e(s.get('detail') or '—')}</dd>
          <dt>Checked</dt><dd>{fmt_date(CONFIG.get('checked_at'))}</dd>
        </dl>
      </div>
      {gh_panel}
      {pricing_panel}
      <div class="panel" style="margin-top:12px">
        <h3>Cite or share</h3>
        <div class="code"><button class="copy" type="button">copy</button><pre>{absu(s['url'])}</pre></div>
      </div>
    </aside>
  </div>
</div>
"""
    ld = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": s["title"],
        "description": truncate(s["description"], 300),
        "url": absu(s["url"]),
        "applicationCategory": "DeveloperApplication",
        "operatingSystem": "Any",
        "softwareVersion": s.get("version") or None,
        "author": {"@type": "Organization" if "." in s["namespace"] else "Person",
                   "name": s["namespace"]},
    }
    if s.get("repository"):
        ld["codeRepository"] = s["repository"]
    if s.get("website"):
        ld["sameAs"] = [s["website"]]
    if s.get("pricing") and isinstance(s["pricing"], dict) and s["pricing"].get("freeTier"):
        ld["offers"] = {"@type": "Offer", "price": "0", "priceCurrency": "USD",
                        "description": str(s["pricing"]["freeTier"])[:200]}
    crumbs = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Servers", "item": absu("/servers/")},
            {"@type": "ListItem", "position": 2, "name": s["cat_label"],
             "item": absu(f"/categories/{s['category']}/")},
            {"@type": "ListItem", "position": 3, "name": s["title"]},
        ],
    }
    jsonld = json.dumps([ld, crumbs], ensure_ascii=False)
    title = f"{s['title']} MCP server — {STATUS_META.get(s['status'], ('', 'status'))[1].lower()}" \
            f"{', ' + str(s['latency']) + ' ms' if s['latency'] else ''}"
    noindex = not s["indexable"]
    write(s["url"] + "index.html", layout(
        title,
        f"{s['title']}: {truncate(s['description'], 120)}. Measured status: "
        f"{STATUS_META.get(s['status'], ('', 'unchecked'))[1]}, latency "
        f"{s['latency'] if s['latency'] is not None else 'n/a'} ms. Install snippets for Claude Code, "
        f"Cursor and VS Code.",
        body, s["url"], noindex=noindex, jsonld=jsonld, og_type="article"))


def page_category(slug: str, label: str, servers: list[dict], all_servers) -> None:
    up = sum(1 for s in servers if s["status"] == "UP")
    auth = sum(1 for s in servers if s["status"] == "AUTH_REQUIRED")
    lat = sorted(s["latency"] for s in servers if isinstance(s["latency"], int))
    median = lat[len(lat) // 2] if lat else None
    blurb = content.CATEGORY_BLURBS.get(slug, f"Servers classified as {label.lower()} by keyword rules "
                                             f"applied to the registry entry.")
    rows = "".join(server_row(s, show_cat=False) for s in sorted(
        servers, key=lambda s: (s["status"] != "UP", -(s.get("stars") or 0),
                                s["latency"] if isinstance(s["latency"], int) else 9999)))
    related = [c for c in taxonomy.CATEGORIES if c[0] != slug and c[0] in BUILT_CATS][:6]
    body = f"""
<div class="wrap">
  <div class="crumbs"><a href="{A('/')}">Home</a> / <a href="{A('/categories/')}">Categories</a> /
    {e(label)}</div>
  <section style="padding-top:10px">
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 10px">{e(label)} MCP servers</h1>
    <p class="sub" style="max-width:760px">{e(blurb)}</p>
    <div class="kpis" style="max-width:640px">
      <div class="kpi"><b>{len(servers)}</b><span>servers</span></div>
      <div class="kpi"><b>{up}</b><span>live last probe</span></div>
      <div class="kpi"><b>{auth}</b><span>need a key</span></div>
      <div class="kpi"><b>{median if median else '—'} ms</b><span>median latency</span></div>
    </div>
  </section>
  <section>
    <div class="tablewrap">
      <table class="data">
        <thead><tr><th>Server</th><th>Status</th><th>Latency</th><th>Stars</th><th>Updated</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
  </section>
  <section>
    <h2>Other categories</h2>
    <div class="chips">
      {"".join(f'<a class="chip" href="{A("/categories/" + c[0] + "/")}" style="text-decoration:none">{e(c[1])}</a>' for c in related)}
    </div>
  </section>
</div>
"""
    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"{label} MCP servers",
        "numberOfItems": len(servers),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": s["title"], "url": absu(s["url"])}
            for i, s in enumerate(servers[:50])
        ],
    }, ensure_ascii=False)
    write(f"/categories/{slug}/index.html", layout(
        f"{label} MCP servers — {len(servers)} indexed, status checked weekly",
        f"{len(servers)} {label.lower()} MCP servers with measured status and latency. {blurb}",
        body, f"/categories/{slug}/", current="/categories/", jsonld=jsonld,
        noindex=len(servers) < CATEGORY_INDEX_MIN))


def page_categories(all_servers) -> None:
    counts = Counter(s.get("category") for s in all_servers)
    up = Counter(s.get("category") for s in all_servers if s["status"] == "UP")
    cards = []
    for slug, label, _ in sorted(taxonomy.CATEGORIES, key=lambda c: -counts[c[0]]):
        n = counts[slug]
        if n < 3:
            continue
        blurb = content.CATEGORY_BLURBS.get(slug, "")
        cards.append(f"""<a class="card" href="{A('/categories/' + slug + '/')}">
          <h3>{e(label)}</h3><p>{e(truncate(blurb, 110))}</p>
          <div class="meta"><span class="badge b-plain">{n} servers</span>
          <span class="badge b-up"><span class="dot"></span>{up[slug]} live</span></div></a>""")
    body = f"""
<div class="wrap">
  <section style="padding-top:26px">
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 8px">Categories</h1>
    <p class="sub">Functional domains, assigned by keyword rules over the registry entry — no model
    calls, so the same server always lands in the same place. Counts include servers whose endpoint did
    not answer.</p>
    <div class="grid three">{"".join(cards)}</div>
  </section>
</div>
"""
    write("/categories/index.html", layout(
        "MCP server categories — databases, dev tools, finance and more",
        "Browse MCP servers by category with live counts and health-check results.", body,
        "/categories/", current="/categories/"))


def page_collections(all_servers) -> None:
    built = build_collections(all_servers)
    cards = "".join(f"""<a class="card" href="{A('/collections/' + c['slug'] + '/')}">
      <h3>{e(c['title'])}</h3><p>{e(truncate(c['tagline'], 110))}</p>
      <div class="meta"><span class="badge b-plain">{len(c['servers'])} servers</span>
      <span class="badge b-up"><span class="dot"></span>{sum(1 for s in c['servers'] if s['status'] == 'UP')} live</span></div></a>"""
                     for c in built)
    body = f"""
<div class="wrap">
  <section style="padding-top:26px">
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 8px">Collections</h1>
    <p class="sub">Curated slices that cut across categories: a use case, a region, or an operational
    property such as “answers without a key”.</p>
    <div class="grid three">{cards}</div>
  </section>
</div>
"""
    write("/collections/index.html", layout(
        "MCP server collections — Korea data, no-key remote servers, dev workflow",
        "Hand-curated MCP server collections with live status: Korea data, databases, web research, "
        "finance, productivity and no-auth remote endpoints.", body, "/collections/", current="/collections/"))


def build_collections(all_servers) -> list[dict]:
    out = []
    for spec in taxonomy.COLLECTIONS:
        if spec.get("special") == "no_auth":
            members = [s for s in all_servers if s["remote"] and not s["auth"] and s["status"] == "UP"]
        elif spec.get("category"):
            members = [s for s in all_servers if s.get("category") == spec["category"]]
        else:
            words = spec.get("match") or []
            members = []
            for s in all_servers:
                blob = " ".join([s["name"], s["title"], s["description"]] + (s.get("tags") or [])).lower()
                if any(w in blob for w in words):
                    members.append(s)
        members = [s for s in members if s.get("indexable", True)]
        if len(members) < spec.get("min", 5):
            continue
        members.sort(key=lambda s: (s["status"] != "UP", -(s.get("stars") or 0),
                                    s["latency"] if isinstance(s["latency"], int) else 9999))
        out.append({**spec, "servers": members})
    return out


def page_collection(c: dict) -> None:
    up = sum(1 for s in c["servers"] if s["status"] == "UP")
    body = f"""
<div class="wrap">
  <div class="crumbs"><a href="{A('/')}">Home</a> / <a href="{A('/collections/')}">Collections</a> /
    {e(c['title'])}</div>
  <section style="padding-top:12px">
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 10px">{e(c['title'])}</h1>
    <p class="sub" style="max-width:780px">{e(c['tagline'])}</p>
    <p style="max-width:780px;color:var(--muted)">{e(c['intro'])}</p>
    <p style="font-size:13px;color:var(--faint)">{len(c['servers'])} servers · {up} live at the last
    check · list rebuilt every build, so it cannot go stale.</p>
  </section>
  <section>
    <div class="grid three">{"".join(server_card(s) for s in c['servers'])}</div>
  </section>
</div>
"""
    write(f"/collections/{c['slug']}/index.html", layout(
        f"{c['title']} — MCP servers", f"{c['tagline']} {len(c['servers'])} servers with weekly status.",
        body, f"/collections/{c['slug']}/", current="/collections/",
        noindex=len(c["servers"]) < COLLECTION_INDEX_MIN))


def page_client(c: dict, servers) -> None:
    # example: a live remote server in a relevant category
    example = None
    for cand in sorted([x for x in servers if x["remote"] and x["status"] == "UP" and not x["auth"]],
                       key=lambda x: -(x.get("stars") or 0)):
        example = cand
        break
    ex_name = example["short_slug"] if example else "my-server"
    ex_url = (example.get("endpoint") if example else "https://example.com/mcp")

    if c["slug"] == "claude-code":
        snippet = f"claude mcp add --transport http {ex_name} {ex_url}"
    elif c["slug"] == "claude-desktop":
        snippet = json.dumps({"mcpServers": {ex_name: {"command": "npx",
                                                        "args": ["-y", "mcp-remote", ex_url]}}}, indent=2)
    elif c["slug"] == "cursor":
        snippet = json.dumps({"mcpServers": {ex_name: {"url": ex_url}}}, indent=2)
    elif c["slug"] == "vscode":
        snippet = json.dumps({"servers": {ex_name: {"type": "http", "url": ex_url}}}, indent=2)
    elif c["slug"] == "windsurf":
        snippet = json.dumps({"mcpServers": {ex_name: {"serverUrl": ex_url}}}, indent=2)
    elif c["slug"] == "cline":
        snippet = json.dumps({"mcpServers": {ex_name: {"url": ex_url, "disabled": False,
                                                        "autoApprove": []}}}, indent=2)
    elif c["slug"] == "codex":
        snippet = f'[mcp_servers.{ex_name}]\nurl = "{ex_url}"'
    else:
        snippet = json.dumps({"mcpServers": {ex_name: {"httpUrl": ex_url}}}, indent=2)

    picks = sorted([s for s in servers if s["remote"] and s["status"] == "UP"],
                   key=lambda s: (s["latency"] if isinstance(s["latency"], int) else 9999))[:6]
    steps = "".join(f"<li>{st}</li>" for st in c["steps"])
    notes = "".join(f"<li>{n}</li>" for n in c["notes"])
    body = f"""
<div class="wrap">
  <div class="crumbs"><a href="{A('/')}">Home</a> / <a href="{A('/clients/')}">Clients</a> / {e(c['name'])}</div>
  <section style="padding-top:12px">
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 10px">MCP servers in {e(c['name'])}</h1>
    <p class="sub" style="max-width:760px">{c['intro']}</p>
  </section>
  <div class="layout">
    <div class="prose">
      <h2>Steps</h2>
      <ol>{steps}</ol>
      <h2>Working example</h2>
      <p>{e(example['title']) if example else 'Any live server'} from this index
      ({status_badge(example['status']) if example else ''}):
      {('<a href="' + A(example['url']) + '">server page</a>') if example else ''}</p>
      {code_block(snippet)}
      <h2>Notes</h2>
      <ul>{notes}</ul>
      <h2>Something to try first</h2>
      <p>Ask the model to list what the server can do, not to do something with it. Tool descriptions
      are written for a model, and reading them through the client is the fastest way to spot a server
      that is broader than you want.</p>
      <h2>Fastest live servers right now</h2>
      <div class="grid three">{"".join(server_card(s) for s in picks[:3])}</div>
    </div>
    <aside>
      <div class="panel">
        <h3>At a glance</h3>
        <dl>
          <dt>Transport</dt><dd>{'HTTP + SSE' if c['slug'] in ('claude-code', 'cursor', 'vscode') else 'via bridge / stdio'}</dd>
          <dt>Config</dt><dd>{'CLI command' if c['slug'] == 'claude-code' else 'JSON file'}</dd>
          <dt>Restart</dt><dd>{'session reload' if c['slug'] == 'claude-code' else 'yes, fully'}</dd>
        </dl>
      </div>
      <div class="panel" style="margin-top:12px">
        <h3>Other clients</h3>
        <dl>{"".join(f'<dt><a href="{A("/clients/" + o["slug"] + "/")}">{e(o["name"])}</a></dt><dd></dd>' for o in content.CLIENTS if o["slug"] != c["slug"])}</dl>
      </div>
    </aside>
  </div>
</div>
"""
    write(f"/clients/{c['slug']}/index.html", layout(
        f"MCP servers in {c['name']} — setup and config",
        f"How to add an MCP server to {c['name']}: {c['tagline']}",
        body, f"/clients/{c['slug']}/", current="/clients/"))


def page_clients(servers) -> None:
    cards = "".join(f"""<a class="card" href="{A('/clients/' + c['slug'] + '/')}">
      <h3>{e(c['name'])}</h3><p>{e(truncate(c['tagline'], 100))}</p></a>""" for c in content.CLIENTS)
    body = f"""
<div class="wrap">
  <section style="padding-top:26px">
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 8px">Client setup</h1>
    <p class="sub">The same server looks different in every client: a URL field here, a command there,
    a different JSON key somewhere else. Each guide shows the exact block for that client, using a live
    server from this index as the example.</p>
    <div class="grid three">{cards}</div>
  </section>
  <section>
    <h2>Which client should you use?</h2>
    <p class="sub" style="max-width:780px">If you only want to try a server, use Claude Code or Cursor:
    both take a remote URL directly, with no bridge process. Claude Desktop needs a Node bridge for
    hosted servers, which adds a failure point. VS Code works well once a workspace is trusted, and its
    input variables keep keys out of the repository.</p>
  </section>
</div>
"""
    write("/clients/index.html", layout(
        "MCP client setup guides — Claude Code, Cursor, VS Code, Windsurf",
        "Step-by-step MCP server setup for Claude Code, Claude Desktop, Cursor, VS Code, Windsurf, "
        "Cline, Codex CLI and Gemini CLI.", body, "/clients/", current="/clients/"))


COMPARE_TOPICS = [
    # topics people actually type as "X vs Y" — product names and data sources with real search demand
    "figma", "notion", "postgres", "postgresql", "playwright", "puppeteer", "docker", "kubernetes",
    "supabase", "stripe", "youtube", "shopify", "slack", "github", "gitlab", "linear", "jira",
    "sentry", "browserbase", "memory", "korea", "naver", "odoo", "erpnext", "transcript", "calendar",
    "gmail", "drive", "pdf", "sqlite", "mongodb", "redis", "clickhouse", "snowflake", "bigquery",
    "airtable", "hubspot", "salesforce", "twilio", "telegram", "discord", "reddit", "arxiv", "pubmed",
    "edgar", "weather", "flight", "tiktok", "instagram", "linkedin", "obsidian", "excel",
]


def pick_pairs(servers: list[dict], limit: int = 24) -> list[tuple[dict, dict]]:
    """Pair servers that share a topic from COMPARE_TOPICS.

    Comparisons exist for questions someone actually asks ("figma mcp server vs ..."), not for every
    pair that happens to sit in the same category. Each pair needs two different publishers, both
    indexed, both answering or requiring a key.
    """
    pool = [s for s in servers if s["indexable"] and s["remote"] and s["status"] != "DOWN"
            and s["title"].strip().lower() not in GENERIC_TITLES and 4 < len(s["title"].strip()) <= 42]
    pairs, seen = [], set()
    for topic in COMPARE_TOPICS:
        group = [s for s in pool if topic in (s["title"] + " " + s["short"]).lower()]
        group.sort(key=lambda s: (-(s.get("stars") or 0),
                                  s["latency"] if isinstance(s["latency"], int) else 9999))
        picked = []
        for s in group:
            if any(s["namespace"] == p["namespace"] for p in picked):
                continue
            picked.append(s)
            if len(picked) == 2:
                break
        if len(picked) < 2:
            continue
        a, b = picked
        key = tuple(sorted([a["id"], b["id"]]))
        if key in seen:
            continue
        seen.add(key)
        pairs.append((a, b))
        if len(pairs) >= limit:
            break
    return pairs


def page_compare(pair: tuple[dict, dict], others: list[dict], slug: str) -> None:
    a, b = pair
    rows = [
        ("Status (weekly probe)", status_badge(a["status"]), status_badge(b["status"])),
        ("Latency", f"{a['latency'] if a['latency'] is not None else '—'} ms",
         f"{b['latency'] if b['latency'] is not None else '—'} ms"),
        ("Authentication", "Key required" if a["auth"] else "None advertised",
         "Key required" if b["auth"] else "None advertised"),
        ("Transport", e(a.get("transport") or "—"), e(b.get("transport") or "—")),
        ("Install", "Hosted endpoint" if a["remote"] else "Local package",
         "Hosted endpoint" if b["remote"] else "Local package"),
        ("GitHub stars", format(a["stars"], ",") if a.get("stars") else "—",
         format(b["stars"], ",") if b.get("stars") else "—"),
        ("License", e(a.get("license") or "—"), e(b.get("license") or "—")),
        ("Last registry update", fmt_date(a.get("updated")), fmt_date(b.get("updated"))),
        ("Publisher", e(a["namespace"]), e(b["namespace"])),
    ]
    table = "".join(f"<tr><th>{k}</th><td>{v1}</td><td>{v2}</td></tr>" for k, v1, v2 in rows)

    def pick_reason(x, y) -> str:
        bits = []
        if x["status"] == "UP" and y["status"] != "UP":
            bits.append("its endpoint answered the last check while the other did not")
        if isinstance(x["latency"], int) and isinstance(y["latency"], int) and x["latency"] < y["latency"] * 0.7:
            bits.append(f"it answers in {x['latency']} ms against {y['latency']} ms")
        if not x["auth"] and y["auth"]:
            bits.append("it needs no key, so you can test it in a minute")
        if (x.get("stars") or 0) > (y.get("stars") or 0) * 2 and x.get("stars"):
            bits.append(f"the repository has {x['stars']:,} stars against {y.get('stars') or 0:,}")
        if (x.get("updated") or "") > (y.get("updated") or ""):
            bits.append(f"its registry entry was updated more recently ({fmt_date(x.get('updated'))})")
        if not bits:
            bits.append("it matches your stack more closely on paper — read both tool lists before choosing")
        return "; ".join(bits[:3])

    body = f"""
<div class="wrap">
  <div class="crumbs"><a href="{A('/')}">Home</a> / <a href="{A('/compare/')}">Compare</a> /
    {e(a['short'])} vs {e(b['short'])}</div>
  <section style="padding-top:12px">
    <h1 style="font-size:30px;letter-spacing:-.02em;margin:0 0 10px">
      {e(a['title'])} vs {e(b['title'])}</h1>
    <p class="sub" style="max-width:780px">Both sit in {e(a['cat_label'])}. The table uses our own
    measurements and public repository data; the recommendation below only follows from those numbers.</p>
  </section>
  <section>
    <div class="tablewrap">
      <table class="data">
        <thead><tr><th style="width:200px"></th>
          <th><a href="{A(a['url'])}">{e(a['title'])}</a></th>
          <th><a href="{A(b['url'])}">{e(b['title'])}</a></th></tr></thead>
        <tbody>{table}</tbody>
      </table>
    </div>
  </section>
  <section class="grid two">
    <div class="card" style="cursor:default">
      <h3>Choose {e(a['title'])} if…</h3>
      <p>{e(pick_reason(a, b))}.</p>
      <p style="margin-top:10px">{e(truncate(a['description'], 200))}</p>
    </div>
    <div class="card" style="cursor:default">
      <h3>Choose {e(b['title'])} if…</h3>
      <p>{e(pick_reason(b, a))}.</p>
      <p style="margin-top:10px">{e(truncate(b['description'], 200))}</p>
    </div>
  </section>
  <section>
    <h2>Other options in {e(a['cat_label'])}</h2>
    <div class="grid three">{"".join(server_card(s) for s in others)}</div>
  </section>
</div>
"""
    write(f"/compare/{slug}/index.html", layout(
        f"{a['title']} vs {b['title']} — status, latency and fit",
        f"Side-by-side comparison of {a['title']} and {b['title']}: measured status, latency, auth, "
        f"licence and repository activity.", body, f"/compare/{slug}/", current="/compare/"))


def page_compare_index(pairs) -> None:
    rows = "".join(
        f'<tr><td><a href="{A("/compare/" + a["short_slug"] + "-vs-" + b["short_slug"] + "/")}">'
        f'{e(a["title"])} vs {e(b["title"])}</a></td><td>{e(a["cat_label"])}</td>'
        f'<td>{status_badge(a["status"])}</td><td>{status_badge(b["status"])}</td></tr>'
        for a, b in pairs)
    body = f"""
<div class="wrap">
  <section style="padding-top:26px">
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 8px">Compare servers</h1>
    <p class="sub">Pairs that people actually mix up: same category, overlapping tools, different
    operational reality. Only pairs where both sides have enough data to compare honestly.</p>
    <div class="tablewrap"><table class="data">
      <thead><tr><th>Comparison</th><th>Category</th><th>First</th><th>Second</th></tr></thead>
      <tbody>{rows}</tbody></table></div>
  </section>
</div>
"""
    write("/compare/index.html", layout(
        "Compare MCP servers side by side", "Head-to-head comparisons of MCP servers in the same "
        "category, using measured status and public repository data.", body, "/compare/",
        current="/compare/", noindex=True))


def page_new(servers) -> None:
    months = defaultdict(list)
    for s in servers:
        if s.get("updated"):
            months[s["updated"][:7]].append(s)
    blocks = []
    for ym in sorted(months, reverse=True)[:4]:
        items = sorted(months[ym], key=lambda s: s["updated"], reverse=True)[:30]
        y, m = ym.split("-")
        blocks.append(f"""<h2>{datetime(int(y), int(m), 1).strftime('%B %Y')}</h2>
        <div class="grid three">{"".join(server_card(s) for s in items)}</div>""")
    body = f"""
<div class="wrap">
  <section style="padding-top:26px">
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 8px">Recently updated</h1>
    <p class="sub">Grouped by the month the registry entry changed. A new version is the best public
    signal that a server is still being maintained.</p>
    <p style="font-size:13px;color:var(--faint)">Want this weekly by mail or RSS?
      <a href="{A('/feed.xml')}">RSS feed</a>.</p>
    {"".join(blocks)}
  </section>
</div>
"""
    write("/new/index.html", layout(
        "New and recently updated MCP servers", "The MCP servers whose registry entries changed most "
        "recently, grouped by month.", body, "/new/", current="/servers/", noindex=True))


def page_tool() -> None:
    body = f"""
<div class="wrap">
  <section style="padding-top:26px">
    <p class="eyebrow">Free tool · nothing is uploaded</p>
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 10px">MCP config builder &amp; validator</h1>
    <p class="sub" style="max-width:800px">Paste a <code class="inline">claude_desktop_config.json</code>,
    a Cursor <code class="inline">mcp.json</code> or a VS Code <code class="inline">.vscode/mcp.json</code>
    and get three things: the exact line of any JSON error, a list of the mistakes that stop servers
    from starting, and the same servers rewritten for a different client.</p>
  </section>
  <div class="layout">
    <div class="prose">
      <div class="builder">
        <div class="toolbar">
          <label for="cb-target">Client</label>
          <select id="cb-target" aria-label="Target client">
            <option value="claude-desktop">Claude Desktop — claude_desktop_config.json</option>
            <option value="cursor">Cursor — .cursor/mcp.json</option>
            <option value="vscode">VS Code — .vscode/mcp.json</option>
            <option value="claude-code">Claude Code — .mcp.json</option>
            <option value="windsurf">Windsurf — mcp_config.json</option>
            <option value="cline">Cline — cline_mcp_settings.json</option>
          </select>
          <button id="cb-example" class="chip" type="button">Load an example</button>
          <button id="cb-format" class="chip" type="button">Format</button>
          <button id="cb-clear" class="chip" type="button">Clear</button>
        </div>
        <label class="tool-label" for="cb-input">Your config</label>
        <textarea id="cb-input" class="tool-input" spellcheck="false" rows="14"
          placeholder='Paste JSON here, or use “Load an example”.'
          aria-describedby="cb-help"></textarea>
        <p class="tool-help" id="cb-help">Checks run as you type. Nothing leaves this page — the file
        is read by your browser only.</p>
        <div id="cb-report" class="report" aria-live="polite">
          <p class="report-idle">No config checked yet.</p>
        </div>
      </div>

      <div class="builder" style="margin-top:16px">
        <h3 style="margin-top:0">Output for <span id="cb-target-name">Claude Desktop</span></h3>
        <p class="tool-help">The same servers, in the keys that client expects. Copy it into the file
        named above.</p>
        <div class="code"><button class="copy" type="button">copy</button><pre id="cb-output">{""}</pre></div>
        <button id="cb-download" class="chip" type="button">Download as a file</button>
      </div>

      <form id="cb-add" class="builder" style="margin-top:16px" autocomplete="off">
        <h3 style="margin-top:0">Build an entry</h3>
        <div class="fieldgrid">
          <div><label for="cb-name">Server name</label>
            <input id="cb-name" type="text" placeholder="weather-notes" required></div>
          <div><label for="cb-transport">How it runs</label>
            <select id="cb-transport">
              <option value="remote">Remote URL (Streamable HTTP / SSE)</option>
              <option value="npx">Local Node package (npx)</option>
              <option value="uvx">Local Python package (uvx)</option>
              <option value="docker">Container (docker run)</option>
            </select></div>
          <div class="wide" id="cb-url-row"><label for="cb-url">Endpoint URL</label>
            <input id="cb-url" type="text" placeholder="https://example.com/mcp"></div>
          <div class="wide" id="cb-pkg-row" hidden><label for="cb-command">Package or image</label>
            <input id="cb-command" type="text" placeholder="@scope/server@1.2.0"></div>
          <div class="wide" id="cb-args-row" hidden><label for="cb-args">Arguments (one per line)</label>
            <textarea id="cb-args" rows="2" spellcheck="false"></textarea></div>
          <div class="wide"><label for="cb-env">Environment, one KEY=value per line</label>
            <textarea id="cb-env" rows="2" spellcheck="false" placeholder="API_KEY=${{API_KEY}}"></textarea></div>
        </div>
        <button class="chip" type="submit">Add to config</button>
        <p class="tool-help">The entry is added to the config above and validated immediately. Values you
        leave as <code class="inline">${{VAR}}</code> stay references, not secrets.</p>
      </form>

      <h2>Why config errors are so common</h2>
      <p>An MCP config is a single JSON file that four different programs read with four different
      expectations. Claude Desktop wants <code class="inline">mcpServers</code> and refuses a URL; VS Code
      wants <code class="inline">servers</code> and a <code class="inline">type</code>; Windsurf wants
      <code class="inline">serverUrl</code>; Cursor accepts <code class="inline">url</code> and ignores
      half of everything else. When a key is wrong, most clients do not complain — they skip the entry and
      show an empty tool list. That silence is what makes a two-character mistake cost an hour.</p>

      <h2>What this tool checks</h2>
      <p><strong>Syntax.</strong> The file has to parse. Trailing commas, comments and curly quotes pasted
      from a blog post are the three most common causes, and the report points at the line and column
      rather than at the whole file.</p>
      <p><strong>Shape.</strong> One root key the client recognises, an object per server, and a known
      way to start it: a URL or a command. Anything else is reported, including the fragments people
      paste from tutorials — an entry nested one level too deep looks identical to a server named
      “config”.</p>
      <p><strong>Client fit.</strong> The checks change with the client you pick. A URL in a Claude Desktop
      config is flagged because that app cannot load one; <code class="inline">serverUrl</code> in Cursor is
      flagged as an unknown field; a <code class="inline">url</code> without
      <code class="inline">"type": "http"</code> in VS Code is flagged before you spend ten minutes on a
      server that never starts.</p>
      <p><strong>Security smells.</strong> An inline key that looks live, a plain
      <code class="inline">http://</code> endpoint, a variable reference the chosen client will not expand,
      an unpinned <code class="inline">npx -y</code> package, a mounted Docker socket, an
      <code class="inline">autoApprove</code> list wider than it looks. None of these are errors; all of
      them are things to decide on purpose.</p>

      <h2>How the conversion works</h2>
      <p>The parser reduces every entry to one of two things: a process to start, or a URL to call. The
      output stage then writes that back out in the target client’s dialect. A hosted endpoint becomes an
      <code class="inline">mcp-remote</code> bridge for Claude Desktop, a <code class="inline">url</code> for
      Cursor, a typed HTTP server for VS Code. Environment values survive unchanged, so a config that used
      <code class="inline">${{DATABASE_URL}}</code> keeps the reference rather than the secret.</p>
      <p>Conversion is deliberately conservative: unknown fields are dropped, because copying an
      <code class="inline">autoApprove</code> list into a client that honours it is a worse outcome than
      losing a setting you can re-add.</p>

      <h2>What it will not tell you</h2>
      <p>A valid config is not a working server. This tool cannot know whether an endpoint is up (the
      <a href="{A('/servers/')}">directory</a> answers that with a weekly probe), whether a key is
      accepted, whether a tool is safe, or whether the model will choose it well. It also cannot read your
      client’s private settings: if the app does not inherit your PATH, a perfectly valid config still
      fails to start a local package. The <a href="{A('/guides/claude-desktop-config-errors/')}">eleven
      config errors</a> guide covers those cases one by one.</p>

      <h2>Privacy, plainly</h2>
      <p>Everything on this page runs in your browser. There is no submit request, no analytics script and
      no server-side component: the JSON you paste is read by JavaScript on your own machine and never
      sent anywhere. That matters here, because the realistic way people use a validator is by pasting a
      config that still contains a key.</p>
    </div>
    <aside>
      <div class="panel">
        <h3>Report legend</h3>
        <dl>
          <dt><span class="badge b-down">error</span></dt><dd>will not load or will not start</dd>
          <dt><span class="badge b-auth">warning</span></dt><dd>works, but check it</dd>
          <dt><span class="badge b-up">ok</span></dt><dd>passed this check</dd>
        </dl>
      </div>
      <div class="panel" style="margin-top:12px">
        <h3>Files, per client</h3>
        <dl>
          <dt>Claude Desktop</dt><dd>claude_desktop_config.json</dd>
          <dt>Cursor</dt><dd>.cursor/mcp.json</dd>
          <dt>VS Code</dt><dd>.vscode/mcp.json</dd>
          <dt>Claude Code</dt><dd>.mcp.json</dd>
          <dt>Windsurf</dt><dd>mcp_config.json</dd>
          <dt>Cline</dt><dd>cline_mcp_settings.json</dd>
        </dl>
      </div>
      <div class="panel" style="margin-top:12px">
        <h3>Related reading</h3>
        <dl>
          <dt><a href="{A('/guides/mcp-config-fields-reference/')}">Field reference</a></dt><dd></dd>
          <dt><a href="{A('/guides/claude-desktop-config-errors/')}">Desktop errors</a></dt><dd></dd>
          <dt><a href="{A('/guides/mcp-transports-explained/')}">Transports</a></dt><dd></dd>
          <dt><a href="{A('/clients/')}">All clients</a></dt><dd></dd>
        </dl>
      </div>
    </aside>
  </div>
</div>
"""
    ld = [
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": "MCP config builder & validator",
            "applicationCategory": "DeveloperApplication",
            "operatingSystem": "Any",
            "url": absu("/tools/config-builder/"),
            "description": "Validate and generate MCP client configuration files in the browser: "
                           "syntax errors with line numbers, client-specific field checks, and "
                           "conversion between Claude Desktop, Cursor, VS Code, Claude Code, Windsurf "
                           "and Cline.",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "isAccessibleForFree": True,
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": absu("/")},
                {"@type": "ListItem", "position": 2, "name": "Tools"},
            ],
        },
    ]
    write("/tools/config-builder/index.html", layout(
        "MCP config builder & validator — check claude_desktop_config.json for free",
        "Paste an MCP config and get line-accurate JSON errors, client-specific field checks, security "
        "warnings and a copy-ready version for Claude Desktop, Cursor, VS Code, Claude Code, Windsurf "
        "or Cline. Runs entirely in your browser.",
        body, "/tools/config-builder/", current="/tools/config-builder/",
        jsonld=json.dumps(ld, ensure_ascii=False),
        extra_head=f'<script src="{A("/assets/tool.js")}" defer></script>'))


def _guide_body(g: dict) -> str:
    """Guide bodies are hand-written HTML, so a relative link inside one would resolve against
    /guides/<slug>/. Rewrite href="../x/" to the configured absolute path at render time."""
    return re.sub(r'href="\.\./([^"]+)"', lambda m: 'href="' + A("/" + m.group(1)) + '"', g["body"])


def page_guide(g: dict) -> None:
    body = f"""
<div class="wrap">
  <div class="crumbs"><a href="{A('/')}">Home</a> / <a href="{A('/guides/')}">Guides</a> / {e(g['title'])}</div>
  <article class="prose" style="max-width:740px;margin:0 auto">
    <p class="eyebrow" style="margin-top:20px">{e(g.get('kind', 'Guide'))} · updated {fmt_date(g['date'])}</p>
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 14px">{e(g['title'])}</h1>
    <p style="font-size:18px;color:var(--muted)">{e(g['description'])}</p>
    {_guide_body(g)}
    <p style="margin-top:34px"><a href="{A('/servers/')}">Browse live servers →</a>
    &nbsp;·&nbsp; <a href="{A('/tools/config-builder/')}">Check a config →</a></p>
  </article>
</div>
"""
    ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": g["title"],
        "description": g["description"],
        "datePublished": g["date"],
        "dateModified": g["date"],
        "author": {"@type": "Organization", "name": CONFIG["name"]},
        "mainEntityOfPage": absu(f"/guides/{g['slug']}/"),
    }
    write(f"/guides/{g['slug']}/index.html", layout(
        f"{g['title']} — {CONFIG['name']}", g["description"], body,
        f"/guides/{g['slug']}/", current="/guides/", og_type="article",
        jsonld=json.dumps(ld, ensure_ascii=False)))


def page_guides() -> None:
    guides = sorted(content.GUIDES, key=lambda x: (x["date"], x["slug"]), reverse=True)
    tags = sorted({x.get("tag", "Guide") for x in guides})

    def card(x: dict) -> str:
        return (f'<a class="card" href="{A("/guides/" + x["slug"] + "/")}">'
                f'<h3>{e(x["title"])}</h3><p>{e(x["description"])}</p>'
                f'<div class="meta"><span class="badge b-plain">{e(x.get("kind", "Guide"))}</span>'
                f'<span class="badge b-plain">{e(x.get("tag", "Guide"))}</span>'
                f'<span class="badge b-plain">{fmt_date(x["date"])}</span></div></a>')

    body = f"""
<div class="wrap">
  <section style="padding-top:26px">
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 8px">Guides</h1>
    <p class="sub" style="max-width:780px">{len(guides)} write-ups about running MCP servers in real
    setups: transport choices, config files that will not load, credentials, context budgets and
    reviews of the servers people actually install. No affiliate links, no “top 10” lists — every page
    says what it measured or which command it ran.</p>
    <div class="card" style="display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap;cursor:default">
      <div><h3 style="margin:0 0 4px">Config builder &amp; validator</h3>
      <p style="max-width:560px">A free tool on this site: paste an MCP config, get the exact JSON error
      line, the client-specific mistakes and a copy-ready version for another client. Runs in your
      browser.</p></div>
      <a class="chip" href="{A('/tools/config-builder/')}" style="text-decoration:none">Open the tool →</a>
    </div>
    <div class="card" style="display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap;cursor:default">
      <div><h3 style="margin:0 0 4px">korea-data-mcp in 10 AI clients</h3>
      <p style="max-width:560px">One hosted Korean public-data server, ten setup pages: Claude Desktop
      and Code, Cursor, VS Code, Cline, Windsurf, ChatGPT, Zed, Gemini CLI and Codex CLI — the exact
      config each one reads and the first tool call that proves it.</p></div>
      <a class="chip" href="{A('/guides/korea-data-mcp/')}" style="text-decoration:none">Open the set →</a>
    </div>
  </section>
  <section>
    <h2>All guides</h2>
    <p class="sub">Newest first. Topics: {", ".join(e(t) for t in tags)}.</p>
    <div class="grid three">{"".join(card(x) for x in guides)}</div>
  </section>
</div>
"""
    write("/guides/index.html", layout(
        f"MCP guides — {len(guides)} practical write-ups on setup, security and operations",
        "Practical guides to installing, evaluating, securing and operating MCP servers: transport "
        "choice, config errors, credentials, context cost and server reviews.", body,
        "/guides/", current="/guides/"))


KOREA_ROWS = {
    # slug -> (how it is added, where the entry lives)
    "korea-data-mcp-claude-desktop": ("Custom connector: paste the URL, keep the detected OAuth",
                                     "In the app — Customize → Connectors"),
    "korea-data-mcp-claude-code": ("<code class=\"inline\">claude mcp add --transport http</code>",
                                  "<code class=\"inline\">~/.claude.json</code> or project <code class=\"inline\">.mcp.json</code>"),
    "korea-data-mcp-cursor": ("<code class=\"inline\">url</code> entry, then restart",
                             "<code class=\"inline\">.cursor/mcp.json</code> or <code class=\"inline\">~/.cursor/mcp.json</code>"),
    "korea-data-mcp-vscode": ("Add Server → HTTP, or an <code class=\"inline\">mcpServers</code> entry",
                             "<code class=\"inline\">~/.copilot/mcp-config.json</code> or workspace <code class=\"inline\">.mcp.json</code>"),
    "korea-data-mcp-cline": ("Remote Servers tab, or <code class=\"inline\">cline mcp add … --transport http</code>",
                            "<code class=\"inline\">~/.cline/data/settings/cline_mcp_settings.json</code>"),
    "korea-data-mcp-windsurf": ("<code class=\"inline\">devin mcp add</code> + <code class=\"inline\">devin mcp login</code>",
                               "<code class=\"inline\">.devin/mcp_config.json</code> or <code class=\"inline\">~/.config/devin/mcp_config.json</code>"),
    "korea-data-mcp-chatgpt": ("Plugins → Add custom MCP server (Business/Enterprise)",
                              "ChatGPT on the web — no local file"),
    "korea-data-mcp-zed": ("Add Remote Server, or a <code class=\"inline\">context_servers</code> entry",
                          "Zed <code class=\"inline\">settings.json</code>"),
    "korea-data-mcp-gemini-cli": ("<code class=\"inline\">gemini mcp add --transport http</code>",
                                 "<code class=\"inline\">~/.gemini/settings.json</code> as <code class=\"inline\">httpUrl</code>"),
    "korea-data-mcp-codex-cli": ("<code class=\"inline\">codex mcp add --url</code> + <code class=\"inline\">codex mcp login</code>",
                                "<code class=\"inline\">~/.codex/config.toml</code>"),
}


def page_korea_hub() -> None:
    """The index for the ten korea-data-mcp client guides.

    Kept apart from /guides/ so the ten pages read as one setup set instead of ten unrelated articles,
    and so the shared parts (endpoint, the 401 gate, the first tool call) are stated once.
    """
    kg = content.KOREA_GUIDES
    rows = "".join(
        f'<tr><th><a href="{A("/guides/" + g["slug"] + "/")}">{e(g["client"])}</a></th>'
        f'<td>{KOREA_ROWS.get(g["slug"], ("", ""))[0]}</td>'
        f'<td>{KOREA_ROWS.get(g["slug"], ("", ""))[1]}</td></tr>' for g in kg)
    cards = "".join(
        f'<a class="card" href="{A("/guides/" + g["slug"] + "/")}"><h3>{e(g["title"])}</h3>'
        f'<p>{e(g["description"])}</p><div class="meta"><span class="badge b-plain">{e(g["client"])}</span>'
        f'<span class="badge b-plain">Setup guide</span></div></a>' for g in kg)
    body = f"""
<div class="wrap">
  <div class="crumbs"><a href="{A('/')}">Home</a> / <a href="{A('/guides/')}">Guides</a> /
    korea-data-mcp client setup</div>
  <section style="padding-top:12px">
    <p class="eyebrow">Setup guide set · {len(kg)} clients · updated {fmt_date('2026-12-12')}</p>
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 10px">korea-data-mcp in {len(kg)} AI
    clients</h1>
    <p class="sub" style="max-width:800px">Korean public data as one hosted MCP server: Apple Music
    Korea's real-time chart, K-Startup and 기업마당 grant announcements, apartment sale prices with the
    commercial mix, and the Korea Tourism Organization's English listings. One endpoint, seven tools,
    four of them free and keyless. These pages are the exact setup for each client — the config file
    it reads, the entry that works, and the first tool call that proves it.</p>
  </section>
  <div class="layout">
    <div class="prose">
      <h2>Three lines, then the client you use</h2>
      <ul>
        <li><strong>Endpoint:</strong>
        <code class="inline">https://korea-data-mcp.mcpize.run</code> — streamable HTTP, hosted on
        MCPize. No path suffix.</li>
        <li><strong>Sign-in:</strong> MCPize OAuth. A plain browser visit returns
        <code class="inline">401</code> with a <code class="inline">WWW-Authenticate: Bearer
        realm="mcpize"</code> challenge — that is the gate working, not an outage.</li>
        <li><strong>Proof:</strong> <code class="inline">korea_kpop_top_charts</code> with
        <code class="inline">limit 5</code> returns five ranked songs with artist, genre and an
        Apple Music link, plus the source and fetch time the server appends to every answer.</li>
      </ul>

      <h2>The same three steps everywhere</h2>
      <ol>
        <li>Add the URL as a <em>remote</em> server (streamable HTTP, sometimes called "HTTP" or
        "httpUrl"). Every client below has a different name for that; a few also have a UI for it.</li>
        <li>Complete the browser sign-in the client opens. Clients that register themselves with the
        server's authorization endpoint need no client id from you; MCPize advertises dynamic client
        registration and PKCE, so the prompt is just a sign-in.</li>
        <li>Name the tool in your first request. "What can this server do?" is a fine second
        question; a specific call is what proves the handshake actually completed.</li>
      </ol>

      <h2>Client by client</h2>
      <table>
        <tr><th>Client</th><th>How you add it</th><th>Where the entry lives</th></tr>
        {rows}
      </table>
      <p class="note">Everything in that table was checked against each client's own documentation on
      2026-12-12. Client config formats move faster than any directory: where a page describes a
      file the client has since replaced, the page says so and links the official document so you can
      confirm against your version.</p>
    </div>
    <aside>
      <div class="panel">
        <h3>At a glance</h3>
        <dl>
          <dt>Transport</dt><dd>streamable HTTP</dd>
          <dt>Auth</dt><dd>OAuth (MCPize), DCR + PKCE</dd>
          <dt>Free tools</dt><dd>4, no key</dd>
          <dt>Pro tools</dt><dd>3, license key</dd>
          <dt>Registry</dt><dd><code class="inline">io.github.hyungseok2051/korea-data-mcp@1.0.0</code></dd>
        </dl>
      </div>
      <div class="panel" style="margin-top:12px">
        <h3>Server links</h3>
        <dl>
          <dt><a href="{MCP_LINKS['mcpize']}">MCPize listing</a></dt><dd>tools + upgrade</dd>
          <dt><a href="{A(MCP_LINKS['server_page'])}">Our server page</a></dt><dd>weekly probe</dd>
          <dt><a href="{MCP_LINKS['glama']}">Glama</a></dt><dd>mirror listing</dd>
        </dl>
      </div>
    </aside>
  </div>
  <section>
    <h2>All {len(kg)} setup guides</h2>
    <div class="grid three">{cards}</div>
  </section>
  <section>
    <div class="prose" style="max-width:800px">
      <h2>What the seven tools return</h2>
      <ul>
        <li><code class="inline">korea_kpop_top_charts</code> — Apple Music Korea most-played songs
        or albums; <code class="inline">limit</code> 1–25, <code class="inline">chart</code>,
        <code class="inline">kpop_only</code>.</li>
        <li><code class="inline">korea_startup_grants_search</code> — newest open K-Startup and
        기업마당 announcements with organizer, target, region, deadline and D-day;
        <code class="inline">keyword</code>, <code class="inline">region</code>,
        <code class="inline">include_closed</code>.</li>
        <li><code class="inline">korea_realestate_trades</code> — reported apartment sale prices for
        one district and month, in 억 and KRW; <code class="inline">region</code>,
        <code class="inline">month</code>, <code class="inline">include_commercial</code>.</li>
        <li><code class="inline">korea_tourism_search</code> — official English attractions,
        festivals, culture, shopping, dining and lodging with coordinates;
        <code class="inline">keyword</code>, <code class="inline">region</code>,
        <code class="inline">content_type</code>.</li>
        <li>Pro: <code class="inline">korea_data_bulk_export</code>,
        <code class="inline">korea_startup_grants_match</code>,
        <code class="inline">korea_realestate_compare</code> — up to 100 rows per domain, deadline-sorted
        matching, district comparisons. They take a <code class="inline">license_key</code> argument
        and answer with an upgrade message instead of an error when it is missing.</li>
      </ul>

      <h2>What is not on this list</h2>
      <p>Continue is missing on purpose. Its MCP client implements OAuth only for the legacy SSE
      transport, and it sends no bearer token to a streamable HTTP endpoint, so it cannot get through
      MCPize's gate at all — a setup page for it would be a page that does not work. That leaves ten
      clients whose current documentation describes a remote server this endpoint can satisfy.</p>

      <h2>Pro is a license key, not a login</h2>
      <p>The three Pro tools are $15/month through Polar, and the checkout is linked from the MCPize
      page. Nothing in a client config changes when you buy one: the key goes into the
      <code class="inline">license_key</code> argument of the call. As of 2026-12-12 that Polar
      checkout was still in test mode, so the upgrade link may show a test-mode banner and no working
      payment form; the four free tools are unaffected either way.</p>

      <p class="note">Disclosure: this site's operator publishes korea-data-mcp. It is listed and
      documented here the same way any other server is, with its measured status on
      <a href="{A(MCP_LINKS['server_page'])}">its server page</a>, and no affiliate links are
      involved.</p>
    </div>
  </section>
</div>
"""
    write("/guides/korea-data-mcp/index.html", layout(
        f"korea-data-mcp setup for {len(kg)} AI clients — Claude, Cursor, VS Code, ChatGPT and more",
        "Exact MCP setup for korea-data-mcp in Claude Desktop, Claude Code, Cursor, VS Code, Cline, "
        "Windsurf, ChatGPT, Zed, Gemini CLI and Codex CLI: the config each one reads, the working "
        "entry, and the first tool call that proves the connection.",
        body, "/guides/korea-data-mcp/", current="/guides/"))


def page_static(servers, stats) -> None:
    total = len(servers)
    up = sum(1 for s in servers if s["status"] == "UP")
    auth = sum(1 for s in servers if s["status"] == "AUTH_REQUIRED")
    down = sum(1 for s in servers if s["status"] == "DOWN")
    checked = stats.get("checked_at") or ""

    submit = f"""
<div class="wrap">
  <section style="padding-top:26px">
    <h1 style="font-size:32px;letter-spacing:-.02em;margin:0 0 10px">Submit or claim a server</h1>
    <p class="sub" style="max-width:760px">Listings are free and come from the official MCP Registry.
    Two things you can do here: correct what we show, or claim a listing as its publisher.</p>
  </section>
  <section class="grid two">
    <div class="prose">
      <h2>1. Get listed (free)</h2>
      <p>Publish your server in the <a href="https://registry.modelcontextprotocol.io/" rel="nofollow">official
      MCP Registry</a>. This site rebuilds from the registry, so once your entry is live and your
      endpoint answers, you appear in the next build — no form, no fee. Entries need a description of
      at least 80 characters and a remote endpoint or installable package to be indexed.</p>
      <h2>2. If your status says “no response”</h2>
      <p>That is the result of one HTTP GET at the time shown on your page. Restart the service, check
      that the advertised URL is the one you serve, and it will change at the next weekly check. If the
      URL in the registry is wrong, fix it in the registry entry — we read it from there.</p>
      <h2>3. Claim your listing</h2>
      <p>Claiming adds a verified badge, puts your server at the top of its category and lets you set
      the “what it does” paragraph yourself. Intended for publishers with control of the domain in the
      endpoint URL or the linked repository. Paid placement is a separate, clearly marked slot — it
      never changes a status badge.</p>
      <h2>4. Ask for a correction</h2>
      <p>Wrong category, outdated description, duplicate listing: open an issue at
      <a href="{e(CONFIG['repo'])}/issues" rel="nofollow">{e(CONFIG['repo'].replace('https://github.com/', ''))}</a>
      with the server name and what is wrong.</p>
      <h2>5. Terms in one paragraph</h2>
      <p>Listings are free and editorial. Status badges and ordering are never sold, paid placement (when
      it exists) is labelled, and a publisher who asks to be removed is removed without argument. The
      <a href="{A('/terms/')}">terms page</a> has the rest, including what we do and do not guarantee
      about the data.</p>
    </div>
    <aside>
      <div class="panel">
        <h3>Current index</h3>
        <dl>
          <dt>Servers</dt><dd class="num">{total:,}</dd>
          <dt>Live at last check</dt><dd class="num">{up:,}</dd>
          <dt>Key required</dt><dd class="num">{auth:,}</dd>
          <dt>No response</dt><dd class="num">{down:,}</dd>
          <dt>Last probe</dt><dd>{fmt_date(checked)}</dd>
        </dl>
      </div>
      <div class="panel" style="margin-top:12px">
        <h3>What we never do</h3>
        <dl><dt>Status</dt><dd>never sold</dd><dt>Ordering</dt><dd>status first</dd>
        <dt>Copy</dt><dd>never rewritten for a fee</dd></dl>
      </div>
    </aside>
  </section>
  <section id="contact">
    <h2>Contact</h2>
    <p class="sub" style="max-width:760px">Email
    <a href="mailto:{e(CONFIG['contact_email'])}">{e(CONFIG['contact_email'])}</a> for corrections,
    removal requests, data questions or anything about the weekly check. Include the server’s full
    registry name (the <code class="inline">io.github.…</code> identifier on its page) and what should
    change; those two details are what let a correction land in the next build. For a takedown, the
    request is enough — no justification needed.</p>
    <p style="color:var(--muted);max-width:760px">There is no account system on this site, so we hold no
    profile to delete and no password to reset. What the site stores is described on the
    <a href="{A('/privacy/')}">privacy page</a>.</p>
  </section>
</div>
"""
    write("/submit/index.html", layout(
        "Submit or claim an MCP server listing", "Free listings from the official MCP Registry, how "
        "the weekly status works, and how publishers claim a listing.", submit, "/submit/",
        current="/submit/"))

    about = f"""
<div class="wrap">
  <article class="prose" style="max-width:740px;margin:0 auto;padding-top:26px">
    <h1>About this directory</h1>
    <p>{total:,} MCP servers, one weekly HTTP check each, and the results published on every page.</p>
    <h2>What it is</h2>
    <p>An index of Model Context Protocol servers built from the official registry
    (<code class="inline">registry.modelcontextprotocol.io</code>), enriched with three things the
    registry does not have: a live reachability check for every remote endpoint, the latency we
    measured, and public repository activity from GitHub.</p>
    <h2>What it is not</h2>
    <p>It is not a curated “best of” list and not a security review. Every server that meets the data
    gate is listed, including ones that are broken or abandoned — that is the point of publishing the
    check. A listing is not an endorsement, and the absence of a warning is not a clean bill of
    health.</p>
    <h2>Where the data comes from</h2>
    <ul>
      <li><strong>Registry</strong> — name, description, version, remotes, packages, timestamps.</li>
      <li><strong>Our probe</strong> — one GET per endpoint per week; status, HTTP code, latency.</li>
      <li><strong>GitHub public API</strong> — stars, licence, last push, archived flag, inside its
      rate limits.</li>
      <li><strong>Publisher-provided metadata</strong> — pricing blocks where a publisher chose to
      include them in the registry entry.</li>
    </ul>
    <h2>Independence</h2>
    <p>The operator publishes one server listed in this index, <a href="{A('/servers/io-github-hyungseok2051/korea-data-mcp/')}">Korea
    Data MCP</a>, and it is labelled wherever it appears. Paid placement, when it exists, is marked and
    never affects the status badge or the order of a category page.</p>
    <h2>Contact</h2>
    <p>Corrections and takedown requests: <a href="mailto:{e(CONFIG['contact_email'])}">{e(CONFIG['contact_email'])}</a>
    or an issue at <a href="{e(CONFIG['repo'])}/issues" rel="nofollow">{e(CONFIG['repo'].replace('https://github.com/', ''))}</a>.
    A publisher asking to be delisted is honoured without argument.</p>
  </article>
</div>
"""
    write("/about/index.html", layout(
        "About MCP Index", "What this MCP directory indexes, where the data comes from, and how the "
        "weekly status check works.", about, "/about/", current=""))

    method = f"""
<div class="wrap">
  <article class="prose" style="max-width:760px;margin:0 auto;padding-top:26px">
    <h1>How the status check works</h1>
    <p>Every remote endpoint advertised in the registry gets one HTTP GET per week. That is all.
    Here is exactly what happens, so you can judge what the badge means.</p>
    <h2>The request</h2>
    <div class="code"><pre>curl -X GET "&lt;endpoint&gt;" \\
  -H "Accept: application/json, text/event-stream" \\
  -H "MCP-Protocol-Version: 2025-06-18" \\
  -A "MCP-Index-Probe/1.0" \\
  --max-time {CONFIG.get('probe_timeout', 6)}s</pre></div>
    <p>No POST, no session, no credentials. A GET is the cheapest request that proves a host is
    serving the endpoint.</p>
    <h2>How the answer is read</h2>
    <ul>
      <li><strong>Live</strong> — 2xx, or 400/404/405/406/415. A streamable-HTTP MCP endpoint is
      supposed to refuse a plain GET, so 405 is a healthy answer, not an error.</li>
      <li><strong>Key required</strong> — 401/403, or an HTML sign-in page.</li>
      <li><strong>No response</strong> — timeout, DNS failure, refused connection, TLS error, or 5xx.</li>
    </ul>
    <h2>Latency</h2>
    <p>Time to first response byte, from one machine in one region. It is a relative signal —
    comparing servers measured in the same run — not a promise about your own network path.</p>
    <h2>What it cannot tell you</h2>
    <ul>
      <li>Whether the tools work, or whether their answers are any good.</li>
      <li>Whether the server is safe, well-maintained, or respects your data.</li>
      <li>Whether it will be up tomorrow. The badge carries the timestamp of the check for that reason.</li>
    </ul>
    <h2>Indexing gate</h2>
    <p>A server is indexed (rather than served with <code class="inline">noindex</code>) when its
    description is at least 80 characters, it has a remote endpoint or an installable package, its
    title is a real name, it has a source link, and it is either answering or was updated in the last
    four months. Everything else stays reachable but out of the index and out of the sitemap.</p>
    <h2>Rebuild cadence</h2>
    <p>Probe and build run weekly in a scheduled workflow; the footer shows the build time. Data lives
    in the repository as JSON, so every change is auditable in git history.</p>
  </article>
</div>
"""
    write("/methodology/index.html", layout(
        "Methodology — how MCP server status is measured", "The exact request, the classification "
        "rules and the indexing gate behind every status badge on this site.", method,
        "/methodology/", current=""))

    privacy = f"""
<div class="wrap">
  <article class="prose" style="max-width:740px;margin:0 auto;padding-top:26px">
    <h1>Privacy</h1>
    <p>Short version: this site has no accounts, no analytics scripts, no cookies for tracking, and no
    third-party embeds.</p>
    <h2>What is stored on your device</h2>
    <p>One <code class="inline">localStorage</code> key holds your light/dark preference. Nothing else.
    The <a href="{A('/tools/config-builder/')}">config builder</a> reads the JSON you paste into it
    in the browser only; that text is never transmitted, stored or logged.</p>
    <h2>Advertising</h2>
    <p>This site may display advertising served by Google AdSense. Where ads are shown, Google and its
    partners may use cookies or similar technologies to serve ads based on your prior visits to this
    or other websites. You can opt out of personalised advertising in
    <a href="https://adssettings.google.com/" rel="nofollow noopener" target="_blank">Google Ads
    Settings</a>, and read how Google uses data at
    <a href="https://policies.google.com/technologies/partner-sites" rel="nofollow noopener"
    target="_blank">policies.google.com</a>. Advertising has no effect on which servers are listed, on
    a status badge, or on the order of any page. Our <code class="inline">ads.txt</code> file names the
    advertising systems authorised to sell inventory here.</p>
    <h2>Server logs</h2>
    <p>The static host records ordinary request logs (IP, path, user agent) for operations and abuse
    prevention, as any web server does. They are not used to profile visitors and are not joined with
    any other data.</p>
    <h2>Outbound links</h2>
    <p>Links to publishers, repositories and pricing pages go straight to those sites; they see your
    request when you click, exactly as if you had typed the address. Outbound commercial links are
    marked <code class="inline">rel="nofollow"</code>.</p>
    <h2>Our probe</h2>
    <p>The weekly check sends a bare GET with no credentials and no user data to each advertised
    endpoint. It identifies itself with a user agent string and nothing else.</p>
    <h2>Requests</h2>
    <p>To have a listing removed, or to ask what data we hold about you (nothing beyond the above),
    open an issue at <a href="{e(CONFIG['repo'])}/issues" rel="nofollow">{e(CONFIG['repo'].replace('https://github.com/', ''))}</a>.</p>
  </article>
</div>
"""
    write("/privacy/index.html", layout(
        "Privacy — MCP Index", "No accounts, no analytics, no tracking cookies. What the site stores, "
        "what the weekly probe sends, and how advertising cookies work if ads are shown.", privacy, "/privacy/"))

    terms = f"""
<div class="wrap">
  <article class="prose" style="max-width:740px;margin:0 auto;padding-top:26px">
    <h1>Terms of use</h1>
    <p>Using this site means accepting what follows. It is short because the site is simple: an index
    of public MCP servers, one weekly check, and a few tools that run in your browser.</p>

    <h2>What this site is</h2>
    <p>An independent directory of Model Context Protocol servers. Entries come from the official MCP
    Registry and public GitHub metadata, enriched with our own reachability check. We are not affiliated
    with the publishers listed, with Anthropic, or with any client vendor named on these pages.</p>

    <h2>What we do not guarantee</h2>
    <p>Data is published as measured and as found. A status badge is one HTTP request at one moment, not a
    promise of uptime. A listing is not an endorsement, and the absence of a warning is not a security
    review — we do not audit code, permissions or privacy practices of the servers we list. Category
    assignments and latency figures are heuristics, described on the
    <a href="{A('/methodology/')}">methodology page</a>, and may be wrong.</p>

    <h2>Use at your own risk</h2>
    <p>Installing a server, connecting a credential and running a tool are decisions you make and
    actions you take. We are not responsible for what a third-party server does with your data, your
    credentials or your systems, nor for any loss arising from relying on information published here.
    To the extent permitted by law, the site is provided without warranties of any kind.</p>

    <h2>Listings, claims and removal</h2>
    <p>Listings are free. A publisher may claim a listing or ask for it to be corrected or removed; a
    removal request is honoured without argument, and the entry disappears from the next rebuild. Paid
    placement, if it is ever sold, is labelled, and never changes a status badge, a category
    assignment or the order of an editorial page.</p>

    <h2>Our text</h2>
    <p>The guides, reviews and page copy are written for this site and are ours. Quote them with a link;
    do not republish them wholesale. Registry data belongs to its publishers and is used under the
    registry’s own terms; GitHub metadata is used within the public API’s limits. Product names and
    logos belong to their owners and are used only to refer to the products.</p>

    <h2>Advertising</h2>
    <p>Advertising, where shown, is served by third parties and marked as such. Advertisers have no
    influence over editorial content, rankings or status badges. The
    <a href="{A('/privacy/')}">privacy page</a> explains the cookies involved and how to opt out.</p>

    <h2>Changes</h2>
    <p>These terms may change as the site does. The version published here is the one in force. Questions,
    corrections and removal requests: <a href="mailto:{e(CONFIG['contact_email'])}">{e(CONFIG['contact_email'])}</a>.</p>
  </article>
</div>
"""
    write("/terms/index.html", layout(
        "Terms of use — MCP Index", "What the directory guarantees, what it does not, how listings and "
        "removal work, and how editorial content relates to advertising.", terms, "/terms/"))

    notfound = f"""
<div class="wrap" style="text-align:center;padding:80px 20px">
  <h1 style="font-size:40px;margin:0 0 10px">404</h1>
  <p style="color:var(--muted)">That page is not here. Servers move, endpoints die, links rot.</p>
  <p><a class="chip" href="{A("/servers/")}" style="text-decoration:none">Browse the directory →</a></p>
</div>
"""
    write("/404.html", layout("Not found — MCP Index", "Page not found.", notfound, "/404.html",
                              noindex=True))


def page_readme_feed(servers) -> None:
    recent = sorted([s for s in servers if s["indexable"]], key=lambda s: s.get("updated") or "",
                    reverse=True)[:30]
    items = "".join(f"""<item><title>{e(s['title'])}</title><link>{absu(s['url'])}</link>
      <guid>{absu(s['url'])}</guid><pubDate>{e(s.get('updated') or '')}</pubDate>
      <description>{e(truncate(s['description'], 300))}</description></item>""" for s in recent)
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>{e(CONFIG['name'])} — recently updated servers</title>
<link>{CONFIG['base_url']}{BASE_PATH}/</link>
<description>{e(CONFIG['tagline'])}</description>
{items}
</channel></rss>"""
    write("/feed.xml", feed)


# ---------------------------------------------------------------- sitemaps


def write_sitemaps(urls: list[tuple[str, str, str]]) -> None:
    """urls: (path, lastmod, priority). Split into 5,000-URL chunks."""
    files = []
    chunk = 5000
    parts = [urls[i:i + chunk] for i in range(0, len(urls), chunk)] or [[]]
    for i, part in enumerate(parts, 1):
        name = f"sitemap-{i}.xml"
        files.append(name)
        body = ['<?xml version="1.0" encoding="UTF-8"?>',
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for path, lastmod, prio in part:
            lm = f"<lastmod>{lastmod[:10]}</lastmod>" if lastmod else ""
            body.append(f"<url><loc>{absu(path)}</loc>{lm}<priority>{prio}</priority></url>")
        body.append("</urlset>")
        write("/" + name, "\n".join(body))
    idx = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for name in files:
        idx.append(f"<sitemap><loc>{CONFIG['base_url']}{BASE_PATH}/{name}</loc></sitemap>")
    idx.append("</sitemapindex>")
    write("/sitemap.xml", "\n".join(idx))
    write("/robots.txt", f"""User-agent: *
Allow: /
Disallow: /assets/servers-index.json

Sitemap: {CONFIG['base_url']}{BASE_PATH}/sitemap.xml
""")


# ---------------------------------------------------------------- main


def main() -> int:
    servers, stats = load_data()
    CONFIG["checked_at"] = stats.get("checked_at", "")
    if os.path.isdir(DIST):
        shutil.rmtree(DIST, ignore_errors=True)
        if os.path.isdir(DIST):                 # some filesystems refuse a fast recursive delete
            shutil.rmtree(DIST, ignore_errors=True)
    os.makedirs(DIST, exist_ok=True)
    os.makedirs(os.path.join(DIST, "assets"), exist_ok=True)
    for f in ("style.css", "app.js"):
        shutil.copy(os.path.join(ASSETS, f), os.path.join(DIST, "assets", f))
    open(os.path.join(DIST, ".nojekyll"), "w").close()
    write("/_headers", """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: geolocation=(), camera=(), microphone=()
  X-Frame-Options: SAMEORIGIN

/assets/*
  Cache-Control: public, max-age=31536000, immutable

/servers/*
  Cache-Control: public, max-age=3600
""")

    # ads.txt: comments-only template, so a placeholder publisher id is never published as fact.
    # Source of truth is ads.txt.template in the repository root; the fallback keeps the build working
    # if that file is removed.
    template_path = os.path.join(ROOT, "ads.txt.template")
    try:
        with open(template_path, encoding="utf-8") as f:
            ads_template = f.read()
    except OSError:
        ads_template = ("# ads.txt — Authorized Digital Sellers\n"
                        "# Nothing is authorised to sell inventory here yet.\n"
                        "# google.com, PUBLISHER_ID, DIRECT, f08c47fec0942fa0\n")
    write("/ads.txt", ads_template)

    by_cat = defaultdict(list)
    for s in servers:
        by_cat[s.get("category")].append(s)

    BUILT_CATS.clear()
    BUILT_CATS.update(slug for slug, _l, _ in taxonomy.CATEGORIES if len(by_cat[slug]) >= 3)

    pages = 0
    page_home(servers, stats)
    page_servers_index(servers)
    page_categories(servers)
    for slug, label, _ in taxonomy.CATEGORIES:
        if slug in BUILT_CATS:
            page_category(slug, label, by_cat[slug], servers)
            pages += 1
    page_collections(servers)
    built = build_collections(servers)
    for c in built:
        page_collection(c)
        pages += 1
    page_clients(servers)
    for c in content.CLIENTS:
        page_client(c, servers)
        pages += 1
    page_guides()
    page_korea_hub()
    pages += 1
    for g in content.GUIDES:
        page_guide(g)
        pages += 1
    page_tool()
    pages += 1
    page_new(servers)

    # server pages
    by_cat_live = defaultdict(list)
    for s in servers:
        by_cat_live[s["category"]].append(s)
    for s in servers:
        pool = [o for o in by_cat_live[s["category"]]
                if o["id"] != s["id"] and o["indexable"] and o["status"] != "DOWN"]
        pool.sort(key=lambda o: (o["status"] != "UP", -(o.get("stars") or 0)))
        page_server(s, pool[:3])
        pages += 1

    # comparisons: two servers that talk about the same thing (same distinctive word in the title),
    # so the pair is a real choice rather than an arbitrary "both are dev tools".
    pairs = pick_pairs(servers)
    page_compare_index(pairs)
    used_slugs = set()
    for a, b in pairs:
        slug = f"{a['short_slug']}-vs-{b['short_slug']}"
        if slug in used_slugs:
            slug = f"{slug}-{len(used_slugs)}"
        used_slugs.add(slug)
        others = [s for s in by_cat_live[a["category"]]
                  if s["id"] not in (a["id"], b["id"]) and s["indexable"]][:3]
        page_compare((a, b), others, slug)
        pages += 1

    page_static(servers, stats)
    page_readme_feed(servers)

    # search index
    idx = []
    for s in servers:
        idx.append({
            "u": s["url"], "t": s["title"], "n": s["name"],   # base path is added by app.js
            "d": truncate(s["description"], 150), "c": s["cat_label"],
            "s": s["status"], "ms": s["latency"], "stars": s.get("stars") or 0,
            "up": (s.get("updated") or "")[:10],
            "tags": " ".join(s.get("tags") or []),
        })
    with open(os.path.join(DIST, "assets", "servers-index.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))

    # sitemap: indexable only
    urls = [("/", datetime.now(timezone.utc).isoformat(), "1.0"),
            ("/categories/", "", "0.8"),
            ("/collections/", "", "0.8"),
            ("/clients/", "", "0.7"),
            ("/guides/", "", "0.8"),
            ("/guides/korea-data-mcp/", "2026-12-12", "0.8"),
            ("/tools/config-builder/", "", "0.9"),
            ("/submit/", "", "0.5"),
            ("/about/", "", "0.3"),
            ("/methodology/", "", "0.3"),
            ("/privacy/", "", "0.2"),
            ("/terms/", "", "0.2")]
    for slug, label, _ in taxonomy.CATEGORIES:
        if len(by_cat[slug]) >= CATEGORY_INDEX_MIN:
            urls.append((f"/categories/{slug}/", "", "0.7"))
    for c in built:
        if len(c["servers"]) >= COLLECTION_INDEX_MIN:
            urls.append((f"/collections/{c['slug']}/", "", "0.7"))
    for c in content.CLIENTS:
        urls.append((f"/clients/{c['slug']}/", "", "0.6"))
    for g in content.GUIDES:
        urls.append((f"/guides/{g['slug']}/", g["date"], "0.6"))
    for a, b in pairs:
        urls.append((f"/compare/{a['short_slug']}-vs-{b['short_slug']}/", "", "0.5"))
    for s in servers:
        if s["indexable"]:
            urls.append((s["url"], s.get("updated") or "", "0.6"))
    write_sitemaps(urls)

    noindexed = sum(1 for s in servers if not s["indexable"])
    html_count = sum(len([f for f in files if f.endswith(".html")])
                     for _dir, _dirs, files in os.walk(DIST))
    summary = {
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "servers": len(servers),
        "indexable_servers": len(servers) - noindexed,
        "noindex_servers": noindexed,
        "category_pages": sum(1 for slug, _, _ in taxonomy.CATEGORIES if len(by_cat[slug]) >= 3),
        "category_pages_indexed": sum(1 for slug, _, _ in taxonomy.CATEGORIES
                                     if len(by_cat[slug]) >= CATEGORY_INDEX_MIN),
        "collection_pages": len(built),
        "client_pages": len(content.CLIENTS),
        "guide_pages": len(content.GUIDES),
        "tool_pages": 1,
        "compare_pages": len(pairs),
        "sitemap_urls": len(urls),
        "html_pages": html_count,
        "probe": stats,
    }
    with open(os.path.join(DIST, "build-summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
