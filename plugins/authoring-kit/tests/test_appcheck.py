"""Unit tests for skills/building-mcp-apps/scripts/appcheck.py (offline).

Run from the plugin root:  python3 -m unittest tests.test_appcheck -v
"""

import base64
import importlib.util
import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPCHECK = os.path.join(ROOT, "skills", "building-mcp-apps", "scripts", "appcheck.py")

_spec = importlib.util.spec_from_file_location("appcheck", APPCHECK)
appcheck = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(appcheck)

GOOD_HTML = """<!doctype html><html><head>
<meta name="color-scheme" content="light dark">
<style>
html, body { margin: 0; background: transparent; }
.app { background: var(--color-background-primary); color: var(--color-text-primary, light-dark(#141413, #faf9f5));
  border-radius: var(--border-radius-md); font-family: system-ui; }
</style></head><body><div class="app" id="root">hi</div>
<script>
const app = new App({name:"x", version:"1"}, {availableDisplayModes:["inline","fullscreen"]});
app.ontoolresult = (r) => { render(r); };
app.onhostcontextchanged = (c) => { const i = c.safeAreaInsets; const d = c.containerDimensions; };
app.connect();
btn.addEventListener("click", async () => { await app.sendMessage({role:"user", content:[]}); });
</script></body></html>"""


def ids(findings, id_=None, sev=None):
    return [f for f in findings if (id_ is None or f.id == id_) and (sev is None or f.severity == sev)]


def lint(html, **kw):
    return appcheck.lint_html(html, "v.html", **kw)


def has(findings, id_, sev=None, fragment=""):
    return any(f.id == id_ and (sev is None or f.severity == sev) and fragment in f.message for f in findings)


def with_script(js, head="", style=""):
    return ('<!doctype html><html><head><meta name="color-scheme" content="light dark">'
            f"<style>{style}</style>{head}</head><body><script>{js}</script></body></html>")


