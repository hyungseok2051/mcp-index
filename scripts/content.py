"""Hand-written site copy: client setup pages, guides, category blurbs.

Everything here is original text (no registry copy). Keep instructions short, concrete and
checkable; the build only interpolates example servers and counts.
"""

CLIENTS = [
    {
        "slug": "claude-code",
        "name": "Claude Code",
        "tagline": "Anthropic's terminal agent. Adds remote servers with one command, no config file.",
        "intro": "Claude Code speaks streamable HTTP and SSE directly, so a hosted MCP server is a "
                 "single command away. Servers added with <code class=\"inline\">--scope user</code> "
                 "follow you across projects; the default project scope writes a "
                 "<code class=\"inline\">.mcp.json</code> that you can commit for a team.",
        "steps": [
            "Install the CLI and sign in (<code class=\"inline\">npm i -g @anthropic-ai/claude-code</code>).",
            "Add a remote server with the transport it advertises.",
            "Run <code class=\"inline\">/mcp</code> inside a session to confirm the tools are listed.",
        ],
        "notes": [
            "Use <code class=\"inline\">--transport sse</code> for servers that only publish an SSE endpoint.",
            "For key-based servers, export the API key first and pass the header with "
            "<code class=\"inline\">--header \"Authorization: Bearer $KEY\"</code>.",
            "Remove a server with <code class=\"inline\">claude mcp remove &lt;name&gt;</code>.",
        ],
    },
    {
        "slug": "claude-desktop",
        "name": "Claude Desktop",
        "tagline": "The macOS and Windows app. Reads a JSON config and can bridge remote servers.",
        "intro": "The desktop app starts every server in its config file at launch and speaks stdio. "
                 "A hosted server is reached through the <code class=\"inline\">mcp-remote</code> "
                 "bridge, which turns a remote URL into a local process. On paid plans the same "
                 "endpoint can also be added as a custom connector in Claude.ai, without a config file.",
        "steps": [
            "Open <code class=\"inline\">claude_desktop_config.json</code> "
            "(macOS: <code class=\"inline\">~/Library/Application Support/Claude/</code>, "
            "Windows: <code class=\"inline\">%APPDATA%\\Claude\\</code>).",
            "Add an entry under <code class=\"inline\">mcpServers</code> using the bridge command.",
            "Restart the app completely (quit from the tray, not just the window).",
        ],
        "notes": [
            "The bridge needs Node.js 18 or newer on your machine; it downloads once and caches.",
            "If a server needs a header, pass it through the bridge with "
            "<code class=\"inline\">--header</code> and keep the value in an environment variable.",
            "A server that fails to start is skipped silently — check the app's own log before "
            "blaming the endpoint.",
        ],
    },
    {
        "slug": "cursor",
        "name": "Cursor",
        "tagline": "The AI code editor. Configured with mcp.json, project or global scope.",
        "intro": "Cursor reads MCP servers from <code class=\"inline\">.cursor/mcp.json</code> in a "
                 "project or <code class=\"inline\">~/.cursor/mcp.json</code> globally. Remote "
                 "servers take a <code class=\"inline\">url</code>; local ones take a command. The "
                 "editor shows each server's tool list in Settings → MCP and lets you toggle them "
                 "per chat.",
        "steps": [
            "Create <code class=\"inline\">.cursor/mcp.json</code> in the project root (or the global "
            "file for every project).",
            "Paste the JSON below and restart Cursor.",
            "Open Settings → MCP, confirm the server is green, then enable the tools you want in "
            "the chat's tool picker.",
        ],
        "notes": [
            "Cursor asks for approval the first time an agent calls a tool; read the argument "
            "preview before accepting a write operation.",
            "A red server usually means the endpoint refused the request — compare with the status "
            "we measured on this site before debugging your config.",
        ],
    },
    {
        "slug": "vscode",
        "name": "VS Code",
        "tagline": "GitHub Copilot agent mode. Servers live in .vscode/mcp.json.",
        "intro": "VS Code keeps MCP servers in <code class=\"inline\">.vscode/mcp.json</code> under a "
                 "<code class=\"inline\">servers</code> key (not "
                 "<code class=\"inline\">mcpServers</code>). Remote endpoints use "
                 "<code class=\"inline\">\"type\": \"http\"</code> with a url; local ones use "
                 "<code class=\"inline\">\"type\": \"stdio\"</code> with a command. The Command "
                 "Palette entry <em>MCP: Add Server</em> writes the same block for you.",
        "steps": [
            "Open the Command Palette and run <em>MCP: Add Server</em>, or create "
            "<code class=\"inline\">.vscode/mcp.json</code> directly.",
            "Paste the JSON below, then start the server from the MCP view (the play button).",
            "Switch Copilot Chat to Agent mode and open the tools picker to confirm the server's "
            "tools appear.",
        ],
        "notes": [
            "Inputs can be declared once and referenced as "
            "<code class=\"inline\">${input:apiKey}</code> so keys never sit in the file.",
            "Workspace trust matters: in an untrusted folder the servers stay stopped until you "
            "allow them.",
        ],
    },
    {
        "slug": "windsurf",
        "name": "Windsurf",
        "tagline": "Codeium's editor. One global mcp_config.json for every workspace.",
        "intro": "Windsurf stores servers in "
                 "<code class=\"inline\">~/.codeium/windsurf/mcp_config.json</code> and uses "
                 "<code class=\"inline\">serverUrl</code> for remote endpoints — a detail that "
                 "trips up configs copied from Cursor. Every server runs for every workspace, so "
                 "keep experimental ones disabled.",
        "steps": [
            "Open the MCP panel (Cascade → MCP) and choose <em>Configure</em>.",
            "Add the server with <code class=\"inline\">serverUrl</code> for a remote endpoint.",
            "Refresh the panel; the green dot means the handshake succeeded.",
        ],
        "notes": [
            "Tool calls run without a separate approval step; use a read-only key while testing.",
            "The config file is shared across workspaces — see the security checklist before adding "
            "write-capable servers.",
        ],
    },
    {
        "slug": "cline",
        "name": "Cline",
        "tagline": "The VS Code agent extension. Uses its own cline_mcp_settings.json.",
        "intro": "Cline keeps MCP servers in <code class=\"inline\">cline_mcp_settings.json</code>, "
                 "opened from the extension's MCP Servers panel. Remote entries take a url inside "
                 "<code class=\"inline\">mcpServers</code>. Because Cline is an autonomous agent, it "
                 "can chain tool calls without asking each time — review the auto-approve list.",
        "steps": [
            "Open the Cline sidebar → MCP Servers → <em>Configure MCP Servers</em>.",
            "Paste the JSON below and save; the extension reloads the server list.",
            "Set auto-approve per tool, not globally, until you trust the server's behaviour.",
        ],
        "notes": [
            "Cline shows each tool result inline; long tool output costs context, so prefer servers "
            "with narrow, paged reads.",
        ],
    },
    {
        "slug": "codex",
        "name": "Codex CLI",
        "tagline": "OpenAI's terminal agent. Servers are declared in config.toml.",
        "intro": "Codex CLI reads MCP servers from <code class=\"inline\">~/.codex/config.toml</code>. "
                 "Each server is a <code class=\"inline\">[mcp_servers.name]</code> table with either "
                 "a <code class=\"inline\">command</code> or a <code class=\"inline\">url</code>. It "
                 "runs in a sandbox by default, which is a good default for unfamiliar servers.",
        "steps": [
            "Edit <code class=\"inline\">~/.codex/config.toml</code>.",
            "Add the table below with the endpoint as the url.",
            "Start Codex and run <code class=\"inline\">/mcp</code> to list tools.",
        ],
        "notes": [
            "Sandboxed runs may block a server that needs to open a browser; grant network access "
            "per server rather than globally.",
        ],
    },
    {
        "slug": "gemini-cli",
        "name": "Gemini CLI",
        "tagline": "Google's terminal agent. settings.json with httpUrl for remote servers.",
        "intro": "Gemini CLI uses <code class=\"inline\">~/.gemini/settings.json</code> and names the "
                 "remote field <code class=\"inline\">httpUrl</code>. Local servers keep "
                 "<code class=\"inline\">command</code> and <code class=\"inline\">args</code>. The "
                 "<code class=\"inline\">/mcp</code> command shows connection state per server.",
        "steps": [
            "Open <code class=\"inline\">~/.gemini/settings.json</code>.",
            "Add the entry below under <code class=\"inline\">mcpServers</code>.",
            "Run <code class=\"inline\">/mcp</code> in the CLI to confirm.",
        ],
        "notes": [
            "The CLI ships a generous default tool-call limit; narrow the tool set to the ones you "
            "actually use to keep context small.",
        ],
    },
]

