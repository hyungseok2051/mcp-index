"""Client setup guides for korea-data-mcp — ten pages, one per AI client.

Every page follows the same six parts: a three-line summary, the exact config file or command,
the working korea-data-mcp entry, how to check the first tool call, where people get stuck, and
the links. The commands and file paths come from each client's own documentation, read on
2026-12-12; the official URL is cited at the bottom of the page it was used on.

korea-data-mcp facts used here (verified 2026-12-12, not copied from a listing):
  * endpoint  https://korea-data-mcp.mcpize.run  (streamable HTTP, hosted by MCPize)
  * a plain GET returns 401 with
    `WWW-Authenticate: Bearer realm="mcpize", scope="mcp:tools mcp:resources mcp:prompts"`,
    i.e. the MCPize OAuth gate, not an outage. The protected-resource metadata is at
    https://mcpize.run/.well-known/oauth-protected-resource/korea-data-mcp and the authorization
    server publishes a registration endpoint (DCR) and PKCE S256 support.
  * 7 tools: 4 free, 3 Pro (license_key argument, Polar $15/month).
"""

MCP = {
    "name": "korea-data-mcp",
    "endpoint": "https://korea-data-mcp.mcpize.run",
    "mcpize": "https://mcpize.com/mcp/korea-data-mcp",
    "glama": "https://glama.ai/mcp/servers/hyungseok2051/korea-data-mcp",
    "registry": "io.github.hyungseok2051/korea-data-mcp@1.0.0",
    "registry_url": "https://registry.modelcontextprotocol.io/v0/servers?search=korea-data-mcp",
    "server_page": "/servers/io-github-hyungseok2051/korea-data-mcp/",
}

DATE = "2026-12-12"
KIND = "Setup guide"
TAG = "Korea Data MCP"


def links(*docs: tuple[str, str]) -> str:
    """Footer of every page: the client's own docs first, then the server's three public listings."""
    doc_items = "".join(
        f'\n  <li>Official documentation: <a href="{url}" rel="nofollow noopener">{label}</a></li>'
        for label, url in docs
    )
    return f"""
<h2>Sources and links</h2>
<ul>{doc_items}
  <li>The server: <a href="{MCP['mcpize']}">korea-data-mcp on MCPize</a> — endpoint, the seven
  tools with their real descriptions, and the upgrade link for the three Pro tools.</li>
  <li>Registry entry: <code class="inline">{MCP['registry']}</code>, readable from the
  <a href="{MCP['registry_url']}" rel="nofollow noopener">official MCP Registry</a>. Our own
  <a href="{MCP['server_page']}">server page</a> on this site carries the weekly probe result.</li>
  <li>Mirror listing: <a href="{MCP['glama']}" rel="nofollow noopener">Glama</a>.</li>
</ul>
"""