class DomainVectors(unittest.TestCase):
    def test_corpus_vector(self):
        # The value printed in Anthropic's getting-started page for this URL.
        self.assertEqual(appcheck.compute_domain("https://example.com/mcp"),
                         "c3d80a4ed901ee05b21755a88273b4a4.claudemcpcontent.com")

    def test_trailing_slash_changes_hash(self):
        self.assertNotEqual(appcheck.compute_domain("https://example.com/mcp"),
                            appcheck.compute_domain("https://example.com/mcp/"))

    def test_cli(self):
        p = subprocess.run([sys.executable, APPCHECK, "domain", "https://example.com/mcp"], capture_output=True, text=True)
        self.assertEqual(p.stdout.strip(), "c3d80a4ed901ee05b21755a88273b4a4.claudemcpcontent.com")
        p = subprocess.run([sys.executable, APPCHECK, "domain", "stdio:foo"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


class RulesCatalogue(unittest.TestCase):
    def test_every_rule_has_reason_and_limit(self):
        for id_, sev, assertion, why, limit in appcheck.RULES:
            self.assertIn(sev, ("error", "warn", "info"))
            self.assertTrue(assertion and why and limit, id_)
        self.assertEqual(len({r[0] for r in appcheck.RULES}), len(appcheck.RULES))
        for n in range(1, 15):
            self.assertIn(f"AH{n:03d}", appcheck.RULE_INDEX)
        for n in range(1, 10):
            self.assertIn(f"AM{n:03d}", appcheck.RULE_INDEX)

    def test_rules_json_and_text(self):
        p = subprocess.run([sys.executable, APPCHECK, "rules", "--json"], capture_output=True, text=True)
        self.assertEqual(len(json.loads(p.stdout)), 23)
        p = subprocess.run([sys.executable, APPCHECK, "rules"], capture_output=True, text=True)
        self.assertIn("why:", p.stdout)

    def test_known_variable_names(self):
        for name in ("--color-background-primary", "--border-radius-sm", "--border-width-regular", "--font-heading-3xl-line-height", "--shadow-hairline"):
            self.assertIn(name, appcheck.HOST_VARIABLES)
        self.assertNotIn("--border-radius-small", appcheck.HOST_VARIABLES)
        self.assertNotIn("--color-ring-tertiary", appcheck.HOST_VARIABLES)


class HtmlGood(unittest.TestCase):
    def test_good_view_has_no_errors_or_warnings(self):
        f = lint(GOOD_HTML)
        self.assertEqual([x.as_line() for x in f if x.severity != "info"], [])


class HtmlChecks(unittest.TestCase):
    def test_ah001(self):
        self.assertTrue(has(lint("<html><body>x</body></html>"), "AH001", "warn"))
        self.assertFalse(has(lint(GOOD_HTML), "AH001"))
        self.assertTrue(has(lint('<meta name="color-scheme" content="light"><script>x.connect()</script>'), "AH001"))

    def test_ah002(self):
        self.assertTrue(has(lint(with_script("a.connect()", style="body{background:#fff}")), "AH002", "error"))
        self.assertTrue(has(lint(with_script("a.connect()", style="html,body{background-color: var(--color-background-primary)}")), "AH002", "error", "inner container"))
        self.assertTrue(has(lint(with_script("a.connect()", style=":root{background: rgb(0,0,0)}")), "AH002"))
        self.assertTrue(has(lint('<body style="background:white"><script>a.connect()</script>'), "AH002"))
        for ok in ("body{background:transparent}", "body{background:none}", "body{background: rgba(0,0,0,0)}",
                   ".a{background:#fff}", ":root{--color-background-primary: #fff}"):
            self.assertFalse(has(lint(with_script("a.connect()", style=ok)), "AH002"), ok)

    def test_ah003(self):
        f = lint(with_script("a.connect()", style="a{border-radius:var(--border-radius-small);color:var(--color-bg)}"))
        self.assertTrue(has(f, "AH003", "error", "Did you mean --border-radius-sm"))
        self.assertTrue(has(f, "AH003", "error", "Did you mean --color-background-primary"))
        self.assertFalse(has(lint(with_script("a.connect()", style="a{color:var(--color-text-primary)}")), "AH003"))
        # page-defined custom properties are ignored
        self.assertFalse(has(lint(with_script("a.connect()", style=":root{--color-brand:#f00} a{color:var(--color-brand)}")), "AH003"))
        self.assertTrue(has(lint(with_script("a.connect()", style="a{box-shadow:var(--shadow-xl)}")), "AH003"))

    def test_ah004(self):
        self.assertTrue(has(lint(with_script("a.connect()", style="a{color:#ff0000}")), "AH004", "warn"))
        self.assertTrue(has(lint(with_script("a.connect()", style="a{color:hsl(10,20%,30%)}")), "AH004"))
        self.assertFalse(has(lint(with_script("a.connect()", style="a{color:var(--color-text-primary,#141413)}")), "AH004"))
        self.assertFalse(has(lint(with_script("a.connect()", style="a{color:light-dark(#111,#eee)}")), "AH004"))

    def test_ah005(self):
        self.assertTrue(has(lint(with_script("a.connect()", style="@media (prefers-color-scheme: dark){a{color:red}}")), "AH005", "info"))
        self.assertFalse(has(lint(GOOD_HTML), "AH005"))

    def test_ah006(self):
        self.assertTrue(has(lint(with_script("const app = 1;")), "AH006", "error", "connect"))
        late = lint(with_script("app.connect(); app.ontoolresult = r => {};"))
        self.assertTrue(has(late, "AH006", "error", "ontoolresult"))
        late = lint(with_script("app.connect(); app.addEventListener('toolresult', r => {});"))
        self.assertTrue(has(late, "AH006", "error", "toolresult"))
        self.assertTrue(has(lint(with_script("app.connect(); app.registerTool('x', {}, () => {});")), "AH006", "warn", "registerTool"))
        self.assertFalse(has(lint(GOOD_HTML), "AH006"))

    def test_ah007(self):
        for js, frag in (("window.open('x')", "window.open"), ("alert('hi')", "alert"), ("window.print()", "print"),
                         ("el.requestFullscreen()", "requestFullscreen"), ("URL.createObjectURL(b)", "createObjectURL")):
            self.assertTrue(has(lint(with_script("a.connect();" + js)), "AH007", "warn", frag), js)
        self.assertTrue(has(lint('<a download href="x">d</a><script>a.connect()</script>'), "AH007"))
        self.assertTrue(has(lint('<a target="_blank" href="x">d</a><script>a.connect()</script>'), "AH007"))
        self.assertTrue(has(lint('<a href="data:text/csv,a">d</a><script>a.connect()</script>'), "AH007"))
        self.assertFalse(has(lint(GOOD_HTML), "AH007"))
        # words in prose or a string are not calls
        self.assertFalse(has(lint(with_script("a.connect(); const s = 'alert(1)'; app.prompt(1)")), "AH007"))

    def test_ah008(self):
        self.assertTrue(has(lint('<select></select><script>a.connect()</script>'), "AH008", "warn", "select"))
        self.assertTrue(has(lint('<dialog></dialog><script>a.connect()</script>'), "AH008"))
        self.assertTrue(has(lint('<div popover>x</div><script>a.connect()</script>'), "AH008"))
        self.assertTrue(has(lint(with_script("a.connect()", style="body{overflow-y:auto}")), "AH008"))
        self.assertTrue(has(lint(with_script("a.connect()", style="#root{min-height:100vh}")), "AH008", "warn", "100vh"))
        self.assertFalse(has(lint(with_script("a.connect()", style=".list{overflow-y:auto;height:300px}")), "AH008"))

    def test_ah009(self):
        for text in ("window.openai.callTool()", "text/html+skybridge", "openai/outputTemplate", "openai/widgetCSP"):
            self.assertTrue(has(lint(with_script("a.connect();var s='" + text + "'")), "AH009", "error"), text)
        self.assertFalse(has(lint(GOOD_HTML), "AH009"))

    def test_ah010(self):
        bad = lint(with_script("app.connect(); new App({}, {availableDisplayModes: ['inline','sidebar']})"))
        self.assertTrue(has(bad, "AH010", "error", "sidebar"))
        self.assertFalse(has(lint(GOOD_HTML), "AH010"))
        self.assertFalse(has(lint(with_script("app.connect(); x={availableDisplayModes:['pip']}")), "AH010"))

    def test_ah011(self):
        js = "app.connect(); if (ctx.displayMode === 'fullscreen') { wide(); }"
        self.assertTrue(has(lint(with_script(js)), "AH011", "info"))
        self.assertFalse(has(lint(with_script(js + " ctx.containerDimensions")), "AH011"))

    def test_ah012(self):
        self.assertTrue(has(lint(with_script("app.connect(); applyHostFonts(x)")), "AH012", "warn"))
        self.assertTrue(has(lint(with_script("app.connect()", style="a{font-family:var(--font-sans,system-ui)}")), "AH012"))
        self.assertFalse(has(lint(GOOD_HTML), "AH012"))
        self.assertFalse(has(lint(with_script("app.connect(); applyHostFonts(x)"), skip=("AH012",)), "AH012"))

    def test_ah013(self):
        js = "app.connect(); new App({}, {availableDisplayModes:['inline','fullscreen']})"
        self.assertTrue(has(lint(with_script(js)), "AH013", "info"))
        self.assertFalse(has(lint(with_script(js + " c.safeAreaInsets")), "AH013"))
        self.assertFalse(has(lint(with_script("app.connect(); new App({}, {availableDisplayModes:['inline']})")), "AH013"))

    def test_ah014(self):
        top = lint(with_script("app.connect(); app.sendMessage({});"))
        self.assertTrue(has(top, "AH014", "warn", "top level"))
        timer = lint(with_script("app.connect(); setTimeout(() => { app.openLink({url:'u'}) }, 5);"))
        self.assertTrue(has(timer, "AH014", "warn", "timer"))
        load = lint(with_script("app.connect(); window.addEventListener('load', function () { app.requestDisplayMode({mode:'fullscreen'}); });"))
        self.assertTrue(has(load, "AH014", "warn", "load"))
        # inside handlers: fine
        for js in ("b.addEventListener('click', async () => { await app.sendMessage({}) });",
                   "b.onclick = () => app.downloadFile({});",
                   "b.addEventListener('click', () => { items.forEach((i) => { app.openLink(i) }) });"):
            self.assertFalse(has(lint(with_script("app.connect();" + js)), "AH014"), js)
        # a string mentioning it is not a call
        self.assertFalse(has(lint(with_script("app.connect(); const s = 'app.sendMessage(x)'")), "AH014"))

    def test_am009(self):
        mod = '<script type="module">import {App} from "@modelcontextprotocol/ext-apps"; new App().connect()</script>'
        self.assertTrue(has(lint(mod), "AM009", "warn"))
        self.assertFalse(has(lint('<script type="importmap">{"imports":{}}</script>' + mod), "AM009"))
        url = '<script type="module">import {App} from "https://esm.sh/@modelcontextprotocol/ext-apps"; new App().connect()</script>'
        self.assertFalse(has(lint(url), "AM009"))


# ---------------------------------------------------------------------------
# Offline fixture MCP server
# ---------------------------------------------------------------------------
def good_tool(**over):
    t = {"name": "show_chart", "title": "Chart", "description": "d", "inputSchema": {"type": "object", "properties": {}},
         "_meta": {"ui": {"resourceUri": "ui://app/view"}, "ui/resourceUri": "ui://app/view"}}
    t.update(over)
    return t


def good_item(**over):
    item = {"uri": "ui://app/view", "mimeType": "text/html;profile=mcp-app", "text": GOOD_HTML,
            "_meta": {"ui": {"prefersBorder": False, "csp": {"resourceDomains": ["https://assets.claude.ai"]}}}}
    item.update(over)
    return item


class Fixture:
    """A local MCP server; mutate .tools / .items between tests."""

    def __init__(self, tools=None, items=None, mode="json", token=None):
        self.tools = tools if tools is not None else [good_tool()]
        self.items = items if items is not None else {"ui://app/view": good_item()}
        self.mode = mode  # json | sse | session | redirect
        self.token = token
        self.seen = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                outer.seen.append((body.get("method"), self.headers.get("Mcp-Session-Id")))
                if outer.mode == "redirect":
                    self.send_response(307)
                    self.send_header("Location", "http://elsewhere.invalid/")
                    self.end_headers()
                    return
                if outer.token and self.headers.get("Authorization") != f"Bearer {outer.token}":
                    self.send_response(401)
                    self.end_headers()
                    return
                method = body.get("method")
                if method == "initialize":
                    return self.reply(body, {"protocolVersion": "2025-11-25", "capabilities": {}, "serverInfo": {"name": "f", "version": "1"}},
                                      {"Mcp-Session-Id": "sess-1"} if outer.mode == "session" else {})
                if method == "notifications/initialized":
                    self.send_response(202)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if outer.mode == "session" and self.headers.get("Mcp-Session-Id") != "sess-1":
                    self.send_response(400)
                    out = json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32000, "message": "Bad Request: Missing session ID"}}).encode()
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.end_headers()
                    self.wfile.write(out)
                    return
                if method == "tools/list":
                    return self.reply(body, {"tools": outer.tools})
                if method == "resources/list":
                    return self.reply(body, {"resources": [{"uri": u, "name": u} for u in outer.items]})
                if method == "resources/read":
                    uri = body["params"]["uri"]
                    if uri not in outer.items:
                        return self.reply(body, error={"code": -32002, "message": "Resource not found"})
                    return self.reply(body, {"contents": [outer.items[uri]]})
                return self.reply(body, error={"code": -32601, "message": "no method"})

            def reply(self, req, result=None, headers=None, error=None):
                msg = {"jsonrpc": "2.0", "id": req.get("id")}
                msg.update({"error": error} if error else {"result": result})
                data = json.dumps(msg)
                if outer.mode == "sse":
                    out, ctype = f"event: message\ndata: {data}\n\n".encode(), "text/event-stream"
                else:
                    out, ctype = data.encode(), "application/json"
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

        self.httpd = HTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/mcp"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *a):
        self.httpd.shutdown()
        self.httpd.server_close()

    def probe(self, **kw):
        return appcheck.probe(appcheck.McpClient(self.url, token=kw.pop("token", None), timeout=5), **kw)


