# MCP Index — a measured MCP server directory

A static directory of Model Context Protocol servers built from the official MCP Registry, with one
thing the other directories do not publish: **a weekly HTTP check of every remote endpoint**, plus
GitHub activity and per-client install snippets.

- **$0 to run.** No database, no server, no paid API. Python 3.12 standard library + `curl` at build
  time; plain HTML/CSS/JS at runtime.
- **Working pages:** home with instant search, 900+ server pages, category pages, 10 collections,
  8 client setup guides, 14 comparisons, 31 long-form guides and reviews, a client-side
  **config builder & validator**, split sitemap, RSS feed.
- **Honest by construction:** a listing is not an endorsement; the status badge carries the timestamp
  of the check it came from; thin or stale entries are `noindex` and kept out of the sitemap.

## Layout

```
site/
  config.json                 site name, base URL, repo link (edit this first)
  assets/style.css, app.js    the entire front end (~16 KB + 8 KB)
  assets/tool.js              config builder & validator (client-side only, no network)
  ads.txt.template            comments-only ads.txt template (build.py copies it to dist/ads.txt)
  data/servers.json           normalized registry snapshot (committed)
  data/probe.json             last probe results, per URL (committed)
  data/github.json            cached repo metadata (committed)
  data/curated.json           hand-added entries (e.g. a server not yet in the registry)
  scripts/ingest.py           registry -> data/servers.json
  scripts/enrich_github.py    stars/license/last push -> data/github.json
  scripts/probe.py            GET every remote endpoint -> data/probe.json
  scripts/build.py            data -> dist/
  scripts/check.py            post-build verification
  scripts/content.py          client copy, category blurbs, the original six guides
  scripts/guides_extra.py     the 25 long-form guides and reviews
  .github/workflows/refresh.yml   weekly ingest + probe + build + deploy
  dist/                       generated site (regenerate any time)
```

## Build locally

```bash
cd site
python3 scripts/ingest.py --pages 6 --limit 900   # ~1 min, keyless
python3 scripts/enrich_github.py                  # 55 repos/hour without a token
python3 scripts/probe.py                          # ~30 s for ~900 endpoints
python3 scripts/build.py                          # writes dist/
python3 scripts/check.py                          # links, structure, JSON-LD, sitemap
python3 -m http.server 8000 -d dist               # preview at localhost:8000
```

`GITHUB_TOKEN=... python3 scripts/enrich_github.py --max 400` raises the GitHub budget to 5,000/hour
(this is what the workflow does).

## Deploy — three options, all $0

### A. Cloudflare Pages, Git integration (recommended)

1. Create an empty public repo and push this folder as its root.
2. Cloudflare dashboard → Workers & Pages → Pages → *Connect to Git* → pick the repo.
3. Framework preset **None**, build command **empty**, output directory `dist`.
   The repo already contains a built `dist/`, so the first deploy needs no build step; the weekly
   workflow keeps it fresh and commits the new `dist/`.
4. Site is live at `https://<project>.pages.dev`. Add a custom domain later if the 30-day numbers
   justify the ~$10/year.

To build on Cloudflare instead of inside Actions, set build command
`python3 scripts/build.py` and keep `dist` as the output directory (Python 3 is available in the
Pages build image).

### B. Cloudflare Pages, direct upload (fastest to first deploy)

```bash
cd site
npx --yes wrangler@4 pages deploy dist --project-name=mcp-index
```

Add `CLOUDFLARE_API_TOKEN` (and `CLOUDFLARE_ACCOUNT_ID`) as repository secrets to let the weekly
workflow deploy this way too — the `deploy-cloudflare` job activates automatically when the secret
exists.

### C. GitHub Pages

Push the repo, then Settings → Pages → Source: **GitHub Actions**. The workflow's `deploy-pages` job
publishes `dist/`. A project site is served under `/<repo>/`, so set in `config.json`:

```json
{ "base_url": "https://<user>.github.io", "base_path": "/<repo>" }
```

and rebuild. All internal links, canonicals and the sitemap follow `base_path`.

## What each script does

| Script | Source | Output | Cost |
|---|---|---|---|
| `ingest.py` | `registry.modelcontextprotocol.io/v0/servers` (keyless) | `data/servers.json` | $0 |
| `enrich_github.py` | `api.github.com/repos/{owner}/{repo}` | `data/github.json` | $0 (rate limited) |
| `probe.py` | the endpoints themselves, one GET each | `data/probe.json` | $0 |
| `build.py` | the three JSON files | `dist/` | $0 |
| `check.py` | `dist/` | exit code | $0 |

### Status classification

| Result | Meaning |
|---|---|
| **Live** | 2xx, or 400/404/405/406/415 — the normal answer to a GET on an MCP endpoint |
| **Key required** | 401/403, a templated URL (`{api_key}`), or an HTML sign-in page |
| **No response** | timeout, DNS/connection/TLS failure, or 5xx |

A second, low-concurrency pass (`--recheck-down`) re-tests anything that failed so a local network
hiccup is not published as a dead server.

### Indexing gate (`noindex` when it fails)

Description ≥ 80 characters · has a remote endpoint or an installable package · title is a real name ·
has a source link · endpoint answers **or** the entry changed within 120 days. Failing pages stay
reachable for humans and are excluded from `sitemap.xml`.

## Before you publish

- `config.json` → `base_url`, `repo`, `contact_email`. The repo URL feeds the "submit a correction"
  links on `/submit/` and `/privacy/`.
- Replace the operator note in `data/curated.json` / `/about/` if you do not want your own server
  listed.
- `/ads.txt` is generated as a comments-only template. AdSense reads ads.txt from the **domain root**,
  so a project site at `/<repo>/` also needs the same line served at `https://<user>.github.io/ads.txt`.

## AdSense readiness

- **Content:** 31 editorial guides and reviews (25 added for depth), all original prose, 460–790 words
  each, in `scripts/guides_extra.py`; plus the config builder page, which carries ~700 words of
  explanatory copy around the tool.
- **Tool:** `/tools/config-builder/` validates and generates `claude_desktop_config.json`,
  `.mcp.json`, `.cursor/mcp.json`, `.vscode/mcp.json`, Windsurf and Cline configs. 100%
  client-side JavaScript, no fetch, no analytics; checked in `scripts/_test_tool.py` and
  `scripts/_test_tool_dom.py`.
- **Policy pages:** `/about`, `/methodology`, `/privacy`, `/terms`, `/submit` (contact + how listings
  work), all linked from the footer and present in the sitemap.
- **`noindex, follow` on every thin or filter page:** server pages that fail the indexing gate, the
  full table (`/servers/`), `/new/`, `/compare/`, category pages under 12 servers and collections under
  8 members. Those pages stay reachable for humans but out of the index and out of the sitemap.
- **Advertising disclosure** is written into `/privacy` and `/terms` (Google AdSense cookies, opt-out
  link) so the policy text does not have to be rewritten after approval.

## Known limits

- Latency is measured from one machine in one region; treat it as relative, not absolute.
- The registry includes many auto-generated entries. The probe is what separates the living from the
  dead — that is the point of the site, and roughly 10% of endpoints currently fail the check.
- GitHub enrichment without a token covers ~55 repos per hour; with `GITHUB_TOKEN` (the workflow) it
  covers all referenced repos in one run.
