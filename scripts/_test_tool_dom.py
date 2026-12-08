"""Smoke-test tool.js DOM wiring with a minimal fake DOM (no browser involved).

Requires: pip install quickjs (test-only; not needed to build the site).
"""
import json
import quickjs

STUB = r"""
var els = {};
function El(id) {
  this.id = id; this.value = ""; this.innerHTML = ""; this.textContent = "";
  this.hidden = false; this.listeners = {}; this.className = ""; this.children = [];
}
El.prototype.addEventListener = function (t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); };
El.prototype.setAttribute = function () {};
El.prototype.getAttribute = function () { return null; };
El.prototype.appendChild = function () {};
El.prototype.removeChild = function () {};
El.prototype.click = function () {};
El.prototype.fire = function (t, ev) { (this.listeners[t] || []).forEach(function (f) { f(ev || {}); }); };

["cb-input","cb-target","cb-report","cb-output","cb-target-name","cb-example","cb-format","cb-clear",
 "cb-download","cb-add","cb-name","cb-transport","cb-url","cb-url-row","cb-pkg-row","cb-args-row",
 "cb-args","cb-command","cb-env","theme-toggle","search-input"].forEach(function (id) {
  els[id] = new El(id);
});
els["cb-target"].value = "claude-desktop";
els["cb-transport"].value = "remote";

var document = {
  readyState: "complete",
  getElementById: function (id) { return els[id] || null; },
  addEventListener: function () {},
  createElement: function () { return new El("tmp"); },
  body: new El("body")
};
var window = {};
"""

ctx = quickjs.Context()
ctx.eval(STUB)
ctx.eval(open("assets/tool.js", encoding="utf-8").read())

print("booted without error")
print("idle report:", ctx.eval("els['cb-report'].innerHTML")[:80])

# click "Load an example"
ctx.eval("els['cb-example'].fire('click')")
print("after example, input starts:", ctx.eval("els['cb-input'].value").splitlines()[0])
print("report head:", ctx.eval("els['cb-report'].innerHTML")[:220])
print("output head:", ctx.eval("els['cb-output'].textContent")[:160].replace("\n", " "))

# switch to vscode and re-run
ctx.eval("els['cb-target'].value='windsurf'; els['cb-target'].fire('change')")
print("windsurf output:", ctx.eval("els['cb-output'].textContent").replace("\n", " ")[:200])

# builder: add a remote server for claude-desktop (bridge conversion)
ctx.eval("""
els['cb-target'].value='claude-desktop'; els['cb-target'].fire('change');
els['cb-name'].value='search';
els['cb-transport'].value='remote'; els['cb-transport'].fire('change');
els['cb-url'].value='https://search.example.org/mcp';
els['cb-add'].fire('submit', {preventDefault: function(){}});
""")
out = ctx.eval("els['cb-output'].textContent")
print("builder output:", out.replace("\n", " ")[:260])
parsed = json.loads(out)
assert "mcpServers" in parsed and "search" in parsed["mcpServers"], parsed
assert parsed["mcpServers"]["search"]["args"][1] == "mcp-remote"
print("builder produced a bridge entry: OK")

# builder: add a local npx package
ctx.eval("""
els['cb-name'].value='fs';
els['cb-transport'].value='npx'; els['cb-transport'].fire('change');
els['cb-command'].value='@modelcontextprotocol/server-filesystem@2025.1.1';
els['cb-args'].value='/Users/you/Documents';
els['cb-env'].value='TOKEN=${FS_TOKEN}';
els['cb-add'].fire('submit', {preventDefault: function(){}});
""")
out2 = json.loads(ctx.eval("els['cb-output'].textContent"))
print("two servers:", list(out2["mcpServers"].keys()))
print("fs entry:", json.dumps(out2["mcpServers"]["fs"]))
print("report:", ctx.eval("els['cb-report'].innerHTML")[:300].replace("<", "\n<")[:400])