def run_meta(fx, *extra):
    p = subprocess.run([sys.executable, APPCHECK, "meta", fx.url, *extra], capture_output=True, text=True)
    return p


class MetaChecks(unittest.TestCase):
    def check(self, tools=None, items=None, connector_url=None, mode="json"):
        with Fixture(tools, items, mode=mode) as fx:
            return fx.probe(connector_url=connector_url)

    def test_good_server_is_clean(self):
        f = self.check()
        self.assertEqual([x.as_line() for x in f if x.severity != "info"], [])

    def test_am001(self):
        f = self.check(tools=[good_tool(_meta={"ui": {"resourceUri": "http://x/y"}})])
        self.assertTrue(has(f, "AM001", "error", "ui://"))
        f = self.check(tools=[good_tool(_meta={"ui": {"resourceUri": "ui://app/view"}, "ui/resourceUri": "ui://app/other"})])
        self.assertTrue(has(f, "AM001", "warn", "disagree"))
        f = self.check(tools=[good_tool(_meta={"ui/resourceUri": "ui://app/view"})])
        self.assertTrue(has(f, "AM001", "warn", "legacy"))
        self.assertFalse(has(self.check(), "AM001"))

    def test_am002(self):
        f = self.check(items={"ui://app/view": good_item(mimeType="text/html")})
        self.assertTrue(has(f, "AM002", "error", "text/html;profile=mcp-app"))
        f = self.check(items={"ui://app/view": good_item(text="")})
        self.assertTrue(has(f, "AM002", "error", "no non-empty"))
        f = self.check(items={})
        self.assertTrue(has(f, "AM002", "error", "resources/read failed"))
        blob = good_item()
        blob.pop("text")
        blob["blob"] = base64.b64encode(GOOD_HTML.encode()).decode()
        f = self.check(items={"ui://app/view": blob})
        self.assertFalse(has(f, "AM002"))
        self.assertFalse(has(f, "AH001"))  # the decoded view was linted

    def test_am003(self):
        t = good_tool(_meta={"ui": {"resourceUri": "ui://app/view", "csp": {"connectDomains": ["https://a.example"]}, "permissions": {"camera": {}}}})
        f = self.check(tools=[t])
        self.assertTrue(has(f, "AM003", "error", "csp"))
        self.assertTrue(has(f, "AM003", "error", "permissions"))
        self.assertFalse(has(self.check(), "AM003"))

    def test_am004(self):
        def csp(c):
            it = good_item()
            it["_meta"] = {"ui": {"prefersBorder": False, "csp": c}}
            return self.check(items={"ui://app/view": it})
        self.assertTrue(has(csp({"resource_domains": ["https://a.example"]}), "AM004", "error", "resourceDomains"))
        self.assertTrue(has(csp({"fooDomains": []}), "AM004", "error", "not one of"))
        self.assertTrue(has(csp({"baseUriDomains": ["https://a.example"]}), "AM004", "warn", "ignored"))
        self.assertTrue(has(csp({"connectDomains": ["api.example.com"]}), "AM004", "error", "no scheme"))
        self.assertTrue(has(csp({"frameDomains": ["https://e.example/path"]}), "AM004", "error", "path"))
        self.assertTrue(has(csp({"frameDomains": ["https://e.example/"]}), "AM004", "error", "trailing slash"))
        self.assertTrue(has(csp({"frameDomains": ["http://e.example"]}), "AM004", "error", "https"))
        self.assertTrue(has(csp({"frameDomains": ["https://*.claudemcpcontent.com"]}), "AM004", "error", "claudemcpcontent"))
        self.assertTrue(has(csp({"frameDomains": ["https://*.co.uk"]}), "AM004", "error", "share"))
        self.assertTrue(has(csp({"frameDomains": ["https://10.0.0.1"]}), "AM004", "error", "IP"))
        self.assertTrue(has(csp({"frameDomains": ["https://app.internal"]}), "AM004", "error", "private"))
        self.assertTrue(has(csp({"frameDomains": ["https://claude.ai"]}), "AM004", "error", "Anthropic"))
        good = csp({"connectDomains": ["https://api.example.com", "wss://ws.example.com"], "resourceDomains": ["https://cdn.example.com"],
                    "frameDomains": ["https://editor.example.com", "https://*.example.com:8443"]})
        self.assertFalse(has(good, "AM004"))

    def test_am005(self):
        it = good_item()
        it["_meta"] = {"ui": {}}
        self.assertTrue(has(self.check(items={"ui://app/view": it}), "AM005", "warn"))
        it["_meta"] = {"ui": {"prefersBorder": "yes"}}
        self.assertTrue(has(self.check(items={"ui://app/view": it}), "AM005", "warn"))
        self.assertFalse(has(self.check(), "AM005"))

    def test_am006(self):
        html = GOOD_HTML.replace("<script>", "<script>applyHostFonts(x);")
        it = good_item(text=html)
        it["_meta"] = {"ui": {"prefersBorder": False}}
        f = self.check(items={"ui://app/view": it})
        self.assertTrue(has(f, "AM006", "warn", "assets.claude.ai"))
        self.assertFalse(has(f, "AH012"))  # AM006 supersedes the heuristic
        it["_meta"] = {"ui": {"prefersBorder": False, "csp": {"resourceDomains": ["https://assets.claude.ai"]}}}
        self.assertFalse(has(self.check(items={"ui://app/view": it}), "AM006"))

    def test_am007(self):
        it = good_item()
        it["_meta"] = {"ui": {"prefersBorder": False, "domain": "deadbeef.claudemcpcontent.com"}}
        with Fixture(items={"ui://app/view": it}) as fx:
            f = fx.probe()
            self.assertTrue(has(f, "AM007", "error", appcheck.compute_domain(fx.url)))
            self.assertTrue(has(f, "AM007", "error", "local URL"))
            it["_meta"]["ui"]["domain"] = appcheck.compute_domain("https://example.com/mcp")
            self.assertTrue(has(fx.probe(), "AM007"))
            self.assertFalse(has(fx.probe(connector_url="https://example.com/mcp"), "AM007"))
            self.assertTrue(has(fx.probe(connector_url="https://example.com/mcp/"), "AM007"))

    def entry(self, **over):
        meta = {"ui": {"resourceUri": "ui://app/view"}, "openai/ui": {"entrypoints": [{"type": "global"}]}}
        t = good_tool(name="open_studio", title="Example Studio", _meta=meta)
        t.update(over)
        return [t]

    def test_am008(self):
        self.assertEqual([x for x in self.check(tools=self.entry()) if x.id == "AM008" and x.severity != "info"], [])
        f = self.check(tools=self.entry(_meta={"openai/ui": {"entrypoints": [{"type": "global"}]}}))
        self.assertTrue(has(f, "AM008", "error", "resourceUri"))
        self.assertTrue(has(self.check(tools=self.entry(title=None)), "AM008", "warn", "no title"))
        self.assertTrue(has(self.check(tools=self.entry(title="x" * 61)), "AM008", "warn", "61"))
        self.assertTrue(has(self.check(tools=self.entry(title="Claude Studio")), "AM008", "warn", "Claude"))
        for bad in ("open__studio", "open..studio", "open._studio", "open_.studio"):
            self.assertTrue(has(self.check(tools=self.entry(name=bad)), "AM008", "error", "name contains"), bad)
        t = self.entry()
        t[0]["_meta"]["ui"]["visibility"] = ["app"]
        self.assertTrue(has(self.check(tools=t), "AM008", "warn", "visibility"))
        t[0]["_meta"]["ui"]["visibility"] = ["model", "app"]
        self.assertFalse(has(self.check(tools=t), "AM008", "warn", "visibility"))
        req = self.entry(inputSchema={"type": "object", "properties": {"q": {}}, "required": ["q"]})
        self.assertTrue(has(self.check(tools=req), "AM008", "info", "required"))
        # no entry point mark: nothing to check
        self.assertFalse(has(self.check(tools=[good_tool(name="a__b")]), "AM008"))

    def test_am009_through_meta(self):
        html = '<meta name="color-scheme" content="light dark"><script type="module">import {App} from "@modelcontextprotocol/ext-apps"; new App().connect()</script>'
        f = self.check(items={"ui://app/view": good_item(text=html)})
        self.assertTrue(has(f, "AM009", "warn"))