GUIDES = [
    {
        "slug": "what-is-an-mcp-server",
        "title": "What is an MCP server, in plain terms",
        "description": "The Model Context Protocol in one page: what a server exposes, how a client "
                       "reaches it, and what hosted versus local actually changes.",
        "date": "2026-12-08",
        "body": """
<p>An MCP server is a small program that exposes capabilities to an AI client in a standard
shape. Instead of every assistant inventing its own plugin format, the client speaks one
protocol — the Model Context Protocol — and any server that speaks it can be attached.</p>

<h2>What a server exposes</h2>
<ul>
  <li><strong>Tools</strong> — functions the model can call with arguments (query a database, open a
  pull request, search the web). The client decides whether to ask you first.</li>
  <li><strong>Resources</strong> — read-only data addressed by a URI, closer to files than functions.</li>
  <li><strong>Prompts</strong> — prepared instruction templates the client can offer in its UI.</li>
</ul>
<p>In practice almost every directory entry is about tools. A server that only offers resources
still works, but fewer clients surface them.</p>

<h2>Two ways to reach a server</h2>
<p><strong>Local (stdio).</strong> The client starts the server as a child process and talks over
standard input and output. Nothing leaves your machine unless the server itself calls out.
Installed with <code class="inline">npx</code>, <code class="inline">uvx</code>, Docker or a binary,
and configured with a command plus arguments.</p>
<p><strong>Remote (HTTP).</strong> The server runs on the publisher's infrastructure and the client
sends JSON-RPC over HTTP — streamable HTTP today, the older SSE transport on legacy endpoints.
You configure a URL, and authentication happens with a header, an API key or OAuth.</p>
<p>The split matters when you evaluate. A local server is a supply-chain decision (you run its
code); a remote server is a trust decision (your queries go to their service) plus an
availability decision (their endpoint has to answer). This site measures the second part: every
remote endpoint is called once a week and the result is published on the server's page.</p>

<h2>What the status word on this site means</h2>
<p><strong>Live</strong> — the endpoint answered a plain HTTP GET: a 2xx, or one of the 4xx codes a
correctly working MCP endpoint returns to a GET it does not serve (400, 404, 405, 406, 415).</p>
<p><strong>Key required</strong> — the endpoint answered with 401/403, or with a sign-in page. The
service is up; you need credentials before the first tool call.</p>
<p><strong>No response</strong> — no HTTP answer within the timeout: DNS failure, refused
connection, TLS error or a 5xx. Either the server is gone or it is down at the moment we checked.</p>
<p>Status is a snapshot, not a guarantee, and it says nothing about answer quality. A live
endpoint can still return nonsense.</p>

<h2>Where to go next</h2>
<p>Pick a client from the <a href="/clients/">client guides</a>, then use the
<a href="/servers/">directory</a> filters: <em>Live</em> for a five-minute test drive,
<em>Key required</em> when you already hold an account.</p>
""",
    },
    {
        "slug": "install-mcp-in-claude-code",
        "title": "Add an MCP server to Claude Code",
        "description": "One command for a hosted server, one for a local package, and how to check "
                       "that the tools really loaded.",
        "date": "2026-12-08",
        "body": """
<p>Claude Code is the least fussy client to test a server with: it speaks streamable HTTP and SSE
natively, so a hosted endpoint needs no bridge and no config file.</p>

<h2>Add a hosted server</h2>
<div class="code"><pre>claude mcp add --transport http notion https://mcp.notion.com/mcp</pre></div>
<p>The signature is <code class="inline">claude mcp add --transport &lt;http|sse&gt; &lt;name&gt;
&lt;url&gt;</code>. Choose the transport the publisher advertises; an endpoint that offers both
usually works better over streamable HTTP.</p>

<h2>Choose the scope deliberately</h2>
<ul>
  <li><code class="inline">--scope local</code> (default) — only this project, only you.</li>
  <li><code class="inline">--scope project</code> — writes <code class="inline">.mcp.json</code>
  next to the code, so the team inherits it with the repository.</li>
  <li><code class="inline">--scope user</code> — available in every project on this machine.</li>
</ul>
<p>For a server that can write (issues, files, deploys) project scope is usually right: it is
reviewed like any other config change.</p>

<h2>Servers that need a key</h2>
<div class="code"><pre>export MCP_API_KEY=...
claude mcp add --transport http my-server https://example.com/mcp \\
  --header "Authorization: Bearer $MCP_API_KEY"</pre></div>
<p>Keep the value in the environment rather than in shell history. Because the header is stored in
the config, prefer a key you can rotate.</p>

<h2>Add a local package</h2>
<div class="code"><pre>claude mcp add my-files -- npx -y @modelcontextprotocol/server-filesystem ~/notes</pre></div>
<p>Everything after <code class="inline">--</code> is the command Claude Code runs. Nothing appears
in the tool list until the process starts and completes the handshake.</p>

<h2>Check that it worked</h2>
<p>Inside a session, <code class="inline">/mcp</code> lists every server with its state and tools.
If a server shows as failed, the command or URL is wrong, or the endpoint refused the request —
compare with the status we publish for that server. Logs live in
<code class="inline">~/.claude/logs</code>.</p>

<h2>Remove it</h2>
<div class="code"><pre>claude mcp remove my-server</pre></div>
""",
    },
    {
        "slug": "install-mcp-in-cursor",
        "title": "Add an MCP server to Cursor",
        "description": "The mcp.json format, project versus global scope, and the approval step that "
                       "catches bad tool calls.",
        "date": "2026-12-08",
        "body": """
<p>Cursor reads MCP servers from a JSON file: <code class="inline">.cursor/mcp.json</code> in the
project, or <code class="inline">~/.cursor/mcp.json</code> for every project. The same file holds
remote and local servers.</p>

<h2>A remote server</h2>
<div class="code"><pre>{
  "mcpServers": {
    "context7": { "url": "https://mcp.context7.com/mcp" }
  }
}</pre></div>
<p>That is the whole config for an endpoint that needs no key. Note the key is
<code class="inline">mcpServers</code>, and a remote entry is just a url.</p>

<h2>A server that needs a key</h2>
<div class="code"><pre>{
  "mcpServers": {
    "my-server": {
      "url": "https://example.com/mcp",
      "headers": { "Authorization": "Bearer ${env:MCP_API_KEY}" }
    }
  }
}</pre></div>
<p>Cursor expands <code class="inline">${env:NAME}</code> from your environment, which keeps the
secret out of a file you might commit.</p>

<h2>A local package</h2>
<div class="code"><pre>{
  "mcpServers": {
    "sqlite": {
      "command": "uvx",
      "args": ["mcp-server-sqlite", "--db-path", "/Users/me/data.db"]
    }
  }
}</pre></div>

<h2>Enable and verify</h2>
<p>Restart Cursor, then open Settings → MCP. Each server shows a dot and its tool count. Tools
appear in the chat's tool picker; Cursor asks for approval the first time an agent calls one, and
shows the arguments it will send. Read that preview for anything that writes.</p>

<h2>When it stays red</h2>
<ul>
  <li>Check the endpoint in a browser or with <code class="inline">curl -I</code>. A 405 means the
  server is alive and simply does not answer GET — that is normal.</li>
  <li>A 401 means the key is missing or wrong.</li>
  <li>No answer at all means the server is down; our directory page for that server shows the
  result of the same check.</li>
</ul>
""",
    },
    {
        "slug": "install-mcp-in-vscode",
        "title": "Add an MCP server to VS Code",
        "description": "The servers key, http versus stdio, and the input variables that keep API keys "
                       "out of the file.",
        "date": "2026-12-08",
        "body": """
<p>VS Code (with GitHub Copilot) stores MCP servers in
<code class="inline">.vscode/mcp.json</code>. The file uses a
<code class="inline">servers</code> key — copying a Cursor config verbatim is the most common
mistake, because Cursor uses <code class="inline">mcpServers</code>.</p>

<h2>Add a remote server</h2>
<div class="code"><pre>{
  "servers": {
    "github": {
      "type": "http",
      "url": "https://api.githubcopilot.com/mcp/"
    }
  }
}</pre></div>
<p>Then start it from the MCP view — VS Code does not start servers automatically in an untrusted
workspace — and switch Copilot Chat to Agent mode. The tools picker lists what the server offers.</p>

<h2>Ask for the key instead of storing it</h2>
<div class="code"><pre>{
  "inputs": [
    { "id": "api-key", "type": "promptString", "description": "API key", "password": true }
  ],
  "servers": {
    "my-server": {
      "type": "http",
      "url": "https://example.com/mcp",
      "headers": { "Authorization": "Bearer ${input:api-key}" }
    }
  }
}</pre></div>
<p>VS Code asks once per session. Nothing secret lands in the repository, which also means the
config is safe to commit for a team.</p>

<h2>Local servers</h2>
<div class="code"><pre>{
  "servers": {
    "fetch": { "type": "stdio", "command": "uvx", "args": ["mcp-server-fetch"] }
  }
}</pre></div>

<h2>Diagnostics</h2>
<p>Each server has an output channel (<em>MCP: &lt;name&gt;</em>) with the handshake and every tool
call. When a call fails, that log names the tool and the error the server returned — much faster
than guessing from the chat.</p>
""",
    },
    {
        "slug": "mcp-server-security-checklist",
        "title": "A security checklist before you connect an MCP server",
        "description": "Ten checks that catch the failures people actually hit: over-broad keys, tool "
                       "output that carries instructions, and servers that can write.",
        "date": "2026-12-08",
        "body": """
<p>An MCP server is code or a service that an autonomous agent calls with your credentials. The
risks are ordinary and mostly avoidable.</p>

<h2>1. Read what the server can do, not what it says</h2>
<p>The tool descriptions are the real surface. A “search” tool that also accepts a URL and returns
page contents can fetch anything the network allows. Look at argument schemas before the marketing
copy.</p>

<h2>2. Use the narrowest credential</h2>
<p>A read-only token, a scoped project key, a database user limited to one schema. Never a
personal admin token. If the server only needs to read files, do not give it a shell.</p>

<h2>3. Treat tool output as untrusted input</h2>
<p>This is the one people miss. A server that reads a web page, an inbox or an issue tracker can
carry text written by a stranger, and that text can read like an instruction. Prefer clients that
show the tool result before the next action, and avoid auto-approve on servers that read
third-party content.</p>

<h2>4. Separate read servers from write servers</h2>
<p>Keep a server that can deploy, merge or pay in a different config scope, ideally in a different
session, from the ones that gather information. If a write tool is not needed for the task, disable
it rather than trusting the model to skip it.</p>

<h2>5. Know where the data goes</h2>
<p>For a hosted server your queries leave your machine. Check the publisher, the privacy page and
the jurisdiction. For a local server, the process runs with your permissions and can read what you
can read.</p>

<h2>6. Watch the transport</h2>
<p>Prefer HTTPS endpoints only. A config that accepts an <code class="inline">http://</code> URL is
sending credentials in clear text. Self-signed certificates are a red flag for anything holding a
key.</p>

<h2>7. Pin versions for local packages</h2>
<p><code class="inline">npx -y package</code> always installs the latest release. For anything that
stays in a workflow, pin a version so an update cannot silently change what runs.</p>

<h2>8. Check whether it is alive before you debug your config</h2>
<p>Half of “broken MCP server” reports are dead endpoints. Our directory shows the weekly check
result for remote servers, including the HTTP code we received.</p>

<h2>9. Limit the blast radius of a mistake</h2>
<p>Run experimental servers in a scratch workspace with test credentials. Give IRC-style “just try
it” servers nothing that matters.</p>

<h2>10. Rotate and revoke</h2>
<p>Keep a list of which key belongs to which server. When a server leaves your config, revoke its
key — deleting the config does not invalidate anything on the publisher's side.</p>

<p class="note">No scanner can certify a server for you. This is a short list of things you can check
in five minutes, not a security audit.</p>
""",
    },
    {
        "slug": "korean-data-for-ai-agents",
        "title": "Korean public data for AI agents: where the sources are",
        "description": "data.go.kr, KOSIS, DART, law and real-estate records — which APIs exist, what "
                       "they need, and which MCP servers wrap them today.",
        "date": "2026-12-08",
        "body": """
<p>Korean public data is thinner in the MCP ecosystem than it should be: the sources are open, but
most English-language directories index only a handful of servers that read them. Here is the
landscape, honestly, with what each source requires.</p>

<h2>The sources worth knowing</h2>
<ul>
  <li><strong>data.go.kr</strong> (공공데이터포털) — the national open-data portal. Thousands of
  datasets behind one API-key system, with per-dataset usage limits and a separate “활용신청”
  approval for some of them. The key is free; approval can take a day.</li>
  <li><strong>KOSIS</strong> — the national statistics office. Population, employment, prices,
  regional indicators. An open API with a key, and a taxonomy that takes a while to learn.</li>
  <li><strong>DART</strong> — corporate filings for KOSPI and KOSDAQ companies. Free key, XML
  responses, and an English interface that lags the Korean one.</li>
  <li><strong>국가법령정보센터</strong> — statutes and bills, with an open API for law text.</li>
  <li><strong>Real-estate transaction data</strong> — the Ministry of Land publishes actual
  transaction prices per apartment complex; the public API needs a key and returns per-month
  batches, not a search index.</li>
</ul>

<h2>What the friction actually is</h2>
<p>Three things, repeatedly: an API key that must be requested per dataset, Korean-language field
names and codes that need a lookup table, and pagination shapes that differ per dataset. A good MCP
server absorbs all three and returns something a model can reason about.</p>

<h2>Servers that wrap Korean data today</h2>
<p>The <a href="/collections/korea-data/">Korea Data collection</a> on this site lists every server
in the official registry that touches Korean sources, each with its measured status. At the time of
writing that is a short list — a few dozen entries, of which a majority answer without a key.</p>
<p class="note">One of them is ours: <a href="/servers/io-github-hyungseok2051/korea-data-mcp/">Korea
Data MCP</a>, published by this site's operator. It bundles four Korean sources behind one endpoint
and is marked as operated by us wherever it appears. Its per-client setup pages — Claude Desktop and
Code, Cursor, VS Code, Cline, Windsurf, ChatGPT, Zed, Gemini CLI, Codex CLI — start at
<a href="../guides/korea-data-mcp/">the korea-data-mcp setup set</a>.</p>

<h2>If you are publishing one</h2>
<p>Register it in the official MCP Registry so directories can find it, publish the endpoint over
streamable HTTP, and document the key model. Servers that need a per-dataset approval should say so
on their first screen — that is the single most common reason people abandon a Korean data tool
after five minutes.</p>
""",
    },
]

