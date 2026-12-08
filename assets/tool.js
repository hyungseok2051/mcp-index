/* MCP Index — config builder & validator. 100% client-side: nothing is fetched, posted or stored.
 *
 * Pure logic is exported when this file is loaded in Node so the checks can be tested without a
 * browser (see the module.exports block at the bottom).
 */
(function (root) {
  "use strict";

  var CLIENTS = {
    "claude-desktop": {
      label: "Claude Desktop",
      file: "claude_desktop_config.json",
      root: "mcpServers",
      urlField: null,               // no url support; remote goes through the mcp-remote bridge
      expandsVars: false,
      known: ["command", "args", "env"]
    },
    "cursor": {
      label: "Cursor",
      file: "mcp.json",
      root: "mcpServers",
      urlField: "url",
      expandsVars: false,
      known: ["command", "args", "env", "url", "headers", "type"]
    },
    "vscode": {
      label: "VS Code",
      file: "mcp.json",
      root: "servers",
      urlField: "url",
      expandsVars: false,
      known: ["type", "command", "args", "env", "url", "headers", "cwd"]
    },
    "claude-code": {
      label: "Claude Code",
      file: ".mcp.json",
      root: "mcpServers",
      urlField: "url",
      expandsVars: true,
      known: ["type", "command", "args", "env", "url", "headers"]
    },
    "windsurf": {
      label: "Windsurf",
      file: "mcp_config.json",
      root: "mcpServers",
      urlField: "serverUrl",
      expandsVars: false,
      known: ["command", "args", "env", "serverUrl"]
    },
    "cline": {
      label: "Cline",
      file: "cline_mcp_settings.json",
      root: "mcpServers",
      urlField: "url",
      expandsVars: false,
      known: ["command", "args", "env", "url", "headers", "disabled", "autoApprove", "alwaysAllow"]
    }
  };

  var ROOT_KEYS = ["mcpServers", "servers", "mcp_servers"];

  /* ---------------------------------------------------------------- helpers */

  function lineCol(text, pos) {
    var upto = text.slice(0, pos);
    var lines = upto.split("\n");
    return { line: lines.length, col: lines[lines.length - 1].length + 1 };
  }

  function isStr(v) { return typeof v === "string"; }
  function isObj(v) { return v !== null && typeof v === "object" && !Array.isArray(v); }

  function looksLikeSecret(value) {
    if (!isStr(value) || value.length < 12) return false;
    if (/^\$\{/.test(value) || /^\$[A-Z_]+$/.test(value)) return false;   // a reference, not a value
    if (/^<.*>$/.test(value)) return false;                                // placeholder
    if (/^(sk-|sk_live_|rk_live_|ghp_|gho_|github_pat_|xox[baprs]-|AIza|glpat-|npm_)[A-Za-z0-9_\-]{8,}/.test(value)) return true;
    if (/^[A-Fa-f0-9]{32,}$/.test(value)) return true;                     // long hex
    if (value.length >= 40 && /^[A-Za-z0-9+/_\-=]{40,}$/.test(value) && /[0-9]/.test(value) && /[A-Za-z]/.test(value)) return true;
    return false;
  }

  function isPinnedPackage(pkg) {
    if (!isStr(pkg)) return true;
    if (pkg.indexOf("@") === -1) return false;
    // scoped package: @scope/name@1.2.3 — the version @ must come after the slash
    var afterScope = pkg.lastIndexOf("@");
    var firstChar = pkg.charAt(0);
    if (firstChar === "@" && afterScope === 0) return false;
    var version = pkg.slice(afterScope + 1);
    return /^[0-9]/.test(version);
  }

  /* ---------------------------------------------------------------- parsing */

  function syntaxHints(text) {
    var hints = [];
    if (/^\s*\/\//m.test(text) || /\/\*/.test(text)) hints.push("JSON does not allow comments — remove // and /* */.");
    if (/[,]\s*[}\]]/.test(text)) hints.push("There is a trailing comma before a closing brace or bracket.");
    if (/[“”‘’]/.test(text)) hints.push("Curly quotes (“ ” ‘ ’) are not valid JSON — replace them with straight \" or '.");
    if (/(^|\n)\s*'/.test(text) || /:\s*'/.test(text)) hints.push("Single quotes are not valid JSON — use double quotes.");
    return hints;
  }

  /** Parse a config document into a canonical list of servers. */
  function parseConfig(text) {
    var raw = String(text == null ? "" : text);
    var out = { ok: false, error: null, hints: [], rootKey: null, servers: [], extraKeys: [] };
    if (!raw.trim()) { out.error = { message: "Nothing has been pasted yet" }; return out; }
    var doc, position = -1;
    try {
      doc = JSON.parse(raw);
    } catch (err) {
      var msg = String(err && err.message ? err.message : err);
      var m = msg.match(/position (\d+)/i);
      var ln = msg.match(/line (\d+) column (\d+)/i);
      var loc = null;
      if (ln) loc = { line: parseInt(ln[1], 10), col: parseInt(ln[2], 10) };
      else if (m) { position = parseInt(m[1], 10); loc = lineCol(raw, position); }
      out.error = { message: msg.replace(/^JSON\.parse:\s*/, ""), line: loc && loc.line, col: loc && loc.col };
      out.hints = syntaxHints(raw);
      return out;
    }
    if (!isObj(doc)) {
      out.error = { message: "The top level must be an object with a server map, not an array or a string." };
      return out;
    }
    var rootKey = null;
    ROOT_KEYS.forEach(function (k) { if (!rootKey && isObj(doc[k])) rootKey = k; });
    out.rootKey = rootKey;
    Object.keys(doc).forEach(function (k) { if (ROOT_KEYS.indexOf(k) === -1) out.extraKeys.push(k); });
    if (!rootKey) {
      out.error = {
        message: "No mcpServers (or servers) key found. A config looks like {\"mcpServers\": {\"name\": {" +
                 "\"command\": \"npx\", \"args\": [\"-y\", \"pkg\"]}}}."
      };
      return out;
    }
    var map = doc[rootKey];
    out.servers = Object.keys(map).map(function (name) {
      return normalise(name, map[name]);
    });
    out.ok = true;
    return out;
  }

  /** Reduce one config entry to {name, kind, ...} regardless of which client wrote it. */
  function normalise(name, entry) {
    var s = {
      name: name, kind: "unknown", url: "", type: "", headers: null,
      command: "", args: null, env: null, cwd: "", raw: entry, problems: []
    };
    if (!isObj(entry)) {
      s.problems.push("entry is not an object");
      return s;
    }
    var url = entry.url || entry.serverUrl || entry.httpUrl || "";
    if (isStr(url) && url.trim()) {
      s.kind = "remote";
      s.url = url.trim();
      s.type = isStr(entry.type) ? entry.type.toLowerCase() : "";
      if (!s.type && /\/sse(\?|$)/i.test(s.url)) s.type = "sse";
      if (isObj(entry.headers)) s.headers = entry.headers;
    } else if (isStr(entry.command) && entry.command.trim()) {
      s.kind = "stdio";
      s.command = entry.command.trim();
      s.args = Array.isArray(entry.args) ? entry.args.slice() : null;
      s.env = isObj(entry.env) ? entry.env : null;
      s.cwd = isStr(entry.cwd) ? entry.cwd : "";
    } else {
      s.kind = "unknown";
    }
    return s;
  }

  /* ---------------------------------------------------------------- checks */

  function check(config, targetKey) {
    var target = CLIENTS[targetKey] || CLIENTS["claude-desktop"];
    var items = [];
    function add(level, where, text) { items.push({ level: level, where: where || "", text: text }); }

    if (config.error) {
      var at = config.error.line ? " (line " + config.error.line + (config.error.col ? ", column " + config.error.col : "") + ")" : "";
      var msg = String(config.error.message)
        .replace(/\s*\(line \d+ column \d+\)\s*$/i, "")
        .replace(/\.\s*$/, "");
      add("error", "file", "Invalid JSON: " + msg + at + ".");
      config.hints.forEach(function (h) { add("warn", "file", h); });
      return items;
    }

    if (config.rootKey && config.rootKey !== target.root) {
      add("error", "file", "This file uses \"" + config.rootKey + "\" but " + target.label +
        " reads \"" + target.root + "\". Rename the key or switch the client at the top of the tool.");
    }
    if (config.extraKeys.length) {
      add("warn", "file", "Unknown top-level key" + (config.extraKeys.length > 1 ? "s" : "") + ": " +
        config.extraKeys.map(function (k) { return "\"" + k + "\""; }).join(", ") +
        ". Most clients ignore these silently — check for a typo of \"" + target.root + "\".");
    }
    if (!config.servers.length) {
      add("warn", "file", "No servers are defined, so the file will load and do nothing.");
    }
    if (items.some(function (i) { return i.level === "error"; })) return items;

    config.servers.forEach(function (s) {
      var where = s.name;

      if (!/^[A-Za-z0-9][A-Za-z0-9._-]{0,47}$/.test(s.name)) {
        add("warn", where, "Server names with spaces or unusual characters are rewritten by some clients " +
          "in their UI and in tool prefixes. Use letters, digits, dot, dash or underscore.");
      }

      if (s.kind === "unknown") {
        add("error", where, "No \"url\" and no \"command\": the client has nothing to start. " +
          "An entry needs exactly one of them.");
        return;
      }

      var raw = isObj(s.raw) ? s.raw : {};

      if (s.kind === "remote") {
        if (!target.urlField) {
          add("error", where, target.label + " cannot load a remote URL directly. Point the entry at the " +
            "bridge (\"" + "command\": \"npx\", \"args\": [\"-y\", \"mcp-remote\", \"" + s.url + "\"]" +
            "\"), or paste it into Cursor, VS Code or Claude Code instead.");
        } else if (target.urlField !== "url" && raw.url && !raw[target.urlField]) {
          add("error", where, target.label + " reads \"" + target.urlField + "\", not \"url\". A config " +
            "copied between clients fails here silently.");
        }
        if (/^http:\/\//i.test(s.url) && !/^http:\/\/(localhost|127\.0\.0\.1|\[::1\])/i.test(s.url)) {
          add("warn", where, "The endpoint is plain http:// — any key or token in the request travels in " +
            "clear text. Use https:// unless this is a loopback address.");
        }
        if (/\s/.test(s.url)) add("error", where, "The URL contains whitespace, which usually means a copy " +
          "that wrapped across lines.");
        if (/[<>]/.test(s.url) || /example\.com|your-server|CHANGEME/i.test(s.url)) {
          add("warn", where, "The URL looks like a placeholder rather than a real endpoint.");
        }
        if (targetKey === "vscode" && !s.type) {
          add("warn", where, "VS Code wants an explicit \"type\": \"http\" (or \"sse\") on a remote entry; " +
            "without it the server may never start.");
        }
        if (targetKey === "vscode" && s.type === "stdio") {
          add("error", where, "\"type\": \"stdio\" with a url — VS Code will try to spawn a command that " +
            "is not there.");
        }
        if (s.type && s.type !== "http" && s.type !== "sse" && s.type !== "streamable-http") {
          add("warn", where, "Unknown transport type \"" + s.type + "\" — expected http or sse.");
        }
      }

      if (s.kind === "stdio") {
        var base = s.command.split(/[\\/]/).pop().toLowerCase();
        var args = s.args || [];
        if (s.args === null && raw.args !== undefined) {
          add("error", where, "\"args\" must be an array of strings.");
        } else if (s.args && s.args.some(function (a) { return !isStr(a); })) {
          add("error", where, "\"args\" contains a non-string value — quote numbers and flags.");
        }
        if (base === "npx" || base === "npx.cmd") {
          if (args.indexOf("-y") === -1 && args.indexOf("--yes") === -1) {
            add("warn", where, "npx without -y asks for confirmation on the first download. Inside a client " +
              "nobody can answer, so the start times out.");
          }
          var pkg = args.filter(function (a) { return isStr(a) && a.charAt(0) !== "-"; })[0];
          if (!pkg) add("error", where, "npx with no package name — add the package as the first argument " +
            "after -y.");
          else if (!isPinnedPackage(pkg)) add("warn", where, "\"" + pkg + "\" is not version-pinned: every " +
            "start runs whatever was published last. Pin it (pkg@1.2.3) for anything you keep.");
        }
        if (base === "uvx") {
          var upkg = args.filter(function (a) { return isStr(a) && a.charAt(0) !== "-"; })[0];
          if (upkg && !/=/.test(upkg)) add("warn", where, "uvx package \"" + upkg + "\" is not version-pinned " +
            "(use name==1.2.3).");
        }
        if (base === "docker") {
          if (args.indexOf("-i") === -1 && args.indexOf("--interactive") === -1) {
            add("error", where, "A stdio container needs -i (interactive): without an attached stdin the " +
              "server exits immediately.");
          }
          if (args.join(" ").indexOf("docker.sock") !== -1) {
            add("warn", where, "Mounted Docker socket — that container can start a privileged container on " +
              "the host, which is root by another name.");
          }
        }
        if (base === "cmd" && args.indexOf("/c") === -1) {
          add("warn", where, "cmd without /c does not run a command and exit; Windows entries need " +
            "\"cmd\", [\"/c\", \"npx\", …].");
        }
        if (s.env) {
          Object.keys(s.env).forEach(function (k) {
            var v = s.env[k];
            if (!isStr(v)) {
              add("error", where, "env." + k + " must be a string (quote numbers and booleans).");
            } else if (looksLikeSecret(v)) {
              add("warn", where, "env." + k + " looks like a live credential. A config file is copied, " +
                "committed and shared; keep the value in your environment and reference it instead.");
            } else if (!target.expandsVars && /^\$\{[^}]+\}$/.test(v)) {
              add("warn", where, "env." + k + " is a variable reference, which " + target.label + " does " +
                "not expand — the server receives the literal text. Put the real value here, or use a " +
                "client that expands it (Claude Code does).");
            }
          });
        }
        if (s.cwd === "" && base === "node" && args[0] && /^\./.test(args[0])) {
          add("warn", where, "A relative script path with no \"cwd\": the client's working directory is not " +
            "the one you tested in. Use an absolute path.");
        }
      }

      Object.keys(raw).forEach(function (k) {
        if (target.known.indexOf(k) !== -1) return;
        if (["url", "serverUrl", "httpUrl"].indexOf(k) !== -1) return;
        add("warn", where, "Field \"" + k + "\" is not used by " + target.label + " and is ignored there.");
      });
      if (raw.autoApprove && Array.isArray(raw.autoApprove) && raw.autoApprove.length > 0) {
        add("warn", where, "autoApprove is set for " + raw.autoApprove.length + " tool(s). In a client that " +
          "honours it, those calls run with no confirmation — make sure none of them write.");
      }
    });

    if (!items.some(function (i) { return i.level === "error"; })) {
      add("ok", "file", "Parses, and every entry has a way to start. The client-specific checks for " +
        target.label + " passed.");
    }
    return items;
  }

  /* ---------------------------------------------------------------- emit */

  function cleanEnv(env) {
    if (!env) return null;
    var out = null;
    Object.keys(env).forEach(function (k) {
      if (out === null) out = {};
      out[k] = isStr(env[k]) ? env[k] : String(env[k]);
    });
    return out;
  }

  /** Write canonical servers as the JSON a given client expects. */
  function emit(servers, targetKey) {
    var target = CLIENTS[targetKey] || CLIENTS["claude-desktop"];
    var map = {};
    servers.forEach(function (s) {
      if (!s || !s.name) return;
      var e = null;
      if (s.kind === "remote") {
        if (targetKey === "claude-desktop") {
          var args = ["-y", "mcp-remote", s.url];
          if (s.headers) {
            Object.keys(s.headers).forEach(function (k) {
              args.push("--header", k + ": " + s.headers[k]);
            });
          }
          e = { command: "npx", args: args };
        } else if (targetKey === "windsurf") {
          e = { serverUrl: s.url };
        } else if (targetKey === "vscode") {
          e = { type: s.type === "sse" ? "sse" : "http", url: s.url };
          if (s.headers) e.headers = s.headers;
        } else if (targetKey === "claude-code") {
          e = { type: s.type === "sse" ? "sse" : "http", url: s.url };
          if (s.headers) e.headers = s.headers;
        } else if (targetKey === "cline") {
          e = { url: s.url, disabled: false, autoApprove: [] };
          if (s.headers) e.headers = s.headers;
        } else {
          e = { url: s.url };
          if (s.headers) e.headers = s.headers;
        }
      } else if (s.kind === "stdio") {
        e = { command: s.command };
        if (s.args && s.args.length) e.args = s.args;
        var env = cleanEnv(s.env);
        if (env) e.env = env;
        if (s.cwd) e.cwd = s.cwd;
        if (targetKey === "vscode") {
          var withType = { type: "stdio" };
          Object.keys(e).forEach(function (k) { withType[k] = e[k]; });
          e = withType;
        }
      }
      if (e) map[s.name] = e;
    });
    var doc = {};
    doc[target.root] = map;
    return JSON.stringify(doc, null, 2);
  }

  /* ---------------------------------------------------------------- DOM */

  function boot() {
    if (typeof document === "undefined") return;
    var $ = function (id) { return document.getElementById(id); };
    var input = $("cb-input");
    if (!input) return;

    var targetSel = $("cb-target");
    var report = $("cb-report");
    var output = $("cb-output");
    var targetName = $("cb-target-name");
    var timer = null;

    var EXAMPLES = {
      "claude-desktop": {
        mcpServers: {
          filesystem: {
            command: "npx",
            args: ["-y", "@modelcontextprotocol/server-filesystem", "/Users/you/Documents"]
          },
          "github-bridge": {
            command: "npx",
            args: ["-y", "mcp-remote", "https://api.githubcopilot.com/mcp/"]
          }
        }
      },
      cursor: {
        mcpServers: {
          postgres: {
            command: "npx",
            args: ["-y", "postgres-mcp@0.3.1", "--read-only"],
            env: { DATABASE_URI: "${DATABASE_URL}" }
          },
          search: { url: "https://example.com/mcp" }
        }
      },
      vscode: {
        servers: {
          filesystem: {
            type: "stdio",
            command: "npx",
            args: ["-y", "@modelcontextprotocol/server-filesystem", "/Users/you/Documents"]
          },
          weather: { type: "http", url: "https://example.com/mcp" }
        }
      },
      "claude-code": {
        mcpServers: {
          postgres: {
            command: "npx",
            args: ["-y", "postgres-mcp@0.3.1", "--read-only"],
            env: { DATABASE_URI: "${DATABASE_URL}" }
          },
          search: { type: "http", url: "https://example.com/mcp" }
        }
      },
      windsurf: {
        mcpServers: {
          filesystem: {
            command: "npx",
            args: ["-y", "@modelcontextprotocol/server-filesystem", "/Users/you/Documents"]
          },
          search: { serverUrl: "https://example.com/mcp" }
        }
      },
      cline: {
        mcpServers: {
          filesystem: {
            command: "npx",
            args: ["-y", "@modelcontextprotocol/server-filesystem", "/Users/you/Documents"]
          },
          search: { url: "https://example.com/mcp", disabled: false, autoApprove: [] }
        }
      }
    };

    function esc(s) {
      return String(s).replace(/[&<>"']/g, function (c) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
      });
    }

    function targetKey() { return targetSel ? targetSel.value : "claude-desktop"; }

    function currentConfig() {
      var parsed = parseConfig(input.value);
      return parsed;
    }

    function renderReport(items, parsed) {
      if (!report) return;
      if (!input.value.trim()) {
        report.innerHTML = '<p class="report-idle">No config checked yet. Paste one above, or press “Load an example”.</p>';
        return;
      }
      var counts = { error: 0, warn: 0, ok: 0 };
      items.forEach(function (i) { counts[i.level] = (counts[i.level] || 0) + 1; });
      var head = counts.error
        ? counts.error + (counts.error === 1 ? " error" : " errors") + " that will stop this config from working"
        : counts.warn
          ? "Loads, with " + counts.warn + (counts.warn === 1 ? " thing" : " things") + " to look at"
          : "No problems found";
      var html = '<div class="report-head"><span class="badge ' +
        (counts.error ? "b-down" : counts.warn ? "b-auth" : "b-up") + '">' + esc(head) + "</span>" +
        (parsed && parsed.servers ? '<span class="report-count">' + parsed.servers.length +
          (parsed.servers.length === 1 ? " server" : " servers") + "</span>" : "") + "</div><ul>";
      items.forEach(function (i) {
        html += '<li class="report-item lvl-' + i.level + '"><span class="lvl">' + i.level + "</span>" +
          (i.where && i.where !== "file" ? '<span class="where">' + esc(i.where) + "</span>" : "") +
          "<span>" + esc(i.text) + "</span></li>";
      });
      report.innerHTML = html + "</ul>";
    }

    function renderOutput(parsed) {
      if (!output) return;
      if (targetName) targetName.textContent = (CLIENTS[targetKey()] || {}).label || "the client";
      if (!parsed || !parsed.ok) { output.textContent = ""; return; }
      output.textContent = emit(parsed.servers, targetKey());
    }

    function run() {
      var parsed = currentConfig();
      var items = check(parsed, targetKey());
      renderReport(items, parsed);
      renderOutput(parsed);
    }

    function schedule() {
      if (timer) clearTimeout(timer);
      timer = setTimeout(run, 220);
    }

    input.addEventListener("input", schedule);
    if (targetSel) targetSel.addEventListener("change", run);

    var btnExample = $("cb-example");
    if (btnExample) btnExample.addEventListener("click", function () {
      var ex = EXAMPLES[targetKey()] || EXAMPLES["claude-desktop"];
      input.value = JSON.stringify(ex, null, 2);
      run();
    });

    var btnFormat = $("cb-format");
    if (btnFormat) btnFormat.addEventListener("click", function () {
      var parsed = currentConfig();
      if (!parsed.ok) { renderReport(check(parsed, targetKey()), parsed); return; }
      input.value = JSON.stringify(JSON.parse(input.value), null, 2);
      run();
    });

    var btnClear = $("cb-clear");
    if (btnClear) btnClear.addEventListener("click", function () {
      input.value = "";
      run();
    });

    var btnDownload = $("cb-download");
    if (btnDownload) btnDownload.addEventListener("click", function () {
      var parsed = currentConfig();
      if (!parsed.ok) { renderReport(check(parsed, targetKey()), parsed); return; }
      var blob = new Blob([emit(parsed.servers, targetKey()) + "\n"], { type: "application/json" });
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = (CLIENTS[targetKey()] || {}).file || "mcp.json";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
    });

    /* builder form */
    var form = $("cb-add");
    var transport = $("cb-transport");
    var urlRow = $("cb-url-row");
    var pkgRow = $("cb-pkg-row");
    var argsRow = $("cb-args-row");
    function syncRows() {
      var kind = transport ? transport.value : "remote";
      if (urlRow) urlRow.hidden = kind !== "remote";
      if (pkgRow) pkgRow.hidden = kind === "remote";
      if (argsRow) argsRow.hidden = kind === "remote";
    }
    if (transport) { transport.addEventListener("change", syncRows); syncRows(); }

    if (form) form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var parsed = currentConfig();
      var servers = parsed.ok ? parsed.servers.slice() : [];
      var name = ($("cb-name") || {}).value || "";
      name = name.trim();
      if (!/^[A-Za-z0-9][A-Za-z0-9._-]{0,47}$/.test(name)) {
        renderReport([{ level: "error", where: "builder", text: "Give the server a name using letters, " +
          "digits, dot, dash or underscore — no spaces." }], { ok: false, servers: [] });
        return;
      }
      var env = {};
      var envText = ($("cb-env") || {}).value || "";
      envText.split("\n").forEach(function (line) {
        line = line.trim();
        if (!line || line.indexOf("=") === -1) return;
        var i = line.indexOf("=");
        env[line.slice(0, i).trim()] = line.slice(i + 1).trim();
      });
      var extra = (($("cb-args") || {}).value || "").split("\n")
        .map(function (l) { return l.trim(); }).filter(Boolean);
      var kind = transport ? transport.value : "remote";
      var entry;
      if (kind === "remote") {
        var url = (($("cb-url") || {}).value || "").trim();
        entry = { name: name, kind: "remote", url: url, type: "", headers: null };
      } else {
        var pkg = (($("cb-command") || {}).value || "").trim();
        var args;
        if (kind === "npx") args = ["-y", pkg].concat(extra);
        else if (kind === "uvx") args = [pkg].concat(extra);
        else args = ["run", "-i", "--rm", pkg].concat(extra);
        entry = {
          name: name, kind: "stdio",
          command: kind === "docker" ? "docker" : kind,
          args: args,
          env: Object.keys(env).length ? env : null,
          cwd: ""
        };
      }
      servers = servers.filter(function (s) { return s.name !== name; });
      servers.push(entry);
      var next = {};
      servers.forEach(function (s) {
        var one = emit([s], targetKey());
        var doc = JSON.parse(one);
        var k = Object.keys(doc)[0];
        Object.keys(doc[k]).forEach(function (n) { next[n] = doc[k][n]; });
      });
      var docOut = {};
      docOut[(CLIENTS[targetKey()] || {}).root] = next;
      input.value = JSON.stringify(docOut, null, 2);
      run();
    });

    run();
  }

  var API = {
    CLIENTS: CLIENTS,
    parseConfig: parseConfig,
    normalise: normalise,
    check: check,
    emit: emit,
    looksLikeSecret: looksLikeSecret,
    isPinnedPackage: isPinnedPackage
  };

  if (typeof module !== "undefined" && module.exports) module.exports = API;
  if (root) root.MCPConfigTool = API;

  if (typeof document !== "undefined") {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
    else boot();
  }
})(typeof window !== "undefined" ? window : null);
