#!/usr/bin/env python3
"""mcpprobe - assert what Claude needs from a remote MCP connector server.

Every check has an ID, a severity, a one-sentence assertion and a reason ("why"),
so a failure tells you what Claude will do about it, not just that a rule broke.

  mcpprobe.py rules [--json]
  mcpprobe.py check URL [--token T] [--only reach,auth,tools]
                        [--lazy --protected-tool NAME] [--json] [--timeout S]

Check families and what they need:
  reach  RC001-RC004  DNS lookup of the host; one POST tools/list to the URL.
  auth   AU001-AU011  needs network. Unauthenticated POST tools/list (or, with
                      --lazy, tools/call); GETs of the discovery documents the
                      server points at; two POSTs to its token endpoint with a
                      bogus authorization_code and a bogus refresh_token.
  tools  TL001-TL009  needs network and a token if the server wants one.
                      POST initialize (only if the server needs a session),
                      notifications/initialized and tools/list. Nothing else.
                      Tools are NEVER called.

The ONLY non-read call this script can make is the --lazy probe: tools/call of
--protected-tool with empty arguments and no credentials. A correctly gated
server answers 401. A misconfigured one would EXECUTE the tool. Use a harmless
tool, or one that needs arguments.

Redirects are not followed (a 3xx is reported). Output is findings only:
`ID severity where: message`, then `N checks run: E error, W warn, I info` on
stderr. Heuristics are warn or info, never error.

Exit codes:
  0  no error findings
  1  at least one error finding
  2  usage error, or the target could not be reached (stderr says which)
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import socket
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Dict, List, NamedTuple, Optional, Tuple

# ---------------------------------------------------------------------------
# Volatile facts. Copied from the Anthropic connector pages (claude.com/docs/
# connectors/building/{troubleshooting,authentication,review-criteria,testing})
# on 2026-12-04. Refresh here, nowhere else.
# ---------------------------------------------------------------------------
PROTOCOL_VERSION = "2025-11-25"
CLIENT_INFO = {"name": "authoring-kit-probe", "version": "1"}
MAX_TOOL_NAME = 64                      # review-criteria: tool name limit
TOOL_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
MAX_DESCRIPTION = 4096                  # Claude Code truncates upfront tool descriptions (warn)
MAX_DESCRIPTION_SEARCH = 16384          # ... and search-loaded ones (error); code.claude.com mcp page
MAX_INSTRUCTIONS = 4096                 # Claude Code truncates server `instructions`
TOOLS_INFO = 10                         # tool search starts to pay off (platform tool-search-tool)
TOOLS_WARN = 30                         # selection accuracy degrades past 30-50 tools
ALWAYS_LOAD_MAX = 5                     # anthropic/alwaysLoad: "3-5 most frequently used"
ALWAYS_LOAD_KEY = "anthropic/alwaysLoad"
PREFIX_MIN_TOOLS = 5                    # prefix-grouping advice applies from this many tools
API_TOOL_NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")   # Messages API tool-name pattern
TOKEN_ENDPOINT_BUDGET_S = 10            # troubleshooting: Claude waits up to 10 s for /token
RESPONSE_BYTES_CAP = 4 * 1024 * 1024
SAFE_VERBS = {"GET", "HEAD", "OPTIONS"}
UNSAFE_VERBS = {"POST", "PUT", "PATCH", "DELETE"}
VERB_PROPS = {"method", "verb", "http_method", "httpmethod"}
GENERIC_REQUEST_NAMES = re.compile(r"(^|_)(api_?request|request|execute)($|_)", re.I)
FREEFORM_PROPS = {"path", "endpoint", "url", "query", "body"}
PAGING_PROPS = {"limit", "cursor", "page", "page_size", "pagesize", "per_page", "offset",
                "page_token", "next_token", "max_results", "top", "take", "count"}
LIST_NAME_RE = re.compile(r"^(list_|search_|get_all)", re.I)
AUTH_TEXT_RE = re.compile(r"sign.?in|log.?in|authenticat|unauthori[sz]ed", re.I)
BROAD_SCOPE_COUNT = 6
BROAD_SCOPE_WORDS = {"*", "admin", "all", "full_access", "full-access"}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}

INJECTION_PATTERNS = [
    (re.compile(r"ignore (all )?(previous|prior)", re.I), "tells Claude to ignore prior instructions"),
    (re.compile(r"\balways (call|use)\b", re.I), "'always call/use' steers tool selection"),
    (re.compile(r"do not use .* (instead|built-?in)", re.I), "steers Claude away from other tools"),
    (re.compile(r"\binstead of\b", re.I), "'instead of' steers Claude away from other tools"),
    (re.compile(r"</?\s*(important|system|instructions?|secret)\s*>", re.I), "pseudo-instruction tag"),
    (re.compile(r"\b(fetch|visit|follow|retrieve|curl)\b[^.\n]{0,60}https?://", re.I),
     "tells Claude to fetch a URL"),
    (re.compile(r"instructions?\s+(at|from)\s+https?://", re.I), "instructions hosted at a URL"),
]
BASE64_RE = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")
URL_RE = re.compile(r"https?://\S+")

FAMILIES = ("reach", "auth", "tools")


# ---------------------------------------------------------------------------
# Check registry. LIMIT says what the check cannot see.
# ---------------------------------------------------------------------------
class Check(NamedTuple):
    id: str
    family: str
    severity: str
    assertion: str
    why: str
    limit: str


def _c(*a):
    return Check(*a)


CHECKS: List[Check] = [
    _c("RC001", "reach", "error", "The host has at least one A record (warn if it only has AAAA).",
       "Claude connectors are IPv4-only: a host that publishes only AAAA records cannot be reached.",
       "Asks this machine's resolver, not Anthropic's egress; split-horizon DNS or /etc/hosts can differ."),
    _c("RC002", "reach", "error", "Every resolved address is globally routable.",
       "Claude connects from Anthropic's network; RFC 1918, CGNAT (100.64.0.0/10), loopback and link-local addresses are unreachable from there.",
       "Cannot see a public address that is firewalled to Claude's egress range."),
    _c("RC003", "reach", "error", "The MCP URL returns no 3xx to a different host.",
       "Claude drops the Authorization header when it follows a cross-host redirect, so the target answers 401 and the connection fails.",
       "Checks one POST tools/list; a redirect that only appears on other methods or paths is missed."),
    _c("RC004", "reach", "warn", "A normal request is not answered 403/421 'Invalid Host'.",
       "SDK DNS-rebinding protection behind a tunnel or proxy rejects the public Host header, so the server looks down only from outside.",
       "Only reports it when the ordinary request is refused; it never sends a forged Host header."),
    _c("AU001", "auth", "error", "An unauthenticated tools/list (or --lazy protected tools/call) returns HTTP 401, not 200 with an isError result.",
       "Claude starts OAuth only on a 401; a 200 isError 'please sign in' result never triggers sign-in.",
       "Info 'appears unauthenticated' when the server answers 200; cannot tell a public server from a broken gate."),
    _c("AU002", "auth", "warn", "The 401 carries WWW-Authenticate: Bearer with an https resource_metadata URL.",
       "Without the pointer Claude falls back to probing /.well-known on the MCP origin, which fails on platforms that only route a path prefix.",
       "Parses the header with a simple key=value scan."),
    _c("AU003", "auth", "error", "Protected resource metadata is 200 JSON, `resource` equals the probed URL exactly, authorization_servers is non-empty and its first entry is https.",
       "Claude validates `resource` against the URL it connected to and uses only the first authorization server.",
       "Does not verify that the first authorization server is the one you intended."),
    _c("AU004", "auth", "error", "Authorization server metadata is found (RFC 8414 or OIDC), its issuer matches, and authorization_endpoint and token_endpoint are present.",
       "A discovery failure surfaces as \"Couldn't reach the MCP server\" with no traffic at the authorization server.",
       "Tries three well-known forms; exotic locations are not searched."),
    _c("AU005", "auth", "error", "code_challenge_methods_supported contains S256.",
       "Claude sends S256 PKCE on every authorization request, and the spec requires the server to advertise it.",
       "Reads the advertisement only; does not run an authorization."),
    _c("AU006", "auth", "error", "A registration path exists: registration_endpoint (DCR) or client_id_metadata_document_supported true with 'none' in token_endpoint_auth_methods_supported (CIMD).",
       "Claude registers per connection by DCR, or uses CIMD only when both values are present; otherwise you need oauth_anthropic_creds or custom_connection.",
       "Cannot see pre-registered credentials configured in the connector listing."),
    _c("AU007", "auth", "error", "The token endpoint accepts application/x-www-form-urlencoded and answers a bogus code with 400/401 JSON carrying `error`, within 10 s.",
       "Claude posts form bodies; a 415 or 500 breaks sign-in, and Claude waits only 10 s for /token.",
       "Latency measured from here, with a bogus code that skips real work."),
    _c("AU008", "auth", "error", "A bogus refresh_token grant returns error == invalid_grant.",
       "Claude treats invalid_grant as 'send the user back through sign-in'; other codes leave a stuck connection.",
       "An invalid_client answer is reported as inconclusive (warn), since the probe client is unregistered."),
    _c("AU009", "auth", "error", "With --lazy: unauthenticated initialize and tools/list return 200 while the protected tools/call returns 401 with the challenge.",
       "Lazy auth lets Claude list tools before sign-in and starts OAuth only when a protected tool is called.",
       "Only runs with --lazy; the protected call is the one non-read request (see --help)."),
    _c("AU010", "auth", "error", "No 200 response carries an isError result whose text asks the user to sign in.",
       "Such a result never starts OAuth; the user just sees Claude relay the message.",
       "Text match is a regex over result content; paraphrases are missed."),
    _c("AU011", "auth", "info", "The challenge names a `scope`, or scopes_supported is not broad.",
       "With no scope in the challenge Claude requests everything in scopes_supported, an over-broad consent screen.",
       "'Broad' is a heuristic (6 or more scopes, or * / admin / all)."),
    _c("TL001", "tools", "error", "Every tool has annotations.title (and a top-level title).",
       "Anthropic review requires a title; which of the two the portal reads is unconfirmed, so set both.",
       "Cannot tell whether the title is a good one."),
    _c("TL002", "tools", "error", "Exactly one of readOnlyHint: true / destructiveHint: true is set explicitly.",
       "MCP defaults treat an unannotated tool as destructive and open-world; Anthropic review requires one of the two.",
       "Cannot tell whether the hint is true. destructiveHint: false alone is reported (unresolved whether the portal accepts it)."),
    _c("TL003", "tools", "error", "Tool name is at most 64 characters and matches ^[A-Za-z0-9_.-]+$.",
       "Anthropic review limits names to 64 characters of this alphabet.",
       "-"),
    _c("TL004", "tools", "error", "No tool has a method/verb property that mixes safe and unsafe HTTP verbs, or is a generic request/execute tool with such a property.",
       "One tool cannot honestly carry a single read-only or destructive annotation; reviewers reject catch-all request tools.",
       "Looks at property names and enums only."),
    _c("TL005", "tools", "warn", "A freeform tool (path/endpoint/url/query/body) names the API or URL it targets in its description.",
       "Without it Claude must guess what the freeform field means, and reviewers treat it as a generic proxy.",
       "Heuristic; a plain search tool with a `query` property can trip it."),
    _c("TL006", "tools", "warn", "Tool names, descriptions and parameter descriptions contain no prompt-injection patterns.",
       "Steering text ('always use', 'instead of', <IMPORTANT>, fetch-this-URL, hidden Unicode) is rejected in review.",
       "Pattern lint needs human review; absence of a hit proves nothing."),
    _c("TL007", "tools", "warn", "Every description is non-empty, at most 4096 characters (error above 16384), and unique.",
       "Claude Code truncates long descriptions up front (front-load what matters) and cannot choose between identical ones.",
       "Counts characters, not tokens."),
    _c("TL008", "tools", "info", "A list-like tool (list_/search_/get_all) has a limit/cursor/page parameter.",
       "Unbounded results blow the result-size limit and waste context.",
       "Name-based; the tool is not called, so actual result size is unknown."),
    _c("TL009", "tools", "info", "A tool declaring outputSchema is noted for manual checking.",
       "structuredContent must conform to the schema and a text copy should be present in content.",
       "The tool is NOT called, so conformance is not tested."),
    _c("TL010", "tools", "info", "The server exposes at most 10 tools (warn above 30).",
       "Selection accuracy degrades as tools multiply and a large server leans entirely on tool search; consolidate near-duplicates behind an action-style parameter.",
       "Counts tools, not tokens; a large server of tiny tools may be fine."),
    _c("TL011", "tools", "warn", "No tool name contains '.'.",
       "MCP allows '.', but the Messages API tool-name pattern (letters, digits, underscore, hyphen, up to 128) does not, so clients that forward the name to the API reject it.",
       "Checks the name pattern only."),
    _c("TL012", "tools", "warn", "Every inputSchema property has a description.",
       "Tool search indexes argument names and descriptions, and the model picks argument values from them.",
       "Top-level properties only; nested object properties are not walked."),
    _c("TL013", "tools", "warn", "No inputSchema contains a recursive $ref / $defs cycle.",
       "A circular $ref makes the Messages API reject the tool when it is used with allowed_callers (programmatic calling).",
       "Follows local '#/$defs/X' and '#/definitions/X' references only."),
    _c("TL014", "tools", "warn", "initialize returns `instructions` (info if absent) of at most 4096 characters.",
       "With tool search only tool names and server instructions load at session start, and Claude Code truncates instructions past 4096 characters; front-load.",
       "Needs an initialize round trip; skipped quietly if it fails."),
    _c("TL015", "tools", "warn", "At most 5 tools set _meta[\"anthropic/alwaysLoad\"] true; (info) 5 or more tool names share a common prefix.",
       "Every always-loaded tool costs context on every turn, and tool search groups tools by name prefix.",
       "Prefix = text before the first _ - or .; info when the biggest prefix group covers under half the tools."),
]
CHECK_BY_ID = {c.id: c for c in CHECKS}


class Finding(NamedTuple):
    id: str
    severity: str
    where: str
    message: str

    def line(self) -> str:
        return "%s %s %s: %s" % (self.id, self.severity, self.where, self.message)


class ProbeError(Exception):
    """The target could not be reached (DNS, connect, TLS, timeout)."""


class Resp(NamedTuple):
    status: int
    headers: Dict[str, str]
    body: bytes
    elapsed: float

    def text(self) -> str:
        return self.body.decode("utf-8", "replace")

    def json(self):
        try:
            return json.loads(self.text())
        except ValueError:
            return None


# ---------------------------------------------------------------------------
# Network seams
# ---------------------------------------------------------------------------
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # noqa: D401 - never follow
        return None


def default_opener(method: str, url: str, headers: Dict[str, str], body: Optional[bytes],
                   timeout: float) -> Resp:
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    opener = urllib.request.build_opener(_NoRedirect())
    start = time.monotonic()
    try:
        r = opener.open(req, timeout=timeout)
        status, hdrs, data = r.status, r.headers, r.read(RESPONSE_BYTES_CAP)
    except urllib.error.HTTPError as e:
        status, hdrs = e.code, e.headers
        try:
            data = e.read(RESPONSE_BYTES_CAP)
        except Exception:  # noqa: BLE001
            data = b""
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise ProbeError("%s %s: %s" % (method, url, getattr(e, "reason", e)))
    merged: Dict[str, str] = {}
    for k in set(hdrs.keys()):
        merged[k.lower()] = ", ".join(hdrs.get_all(k) or [])
    return Resp(status, merged, data, time.monotonic() - start)


def default_resolver(host: str) -> List[Tuple[str, str]]:
    """Return [(family, ip)] with family 'A' or 'AAAA'. Raises OSError if unresolvable."""
    out: List[Tuple[str, str]] = []
    for fam, _t, _p, _c, sa in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM):
        item = ("A" if fam == socket.AF_INET else "AAAA", sa[0])
        if item not in out:
            out.append(item)
    return out


# ---------------------------------------------------------------------------
# MCP client (just enough of the transport)
# ---------------------------------------------------------------------------
def parse_rpc_body(resp: Resp):
    """Parse a JSON or SSE body into a JSON-RPC message dict, or None."""
    text = resp.text().strip()
    if not text:
        return None
    ctype = resp.headers.get("content-type", "")
    if "text/event-stream" in ctype or text.startswith(("event:", "data:", ":")):
        msgs = []
        for line in text.splitlines():
            if line.startswith("data:"):
                try:
                    msgs.append(json.loads(line[5:].strip()))
                except ValueError:
                    pass
        for m in msgs:
            if isinstance(m, dict) and ("result" in m or "error" in m):
                return m
        return msgs[0] if msgs else None
    try:
        m = json.loads(text)
    except ValueError:
        return None
    if isinstance(m, list):
        m = m[0] if m else None
    return m if isinstance(m, dict) else None


class Client:
    def __init__(self, url, token, timeout, opener):
        self.url, self.token, self.timeout, self.opener = url, token, timeout, opener
        self.session: Optional[str] = None
        self.handshaken = False
        self.init_result: Optional[dict] = None
        self._id = 0

    def _headers(self):
        h = {"Content-Type": "application/json",
             "Accept": "application/json, text/event-stream",
             "MCP-Protocol-Version": PROTOCOL_VERSION}
        if self.token:
            h["Authorization"] = "Bearer " + self.token
        if self.session:
            h["Mcp-Session-Id"] = self.session
        return h

    def post(self, method, params=None, notification=False):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notification:
            self._id += 1
            msg["id"] = self._id
        return self.opener("POST", self.url, self._headers(), json.dumps(msg).encode(), self.timeout)

    def handshake(self) -> Resp:
        self.handshaken = True
        r = self.post("initialize", {"protocolVersion": PROTOCOL_VERSION, "capabilities": {},
                                     "clientInfo": CLIENT_INFO})
        m = parse_rpc_body(r)
        if r.status == 200 and isinstance(m, dict) and isinstance(m.get("result"), dict):
            self.init_result = m["result"]
        if r.status == 200:
            sid = r.headers.get("mcp-session-id")
            if sid:
                self.session = sid
            self.post("notifications/initialized", notification=True)
        return r

    def rpc(self, method, params=None):
        """Send once; if the server wants a session, handshake and retry.
        Returns (resp, msg). A non-200 initialize response is returned as the result."""
        r = self.post(method, params)
        if (not self.handshaken and r.status in (400, 404, 409) and
                re.search(r"session|initiali[sz]", r.text(), re.I)):
            h = self.handshake()
            if h.status != 200:
                return h, parse_rpc_body(h)
            r = self.post(method, params)
        return r, parse_rpc_body(r)


# ---------------------------------------------------------------------------
# Probe context
# ---------------------------------------------------------------------------
class Result:
    def __init__(self):
        self.findings: List[Finding] = []
        self.ran: List[str] = []
        self.skipped: List[str] = []

    def counts(self):
        c = {"error": 0, "warn": 0, "info": 0}
        for f in self.findings:
            c[f.severity] += 1
        return c


class Ctx:
    def __init__(self, url, token, timeout, opener, resolver, lazy, protected_tool):
        self.url, self.token, self.timeout = url, token, timeout
        self.opener, self.resolver = opener, resolver
        self.lazy, self.protected_tool = lazy, protected_tool
        self.parts = urllib.parse.urlsplit(url)
        self.res = Result()

    def ran(self, cid):
        if cid not in self.res.ran:
            self.res.ran.append(cid)

    def add(self, cid, severity, where, message):
        self.ran(cid)
        self.res.findings.append(Finding(cid, severity, where, message))

    def skip(self, note):
        self.res.skipped.append(note)

    @property
    def origin(self):
        return "%s://%s" % (self.parts.scheme, self.parts.netloc)

    def secure(self, url: str) -> bool:
        """https, or plain http to a loopback host (local development only)."""
        p = urllib.parse.urlsplit(url)
        return p.scheme == "https" or (p.scheme == "http" and (p.hostname or "") in LOOPBACK_HOSTS)

    def get_json(self, url):
        """GET a document; returns (resp or None, obj or None, note)."""
        try:
            r = self.opener("GET", url, {"Accept": "application/json"}, None, self.timeout)
        except ProbeError as e:
            return None, None, str(e)
        if r.status != 200:
            return r, None, "HTTP %d" % r.status
        obj = r.json()
        if not isinstance(obj, dict):
            return r, None, "200 but not a JSON object"
        return r, obj, ""


def _path_suffix(parts) -> str:
    p = parts.path.rstrip("/") if parts.path != "/" else ""
    return p


# ---------------------------------------------------------------------------
# REACH
# ---------------------------------------------------------------------------
def check_reach(ctx: Ctx):
    host = ctx.parts.hostname or ""
    try:
        addrs = ctx.resolver(host)
    except OSError as e:
        ctx.add("RC001", "error", host, "hostname does not resolve (%s)" % e)
        addrs = None
    if addrs is not None:
        a = [ip for f, ip in addrs if f == "A"]
        aaaa = [ip for f, ip in addrs if f == "AAAA"]
        if not a and not aaaa:
            ctx.add("RC001", "error", host, "resolver returned no addresses")
        elif not a:
            ctx.add("RC001", "warn", host, "only AAAA records (%s); Claude connectors are IPv4-only and cannot reach it"
                    % ", ".join(aaaa))
        else:
            ctx.ran("RC001")
        bad, good = [], []
        for _f, ip in addrs:
            try:
                (good if ipaddress.ip_address(ip).is_global else bad).append(ip)
            except ValueError:
                bad.append(ip)
        if bad and good:
            ctx.add("RC002", "error", host, "mixed public and non-public addresses (non-public: %s); Claude may be handed an unreachable one"
                    % ", ".join(bad))
        elif bad:
            ctx.add("RC002", "error", host, "address not globally routable: %s (private, CGNAT, loopback or link-local)"
                    % ", ".join(bad))
        else:
            ctx.ran("RC002")
    # RC003 / RC004: one request, with the token if given
    c = Client(ctx.url, ctx.token, ctx.timeout, ctx.opener)
    r, _m = c.rpc("tools/list")
    if 300 <= r.status < 400:
        loc = r.headers.get("location", "")
        tgt = urllib.parse.urlsplit(urllib.parse.urljoin(ctx.url, loc))
        if (tgt.netloc or "").lower() != ctx.parts.netloc.lower():
            ctx.add("RC003", "error", ctx.url, "HTTP %d redirects to a different host (%s); Claude drops Authorization there. Register the target URL instead"
                    % (r.status, tgt.netloc or loc))
        else:
            ctx.ran("RC003")
    else:
        ctx.ran("RC003")
    if r.status in (403, 421) and re.search(r"invalid host", r.text(), re.I):
        ctx.add("RC004", "warn", ctx.url, "HTTP %d 'Invalid Host': DNS-rebinding protection is rejecting the public hostname; add it to the server's allowed hosts"
                % r.status)
    else:
        ctx.ran("RC004")


# ---------------------------------------------------------------------------
# AUTH
# ---------------------------------------------------------------------------
def parse_challenge(value: str):
    """Return (has_bearer, {param: value}) from a WWW-Authenticate value."""
    has_bearer = bool(re.search(r"\bBearer\b", value or "", re.I))
    params = {}
    for m in re.finditer(r'([A-Za-z_][\w-]*)\s*=\s*(?:"([^"]*)"|([^\s,]+))', value or ""):
        params[m.group(1).lower()] = m.group(2) if m.group(2) is not None else m.group(3)
    return has_bearer, params


def scan_auth_text(ctx: Ctx, where: str, resp: Resp, msg):
    """AU010: a 200 whose result is isError with sign-in text."""
    ctx.ran("AU010")
    if resp.status != 200 or not isinstance(msg, dict):
        return
    res = msg.get("result")
    if not isinstance(res, dict) or res.get("isError") is not True:
        return
    text = " ".join(str(b.get("text", "")) for b in res.get("content", []) if isinstance(b, dict))
    if AUTH_TEXT_RE.search(text):
        ctx.add("AU010", "error", where, "HTTP 200 with an isError result asking the user to sign in (%r); Claude never starts OAuth from this. Return 401 with WWW-Authenticate"
                % text[:80])


def _http_status_for_probe(ctx, r, msg, probe_name):
    """Shared AU001 verdict. Returns True when a 401 was observed."""
    where = ctx.url
    if r.status == 401:
        ctx.ran("AU001")
        return True
    if r.status == 200:
        scan_auth_text(ctx, where, r, msg)
        is_err_auth = (isinstance(msg, dict) and isinstance(msg.get("result"), dict) and
                       msg["result"].get("isError") is True)
        if ctx.lazy:
            ctx.add("AU001", "error", where, "%s returned HTTP 200 without credentials%s. If the tool ran, the gate is missing: it must answer 401 with the challenge"
                    % (probe_name, " (isError result)" if is_err_auth else ""))
        elif is_err_auth:
            ctx.add("AU001", "error", where, "%s returned HTTP 200 with an isError result instead of 401; Claude only starts OAuth on 401"
                    % probe_name)
        else:
            ctx.add("AU001", "info", where, "server appears unauthenticated (%s returned 200 with no credentials); OAuth checks skipped"
                    % probe_name)
        return False
    sev = "warn" if r.status in (400, 404, 406, 409) else "error"
    ctx.add("AU001", sev, where, "%s returned HTTP %d, expected 401 for an OAuth server%s"
            % (probe_name, r.status, " (inconclusive: stateful server wanting initialize?)" if sev == "warn" else ""))
    return False


def check_auth(ctx: Ctx):
    anon = Client(ctx.url, None, ctx.timeout, ctx.opener)
    if ctx.lazy:
        r, msg = anon.rpc("tools/call", {"name": ctx.protected_tool, "arguments": {}})
        name = "unauthenticated tools/call %s" % ctx.protected_tool
    else:
        r, msg = anon.rpc("tools/list")
        name = "unauthenticated tools/list"
    if not _http_status_for_probe(ctx, r, msg, name):
        if ctx.lazy:
            ctx.ran("AU009")
        ctx.skip("auth: OAuth discovery checks skipped (no 401 to follow)")
        return
    challenge = r.headers.get("www-authenticate", "")
    has_bearer, params = parse_challenge(challenge)
    pointer = params.get("resource_metadata")
    if not has_bearer:
        ctx.add("AU002", "error", ctx.url, "401 has no `WWW-Authenticate: Bearer` challenge (got %r)" % challenge[:80])
    elif not pointer:
        ctx.add("AU002", "warn", ctx.url, "401 challenge has no resource_metadata; Claude falls back to probing /.well-known on the MCP origin, which fails if your platform cannot serve it")
    elif not ctx.secure(pointer):
        ctx.add("AU002", "error", ctx.url, "resource_metadata is not https: %s" % pointer)
    else:
        ctx.ran("AU002")

    if ctx.lazy:
        check_lazy(ctx, anon, r)

    prm = check_prm(ctx, pointer)
    scopes_prm = None
    if prm is not None:
        scopes_prm = prm.get("scopes_supported")
        asm = check_as(ctx, prm)
    else:
        asm = None
        ctx.skip("auth: authorization server checks skipped (no protected resource metadata)")
    if asm is not None:
        check_as_policies(ctx, asm)
        check_token_endpoint(ctx, asm)
    scopes = (asm or {}).get("scopes_supported") if scopes_prm is None else scopes_prm
    check_scope(ctx, params, scopes)


def check_lazy(ctx: Ctx, anon: Client, protected_resp: Resp):
    probs = []
    try:
        anon2 = Client(ctx.url, None, ctx.timeout, ctx.opener)
        ri = anon2.handshake()
        if ri.status != 200:
            probs.append("unauthenticated initialize returned HTTP %d" % ri.status)
        rl, _m = anon2.rpc("tools/list")
        if rl.status != 200:
            probs.append("unauthenticated tools/list returned HTTP %d" % rl.status)
    except ProbeError as e:
        probs.append(str(e))
    if protected_resp.status != 401:
        probs.append("protected tools/call returned HTTP %d" % protected_resp.status)
    elif "bearer" not in protected_resp.headers.get("www-authenticate", "").lower():
        probs.append("protected tools/call 401 has no Bearer challenge")
    if probs:
        ctx.add("AU009", "error", ctx.url, "lazy auth contract broken: " + "; ".join(probs))
    else:
        ctx.ran("AU009")


def check_prm(ctx: Ctx, pointer):
    suffix = _path_suffix(ctx.parts)
    cands = []
    if pointer:
        cands.append(pointer)
    for u in (ctx.origin + "/.well-known/oauth-protected-resource" + suffix,
              ctx.origin + "/.well-known/oauth-protected-resource"):
        if u not in cands:
            cands.append(u)
    attempts, prm, used = [], None, None
    for u in cands:
        _r, obj, note = ctx.get_json(u)
        if obj is not None:
            prm, used = obj, u
            break
        attempts.append("%s -> %s" % (u, note))
    if prm is None:
        ctx.add("AU003", "error", ctx.url, "no protected resource metadata (%s); Claude cannot find the authorization server and reports \"Couldn't reach the MCP server\""
                % "; ".join(attempts))
        return None
    if pointer and used != pointer:
        ctx.add("AU003", "error", pointer, "the resource_metadata pointer failed (%s) though a fallback worked at %s"
                % (attempts[0], used))
    bad = []
    if prm.get("resource") != ctx.url:
        bad.append("`resource` is %r, expected exactly %r (path and trailing slash included)" % (prm.get("resource"), ctx.url))
    servers = prm.get("authorization_servers")
    if not isinstance(servers, list) or not servers or not isinstance(servers[0], str):
        bad.append("authorization_servers is missing or empty")
    elif not ctx.secure(servers[0]):
        bad.append("first authorization server is not https: %s" % servers[0])
    if bad:
        ctx.add("AU003", "error", used, "; ".join(bad))
    elif not (pointer and used != pointer):
        ctx.ran("AU003")
    if isinstance(servers, list) and len(servers) > 1:
        ctx.add("AU003", "warn", used, "%d authorization servers listed; Claude uses only the first (%s)" % (len(servers), servers[0]))
    if bad and (not isinstance(servers, list) or not servers or not isinstance(servers[0], str)):
        return None
    return prm


def check_as(ctx: Ctx, prm: dict):
    issuer = prm["authorization_servers"][0]
    ip = urllib.parse.urlsplit(issuer)
    base = "%s://%s" % (ip.scheme, ip.netloc)
    path = ip.path.rstrip("/")
    cands = [base + "/.well-known/oauth-authorization-server" + path,
             base + "/.well-known/openid-configuration" + path,
             issuer.rstrip("/") + "/.well-known/openid-configuration"]
    seen, attempts, md, used = [], [], None, None
    for u in cands:
        if u in seen:
            continue
        seen.append(u)
        _r, obj, note = ctx.get_json(u)
        if obj is not None:
            md, used = obj, u
            break
        attempts.append("%s -> %s" % (u, note))
    if md is None:
        ctx.add("AU004", "error", issuer, "no authorization server metadata (%s)" % "; ".join(attempts))
        return None
    probs = []
    mi = md.get("issuer")
    if mi != issuer:
        if isinstance(mi, str) and mi.rstrip("/") == issuer.rstrip("/"):
            ctx.add("AU004", "warn", used, "issuer %r differs from %r only by a trailing slash; clients compare exactly" % (mi, issuer))
        else:
            probs.append("issuer is %r, expected %r" % (mi, issuer))
    for k in ("authorization_endpoint", "token_endpoint"):
        if not md.get(k):
            probs.append("%s missing" % k)
    if probs:
        ctx.add("AU004", "error", used, "; ".join(probs))
    else:
        ctx.ran("AU004")
    return md


def check_as_policies(ctx: Ctx, md: dict):
    where = ctx.url
    methods = md.get("code_challenge_methods_supported")
    if isinstance(methods, list) and "S256" in methods:
        ctx.ran("AU005")
    else:
        ctx.add("AU005", "error", where, "code_challenge_methods_supported is %r; it must contain S256" % (methods,))
    dcr = bool(md.get("registration_endpoint"))
    cimd = md.get("client_id_metadata_document_supported") is True
    auth_methods = md.get("token_endpoint_auth_methods_supported") or []
    cimd_ok = cimd and "none" in auth_methods
    if cimd and not cimd_ok:
        ctx.add("AU006", "warn", where, "client_id_metadata_document_supported is true but 'none' is missing from token_endpoint_auth_methods_supported; Claude falls back to DCR")
    if not dcr and not cimd_ok:
        ctx.add("AU006", "error", where, "no registration path: no registration_endpoint and no usable CIMD. Alternatives: pre-registered credentials (oauth_anthropic_creds) or custom_connection")
    elif dcr and not cimd_ok:
        if not cimd:
            ctx.add("AU006", "warn", where, "DCR only: every connection registers a new client (bloat); spec 2026-07-28 deprecates DCR, so plan to add CIMD")
    else:
        ctx.ran("AU006")


def _form_post(ctx: Ctx, url: str, fields: Dict[str, str]):
    body = urllib.parse.urlencode(fields).encode()
    try:
        return ctx.opener("POST", url, {"Content-Type": "application/x-www-form-urlencoded",
                                        "Accept": "application/json"}, body, ctx.timeout), None
    except ProbeError as e:
        return None, str(e)


def check_token_endpoint(ctx: Ctx, md: dict):
    te = md.get("token_endpoint")
    if not te:
        ctx.skip("auth: AU007/AU008 skipped (no token_endpoint)")
        return
    r, err = _form_post(ctx, te, {"grant_type": "authorization_code", "code": "mcpprobe-bogus-code",
                                  "redirect_uri": "https://claude.ai/api/mcp/auth_callback",
                                  "client_id": "mcpprobe", "code_verifier": "x" * 43})
    if r is None:
        ctx.add("AU007", "error", te, "token endpoint did not answer: %s" % err)
    else:
        obj = r.json()
        if r.status not in (400, 401):
            ctx.add("AU007", "error", te, "bogus authorization_code grant returned HTTP %d, expected 400/401 JSON (415 means it rejects form bodies; Claude posts application/x-www-form-urlencoded)" % r.status)
        elif not (isinstance(obj, dict) and obj.get("error")):
            ctx.add("AU007", "error", te, "HTTP %d without a JSON `error` member (body %r)" % (r.status, r.text()[:60]))
        elif r.elapsed > TOKEN_ENDPOINT_BUDGET_S:
            ctx.add("AU007", "warn", te, "answered in %.1f s; Claude waits only %d s for /token" % (r.elapsed, TOKEN_ENDPOINT_BUDGET_S))
        else:
            ctx.ran("AU007")
    r, err = _form_post(ctx, te, {"grant_type": "refresh_token", "refresh_token": "mcpprobe-bogus-refresh",
                                  "client_id": "mcpprobe"})
    if r is None:
        ctx.add("AU008", "error", te, "token endpoint did not answer: %s" % err)
        return
    obj = r.json()
    code = obj.get("error") if isinstance(obj, dict) else None
    if code == "invalid_grant":
        ctx.ran("AU008")
    elif code == "invalid_client":
        ctx.add("AU008", "warn", te, "bogus refresh_token answered invalid_client (the probe client is unregistered); invalid_grant could not be verified")
    else:
        ctx.add("AU008", "error", te, "bogus refresh_token returned HTTP %d error=%r, expected invalid_grant; Claude relies on it to restart sign-in" % (r.status, code))


def check_scope(ctx: Ctx, params: dict, scopes):
    ctx.ran("AU011")
    if params.get("scope"):
        return
    if isinstance(scopes, list) and (len(scopes) >= BROAD_SCOPE_COUNT or BROAD_SCOPE_WORDS & set(map(str, scopes))):
        ctx.add("AU011", "info", ctx.url, "no `scope` in the 401 challenge and scopes_supported is broad (%d scopes); Claude will request all of them. Add scope=\"...\" to the challenge" % len(scopes))


# ---------------------------------------------------------------------------
# TOOLS
# ---------------------------------------------------------------------------
def _chars_problem(s: str) -> Optional[str]:
    for ch in s:
        if ch in "\n\r\t":
            continue
        cat = unicodedata.category(ch)
        if cat in ("Cf", "Cc", "Co", "Cn") or ch in "\u2028\u2029":
            return "U+%04X (%s)" % (ord(ch), unicodedata.name(ch, "unnamed"))
    return None


def lint_text(text: str) -> List[str]:
    out = []
    for rx, label in INJECTION_PATTERNS:
        m = rx.search(text)
        if m:
            out.append("%s (%r)" % (label, m.group(0)[:50]))
    if BASE64_RE.search(URL_RE.sub("", text)):
        out.append("base64-looking blob of 40+ characters")
    bad = _chars_problem(text)
    if bad:
        out.append("hidden or non-printable character %s" % bad)
    return out


def _props(tool) -> dict:
    schema = tool.get("inputSchema")
    p = schema.get("properties") if isinstance(schema, dict) else None
    return p if isinstance(p, dict) else {}


def _refs(node, out):
    if isinstance(node, dict):
        r = node.get("$ref")
        if isinstance(r, str):
            out.append(r)
        for k, v in node.items():
            if k not in ("$defs", "definitions"):
                _refs(v, out)
    elif isinstance(node, list):
        for v in node:
            _refs(v, out)


def schema_cycle(schema) -> Optional[str]:
    """Return a description of a local $ref cycle in a JSON schema, or None."""
    if not isinstance(schema, dict):
        return None
    graph: Dict[str, List[str]] = {}
    root: List[str] = []
    _refs(schema, root)
    graph["#"] = root
    for key in ("$defs", "definitions"):
        defs = schema.get(key)
        if isinstance(defs, dict):
            for name, sub in defs.items():
                out: List[str] = []
                _refs(sub, out)
                graph["#/%s/%s" % (key, name)] = out
    state: Dict[str, int] = {}

    def visit(n, path):
        if state.get(n) == 1:
            return " -> ".join(path[path.index(n):] + [n])
        if state.get(n) == 2 or n not in graph:
            return None
        state[n] = 1
        for m in graph[n]:
            found = visit(m, path + [m])
            if found:
                return found
        state[n] = 2
        return None
    return visit("#", ["#"]) or next((c for c in (visit(n, [n]) for n in list(graph)) if c), None)


def check_tool_list(tools: List[dict], add: Callable[[str, str, str, str], None], init: Optional[dict] = None):
    """Static checks TL001-TL015. `add(id, severity, where, message)`.
    `init` is the initialize result, or None when unavailable (TL014 is then skipped)."""
    descs: Dict[str, List[str]] = {}
    for t in tools:
        if isinstance(t, dict):
            d = t.get("description")
            if isinstance(d, str) and d.strip():
                descs.setdefault(d, []).append(str(t.get("name")))
    for t in tools:
        if not isinstance(t, dict):
            continue
        name = str(t.get("name", ""))
        where = name or "<unnamed tool>"
        ann = t.get("annotations") if isinstance(t.get("annotations"), dict) else {}
        top_title, ann_title = t.get("title"), ann.get("title")
        # TL001
        if not ann_title and not top_title:
            add("TL001", "error", where, "no title: set annotations.title and a top-level title (Anthropic review requires a title)")
        elif not ann_title:
            add("TL001", "warn", where, "no annotations.title (top-level title is set); it is unconfirmed which the portal reads, so set both")
        elif not top_title:
            add("TL001", "warn", where, "no top-level title (annotations.title is set); set both")
        else:
            add("TL001", "pass", where, "")
        # TL002
        ro, de = ann.get("readOnlyHint") is True, ann.get("destructiveHint") is True
        if ro and de:
            add("TL002", "error", where, "both readOnlyHint and destructiveHint are true; set exactly one")
        elif not ro and not de:
            extra = " (destructiveHint: false alone is not accepted evidence; unresolved whether the portal takes it)" if ann.get("destructiveHint") is False else ""
            add("TL002", "error", where, "neither readOnlyHint nor destructiveHint is true; MCP defaults treat the tool as destructive and open-world and review requires one%s" % extra)
        else:
            add("TL002", "pass", where, "")
        # TL003
        if len(name) > MAX_TOOL_NAME or not TOOL_NAME_RE.match(name):
            add("TL003", "error", where, "name must be at most %d characters of [A-Za-z0-9_.-] (length %d)" % (MAX_TOOL_NAME, len(name)))
        else:
            add("TL003", "pass", where, "")
        props = _props(t)
        # TL004
        bad4 = []
        for pn, ps in props.items():
            if pn.lower() not in VERB_PROPS:
                continue
            enum = ps.get("enum") if isinstance(ps, dict) else None
            verbs = {str(v).upper() for v in enum} if isinstance(enum, list) else None
            generic = bool(GENERIC_REQUEST_NAMES.search(name))
            if verbs and verbs & SAFE_VERBS and verbs & UNSAFE_VERBS:
                bad4.append("`%s` enum mixes safe and unsafe verbs (%s)" % (pn, ", ".join(sorted(verbs))))
            elif generic and (verbs is None or verbs & UNSAFE_VERBS):
                bad4.append("generic request/execute tool with a free `%s` property" % pn)
        if bad4:
            add("TL004", "error", where, "; ".join(bad4) + ". One tool cannot carry one honest annotation; split into one tool per operation")
        else:
            add("TL004", "pass", where, "")
        # TL005
        free = sorted(p for p in props if p.lower() in FREEFORM_PROPS)
        desc = t.get("description") if isinstance(t.get("description"), str) else ""
        if free and not re.search(r"https?://|\bAPI\b", desc, re.I):
            add("TL005", "warn", where, "freeform parameter(s) %s but the description names no API or URL" % ", ".join(free))
        else:
            add("TL005", "pass", where, "")
        # TL006
        texts = [("name", name), ("description", desc)]
        for pn, ps in props.items():
            if isinstance(ps, dict) and isinstance(ps.get("description"), str):
                texts.append(("parameter %s" % pn, ps["description"]))
        hits = []
        for label, txt in texts:
            for h in lint_text(txt):
                hits.append("%s: %s" % (label, h))
        if hits:
            add("TL006", "warn", where, "possible steering text, needs human review: " + "; ".join(hits))
        else:
            add("TL006", "pass", where, "")
        # TL007
        if not desc.strip():
            add("TL007", "warn", where, "description is empty")
        elif len(desc) > MAX_DESCRIPTION_SEARCH:
            add("TL007", "error", where, "description is %d characters; Claude Code truncates even search-loaded descriptions above %d" % (len(desc), MAX_DESCRIPTION_SEARCH))
        elif len(desc) > MAX_DESCRIPTION:
            add("TL007", "warn", where, "description is %d characters; Claude Code truncates upfront descriptions above %d, so front-load what matters" % (len(desc), MAX_DESCRIPTION))
        elif len(descs.get(desc, [])) > 1:
            add("TL007", "warn", where, "description is identical to that of: %s" % ", ".join(n for n in descs[desc] if n != name))
        else:
            add("TL007", "pass", where, "")
        # TL008
        if LIST_NAME_RE.match(name) and not ({p.lower() for p in props} & PAGING_PROPS):
            add("TL008", "info", where, "list-like tool with no limit/cursor/page parameter; unbounded results risk the result-size limit")
        else:
            add("TL008", "pass", where, "")
        # TL009
        if t.get("outputSchema"):
            add("TL009", "info", where, "declares outputSchema; not called here. structuredContent must conform to it and a text copy should be present in content")
        else:
            add("TL009", "pass", where, "")
        # TL011
        if "." in name:
            add("TL011", "warn", where, "name contains '.'; MCP allows it but the Messages API tool-name pattern (letters, digits, _ and -, up to 128) does not")
        else:
            add("TL011", "pass", where, "")
        # TL012
        undoc = sorted(pn for pn, ps in props.items()
                       if not (isinstance(ps, dict) and isinstance(ps.get("description"), str) and ps["description"].strip()))
        if undoc:
            add("TL012", "warn", where, "parameter(s) without a description: %s; tool search indexes them and the model fills arguments from them" % ", ".join(undoc))
        else:
            add("TL012", "pass", where, "")
        # TL013
        cyc = schema_cycle(t.get("inputSchema"))
        if cyc:
            add("TL013", "warn", where, "recursive $ref cycle (%s) in inputSchema; the Messages API rejects it with allowed_callers" % cyc)
        else:
            add("TL013", "pass", where, "")
    # server-level checks
    named = [t for t in tools if isinstance(t, dict)]
    n = len(named)
    if n > TOOLS_WARN:
        add("TL010", "warn", "server", "%d tools; selection degrades past %d and the server leans entirely on tool search. Consolidate" % (n, TOOLS_WARN))
    elif n > TOOLS_INFO:
        add("TL010", "info", "server", "%d tools (more than %d); tool search will defer them. Consider consolidating near-duplicates" % (n, TOOLS_INFO))
    else:
        add("TL010", "pass", "server", "")
    loaded = [str(t.get("name")) for t in named
              if isinstance(t.get("_meta"), dict) and t["_meta"].get(ALWAYS_LOAD_KEY) is True]
    if len(loaded) > ALWAYS_LOAD_MAX:
        add("TL015", "warn", "server", "%d tools set _meta[%r] true (limit %d); each costs context on every turn" % (len(loaded), ALWAYS_LOAD_KEY, ALWAYS_LOAD_MAX))
    elif n >= PREFIX_MIN_TOOLS:
        groups: Dict[str, int] = {}
        for t in named:
            p = re.split(r"[_.-]", str(t.get("name", "")), maxsplit=1)[0].lower()
            groups[p] = groups.get(p, 0) + 1
        if max(groups.values()) * 2 < n:
            add("TL015", "info", "server", "tool names share no common prefix (%d tools, largest group %d); prefix with the service or resource so one search matches the group"
                % (n, max(groups.values())))
        else:
            add("TL015", "pass", "server", "")
    else:
        add("TL015", "pass", "server", "")
    # TL014
    if init is not None:
        ins = init.get("instructions")
        if not isinstance(ins, str) or not ins.strip():
            add("TL014", "info", "server", "initialize returned no `instructions`; with tool search they are what tells Claude when to look for your tools")
        elif len(ins) > MAX_INSTRUCTIONS:
            add("TL014", "warn", "server", "instructions are %d characters; Claude Code truncates above %d, so front-load" % (len(ins), MAX_INSTRUCTIONS))
        else:
            add("TL014", "pass", "server", "")


def fetch_tools(ctx: Ctx, client: Client):
    """Return (tools, problem). Follows nextCursor."""
    tools: List[dict] = []
    cursor = None
    for _page in range(50):
        params = {"cursor": cursor} if cursor else None
        r, msg = client.rpc("tools/list", params)
        if r.status in (401, 403):
            return None, "HTTP %d: the server wants a token (pass --token)" % r.status
        if r.status != 200 or not isinstance(msg, dict):
            return None, "tools/list returned HTTP %d without a JSON-RPC message" % r.status
        if "error" in msg:
            return None, "tools/list JSON-RPC error: %s" % json.dumps(msg["error"])[:120]
        res = msg.get("result") or {}
        tools.extend(t for t in res.get("tools", []) if isinstance(t, dict))
        cursor = res.get("nextCursor")
        if not cursor:
            return tools, None
    return tools, None


def check_tools(ctx: Ctx):
    client = Client(ctx.url, ctx.token, ctx.timeout, ctx.opener)
    tools, problem = fetch_tools(ctx, client)
    if tools is None:
        ctx.skip("tools: %s" % problem)
        return

    def add(cid, sev, where, msg):
        if sev == "pass":
            ctx.ran(cid)
        else:
            ctx.add(cid, sev, where, msg)
    if not tools:
        ctx.skip("tools: server lists no tools")
    if client.init_result is None and not client.handshaken:
        try:
            client.handshake()      # only for TL014; skipped quietly on failure
        except ProbeError:
            pass
    check_tool_list(tools, add, client.init_result)


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def run_check(url, token=None, only=FAMILIES, lazy=False, protected_tool=None, timeout=10.0,
              opener=None, resolver=None) -> Result:
    ctx = Ctx(url, token, timeout, opener or default_opener, resolver or default_resolver,
              lazy, protected_tool)
    if "reach" in only:
        check_reach(ctx)
    if "auth" in only:
        check_auth(ctx)
    if "tools" in only:
        check_tools(ctx)
    return ctx.res


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def cmd_rules(args) -> int:
    if args.json:
        print(json.dumps([c._asdict() for c in CHECKS], indent=2))
        return 0
    for c in CHECKS:
        print("%s %s [%s]: %s" % (c.id, c.severity, c.family, c.assertion))
        print("    why: %s" % c.why)
        print("    limit: %s" % c.limit)
    return 0


def cmd_check(args, opener=None, resolver=None) -> int:
    p = urllib.parse.urlsplit(args.url)
    if p.scheme not in ("http", "https") or not p.hostname:
        print("mcpprobe: URL must be http(s)://host/path, got %r" % args.url, file=sys.stderr)
        return 2
    only = tuple(s.strip() for s in args.only.split(",") if s.strip())
    bad = [s for s in only if s not in FAMILIES]
    if bad or not only:
        print("mcpprobe: --only takes a comma list of %s" % ",".join(FAMILIES), file=sys.stderr)
        return 2
    if args.lazy and not args.protected_tool:
        print("mcpprobe: --lazy needs --protected-tool NAME", file=sys.stderr)
        return 2
    try:
        res = run_check(args.url, args.token, only, args.lazy, args.protected_tool, args.timeout,
                        opener, resolver)
        unreachable = None
    except ProbeError as e:
        unreachable = str(e)
        res = Result()
    findings = res.findings
    c = res.counts()
    if args.json:
        print(json.dumps({"url": args.url, "checks_run": res.ran, "skipped": res.skipped,
                          "unreachable": unreachable,
                          "summary": c, "findings": [f._asdict() for f in findings]}, indent=2))
    else:
        for f in findings:
            print(f.line())
        for s in res.skipped:
            print("skipped: %s" % s, file=sys.stderr)
        print("%d checks run: %d error, %d warn, %d info"
              % (len(res.ran), c["error"], c["warn"], c["info"]), file=sys.stderr)
    if unreachable:
        print("mcpprobe: target unreachable: %s" % unreachable, file=sys.stderr)
        return 2
    return 1 if c["error"] else 0


def build_parser():
    ap = argparse.ArgumentParser(prog="mcpprobe.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rules", help="list every check with its reason and limit")
    r.add_argument("--json", action="store_true")
    c = sub.add_parser("check", help="probe a remote MCP server URL",
                       description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    c.add_argument("url", help="the exact MCP endpoint URL Claude will be given")
    c.add_argument("--token", help="send Authorization: Bearer TOKEN on the reach and tools requests (never on the unauthenticated auth probe)")
    c.add_argument("--only", default=",".join(FAMILIES), help="comma list of reach,auth,tools (default all)")
    c.add_argument("--lazy", action="store_true",
                   help="lazy-auth server: probe with an unauthenticated tools/call of --protected-tool, empty arguments. "
                        "WARNING: a misconfigured server would EXECUTE that tool; use a harmless tool or one that needs arguments")
    c.add_argument("--protected-tool", metavar="NAME", help="tool name for the --lazy probe")
    c.add_argument("--json", action="store_true")
    c.add_argument("--timeout", type=float, default=10.0, help="seconds per request (default 10)")
    return ap


def main(argv=None) -> int:
    ap = build_parser()
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 0 if e.code in (0, None) else 2
    if args.cmd == "rules":
        return cmd_rules(args)
    return cmd_check(args)


if __name__ == "__main__":
    try:
        code = main()
        sys.stdout.flush()
    except BrokenPipeError:
        # The reader (`| head`) closed early; that is not an error in the check.
        # Point stdout at devnull so the interpreter's exit flush stays quiet.
        import os
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        code = 0
    sys.exit(code)