CATEGORY_BLURBS = {
    "databases": "Query languages, schema inspection and vector stores. The most contested slice of "
                 "the registry: check whether an endpoint needs a connection string or a hosted key "
                 "before comparing anything else.",
    "dev-tools": "Repositories, issues, reviews, CI, deploys and logs. The largest category and the "
                 "one where a dead endpoint costs the most, because these servers sit in the middle "
                 "of a workflow.",
    "ai-models": "Model catalogues, inference endpoints, embeddings, prompt plumbing and agent "
                 "orchestration. Useful when you are building a layer on top of a provider.",
    "finance": "Market data, filings, payments, invoicing and bookkeeping. Authentication is the "
                 "norm here; the status word tells you whether the service is up, not whether you "
                 "have permission.",
    "media": "Video, audio, transcripts and image generation. Many of these are thin wrappers around "
             "a paid API, so read the tool list before assuming the free tier covers your case.",
    "browser-automation": "Real browsers, scrapers and screenshot services. The heaviest servers in "
                          "latency terms and the ones most sensitive to bot protection on the target "
                          "site.",
    "ecommerce": "Storefronts, catalogues, orders and price monitoring. Shopify dominates this slice; "
                 "several entries are separate wrappers around the same admin API.",
    "productivity": "Notion, Slack, calendars, mail and task boards. Almost everything here uses "
                    "OAuth, so “key required” is the normal, healthy answer.",
    "docs-knowledge": "Documentation retrieval, knowledge bases and memory. The best of these return "
                      "narrow, paged excerpts; the worst dump a whole site into your context.",
    "marketing-seo": "Search console data, keyword research, ads and social scheduling. Check the "
                     "scope of the OAuth grant — read access is usually enough.",
    "maps-travel": "Geocoding, places, routes, weather and travel inventory. Latency matters more "
                   "than usual because agents tend to call these in loops.",
    "legal-gov": "Legislation, patents and public-sector data, including the Korean public-data "
                 "servers in this index. Key models differ per dataset, not per server.",
    "web-search": "Search APIs and SERP wrappers. Several vendors have both an official server and "
                  "third-party mirrors — compare the publisher before the feature list.",
    "security": "Vulnerability data, secret scanning, compliance checks. Treat any server that can "
                "read secrets as write-capable in practice.",
    "data-analytics": "Warehouses, dashboards and metrics. Overlaps with databases; the split here is "
                      "whether the server reads rows or reads aggregates.",
    "design": "Figma files, image generation and design assets. Still the least uniform category — "
              "check transport support per client.",
    "health-science": "Clinical, genomic and research sources. Licensing terms are the real "
                      "constraint, not the protocol.",
    "language": "Translation, localisation and Korean-language utilities. Small but growing.",
    "education": "Courses, flashcards and study tools. Few production-grade servers yet.",
    "files-storage": "Object stores, document conversion and OCR. Choose local over remote when the "
                     "documents are sensitive.",
    "other": "Servers that do not fit a domain keyword rule. Ordered by how recently they were "
             "updated.",
}


# The long-form article archive lives in its own module so this file stays readable; merge it here so
# every page builder sees a single ordered list. The korea-data-mcp client setup guides are a third
# module for the same reason: ten pages that share one structure but not one word.
from guides_extra import GUIDES_EXTRA  # noqa: E402
from korea_guides import KOREA_GUIDES  # noqa: E402

GUIDES = GUIDES + GUIDES_EXTRA + KOREA_GUIDES