class MetaTransport(unittest.TestCase):
    def test_sse_responses(self):
        with Fixture(mode="sse") as fx:
            self.assertEqual([x for x in fx.probe() if x.severity != "info"], [])

    def test_session_handshake_fallback(self):
        with Fixture(mode="session") as fx:
            f = fx.probe()
            self.assertEqual([x for x in f if x.severity != "info"], [])
            methods = [m for m, _ in fx.seen]
            self.assertIn("initialize", methods)
            self.assertIn("notifications/initialized", methods)
            self.assertEqual(fx.seen[-1][1], "sess-1")

    def test_stateless_does_not_initialize(self):
        with Fixture() as fx:
            fx.probe()
            self.assertNotIn("initialize", [m for m, _ in fx.seen])

    def test_never_calls_tools(self):
        with Fixture() as fx:
            fx.probe()
            self.assertTrue(set(m for m, _ in fx.seen) <= {"tools/list", "resources/list", "resources/read"})

    def test_redirect_reported(self):
        with Fixture(mode="redirect") as fx:
            with self.assertRaises(appcheck.ProbeError) as cm:
                fx.probe()
            self.assertIn("redirect", str(cm.exception))

    def test_auth_required_and_token(self):
        with Fixture(token="s3cret") as fx:
            with self.assertRaises(appcheck.ProbeError) as cm:
                fx.probe()
            self.assertIn("--token", str(cm.exception))
            self.assertEqual([x for x in fx.probe(token="s3cret") if x.severity != "info"], [])

    def test_injectable_opener(self):
        calls = []

        def opener(url, headers, body, timeout):
            calls.append(json.loads(body)["method"])
            return 200, {"Content-Type": "application/json"}, json.dumps(
                {"jsonrpc": "2.0", "id": json.loads(body)["id"], "result": {"tools": []}}).encode()
        client = appcheck.McpClient("http://x.invalid/mcp", opener=opener)
        self.assertEqual(appcheck.probe(client), [])
        self.assertEqual(calls[0], "tools/list")


