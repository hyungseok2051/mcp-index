"""Smoke-test tool.js validation logic without a browser.

Requires: pip install quickjs (test-only; not needed to build the site).
"""
import quickjs, json

src = open('assets/tool.js', encoding='utf-8').read()
ctx = quickjs.Context()
ctx.eval("var window = {};")
ctx.eval(src)


def js_check(text, target):
    ctx.set("__text", text)
    ctx.set("__target", target)
    r = ctx.eval("JSON.stringify(window.MCPConfigTool.check(window.MCPConfigTool.parseConfig(__text), __target))")
    return json.loads(r)


def js_emit(text, target):
    ctx.set("__text", text)
    ctx.set("__target", target)
    return ctx.eval("window.MCPConfigTool.emit(window.MCPConfigTool.parseConfig(__text).servers, __target)")


def show(items, n=110):
    for i in items:
        print("  ", i["level"], i["where"], i["text"][:n])


good = json.dumps({"mcpServers": {"fs": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem@1.2.0", "/tmp"]}}})
print("-- good config, claude-desktop")
show(js_check(good, "claude-desktop"))

trailing = '{\n  "mcpServers": {\n    "a": {"command": "npx",},\n  }\n}'
print("\n-- trailing comma")
show(js_check(trailing, "claude-desktop"))

remote = json.dumps({"mcpServers": {"s": {"url": "https://example.com/mcp"}}})
print("\n-- remote endpoint in claude-desktop")
show(js_check(remote, "claude-desktop"))
print("   emit desktop:", js_emit(remote, "claude-desktop").replace("\n", " "))
print("   emit cursor :", js_emit(remote, "cursor").replace("\n", " "))
print("   emit vscode :", js_emit(remote, "vscode").replace("\n", " "))

bad = json.dumps({"mcpServers": {"x": {"command": "npx", "args": ["pkg"], "env": {"KEY": "sk-abcdefghijklmnopqrstuvwx", "N": 5}}}})
print("\n-- npx unpinned + secret + non-string env")
show(js_check(bad, "cursor"))

rootmismatch = json.dumps({"mcpServers": {"a": {"command": "npx", "args": ["-y", "p@1.0.0"]}}})
print("\n-- mcpServers pasted for vscode")
show(js_check(rootmismatch, "vscode"))

docker = json.dumps({"mcpServers": {"d": {"command": "docker", "args": ["run", "--rm", "img:1"]}}})
print("\n-- docker without -i")
show(js_check(docker, "claude-desktop"))

wrongurl = json.dumps({"mcpServers": {"s": {"url": "https://example.com/mcp"}}})
print("\n-- url pasted for windsurf")
show(js_check(wrongurl, "windsurf"))
print("   emit windsurf:", js_emit(wrongurl, "windsurf").replace("\n", " "))

print("\n-- empty input")
show(js_check("", "cursor"))
print("\n-- array root")
show(js_check("[]", "cursor"))
print("\n-- single quotes + comment")
show(js_check("{ // hi\n 'mcpServers': {} }", "cursor"))
print("\n-- builder-style entry emit (docker, stdio, vscode)")
docker_entry = json.dumps({"mcpServers": {"d": {"command": "docker", "args": ["run", "-i", "--rm", "img@sha256:abc"]}}})
print("  ", js_emit(docker_entry, "vscode").replace("\n", " "))