KOREA_GUIDES = [
    # ---------------------------------------------------------------- Claude Desktop
    {
        "slug": "korea-data-mcp-claude-desktop",
        "title": "Add korea-data-mcp to Claude Desktop",
        "description": "Claude Desktop takes the hosted Korean data server as a custom connector: one "
                       "URL, an OAuth sign-in, no config file — and the 401 you will see first.",
        "client": "Claude Desktop",
        "body": """
<p class="note">Claude Desktop adds a hosted MCP server as a <em>connector</em>, not as an entry in
<code class="inline">claude_desktop_config.json</code>: you paste the URL, Claude reads the server's
auth metadata, and you sign in with an MCPize account in the browser. The server's four free tools
(Apple Music Korea chart, startup grants, apartment trades, English tourism) need no API key. The
endpoint answers a plain browser visit with <code class="inline">401</code>, and that is the gate
this page walks you through, not a broken server.</p>

<h2>What you need</h2>
<ul>
  <li>The Claude desktop app (or claude.ai) signed in. Free plans can hold <strong>one</strong> custom
  connector, so if the slot is taken, remove another one first.</li>
  <li>On Team and Enterprise, only an Owner can add a connector for the workspace; members connect
  to it afterwards.</li>
  <li>Nothing else. No Node, no local process: Claude connects to the server from Anthropic's
  infrastructure over public HTTPS on port 443.</li>
</ul>

<h2>Add the connector</h2>
<ol>
  <li>Open <strong>Customize → Connectors</strong>, then <strong>Add → Add custom connector</strong>.</li>
  <li>Name: <code class="inline">korea-data-mcp</code>.</li>
  <li>URL, exactly: <code class="inline">https://korea-data-mcp.mcpize.run</code> — no
  <code class="inline">/mcp</code> suffix, no trailing slash.</li>
  <li>Claude fills in the sign-in method it detected. Keep <strong>OAuth</strong>, and keep the
  detected OAuth client option: the server advertises both a client-metadata document and dynamic
  registration, so either choice works. If the dialog offers "Sign in when needed", leave it on so
  the connector can be added before you sign in.</li>
  <li><strong>Add</strong>, then press <strong>Connect</strong> on the new connector and finish the
  MCPize sign-in in the browser tab that opens.</li>
</ol>

<p>MCPize also publishes an <strong>Add to Claude</strong> button on the server page that pre-fills
the name and URL; it lands on the same dialog, so the two routes are the same connector.</p>

<h2>Check the first tool call</h2>
<p>Start a new conversation and ask, naming the connector:</p>
<div class="code"><pre>Use korea-data-mcp to show the top 5 songs on the Apple Music Korea chart right now.</pre></div>
<p>The answer you want is a five-row list with rank, title, artist, genre, release date and an Apple
Music link, closing with the source and fetch time — that footer is how the server marks a real
fetch. A plausible list with no tool call, or a refusal to name any tool, means the connector is
attached but the session did not use it: toggle it on for the conversation with the "+" button.</p>
<p>Second call, if the first worked: <em>"Find open Korean startup grant announcements for AI
companies in Seoul."</em> That one reaches data.go.kr through the operator's relay and takes a second
or two longer.</p>

<h2>Where people get stuck</h2>
<ul>
  <li><strong>A 401 in the connector status.</strong> The server answered without a token. Press
  Connect and finish the browser sign-in; re-adding the connector does not skip that step.</li>
  <li><strong>Connector added, tools never called.</strong> Connectors are enabled per conversation.
  Check the "+" menu, then ask again with the server named.</li>
  <li><strong>A config-file snippet for this URL.</strong> Anthropic documents
  <code class="inline">claude_desktop_config.json</code> for local (stdio) servers that run on your
  machine. A hosted HTTPS endpoint belongs in the connector dialog; pasting it into the config file
  is the usual cause of "server never appears".</li>
  <li><strong>Team workspace.</strong> If Add is missing, you are not an Owner — ask one to add the
  connector; your own account then connects to it.</li>
</ul>

<h2>Pro tools</h2>
<p>Three of the seven tools are Pro (<code class="inline">korea_data_bulk_export</code>,
<code class="inline">korea_startup_grants_match</code>, <code class="inline">korea_realestate_compare</code>).
They are not key-gated in the connector dialog: they accept a <code class="inline">license_key</code>
argument and answer with an upgrade message instead of data when it is missing. The four free tools
above are unaffected.</p>
""" + links(
            ("Get started with custom connectors using remote MCP",
             "https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp"),
            ("Add a connector that isn't in the directory",
             "https://claude.com/docs/connectors/custom/add-unlisted"),
        ),
    },
    # ---------------------------------------------------------------- Claude Code
    {
        "slug": "korea-data-mcp-claude-code",
        "title": "Add korea-data-mcp to Claude Code",
        "description": "One command adds the hosted Korean public data server to Claude Code; /mcp "
                       "finishes the OAuth sign-in and lists all seven tools.",
        "client": "Claude Code",
        "body": """
<p class="note">Claude Code speaks streamable HTTP natively, so korea-data-mcp is a single command
with no config file and no bridge. The first run after adding it shows <code class="inline">! Needs
authentication</code>; the browser sign-in you start from <code class="inline">/mcp</code> clears it.
Four tools work without any key or subscription, and <code class="inline">korea_kpop_top_charts</code>
is the fastest way to prove the connection.</p>

<h2>Add it</h2>
<div class="code"><pre>claude mcp add --transport http --scope user korea-data-mcp https://korea-data-mcp.mcpize.run</pre></div>
<p>Scope decides where the entry lives: <code class="inline">--scope user</code> keeps it for every
project on this machine, <code class="inline">--scope project</code> writes <code class="inline">.mcp.json</code>
next to the code so a team inherits it, and the default local scope ties it to the current project
only. For a read-only public-data server, user or project scope both make sense; project scope means
the file passes review like any other config change.</p>

<h2>The same thing as JSON</h2>
<p>If you would rather keep it in <code class="inline">.mcp.json</code> (project) or
<code class="inline">~/.claude.json</code> (user), the entry is:</p>
<div class="code"><pre>{
  "mcpServers": {
    "korea-data-mcp": {
      "type": "http",
      "url": "https://korea-data-mcp.mcpize.run"
    }
  }
}</pre></div>
<p>The <code class="inline">type</code> field is not optional here: Claude Code reads an entry that
has a <code class="inline">url</code> but no <code class="inline">type</code> as a stdio server, skips
it, and reports <em>"has a url but no type"</em>. <code class="inline">streamable-http</code> is
accepted as an alias for <code class="inline">http</code>, so JSON copied from another client usually
works once that field is present.</p>

<h2>Sign in, then check the first call</h2>
<ol>
  <li><code class="inline">claude mcp list</code> — the entry is there with
  <code class="inline">! Needs authentication</code>.</li>
  <li>Start <code class="inline">claude</code> and run <code class="inline">/mcp</code>. Pick
  <code class="inline">korea-data-mcp</code> and choose <strong>Authenticate</strong>; the browser
  opens the MCPize sign-in and returns to the CLI.</li>
  <li><code class="inline">/mcp</code> again: the server now shows the tools. Seven of them, four
  free.</li>
  <li>Ask: <em>"Use korea_kpop_top_charts with limit 5 and chart songs."</em> Expect rank, title,
  artist, genre, release date and an Apple Music link per row, plus a source line with the fetch
  time.</li>
</ol>
<p><code class="inline">claude mcp get korea-data-mcp</code> prints the stored configuration and the
connection status without starting a session.</p>

<h2>Where people get stuck</h2>
<ul>
  <li><strong>"Needs authentication" forever.</strong> The OAuth callback needs a browser that can
  reach <code class="inline">localhost</code> on the same machine. Over SSH without port forwarding,
  sign in locally first, or run the CLI on the machine with the browser.</li>
  <li><strong>Entry skipped with a url/type message.</strong> Add <code class="inline">"type": "http"</code>.</li>
  <li><strong>Project-scope server "pending approval".</strong> Run <code class="inline">claude</code>
  in the folder once and accept the workspace trust dialog; a committed
  <code class="inline">.mcp.json</code> cannot approve itself.</li>
  <li><strong>Removing it.</strong> <code class="inline">claude mcp logout korea-data-mcp</code> revokes
  the stored token at the authorization server where supported, then
  <code class="inline">claude mcp remove korea-data-mcp</code> deletes the entry.</li>
  <li><strong>401 on every call.</strong> The token expired or was issued for another MCPize account:
  run <code class="inline">/mcp</code> → Authenticate again.</li>
</ul>

<h2>Pro tools</h2>
<p>The three Pro tools take a <code class="inline">license_key</code> argument in the call itself
(<code class="inline">korea_data_bulk_export</code>, <code class="inline">korea_startup_grants_match</code>,
<code class="inline">korea_realestate_compare</code>). Without a key they answer with an upgrade
message and the free-tool list, so a stray call never breaks a session.</p>
""" + links(
            ("Connect Claude Code to tools via MCP", "https://docs.claude.com/en/docs/claude-code/mcp"),
            ("Claude Code MCP quickstart", "https://code.claude.com/docs/en/mcp-quickstart"),
        ),
    },
    # ---------------------------------------------------------------- Cursor
    {
        "slug": "korea-data-mcp-cursor",
        "title": "Add korea-data-mcp to Cursor",
        "description": "The .cursor/mcp.json entry for korea-data-mcp, project versus global scope, and "
                       "how Cursor's sign-in prompt turns the endpoint's 401 into a tool list.",
        "client": "Cursor",
        "body": """
<p class="note">Cursor reads MCP servers from one JSON file, project or global, and takes a hosted
endpoint as a <code class="inline">url</code>. It handles OAuth for you: the first time it reaches
korea-data-mcp it gets a 401 with an auth challenge, opens a browser sign-in, and stores the token.
The chart tool needs no key, so the round trip takes about a minute.</p>

<h2>Add it</h2>
<p>Create <code class="inline">.cursor/mcp.json</code> in the project (shared with the team, commit
it) or <code class="inline">~/.cursor/mcp.json</code> for every project. Both files are merged, and
the project entry wins when a server name appears in both.</p>
<div class="code"><pre>{
  "mcpServers": {
    "korea-data-mcp": {
      "url": "https://korea-data-mcp.mcpize.run"
    }
  }
}</pre></div>
<p>Then restart Cursor. Open <strong>Settings → MCP</strong>: the server appears in the list with a
status dot. Select it and complete the sign-in prompt if Cursor shows one; if it only shows a red
dot, open the server's panel and press the authenticate action there.</p>

<h2>Check the first tool call</h2>
<p>Open a chat in Agent mode and ask:</p>
<div class="code"><pre>Use the korea-data-mcp tools to list the top 5 songs on the Apple Music Korea chart.</pre></div>
<p>A real answer has five rows with rank, artist, genre and an Apple Music link, and a source line
with the fetch time. If the model says it has no such tool, the server has no token yet or the tools
are switched off for that chat — check the tool picker in the chat box.</p>
<p>Post-approval note: Cursor asks before the first call from a server. The server is read-only, so
you can approve for the session without worrying about writes.</p>

<h2>Where people get stuck</h2>
<ul>
  <li><strong>Red dot, no sign-in prompt.</strong> Usually a stale config: Cursor only re-reads the
  file on restart. Quit fully and reopen.</li>
  <li><strong>A copied <code class="inline">"type": "sse"</code> entry.</strong> korea-data-mcp serves
  streamable HTTP; the SSE legacy transport is a different handshake. Leave
  <code class="inline">type</code> out (Cursor infers HTTP from <code class="inline">url</code>) or
  set it to <code class="inline">http</code>.</li>
  <li><strong>Config works in Claude Code but not here.</strong> Claude Code requires
  <code class="inline">"type": "http"</code> on a url entry; Cursor accepts the shorter form. Copying
  in either direction is fine — just do not drop the field on the Claude Code side.</li>
  <li><strong>Header-based auth.</strong> Do not add an <code class="inline">Authorization</code>
  header with a made-up token: that value wins over OAuth and every call comes back 401.</li>
  <li><strong>Corporate proxy.</strong> The OAuth callback is a loopback URL; a proxy that intercepts
  localhost breaks the return trip.</li>
</ul>

<h2>Pro tools and pricing</h2>
<p><code class="inline">korea_data_bulk_export</code>, <code class="inline">korea_startup_grants_match</code>
and <code class="inline">korea_realestate_compare</code> expect a <code class="inline">license_key</code>
argument (Polar, $15/month). Unlicensed calls return an upgrade message, not an error.</p>
""" + links(
            ("Model context protocol (MCP) — Cursor docs", "https://cursor.com/docs/mcp"),
            ("MCP integrations — install and auth",
             "https://prod.cursor.com/help/customization/mcp"),
        ),
    },
    # ---------------------------------------------------------------- VS Code
    {
        "slug": "korea-data-mcp-vscode",
        "title": "Add korea-data-mcp to VS Code (GitHub Copilot)",
        "description": "Copilot's current MCP configuration: the mcpServers file, the guided Add Server "
                       "flow, and the legacy .vscode/mcp.json format that still confuses people.",
        "client": "VS Code",
        "body": """
<p class="note">VS Code's MCP story changed: the Copilot harness reads a top-level
<code class="inline">mcpServers</code> object from a personal <code class="inline">mcp-config.json</code>
or a workspace-root <code class="inline">.mcp.json</code>, and the older
<code class="inline">.vscode/mcp.json</code> with its <code class="inline">servers</code> key belongs to
the deprecated Local harness. korea-data-mcp is an HTTP server, so it is a URL plus one Authenticate
click. Pick Copilot Global if you want the server in every workspace.</p>

<h2>Route 1 — the guided flow</h2>
<ol>
  <li>In a chat with <strong>Copilot</strong> selected as the session target, run
  <strong>Chat: Open Customizations</strong> and choose <strong>MCP Servers</strong>.</li>
  <li><strong>Add Server (+)</strong> in the <em>User</em> group, then choose
  <strong>HTTP</strong> and enter <code class="inline">https://korea-data-mcp.mcpize.run</code>.</li>
  <li>Server ID: <code class="inline">korea-data-mcp</code>. Destination:
  <strong>Global → Copilot Global</strong> (personal) or the workspace-root
  <code class="inline">.mcp.json</code> if teammates should share it.</li>
  <li>Accept the server trust request, then use <strong>Authenticate</strong> in the server's actions
  when it appears. The OAuth sign-in runs in your browser.</li>
</ol>

<h2>Route 2 — the config file</h2>
<p>Personal configuration: <code class="inline">$COPILOT_HOME/mcp-config.json</code>, or
<code class="inline">~/.copilot/mcp-config.json</code> when <code class="inline">COPILOT_HOME</code> is
unset. Shared: <code class="inline">.mcp.json</code> at the workspace root. Both use the same shape:</p>
<div class="code"><pre>{
  "mcpServers": {
    "korea-data-mcp": {
      "type": "http",
      "url": "https://korea-data-mcp.mcpize.run",
      "tools": ["*"]
    }
  }
}</pre></div>
<p><code class="inline">"type": "http"</code> is streamable HTTP; <code class="inline">tools</code>
limits which of the seven tools are offered, and <code class="inline">["*"]</code> offers all of them.
Do not put a credential in this file: the personal config is not a secret store, and the workspace
file is meant to be committed.</p>

<h2>The legacy file you may already have</h2>
<p>An existing <code class="inline">.vscode/mcp.json</code> uses a different wrapper — and VS Code
documents that format as deprecated, with the Local harness going away in February 2027. It still
works today:</p>
<div class="code"><pre>{
  "servers": {
    "korea-data-mcp": {
      "type": "http",
      "url": "https://korea-data-mcp.mcpize.run"
    }
  }
}</pre></div>
<p>If you keep it there, start the server from the file's inline <strong>Start</strong> action or with
<strong>MCP: List Servers</strong>, and migrate when you next touch the config.</p>

<h2>Check the first tool call</h2>
<p>Ask a low-impact, specific question and name the server:</p>
<div class="code"><pre>Use the korea-data-mcp tools to show the top 5 Apple Music Korea chart songs. Do not change any files.</pre></div>
<p>Expand the tool call in the conversation. You should see <code class="inline">korea_kpop_top_charts</code>
with its arguments, and the answer should carry rank, artist and an Apple Music link. A plausible
answer with no tool block proves nothing.</p>

<h2>Where people get stuck</h2>
<ul>
  <li><strong>Server listed, tool never used.</strong> Confirm the chat's session target is Copilot
  and the tools are enabled in the tool picker; then ask again naming the server.</li>
  <li><strong>Sign-in loops.</strong> VS Code coordinates Copilot's auth in the editor; another
  client's saved token is not reused. Finish the browser step from this window.</li>
  <li><strong><code class="inline">${VAR}</code> in a workspace file.</strong> The guided workspace
  form rejects references; edit the source file through <em>Other Properties</em> instead. There is
  no <code class="inline">envFile</code> or <code class="inline">inputs</code> support in the Copilot
  files.</li>
  <li><strong>Older VS Code.</strong> The Copilot Global destination needs a recent build; update if
  the destination list is missing.</li>
  <li><strong>A 401 during Authenticate.</strong> That is the expected challenge; finish the MCPize
  sign-in and retry the call.</li>
</ul>

<h2>Pro tools</h2>
<p>The three Pro tools need a <code class="inline">license_key</code> argument in each call
(Polar, $15/month). Everything else on this page works on the free tools: chart, grant search,
apartment trades, tourism.</p>
""" + links(
            ("Add and use MCP servers in VS Code",
             "https://code.visualstudio.com/docs/agent-customization/mcp-servers/"),
            ("MCP configuration reference",
             "https://code.visualstudio.com/docs/agents/reference/mcp-configuration"),
        ),
    },
    # ---------------------------------------------------------------- Cline
    {
        "slug": "korea-data-mcp-cline",
        "title": "Add korea-data-mcp to Cline",
        "description": "Cline's cline_mcp_settings.json entry with type streamableHttp, the Remote "
                       "Servers tab, and the `cline mcp add` one-liner.",
        "client": "Cline",
        "body": """
<p class="note">Cline keeps MCP servers in one settings file and needs the transport spelled out:
<code class="inline">streamableHttp</code> for korea-data-mcp. The hosted endpoint also has a
Remote Servers tab in the panel, which is faster than editing JSON by hand.
OAuth is authorized from Cline's MCP menu, and the chart tool needs no key after that.</p>

<h2>Add it in the panel</h2>
<ol>
  <li>Open the Cline panel and click the <strong>MCP Servers</strong> icon (stacked-server icon in the
  top toolbar).</li>
  <li><strong>Remote Servers</strong> tab: Server Name <code class="inline">korea-data-mcp</code>,
  Server URL <code class="inline">https://korea-data-mcp.mcpize.run</code>, Transport
  <strong>Streamable HTTP</strong>. <strong>Add Server</strong>.</li>
  <li>When Cline reports the server needs authorization, run the OAuth step: the
  <strong>Configure</strong> tab's server menu, or <code class="inline">cline mcp</code> in a terminal
  → <em>Authorize OAuth</em>. A browser opens for the MCPize sign-in.</li>
</ol>

<h2>Add it in the file</h2>
<p><strong>Configure</strong> tab → <strong>Configure MCP Servers</strong> opens the settings JSON:
<code class="inline">~/.cline/data/settings/cline_mcp_settings.json</code> in the CLI (override the
path with <code class="inline">CLINE_MCP_SETTINGS_PATH</code>), or the extension's own copy of that
file. Add under <code class="inline">mcpServers</code>:</p>
<div class="code"><pre>{
  "mcpServers": {
    "korea-data-mcp": {
      "type": "streamableHttp",
      "url": "https://korea-data-mcp.mcpize.run",
      "disabled": false,
      "autoApprove": []
    }
  }
}</pre></div>
<p><code class="inline">autoApprove</code> stays empty on purpose. The server cannot write anything,
but auto-approving a server you have not watched answer once is how a surprising tool output reaches
the model without a review step.</p>

<h2>Or from the terminal</h2>
<div class="code"><pre>cline mcp add korea-data-mcp https://korea-data-mcp.mcpize.run --transport http --yes</pre></div>
<p>Then <code class="inline">cline mcp</code> for the interactive menu, which lists servers, toggles
them, and runs <em>Authorize OAuth</em>. <code class="inline">cline config mcp --json</code> prints the
current configuration without the wizard.</p>

<h2>Check the first tool call</h2>
<p>In Cline's chat, ask:</p>
<div class="code"><pre>Use korea_kpop_top_charts with limit 5 to show the current Apple Music Korea songs.</pre></div>
<p>Approve the call when Cline asks. Success looks like five ranked entries with artist, genre and a
link, plus the server's source/timestamp footer. Then try
<code class="inline">korea_startup_grants_search</code> with <code class="inline">keyword</code> set to
a Korean or English word — that one exercises the data.go.kr path.</p>

<h2>Where people get stuck</h2>
<ul>
  <li><strong>Omitting <code class="inline">type</code>.</strong> Cline defaults a URL entry to the
  legacy SSE transport for backward compatibility, so a copied snippet without
  <code class="inline">"type": "streamableHttp"</code> connects to the wrong handshake and fails.</li>
  <li><strong>Auth errors after adding.</strong> The entry is saved but no token exists yet: run the
  OAuth authorization, do not add an Authorization header.</li>
  <li><strong>Tools missing.</strong> Restart the server from the MCP settings page; a server that
  failed its first start does not re-register its tools on its own.</li>
  <li><strong>Timeouts on first use.</strong> A cold relay call can take a few seconds; if Cline's
  MCP timeout is very low, raise it rather than assuming the server is down.</li>
</ul>

<h2>Pro tools</h2>
<p>The three Pro tools take a <code class="inline">license_key</code> argument per call
(Polar, $15/month) and answer with an upgrade message when it is missing. The four free tools —
including the chart you tested above — never need one.</p>
""" + links(
            ("MCP — add, configure and use MCP servers in Cline",
             "https://docs.cline.bot/mcp/configuring-mcp-servers"),
        ),
    },
    # ---------------------------------------------------------------- Windsurf / Devin
    {
        "slug": "korea-data-mcp-windsurf",
        "title": "Add korea-data-mcp to Windsurf (now Devin Desktop)",
        "description": "Windsurf's agent now ships as Devin Desktop and the Devin CLI: devin mcp add, "
                       ".devin/mcp_config.json, and devin mcp login for the MCPize OAuth gate.",
        "client": "Windsurf (Devin Desktop)",
        "body": """
<p class="note">Windsurf's MCP documentation now redirects to Devin's: the editor's agent is the
Devin Local agent, it reads the Devin CLI's MCP configuration, and the command to add a server is
<code class="inline">devin mcp add</code>. The file is <code class="inline">.devin/mcp_config.json</code>
(project) or <code class="inline">~/.config/devin/mcp_config.json</code> (user). Authentication is a
separate step — <code class="inline">devin mcp login</code> — and korea-data-mcp needs it, because
the endpoint answers 401 until an MCPize sign-in completes.</p>

<h2>Add it</h2>
<div class="code"><pre># this computer, every project
devin mcp add -s user korea-data-mcp https://korea-data-mcp.mcpize.run

# or shared with the repository
devin mcp add -s project korea-data-mcp https://korea-data-mcp.mcpize.run</pre></div>
<p>A URL as a positional argument means streamable HTTP, so no transport flag is needed. Without
<code class="inline">-s</code> the entry lands in local scope
(<code class="inline">.devin/mcp_config.local.json</code>), which is gitignored — the right place for
anything you would not commit.</p>

<h2>By hand, if you prefer the file</h2>
<p>Project: <code class="inline">.devin/mcp_config.json</code>. User:
<code class="inline">~/.config/devin/mcp_config.json</code>
(<code class="inline">%APPDATA%\\devin\\mcp_config.json</code> on Windows).</p>
<div class="code"><pre>{
  "mcpServers": {
    "korea-data-mcp": {
      "url": "https://korea-data-mcp.mcpize.run",
      "transport": "http"
    }
  }
}</pre></div>

<h2>Sign in</h2>
<div class="code"><pre>devin mcp login korea-data-mcp</pre></div>
<p>The browser opens, you sign in with MCPize, and the token is stored and refreshed automatically.
Each MCP client keeps its own OAuth session, so signing in from Claude Code earlier does not help
here.</p>

<h2>Check the first tool call</h2>
<div class="code"><pre>devin mcp list
devin mcp get korea-data-mcp</pre></div>
<p>Then ask the agent, in a session in a folder you are happy to have index:
<em>"Use korea-data-mcp to show the top 5 songs on the Apple Music Korea chart."</em> Five ranked
entries with artist and an Apple Music link, plus the source/fetch-time footer, is a working
connection. <code class="inline">/mcp</code> inside the TUI lists the same servers.</p>

<h2>Where people get stuck</h2>
<ul>
  <li><strong>The 401 is not retried as SSE.</strong> Devin reports an authentication challenge
  directly instead of falling back to the legacy SSE handshake. That is correct behaviour: run
  <code class="inline">devin mcp login korea-data-mcp</code>.</li>
  <li><strong>An older Windsurf build.</strong> Config file locations changed in v3000.3 (the Local
  3.6 release); before that, servers lived in the <code class="inline">mcpServers</code> key of
  <code class="inline">config.json</code>. Newer versions migrate those entries on startup — check
  your version before editing paths.</li>
  <li><strong>Wrong scope.</strong> A project entry is not visible in another workspace; use
  <code class="inline">-s user</code> for "everywhere on this machine".</li>
  <li><strong>Browser cannot open.</strong> On a remote box, copy the printed URL to a local browser;
  logins need a loopback callback.</li>
  <li><strong>Expired token.</strong> <code class="inline">devin mcp logout korea-data-mcp</code>,
  then log in again.</li>
</ul>

<h2>Pro tools</h2>
<p>The three Pro tools take a <code class="inline">license_key</code> argument per call (Polar,
$15/month). The free tier — chart, grant announcements, apartment trades, tourism — works as soon as
the sign-in above completes.</p>
""" + links(
            ("MCP configuration — Devin CLI (what Windsurf's docs now point to)",
             "https://docs.devin.ai/cli/extensibility/mcp/configuration"),
            ("Devin Local customizations — the editor's MCP page",
             "https://docs.windsurf.com/windsurf/cascade/mcp"),
        ),
    },
    # ---------------------------------------------------------------- ChatGPT
    {
        "slug": "korea-data-mcp-chatgpt",
        "title": "Add korea-data-mcp to ChatGPT as a custom MCP server",
        "description": "ChatGPT's plugin flow replaced Developer mode: paste the URL, let it discover "
                       "OAuth, scan the tools. Plan and admin requirements included.",
        "client": "ChatGPT",
        "body": """
<p class="note">ChatGPT connects to remote MCP servers through <strong>Plugins</strong> now; you no
longer have to turn on Developer mode to add one. korea-data-mcp goes in as a custom MCP server with
its URL, OAuth is discovered from the endpoint's 401 challenge, and ChatGPT scans the seven tools
before you can use them. The catch is on the account side: custom MCP servers are a Business and
Enterprise/Edu feature, and only admins or authorized developers can create one.</p>

<h2>What you need first</h2>
<ul>
  <li>ChatGPT on the web in a <strong>Business</strong> or <strong>Enterprise/Edu</strong> workspace.
  A personal Plus or Pro account cannot add a custom MCP server.</li>
  <li>The permission to create plugins with MCPs. On Business that means an admin or owner; on
  Enterprise an admin can grant it through role-based access control.</li>
  <li>Nothing else: the endpoint is public HTTPS on 443, which is what ChatGPT requires.</li>
</ul>

<h2>Add it</h2>
<ol>
  <li>Go to <strong>Plugins</strong> and press <strong>+</strong> → <strong>Add custom MCP
  server</strong>.</li>
  <li>Name <code class="inline">korea-data-mcp</code>; description optional, e.g. "Korean public data:
  music chart, startup grants, apartment trades, tourism".</li>
  <li>Under <strong>Connection</strong>, enter the URL:
  <code class="inline">https://korea-data-mcp.mcpize.run</code>.</li>
  <li><strong>Authentication</strong>: choose OAuth. The server advertises dynamic client
  registration and a client-metadata document, so ChatGPT can register itself; if the form offers
  "no authentication" as a fallback, do not pick it — the endpoint rejects unauthenticated calls.</li>
  <li>Read the risk warning, tick <strong>I understand and want to continue</strong>, then
  <strong>Create as a plugin</strong>.</li>
  <li>While ChatGPT scans the tools it will prompt the OAuth sign-in — finish it with your MCPize
  account. The tool list appears when the scan completes.</li>
</ol>

<h2>Check the first tool call</h2>
<p>Install the plugin if it is not already in your list, start a new conversation, type
<code class="inline">@</code> and pick <code class="inline">korea-data-mcp</code>, then ask:</p>
<div class="code"><pre>@korea-data-mcp show the top 5 songs on the Apple Music Korea chart right now</pre></div>
<p>You should get five entries with rank, artist, genre, release date and a link, plus the server's
source and fetch time. Then confirm the call itself in the tool activity, not only the answer text.</p>

<h2>Where people get stuck</h2>
<ul>
  <li><strong>"Add custom MCP server" is missing.</strong> The workspace plan or your role blocks it;
  ask the workspace owner to add the plugin, then install and connect it yourself.</li>
  <li><strong>Tool scan fails with 401.</strong> The OAuth authorization did not complete. Recreate
  the plugin, and finish the browser step during the scan.</li>
  <li><strong>Access expires after a while.</strong> ChatGPT needs refresh tokens from the
  authorization server; if a provider does not advertise <code class="inline">offline_access</code>,
  re-authenticate instead of assuming the server broke.</li>
  <li><strong>Members cannot use it.</strong> A plugin must be installed and connected per person,
  and only admins/owners publish it for the workspace.</li>
  <li><strong>No Developer mode.</strong> That switch belongs to the previous app flow; the current
  path is Plugins, as described above.</li>
</ul>

<h2>Pro tools</h2>
<p>Pro tools take a <code class="inline">license_key</code> argument (Polar, $15/month). ChatGPT does
not fill that in for you — the four free tools are the ones to test here.</p>
""" + links(
            ("Connecting custom MCP servers in ChatGPT (OpenAI Help Center)",
             "https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt"),
            ("Add custom MCP server — API docs", "https://developers.openai.com/api/docs/guides/custom-mcp-server"),
        ),
    },
    # ---------------------------------------------------------------- Zed
    {
        "slug": "korea-data-mcp-zed",
        "title": "Add korea-data-mcp to Zed",
        "description": "A context_servers entry in Zed's settings, the OAuth prompt that appears when "
                       "no Authorization header is set, and the green dot that proves it works.",
        "client": "Zed",
        "body": """
<p class="note">Zed calls MCP servers <em>context servers</em> and keeps them in its own settings
file under <code class="inline">context_servers</code>. A hosted server is
<code class="inline">url</code> and nothing else — Zed notices the missing
<code class="inline">Authorization</code> header, prompts the standard MCP OAuth flow, and stores the
token. The indicator next to the server turns green when the handshake completes.</p>

<h2>Add it from the UI</h2>
<ol>
  <li><strong>Settings → AI → MCP Servers</strong> (or the <code class="inline">agent: open settings</code>
  action, then <em>MCP Servers</em>).</li>
  <li><strong>Add Server</strong> → <strong>Add Remote Server</strong>.</li>
  <li>URL: <code class="inline">https://korea-data-mcp.mcpize.run</code>; name it
  <code class="inline">korea-data-mcp</code>.</li>
  <li>Accept the OAuth prompt when Zed raises it and finish the MCPize sign-in in the browser.</li>
</ol>

<h2>Add it in settings.json</h2>
<p>Open the file with <code class="inline">zed: open settings file</code> and add:</p>
<div class="code"><pre>{
  "context_servers": {
    "korea-data-mcp": {
      "url": "https://korea-data-mcp.mcpize.run"
    }
  }
}</pre></div>
<p>Leave <code class="inline">headers</code> out. A remote server with no configured
<code class="inline">Authorization</code> header is exactly what makes Zed start the OAuth flow; adding
a placeholder header suppresses the prompt and every call returns 401.</p>

<h2>Check the first tool call</h2>
<ol>
  <li><strong>Settings → AI → MCP Servers</strong>: the dot next to <code class="inline">korea-data-mcp</code>
  is green and its tooltip says "Server is active".</li>
  <li>In the Agent Panel, ask: <em>"Using the korea-data-mcp server, show the top 5 songs on the
  Apple Music Korea chart."</em> Naming the server helps the model pick its tools over Zed's
  built-in ones.</li>
  <li>Confirm five ranked entries with artist and an Apple Music link, and the server's source line.</li>
</ol>

<h2>Where people get stuck</h2>
<ul>
  <li><strong>Amber or red dot.</strong> Zed's tooltip gives the reason; 401 means the OAuth sign-in
  never completed, not that the endpoint is down.</li>
  <li><strong>Tools exist but are never called.</strong> Models differ here. A custom profile with
  the built-in tools narrowed down makes the server's tools the obvious choice, and
  <code class="inline">agent.tool_permissions.default</code> stays on <code class="inline">"confirm"</code>
  unless you want automatic approval.</li>
  <li><strong>Per-tool permissions.</strong> MCP tools use the <code class="inline">mcp:&lt;server&gt;:&lt;tool&gt;</code>
  form, so you can allow <code class="inline">korea_kpop_top_charts</code> while keeping the rest on
  confirm.</li>
  <li><strong>Expecting resources.</strong> Zed supports MCP tools and prompts; the server's tools are
  all tools, so nothing is missing.</li>
  <li><strong>External agents.</strong> If you run another agent inside Zed, it may read its own MCP
  config instead of Zed's — the forwarded set is described in Zed's external-agents page.</li>
</ul>

<h2>Pro tools</h2>
<p>Pro tools need a <code class="inline">license_key</code> argument per call (Polar, $15/month). Zed
does not add it for you; the seven tools are listed with their arguments on the MCPize page.</p>
""" + links(
            ("Model Context Protocol — Zed docs", "https://zed.dev/docs/ai/mcp"),
            ("MCP server extensions", "https://zed.dev/docs/extensions/mcp-extensions"),
        ),
    },
    # ---------------------------------------------------------------- Gemini CLI
    {
        "slug": "korea-data-mcp-gemini-cli",
        "title": "Add korea-data-mcp to Gemini CLI",
        "description": "settings.json with httpUrl (not url), automatic OAuth discovery on the "
                       "endpoint's 401, and /mcp auth when the browser step needs a nudge.",
        "client": "Gemini CLI",
        "body": """
<p class="note">Gemini CLI separates its two remote transports by key: <code class="inline">httpUrl</code>
is streamable HTTP and plain <code class="inline">url</code> is the older SSE endpoint. korea-data-mcp
is streamable HTTP, so <code class="inline">httpUrl</code> is the field. Point it at the endpoint, and
the CLI detects the 401, reads the authorization-server metadata, registers itself, and opens a
browser. <code class="inline">/mcp</code> then lists the tools.</p>

<h2>Add it</h2>
<div class="code"><pre>gemini mcp add --transport http -s user korea-data-mcp https://korea-data-mcp.mcpize.run</pre></div>
<p><code class="inline">-s user</code> writes to <code class="inline">~/.gemini/settings.json</code>;
<code class="inline">-s project</code> (the default) writes <code class="inline">.gemini/settings.json</code>
for one repository. The file entry for the HTTP transport looks like this — check yours with
<code class="inline">gemini mcp list</code> if the CLI wrote it for you:</p>
<div class="code"><pre>{
  "mcpServers": {
    "korea-data-mcp": {
      "httpUrl": "https://korea-data-mcp.mcpize.run"
    }
  }
}</pre></div>
<p>No <code class="inline">headers</code>, no <code class="inline">oauth</code> block: discovery from
the server's 401 challenge and its protected-resource metadata is enough. Add
<code class="inline">"timeout": 60000</code> if a cold relay call trips the default.</p>

<h2>Authorize and check the first call</h2>
<ol>
  <li>Start <code class="inline">gemini</code> and run <code class="inline">/mcp</code>. The server is listed
  with an auth state; <code class="inline">/mcp auth korea-data-mcp</code> starts the browser sign-in
  explicitly if it did not start on its own.</li>
  <li>Sign in with MCPize. The callback comes back to
  <code class="inline">http://localhost:&lt;port&gt;/oauth/callback</code>.</li>
  <li><code class="inline">/mcp</code> again — the seven tools should be listed under the server.</li>
  <li>Ask: <em>"Use korea_kpop_top_charts to show the top 5 Apple Music Korea songs."</em> The CLI
  asks for confirmation unless the server is trusted; approve, then check the five ranked rows with
  artist and link.</li>
</ol>

<h2>Where people get stuck</h2>
<ul>
  <li><strong>Connected but no tools.</strong> An <code class="inline">url</code> entry points at SSE;
  swap it for <code class="inline">httpUrl</code>.</li>
  <li><strong>OAuth cannot finish.</strong> The flow needs a local browser and a loopback callback. On
  a headless server or a plain SSH session it will not work — run the CLI locally, or port-forward.</li>
  <li><strong>Every tool call asks permission.</strong> That is the default
  (<code class="inline">trust: false</code>). For a read-only public-data server,
  <code class="inline">"trust": true</code> is a reasonable local choice; keep it off in shared project
  settings.</li>
  <li><strong>Issuer mismatch errors.</strong> Gemini CLI validates the <code class="inline">iss</code>
  parameter strictly. Discovery normally covers it; an explicit <code class="inline">oauth.issuer</code>
  block that disagrees with the server is the usual cause.</li>
  <li><strong><code class="inline">--header</code> pasted from an SSE example.</strong> A static
  Authorization header replaces the OAuth flow and gets 401; remove it.</li>
</ul>

<h2>Pro tools</h2>
<p>Pro tools take a <code class="inline">license_key</code> argument on each call (Polar, $15/month).
The free four — chart, grants, trades, tourism — need nothing beyond the sign-in above.</p>
""" + links(
            ("MCP servers with Gemini CLI (tools/mcp-server.md)",
             "https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/mcp-server.md"),
        ),
    },
    # ---------------------------------------------------------------- Codex CLI
    {
        "slug": "korea-data-mcp-codex-cli",
        "title": "Add korea-data-mcp to Codex CLI",
        "description": "codex mcp add --url, the [mcp_servers] table in config.toml, and codex mcp "
                       "login for the hosted server's OAuth gate.",
        "client": "Codex CLI",
        "body": """
<p class="note">Codex keeps MCP servers in <code class="inline">config.toml</code>, and the ChatGPT
desktop app and the IDE extension read the same file — configure once, use from any of them. A
remote server is <code class="inline">codex mcp add --url</code>, and OAuth is a separate login step.
korea-data-mcp's endpoint needs that login; <code class="inline">codex mcp login</code> handles the
registration and the browser round trip.</p>

<h2>Add it</h2>
<div class="code"><pre>codex mcp add korea-data-mcp --url https://korea-data-mcp.mcpize.run</pre></div>
<p>Then sign in:</p>
<div class="code"><pre>codex mcp login korea-data-mcp</pre></div>
<p>On a machine without a browser, use <code class="inline">codex mcp login --no-browser</code>: open
the printed authorization URL elsewhere and paste the full redirect URL back into the terminal, even
if the browser cannot load the callback page.</p>

<h2>Or write the table yourself</h2>
<p>User configuration lives in <code class="inline">~/.codex/config.toml</code>; a trusted project
can scope servers in <code class="inline">.codex/config.toml</code>.</p>
<div class="code"><pre>[mcp_servers.korea-data-mcp]
url = "https://korea-data-mcp.mcpize.run"</pre></div>
<p><code class="inline">auth</code> defaults to <code class="inline">oauth</code>, which is what this
server wants: stored MCP OAuth credentials, obtained by <code class="inline">codex mcp login</code>.
Do not add <code class="inline">bearer_token_env_var</code> or a static
<code class="inline">http_headers</code> Authorization value — MCPize issues tokens through its own
authorization server, and a hand-made header wins over OAuth and fails.</p>

<h2>Check the first tool call</h2>
<div class="code"><pre>codex mcp list</pre></div>
<p>Inside the TUI, <code class="inline">/mcp</code> shows the connected servers. Then ask:
<em>"Use the korea-data-mcp tools to list the top 5 songs on the Apple Music Korea chart."</em>
Success is five ranked entries with artist, genre and an Apple Music link, plus the server's source
and fetch-time footer.</p>

<h2>Where people get stuck</h2>
<ul>
  <li><strong>401 on the first call.</strong> The server is configured but not authorized: run
  <code class="inline">codex mcp login korea-data-mcp</code>.</li>
  <li><strong>Login completes, tools still missing.</strong> Restart the session; Codex caches the
  server list per run.</li>
  <li><strong>Wrong file.</strong> A project-scoped <code class="inline">.codex/config.toml</code> only
  applies in a trusted project; add it at user scope if you want it everywhere.</li>
  <li><strong>Desktop app or IDE extension.</strong> They share <code class="inline">config.toml</code>
  with the CLI, but each needs to be restarted after a change; both show an Authenticate action for
  servers that require OAuth.</li>
  <li><strong>Callback port conflict.</strong> If <code class="inline">http://127.0.0.1/callback</code>
  is taken, set <code class="inline">mcp_oauth_callback_port</code> in <code class="inline">config.toml</code>.</li>
</ul>

<h2>Pro tools</h2>
<p>Pro tools take a <code class="inline">license_key</code> argument per call (Polar, $15/month). The
free four tools need nothing beyond the login above.</p>
""" + links(
            ("Model Context Protocol — Codex (CLI, config.toml, OAuth login)",
             "https://developers.openai.com/codex/mcp"),
            ("Codex configuration reference", "https://learn.chatgpt.com/codex/config-file/config-reference"),
        ),
    },
]


# Every page gets the same date and the two badges the guides index renders.
for _guide in KOREA_GUIDES:
    _guide.setdefault("date", DATE)
    _guide.setdefault("kind", KIND)
    _guide.setdefault("tag", TAG)