class Cli(unittest.TestCase):
    def test_meta_exit_codes_and_output(self):
        with Fixture() as fx:
            p = run_meta(fx)
            self.assertEqual(p.returncode, 0)
            self.assertIn("checks run: 0 error", p.stderr)
        bad = [good_tool(_meta={"ui": {"resourceUri": "http://x"}})]
        with Fixture(tools=bad, items={}) as fx:
            p = run_meta(fx)
            self.assertEqual(p.returncode, 1)
            self.assertIn("AM001 error tool show_chart:", p.stdout)
            p = run_meta(fx, "--json")
            data = json.loads(p.stdout)
            self.assertGreaterEqual(data["summary"]["error"], 1)
            self.assertEqual(data["findings"][0]["id"], "AM001")

    def test_meta_unreachable_is_exit_2(self):
        p = subprocess.run([sys.executable, APPCHECK, "meta", "http://127.0.0.1:1/mcp", "--timeout", "2"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("cannot reach", p.stderr)
        p = subprocess.run([sys.executable, APPCHECK, "meta", "ftp://x"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)

    def test_meta_redirect_is_exit_2(self):
        with Fixture(mode="redirect") as fx:
            p = run_meta(fx)
            self.assertEqual(p.returncode, 2)
            self.assertIn("redirect", p.stderr)

    def test_html_command(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            good, bad = os.path.join(d, "good.html"), os.path.join(d, "bad.html")
            open(good, "w").write(GOOD_HTML)
            open(bad, "w").write("<body style='background:#fff'><script>x.connect(); window.open('u')</script>")
            p = subprocess.run([sys.executable, APPCHECK, "html", good], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout)
            p = subprocess.run([sys.executable, APPCHECK, "html", good, bad, "--json"], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            data = json.loads(p.stdout)
            self.assertEqual(data["checks_run"], 30)
            self.assertTrue(any(f["id"] == "AH002" and f["where"].startswith(bad) for f in data["findings"]))
            p = subprocess.run([sys.executable, APPCHECK, "html", os.path.join(d, "missing.html")], capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)

    def test_no_args_is_usage_error(self):
        p = subprocess.run([sys.executable, APPCHECK], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
