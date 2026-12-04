#!/usr/bin/env python3
"""appcheck - assert what Claude needs from an MCP App, with the reason for each check.

An MCP App is a `ui://` HTML view plus the server metadata that links it to a tool.
This tool checks both halves.

Subcommands:
  rules [--json]                  List every check: id, severity, assertion, why, limit.
  html FILE... [--json]           Static lint of a view's HTML/CSS/JS (offline). `-` reads stdin.
  meta URL [--token T] [--json] [--timeout S] [--connector-url U]
                                  Probe a server (initialize, tools/list, resources/list,
                                  resources/read of each ui:// resource) and check the
                                  metadata; also runs the html checks on each fetched view.
  domain URL                      Print the `_meta.ui.domain` Claude expects for a connector URL.

Findings print as `ID severity where: message`; the summary line goes to stderr.
The probe only sends initialize, tools/list, resources/list and resources/read. It never
calls a tool.

Exit codes:
  0  no errors (warnings and info do not change the exit code)
  1  at least one error finding
  2  usage error, unreadable file, or the server was unreachable / refused / redirected
"""

from __future__ import annotations
import argparse
import base64
import difflib
import hashlib
import ipaddress
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

# ---------------------------------------------------------------------------
# Volatile facts. Refresh these from the Anthropic pages when they change.
# Copied 2026-12-04 from:
#   https://claude.com/docs/connectors/building/mcp-apps/design-guidelines  (style variables, CSP)
#   https://claude.com/docs/connectors/building/mcp-apps/getting-started    (ui.domain)
#   https://claude.com/docs/connectors/building/mcp-apps/embedded-sites     (frameDomains)
#   https://claude.com/docs/connectors/building/mcp-apps/entry-points       (entry points)
# ---------------------------------------------------------------------------
def _fam(prefix, names):
    return tuple(prefix + n for n in names)


_STATES = ("primary", "secondary", "tertiary", "inverse", "ghost", "info", "danger", "success", "warning", "disabled")
HOST_VARIABLES = frozenset(
    # design-guidelines "Style variables": colour
    _fam("--color-background-", _STATES)
    + _fam("--color-text-", ("primary", "secondary", "tertiary", "inverse", "ghost", "info", "danger", "success", "warning", "disabled"))
    + _fam("--color-border-", _STATES)
    + _fam("--color-ring-", ("primary", "secondary", "inverse", "info", "danger", "success", "warning"))
    # typography
    + ("--font-sans", "--font-mono")
    + _fam("--font-weight-", ("normal", "medium", "semibold", "bold"))
    + _fam("--font-text-", [s + k for s in ("xs", "sm", "md", "lg") for k in ("-size", "-line-height")])
    + _fam("--font-heading-", [s + k for s in ("xs", "sm", "md", "lg", "xl", "2xl", "3xl") for k in ("-size", "-line-height")])
    # borders and shadows
    + _fam("--border-radius-", ("xs", "sm", "md", "lg", "xl", "full"))
    + ("--border-width-regular",)
    + _fam("--shadow-", ("hairline", "sm", "md", "lg"))
)
VAR_PREFIXES = ("--color-", "--font-", "--border-", "--shadow-")
CSP_KEYS = ("connectDomains", "resourceDomains", "frameDomains", "baseUriDomains")  # Claude ignores baseUriDomains
CSP_SNAKE = {"connect_domains": "connectDomains", "resource_domains": "resourceDomains",
             "frame_domains": "frameDomains", "base_uri_domains": "baseUriDomains"}
DISPLAY_MODES = ("inline", "fullscreen", "pip")  # Claude offers inline and fullscreen
RESOURCE_MIME = "text/html;profile=mcp-app"
FONT_CSP_ORIGIN = "https://assets.claude.ai"
DOMAIN_SUFFIX = ".claudemcpcontent.com"
DOMAIN_HASH_CHARS = 32
ENTRY_TITLE_MAX = 60
ENTRY_TITLE_BANNED = ("claude", "anthropic")
# Hosts Claude refuses in frameDomains (anthropic.com, claude.ai, claude.com), and
# suffixes unrelated parties share (a wildcard over these lets anyone's site be framed).
FRAME_REFUSED_SUFFIXES = ("anthropic.com", "claude.ai", "claude.com")
SHARED_SUFFIXES = frozenset("""co.uk org.uk ac.uk com.au net.au co.jp co.nz co.za com.br com.cn co.in
github.io gitlab.io herokuapp.com vercel.app netlify.app pages.dev workers.dev web.app firebaseapp.com
azurewebsites.net cloudfront.net amazonaws.com s3.amazonaws.com blogspot.com appspot.com onrender.com
fly.dev ngrok.io trycloudflare.com""".split())
PRIVATE_SUFFIXES = (".internal", ".local", ".lan", ".localhost", ".corp", ".home", ".intranet")
HTTP_PROTOCOL_VERSION = "2025-11-25"
CLIENT_INFO = {"name": "authoring-kit-probe", "version": "1"}

# ---------------------------------------------------------------------------
# The check catalogue: id -> (severity, assertion, why, limit)
# Severity is the highest a finding of that id can carry.
# ---------------------------------------------------------------------------
RULES = [
    ("AH001", "warn", "The HTML has <meta name=\"color-scheme\" content=\"light dark\">.",
     "Without it an iframe can get an opaque white or near-black canvas backdrop behind a transparent page.",
     "Reads the markup only; the host's runtime applyDocumentTheme call is not seen."),
    ("AH002", "error", "html, body and :root declare no opaque background; --color-background-* belongs on an inner container.",
     "Every Claude frame is transparent; an opaque body hides the chat surface and breaks dark mode.",
     "Reads <style> blocks and inline style on <html>/<body>; scripts that set styles at runtime and linked CSS files are not seen."),
    ("AH003", "error", "Every --color-*/--font-*/--border-*/--shadow-* variable the page uses is a standard host-variable key (or defined by the page).",
     "A name the host does not set resolves to nothing, so the UI silently loses its theme (the spec's own --border-radius-small is not a key).",
     "Names built at runtime (string concatenation) are skipped; a name the page defines itself is trusted."),
    ("AH004", "warn", "Colour literals (#hex, rgb(), hsl()) appear only inside var(--x, fallback) or light-dark().",
     "Hard-coded colours do not follow light/dark; host tokens do.",
     "CSS in <style> and style attributes only; literals in JS strings and in custom-property definitions are not flagged."),
    ("AH005", "info", "The page does not theme through prefers-color-scheme.",
     "The host theme (hostContext.theme plus light-dark() tokens) should drive theming, not the OS setting.",
     "Cannot tell if the media query is a deliberate fallback."),
    ("AH006", "error", "connect() is called, and ontoolresult/ontoolinput/onhostcontextchanged handlers and registerTool() are set before it.",
     "The tool input and result are delivered once right after connect; a handler set later misses them.",
     "Textual order only: handlers wired inside a function that runs before connect() can be flagged wrongly or missed."),
    ("AH007", "warn", "No download links, blob:/data: downloads, window.open, target=_blank, alert/confirm/prompt/print or requestFullscreen.",
     "These do nothing in Claude's sandboxed iframe; use app.downloadFile, app.openLink and in-page UI instead.",
     "Pattern match on the source; indirect calls are not seen."),
    ("AH008", "warn", "No <select>, <dialog>, popover, nested vertical scroller or 100vh root.",
     "Inline cards auto-fit their height, clip popovers and menus, and hand vertical scrolling to the conversation.",
     "Fine in a fullscreen-only app; the check does not know the display mode."),
    ("AH009", "error", "No OpenAI-only surface: window.openai, text/html+skybridge, openai/outputTemplate, openai/widgetCSP.",
     "Claude does not provide these; the code path breaks or never runs.",
     "openai/ui entry points are not flagged (Claude reads them)."),
    ("AH010", "error", "Every availableDisplayModes literal value is inline, fullscreen or pip.",
     "An unknown value such as \"sidebar\" makes the connect handshake fail with invalid params.",
     "Only array literals are read."),
    ("AH011", "info", "A displayMode === \"fullscreen\" branch is paired with containerDimensions.",
     "Claude reports \"fullscreen\" for the side panel as well, which can be about 320px wide; lay out by container size.",
     "Cannot tell if the branch is for layout."),
    ("AH012", "warn", "A page that uses applyHostFonts or --font-sans declares https://assets.claude.ai in csp.resourceDomains.",
     "Without that origin the Anthropic Sans face never loads and --font-sans falls back silently.",
     "The html command cannot see server metadata, so it only warns; `meta` checks it fully as AM006."),
    ("AH013", "info", "A view that advertises fullscreen reads safeAreaInsets.",
     "On mobile fullscreen the nav bar and composer overlay the edges; controls under them cannot be tapped.",
     "Presence of the word only, not that the insets are applied."),
    ("AH014", "warn", "sendMessage/openLink/downloadFile/requestDisplayMode are called from an event handler, not at load or in a timer.",
     "The host refuses these without a recent user gesture, and a refusal can resolve quietly.",
     "Heuristic brace tracking: it flags top level, setTimeout/setInterval/requestAnimationFrame and load callbacks, and stays silent about named functions."),
    ("AM001", "error", "Each tool's _meta.ui.resourceUri (and the flat \"ui/resourceUri\") is a ui:// URI and the two agree.",
     "The host finds the view through that key; the SDK helper writes both and a mismatch means one host reads a stale view.",
     "Only keys on tools/list entries."),
    ("AM002", "error", "resources/read of the view returns mimeType text/html;profile=mcp-app with non-empty text or base64 blob.",
     "Any other MIME type is not rendered as an MCP App.",
     "Does not render the HTML."),
    ("AM003", "error", "_meta.ui csp/permissions/domain/prefersBorder are on the resources/read content item, not on the tool.",
     "The host reads them from the resource; on the tool they are ignored, so the CSP you thought you set is not applied.",
     "Cannot see which one a given host version prefers when both exist."),
    ("AM004", "error", "csp uses only connectDomains/resourceDomains/frameDomains; entries carry a scheme; frameDomains entries are plain https origins.",
     "Claude drops an entry it cannot read (the request then fails with a CSP error), refuses a bad frame origin, and ignores baseUriDomains and snake_case keys.",
     "The public-suffix and private-name lists are short; Claude's own list is longer."),
    ("AM005", "warn", "_meta.ui.prefersBorder is explicitly true or false.",
     "Unset, content is borderless on web and bordered on mobile, which surprises people.",
     "None."),
    ("AM006", "warn", "A view that references applyHostFonts or --font-sans lists https://assets.claude.ai in csp.resourceDomains.",
     "Otherwise the Anthropic Sans face never loads and the page silently gets sans-serif.",
     "Only the fetched HTML is scanned; fonts applied by external scripts are not seen."),
    ("AM007", "error", "A declared _meta.ui.domain equals the value computed from the connector URL.",
     "Claude validates the domain against the URL and shows an error instead of the app when it differs; a trailing slash changes the hash.",
     "Computed from the URL you probed; use --connector-url if you probe a local tunnel. Stdio servers cannot have a domain."),
    ("AM008", "error", "A tool marked as a global entry point has ui.resourceUri, a title of 60 characters or fewer without Claude/Anthropic, a name with no __ .. ._ _., model visibility, and optional inputs.",
     "Otherwise Claude lists the app but cannot open it, or shows a bad tile; the view starts with {} arguments.",
     "Organization access and connector verification are not visible in the metadata."),
    ("AM009", "warn", "No bare-specifier import of an @modelcontextprotocol package in an unbundled inline <script type=module>.",
     "A browser cannot resolve a bare specifier inside the sandbox, so the script fails before connect.",
     "Skipped when an import map is present. Also runs under the html command."),
]
RULE_INDEX = {r[0]: r for r in RULES}
HTML_IDS = [r[0] for r in RULES if r[0].startswith("AH")] + ["AM009"]
ALL_IDS = [r[0] for r in RULES]


class Finding:
    __slots__ = ("id", "severity", "where", "message")

    def __init__(self, id_, severity, where, message):
        self.id, self.severity, self.where, self.message = id_, severity, where, message

    def as_dict(self):
        return {"id": self.id, "severity": self.severity, "where": self.where, "message": self.message}

    def as_line(self):
        return f"{self.id} {self.severity} {self.where}: {self.message}"


def eprint(*a):
    print(*a, file=sys.stderr)


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------
def _blank(m):
    return re.sub(r"[^\n]", " ", m.group(0))


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def blank_js_comments(js):
    """Blank // and /* */ comments (keeping strings); same length as the input."""
    return _scan_js(js, blank_strings=False)


def mask_js(js):
    """Blank comments and the inside of string/template literals; same length."""
    return _scan_js(js, blank_strings=True)


def _scan_js(s, blank_strings):
    out = list(s)
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        nxt = s[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            j = s.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
        elif c == "/" and nxt == "*":
            j = s.find("*/", i + 2)
            j = n if j < 0 else j + 2
            for k in range(i, j):
                if s[k] != "\n":
                    out[k] = " "
            i = j
        elif c in "\"'`":
            j = i + 1
            while j < n and s[j] != c:
                if s[j] == "\\":
                    j += 1
                elif c != "`" and s[j] == "\n":
                    break
                j += 1
            if blank_strings:
                for k in range(i + 1, min(j, n)):
                    if s[k] != "\n":
                        out[k] = " "
            i = j + 1
        else:
            i += 1
    return "".join(out)


_SCRIPT_RE = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.I | re.S)
_STYLE_RE = re.compile(r"<style\b[^>]*>(.*?)</style\s*>", re.I | re.S)
_JS_TYPES = ("", "module", "text/javascript", "application/javascript", "text/babel", "text/jsx")


def _attr(attrs, name):
    m = re.search(r"(?<![\w-])" + name + r"\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", attrs, re.I)
    return None if not m else (m.group(1) or m.group(2) or m.group(3) or "")


def split_html(html):
    """Return (js_only, css_only, module_scripts, has_importmap); first two keep offsets."""
    js = [" " if c != "\n" else "\n" for c in html]
    css = list(js)
    modules, importmap = [], False
    no_comments = re.sub(r"<!--.*?-->", _blank, html, flags=re.S)
    for m in _SCRIPT_RE.finditer(no_comments):
        stype = (_attr(m.group(1), "type") or "").lower()
        if stype == "importmap":
            importmap = True
            continue
        if stype not in _JS_TYPES:
            continue
        for k in range(m.start(2), m.end(2)):
            js[k] = html[k]
        if stype == "module":
            modules.append(m.group(2))
    for m in _STYLE_RE.finditer(no_comments):
        for k in range(m.start(1), m.end(1)):
            css[k] = html[k]
    for m in re.finditer(r"(?<![\w-])style\s*=\s*\"([^\"]*)\"|(?<![\w-])style\s*=\s*'([^']*)'", no_comments, re.I):
        g = 1 if m.group(1) is not None else 2
        for k in range(m.start(g), m.end(g)):
            css[k] = html[k]
    css_text = re.sub(r"/\*.*?\*/", _blank, "".join(css), flags=re.S)
    return "".join(js), css_text, modules, importmap


# ---------------------------------------------------------------------------
# CSS helpers
# ---------------------------------------------------------------------------
ROOT_SELECTORS = {"html", "body", ":root", "html body", "html > body", "html,body"}
ROOT_LIKE = ROOT_SELECTORS | {"#root", "#app", ".app", ".root"}
_RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}")
_NAMED = {"white", "black", "red", "green", "blue", "gray", "grey", "silver", "navy", "yellow", "orange",
          "purple", "pink", "teal", "brown", "whitesmoke", "ghostwhite", "snow", "ivory", "beige"}
_HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})(?![0-9a-zA-Z_-])")
_FUNC_COLOUR_RE = re.compile(r"\b(?:rgba?|hsla?)\(")


def _balanced_end(s, start):
    """Index just after the paren that closes the one opening at s[start]."""
    depth = 0
    for i in range(start, len(s)):
        if s[i] == "(":
            depth += 1
        elif s[i] == ")":
            depth -= 1
            if depth == 0:
                return i + 1
    return len(s)


def mask_css_safe(css):
    """Blank var(...), light-dark(...) and url(...) calls (same length)."""
    out = list(css)
    for m in re.finditer(r"(?<![\w-])(?:var|light-dark|url)\(", css, re.I):
        end = _balanced_end(css, m.end() - 1)
        for k in range(m.start(), end):
            if out[k] != "\n":
                out[k] = " "
    return "".join(out)


def _hex_transparent(h):
    h = h[1:]
    return (len(h) == 8 and h[6:] == "00") or (len(h) == 4 and h[3] == "0")


def _func_transparent(value, start):
    end = _balanced_end(value, value.index("(", start))
    inner = value[value.index("(", start) + 1:end - 1]
    alpha = None
    if "/" in inner:
        alpha = inner.rsplit("/", 1)[1].strip()
    else:
        parts = [p.strip() for p in inner.split(",")]
        if len(parts) == 4:
            alpha = parts[3]
    return alpha in ("0", "0%", "0.0")


def has_opaque_colour(value):
    v = value.strip().lower()
    if v in ("transparent", "none", "inherit", "initial", "unset", "revert", "currentcolor"):
        return False
    if "--color-background-" in v:
        return True
    safe = mask_css_safe(v)
    for m in _HEX_RE.finditer(safe):
        if not _hex_transparent(m.group(0)):
            return True
    for m in _FUNC_COLOUR_RE.finditer(safe):
        if not _func_transparent(safe, m.start()):
            return True
    if re.search(r"light-dark\(", v) and (_HEX_RE.search(v) or _FUNC_COLOUR_RE.search(v)):
        return True
    return any(re.search(r"(?<![\w-])" + n + r"(?![\w-])", safe) for n in _NAMED)


def css_rules(css):
    """Yield (selectors, decls, offset_of_decls)."""
    for m in _RULE_RE.finditer(css):
        sels = [re.sub(r"\s+", " ", s.strip().lower()) for s in m.group(1).split(",")]
        yield [s for s in sels if s], m.group(2), m.start(2)


def _decl_re(prop):
    return re.compile(r"(?<![\w-])" + prop + r"\s*:\s*([^;}]*)", re.I)


# ---------------------------------------------------------------------------
# The HTML checks
# ---------------------------------------------------------------------------
_INLINE_ROOT_STYLE = re.compile(r"<(html|body)\b[^>]*?\sstyle\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", re.I)


def did_you_mean(name):
    fixes = {"--color-bg": "--color-background-primary", "--color-text": "--color-text-primary",
             "--color-border": "--color-border-primary", "--border-radius": "--border-radius-md",
             "--font-family": "--font-sans", "--font-mono-family": "--font-mono", "--shadow": "--shadow-md"}
    if name in fixes:
        return fixes[name]
    alt = name
    for a, b in (("-bg-", "-background-"), ("-small", "-sm"), ("-medium", "-md"), ("-large", "-lg"),
                 ("-xsmall", "-xs"), ("-extra-small", "-xs"), ("-xlarge", "-xl"), ("-round", "-full"),
                 ("-pill", "-full"), ("-bold", "-bold"), ("-regular", "-normal"), ("-default", "-primary")):
        alt = alt.replace(a, b)
    if alt.endswith("-bg"):
        alt = alt[:-3] + "-background-primary"
    if alt in HOST_VARIABLES:
        return alt
    close = difflib.get_close_matches(name, sorted(HOST_VARIABLES), n=1, cutoff=0.6)
    return close[0] if close else None


def lint_html(html, where, skip=()):
    """Run the AH checks and AM009 on one view; return findings."""
    out = []

    def add(id_, sev, pos, msg):
        if id_ in skip:
            return
        loc = f"{where}:{line_of(html, pos)}" if pos is not None else where
        out.append(Finding(id_, sev, loc, msg))

    js_only, css, modules, importmap = split_html(html)
    js_c = blank_js_comments(js_only)
    js_m = mask_js(js_only)
    plain = re.sub(r"<!--.*?-->", _blank, html, flags=re.S)

    # AH001
    ok = False
    for m in re.finditer(r"<meta\b[^>]*>", plain, re.I):
        tag = m.group(0)
        if (_attr(tag, "name") or "").lower() == "color-scheme":
            content = (_attr(tag, "content") or "").lower().split()
            ok = ok or ("light" in content and "dark" in content)
    if not ok:
        add("AH001", "warn", None, "no <meta name=\"color-scheme\" content=\"light dark\"> found.")

    # AH002 (and the rule list reused by AH008)
    rules = list(css_rules(css))
    for sels, decls, off in rules:
        if not any(s in ROOT_SELECTORS for s in sels):
            continue
        for prop in ("background", "background-color"):
            for dm in _decl_re(prop).finditer(decls):
                if has_opaque_colour(dm.group(1)):
                    add("AH002", "error", off + dm.start(),
                        f"`{sels[0]} {{ {prop}: {dm.group(1).strip()} }}` paints an opaque page background; keep html/body transparent "
                        "and put --color-background-* on an inner container.")
    for m in _INLINE_ROOT_STYLE.finditer(plain):
        style = m.group(2) if m.group(2) is not None else m.group(3)
        for prop in ("background", "background-color"):
            for dm in _decl_re(prop).finditer(style):
                if has_opaque_colour(dm.group(1)):
                    add("AH002", "error", m.start(),
                        f"<{m.group(1).lower()} style=\"{prop}: {dm.group(1).strip()}\"> paints an opaque page background.")

    # AH003
    defined = set(re.findall(r"(?<![\w-])(--[\w-]+)\s*:", css))
    defined |= set(re.findall(r"setProperty\(\s*[\"'](--[\w-]+)", js_only))
    seen = {}
    for m in re.finditer(r"(?<![\w-])(--(?:color|font|border|shadow)-[a-z0-9-]*[a-z0-9])", plain):
        name = m.group(1)
        end = m.end()
        if end < len(plain) and plain[end] in "-$":
            continue  # built at runtime
        if name in HOST_VARIABLES or name in defined:
            continue
        seen.setdefault(name, [m.start(), 0])[1] += 1
    for name, (pos, count) in seen.items():
        hint = did_you_mean(name)
        extra = f" Did you mean {hint}?" if hint else ""
        n = f" ({count} uses)" if count > 1 else ""
        add("AH003", "error", pos, f"`{name}` is not a standard host variable and the page does not define it{n}.{extra}")

    # AH004
    safe = mask_css_safe(css)
    safe = re.sub(r"(?<![\w-])--[\w-]+\s*:[^;}]*", _blank, safe)  # custom-property definitions
    hits = []
    for m in _HEX_RE.finditer(safe):
        if not _hex_transparent(m.group(0)):
            hits.append((m.start(), m.group(0)))
    for m in _FUNC_COLOUR_RE.finditer(safe):
        if not _func_transparent(safe, m.start()):
            hits.append((m.start(), safe[m.start():_balanced_end(safe, safe.index("(", m.start()))]))
    if hits:
        hits.sort()
        sample = ", ".join(h[1] for h in hits[:3])
        add("AH004", "warn", hits[0][0],
            f"{len(hits)} colour literal(s) outside var(--x, fallback) or light-dark(): {sample}. Use a host colour token.")

    # AH005
    m = re.search(r"prefers-color-scheme", plain)
    if m:
        add("AH005", "info", m.start(), "uses prefers-color-scheme; the host theme (hostContext.theme, light-dark() tokens) should drive theming.")

    # AH006
    cm = re.search(r"\.connect\s*\(", js_m)
    if not cm:
        add("AH006", "error", None, "no .connect( call found; the view never completes the ui/initialize handshake, so it gets no tool data.")
    else:
        pat = (r"\.(ontoolresult|ontoolinput|ontoolinputpartial|onhostcontextchanged|ontoolcancelled)\s*=(?!=)"
               r"|addEventListener\(\s*[\"'](toolresult|toolinput|toolinputpartial|hostcontextchanged|toolcancelled)[\"']")
        for m in re.finditer(pat, js_c):
            if m.start() > cm.start():
                what = (m.group(1) or m.group(2))
                add("AH006", "error", m.start(),
                    f"`{what}` is set after connect() (line {line_of(html, cm.start())}); the first tool input/result can be missed. Set handlers first.")
        for m in re.finditer(r"\.registerTool\s*\(", js_m):
            if m.start() > cm.start():
                add("AH006", "warn", m.start(), "registerTool( after connect(); register app tools before connecting.")

    # AH007
    for m in re.finditer(r"<a\b[^>]*\sdownload\b[^>]*>", plain, re.I):
        add("AH007", "warn", m.start(), "<a download> does nothing in Claude's sandbox; use app.downloadFile.")
    for m in re.finditer(r"<a\b[^>]*\shref\s*=\s*[\"']?(?:blob|data):", plain, re.I):
        add("AH007", "warn", m.start(), "blob:/data: link download does nothing in Claude's sandbox; use app.downloadFile.")
    for m in re.finditer(r"target\s*=\s*[\"']?_blank", plain, re.I):
        add("AH007", "warn", m.start(), "target=\"_blank\" does nothing in Claude's sandbox; use app.openLink.")
    for pat, msg in ((r"createObjectURL\s*\(", "createObjectURL( blob download does nothing in Claude's sandbox; use app.downloadFile."),
                     (r"(?<![\w$.])window\s*\.\s*open\s*\(", "window.open( does nothing in Claude's sandbox; use app.openLink."),
                     (r"(?<![\w$.])(?:window\s*\.\s*)?(?:alert|confirm|prompt)\s*\(", "native alert/confirm/prompt does nothing in the sandbox; render the UI in the page."),
                     (r"(?<![\w$])window\s*\.\s*print\s*\(", "window.print( does nothing in Claude's sandbox."),
                     (r"\.requestFullscreen\s*\(", ".requestFullscreen( does nothing in Claude's sandbox; use app.requestDisplayMode.")):
        for m in re.finditer(pat, js_m):
            add("AH007", "warn", m.start(), msg)

    # AH008
    for pat, msg in ((r"<select\b", "<select> menus can be clipped by the card; prefer visible controls (segmented buttons, toggles)."),
                     (r"<dialog\b", "<dialog> can clip or clash with host UI; show the content inline."),
                     (r"<[a-z][^>]*\spopover\b", "popover attribute: popovers can be clipped by the container; prefer inline controls.")):
        for m in re.finditer(pat, plain, re.I):
            add("AH008", "warn", m.start(), msg)
    for m in re.finditer(r"\.showPopover\s*\(", js_m):
        add("AH008", "warn", m.start(), "showPopover( : popovers can be clipped by the container.")
    for sels, decls, off in rules:
        hit = next((s for s in sels if s in ROOT_LIKE), None)
        if not hit:
            continue
        for dm in re.finditer(r"(?<![\w-])overflow(?:-y)?\s*:\s*(auto|scroll)\b", decls, re.I):
            add("AH008", "warn", off + dm.start(), f"`{hit}` scrolls vertically; inline cards auto-fit height and the conversation owns vertical scroll. Fine only if fullscreen-only.")
        for dm in re.finditer(r"(?<![\w-])(?:min-)?height\s*:\s*100[dsl]?vh\b", decls, re.I):
            add("AH008", "warn", off + dm.start(), f"`{hit}` uses 100vh; an inline view has no viewport height, so the card collapses or clips.")

    # AH009
    for pat in (r"window\s*\.\s*openai\b", r"text/html\+skybridge", r"openai/outputTemplate", r"openai/widgetCSP"):
        for m in re.finditer(pat, plain):
            add("AH009", "error", m.start(), f"`{m.group(0)}` is an OpenAI-only surface Claude does not provide.")

    # AH010
    modes_text = ""
    for m in re.finditer(r"availableDisplayModes\s*[:=]\s*\[([^\]]*)\]", js_c):
        modes_text += m.group(1)
        for v in re.findall(r"[\"']([^\"']*)[\"']", m.group(1)):
            if v not in DISPLAY_MODES:
                add("AH010", "error", m.start(), f"availableDisplayModes contains \"{v}\"; allowed values are {', '.join(DISPLAY_MODES)}. connect() fails with invalid params.")

    # AH011
    fm = re.search(r"displayMode\s*[!=]==?\s*[\"']fullscreen[\"']", js_c)
    if fm and "containerDimensions" not in js_only:
        add("AH011", "info", fm.start(), "displayMode \"fullscreen\" is used without containerDimensions; Claude reports \"fullscreen\" for the side panel too (about 320px minimum). Lay out by container size.")

    # AH012
    fm = re.search(r"applyHostFonts|--font-sans", plain)
    if fm:
        add("AH012", "warn", fm.start(), "uses host fonts; make sure csp.resourceDomains includes https://assets.claude.ai (heuristic: server metadata not visible here; `meta` checks it as AM006).")

    # AH013
    fs_adv = re.search(r"[\"']fullscreen[\"']", modes_text) or re.search(r"requestDisplayMode\s*\(\s*\{[^}]*[\"']fullscreen[\"']", js_c)
    if fs_adv and "safeAreaInsets" not in js_only:
        add("AH013", "info", None, "fullscreen is advertised or requested but safeAreaInsets is never read; mobile nav and composer can cover controls.")

    # AH014
    for pos, name, why in _gesture_misuse(js_c, js_m):
        add("AH014", "warn", pos, f"`{name}` is called {why}; the host needs a user gesture (heuristic).")

    # AM009
    if not importmap:
        for src in modules:
            for m in re.finditer(r"(?:\bfrom\s*|\bimport\s*\(?\s*)[\"'](@modelcontextprotocol/[^\"']+)[\"']", src):
                add("AM009", "warn", html.find(src) if src else None,
                    f"bare import of `{m.group(1)}` in an unbundled <script type=module> will not resolve in the sandbox; bundle it into the HTML or use a URL import and list its origin in csp.resourceDomains.")
    return out


_EVENTS = r"(?:click|dblclick|pointer\w*|mouse\w*|key\w*|submit|touch\w*|change|input)"
_FN_TAIL = r"(?:function\s*[\w$]*\s*\([^()]*\)|\([^()]*\)\s*=>|[\w$]+\s*=>)\s*$"


def _classify(header):
    """Kind of the function whose body/expression follows `header`: event|timer|load|fn|None."""
    h = header.rstrip()
    h = re.sub(r"\(\s*$", "", re.sub(r"(?:await|return)\s*$", "", h)).rstrip() if h.endswith("=>") else h
    m = re.search(_FN_TAIL, h)
    if not m:
        return None
    prefix = h[:m.start()]
    prefix = re.sub(r"async\s*$", "", prefix).rstrip()
    if re.search(r"(?:setTimeout|setInterval|requestAnimationFrame|queueMicrotask)\s*\(\s*$", prefix):
        return "timer"
    if re.search(r"addEventListener\(\s*[\"'](?:load|DOMContentLoaded)[\"']\s*,\s*$", prefix) or re.search(r"\bon(?:load|DOMContentLoaded)\s*=\s*$", prefix, re.I):
        return "load"
    if re.search(r"addEventListener\(\s*[\"']" + _EVENTS + r"[\"']\s*,\s*$", prefix, re.I) or re.search(r"\bon" + _EVENTS + r"\s*=\s*\{?\s*$", prefix, re.I):
        return "event"
    return "fn"


def _gesture_misuse(js_c, js_m):
    """Calls of gesture-gated host APIs found at top level or in timer/load callbacks."""
    found = []
    for m in re.finditer(r"((?:[\w$]+\??\.)+)(sendMessage|openLink|downloadFile|requestDisplayMode)\s*\(", js_m):
        pos = m.start()
        stack = []
        for i in range(pos):
            c = js_m[i]
            if c == "{":
                stack.append(_classify(js_c[max(0, i - 200):i]))
            elif c == "}" and stack:
                stack.pop()
        bound = max(js_m.rfind(ch, 0, pos) for ch in ";{}")
        stmt = js_c[bound + 1:pos]
        inline = _classify(stmt) if "=>" in stmt else None
        frames = stack + ([inline] if inline else [])
        verdict = None
        fns = [k for k in frames if k]
        if not fns:
            verdict = "at top level"
        else:
            for k in reversed(fns):
                if k == "event":
                    break
                if k == "timer":
                    verdict = "inside a timer callback"
                    break
                if k == "load":
                    verdict = "inside a load callback"
                    break
        if verdict:
            found.append((m.start(2), m.group(2), verdict))
    return found


# ---------------------------------------------------------------------------
# Domain
# ---------------------------------------------------------------------------
def compute_domain(url):
    """The `_meta.ui.domain` Claude expects: sha256(exact URL)[:32] + .claudemcpcontent.com."""
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:DOMAIN_HASH_CHARS] + DOMAIN_SUFFIX


# ---------------------------------------------------------------------------
# MCP transport
# ---------------------------------------------------------------------------
class ProbeError(Exception):
    """The server was unreachable, refused us, or redirected (exit 2)."""


class HttpStatus(ProbeError):
    def __init__(self, status, body=""):
        super().__init__(f"HTTP {status}: {body[:200]}")
        self.status, self.body = status, body


class RpcError(Exception):
    def __init__(self, code, message):
        super().__init__(f"JSON-RPC error {code}: {message}")
        self.code, self.message = code, message


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def default_opener(url, headers, body, timeout):
    """POST body to url; returns (status, headers, bytes). Redirects are not followed."""
    host = urllib.parse.urlsplit(url).hostname or ""
    handlers = [_NoRedirect]
    if host in ("localhost", "127.0.0.1", "::1"):
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        r = opener.open(req, timeout=timeout)
        return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise ProbeError(f"cannot reach {url}: {getattr(e, 'reason', e)}")


def parse_response(content_type, body, want_id):
    text = body.decode("utf-8", "replace").strip()
    if not text:
        return None
    msgs = []
    if "text/event-stream" in (content_type or "").lower() or text.startswith(("event:", "data:", ":")):
        for block in re.split(r"\r?\n\r?\n", text):
            data = "\n".join(l[5:].lstrip() for l in block.splitlines() if l.startswith("data:"))
            if data.strip():
                try:
                    msgs.append(json.loads(data))
                except ValueError:
                    pass
    else:
        try:
            parsed = json.loads(text)
        except ValueError:
            raise ProbeError(f"response is neither JSON nor an event stream: {text[:100]!r}")
        msgs = parsed if isinstance(parsed, list) else [parsed]
    for msg in msgs:
        if isinstance(msg, dict) and msg.get("id") == want_id and ("result" in msg or "error" in msg):
            return msg
    return None


class McpClient:
    def __init__(self, url, token=None, timeout=10.0, opener=default_opener):
        self.url, self.token, self.timeout, self.opener = url, token, timeout, opener
        self.session = None
        self._id = 0

    def _headers(self):
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        if self.session:
            h["Mcp-Session-Id"] = self.session
            h["MCP-Protocol-Version"] = HTTP_PROTOCOL_VERSION
        return h

    def _post(self, payload):
        status, headers, body = self.opener(self.url, self._headers(), json.dumps(payload).encode(), self.timeout)
        low = {k.lower(): v for k, v in headers.items()}
        if 300 <= status < 400:
            raise ProbeError(f"{self.url} redirected (HTTP {status} to {low.get('location', '?')}); redirects are not followed. Probe the final URL.")
        if status in (401, 403):
            raise ProbeError(f"HTTP {status} from {self.url}: the server wants credentials; pass --token.")
        if status >= 400:
            raise HttpStatus(status, body.decode("utf-8", "replace"))
        if "mcp-session-id" in low:
            self.session = low["mcp-session-id"]
        return low.get("content-type", ""), body

    def request(self, method, params=None):
        self._id += 1
        payload = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            payload["params"] = params
        ctype, body = self._post(payload)
        msg = parse_response(ctype, body, self._id)
        if msg is None:
            raise ProbeError(f"no JSON-RPC response to {method}")
        if "error" in msg:
            err = msg["error"] or {}
            raise RpcError(err.get("code"), err.get("message", ""))
        return msg.get("result")

    def handshake(self):
        self.session = None
        self.request("initialize", {"protocolVersion": HTTP_PROTOCOL_VERSION, "capabilities": {}, "clientInfo": CLIENT_INFO})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call(self, method, params=None):
        """Request, doing the initialize handshake once if the server says it needs one."""
        try:
            return self.request(method, params)
        except (HttpStatus, RpcError) as e:
            text = str(e).lower()
            status = getattr(e, "status", None)
            if self.session is None and (status in (400, 404) or "session" in text or "initializ" in text):
                self.handshake()
                return self.request(method, params)
            raise

    def paged(self, method, key):
        items, cursor = [], None
        for _ in range(20):
            res = self.call(method, {"cursor": cursor} if cursor else {}) or {}
            items.extend(res.get(key) or [])
            cursor = res.get("nextCursor")
            if not cursor:
                break
        return items


# ---------------------------------------------------------------------------
# The metadata checks
# ---------------------------------------------------------------------------
def _ui(meta):
    ui = meta.get("ui") if isinstance(meta, dict) else None
    return ui if isinstance(ui, dict) else {}


def tool_resource_uri(tool):
    meta = tool.get("_meta") if isinstance(tool.get("_meta"), dict) else {}
    return _ui(meta).get("resourceUri"), meta.get("ui/resourceUri")


def check_tools(tools):
    out = []
    for tool in tools:
        name = tool.get("name", "?")
        where = f"tool {name}"
        meta = tool.get("_meta") if isinstance(tool.get("_meta"), dict) else {}
        nested, flat = tool_resource_uri(tool)
        if nested is not None or flat is not None:
            for label, val in (("_meta.ui.resourceUri", nested), ("_meta[\"ui/resourceUri\"]", flat)):
                if val is not None and not (isinstance(val, str) and val.startswith("ui://")):
                    out.append(Finding("AM001", "error", where, f"{label} is {val!r}; it must be a ui:// URI."))
            if nested is not None and flat is not None and nested != flat:
                out.append(Finding("AM001", "warn", where, f"_meta.ui.resourceUri ({nested}) and _meta[\"ui/resourceUri\"] ({flat}) disagree; hosts that read the other key get the wrong view."))
            elif nested is None:
                out.append(Finding("AM001", "warn", where, "only the legacy flat _meta[\"ui/resourceUri\"] is set; add _meta.ui.resourceUri."))
        ui = _ui(meta)
        for key in ("csp", "permissions", "domain", "prefersBorder"):
            if key in ui:
                out.append(Finding("AM003", "error", where, f"_meta.ui.{key} is on the tool; it belongs on the resources/read content item and is ignored here."))
        out.extend(check_entry_point(tool, where))
    return out


def check_entry_point(tool, where):
    out = []
    meta = tool.get("_meta") if isinstance(tool.get("_meta"), dict) else {}
    oai = meta.get("openai/ui")
    entries = oai.get("entrypoints") if isinstance(oai, dict) else None
    if not (isinstance(entries, list) and any(isinstance(e, dict) and e.get("type") == "global" for e in entries)):
        return out
    name = tool.get("name", "")
    if not isinstance(_ui(meta).get("resourceUri"), str):
        out.append(Finding("AM008", "error", where, "global entry point has no _meta.ui.resourceUri; Claude cannot open a view for it."))
    title = tool.get("title")
    if not title:
        out.append(Finding("AM008", "warn", where, "global entry point has no title; Claude shows it with the connector name."))
    else:
        if len(title) > ENTRY_TITLE_MAX:
            out.append(Finding("AM008", "warn", where, f"title is {len(title)} characters; use {ENTRY_TITLE_MAX} or fewer."))
        low = title.lower()
        for word in ENTRY_TITLE_BANNED:
            if word in low:
                out.append(Finding("AM008", "warn", where, f"title contains \"{word}\"; leave Claude's and Anthropic's names out."))
    for seq in ("__", "..", "._", "_."):
        if seq in name:
            out.append(Finding("AM008", "error", where, f"name contains \"{seq}\"; Claude lists the app but people cannot open it from the entry point."))
    vis = _ui(meta).get("visibility")
    if vis is not None and not (isinstance(vis, list) and "model" in vis):
        out.append(Finding("AM008", "warn", where, "_meta.ui.visibility is set without \"model\"; Claude cannot call the tool, so no entry point."))
    schema = tool.get("inputSchema")
    req = schema.get("required") if isinstance(schema, dict) else None
    if req:
        out.append(Finding("AM008", "info", where, f"required input(s) {', '.join(map(str, req))}: an entry-point view starts with {{}} arguments; make every input optional."))
    return out


def _host_of(entry):
    return urllib.parse.urlsplit(entry)


def check_csp(csp, where):
    out = []
    if not isinstance(csp, dict):
        return [Finding("AM004", "error", where, f"csp must be an object, got {type(csp).__name__}.")]
    for key, val in csp.items():
        if key in CSP_SNAKE:
            out.append(Finding("AM004", "error", where, f"csp key `{key}` is OpenAI-style snake_case; Claude reads `{CSP_SNAKE[key]}`."))
            continue
        if key not in CSP_KEYS:
            out.append(Finding("AM004", "error", where, f"csp key `{key}` is not one of connectDomains, resourceDomains, frameDomains."))
            continue
        if key == "baseUriDomains":
            out.append(Finding("AM004", "warn", where, "baseUriDomains is ignored by Claude; the base URI stays on the app's own origin."))
            continue
        if not isinstance(val, list) or not all(isinstance(v, str) for v in val):
            out.append(Finding("AM004", "error", where, f"csp.{key} must be a list of strings."))
            continue
        for entry in val:
            if not re.match(r"^[a-z][a-z0-9+.-]*://", entry, re.I):
                out.append(Finding("AM004", "error", where, f"csp.{key} entry `{entry}` has no scheme; start it with https:// or wss://. Claude drops it and requests to it fail."))
                continue
            if key == "frameDomains":
                out.extend(_check_frame_entry(entry, where))
    return out


def _check_frame_entry(entry, where):
    out = []

    def bad(msg):
        out.append(Finding("AM004", "error", where, f"frameDomains entry `{entry}` {msg}"))

    parts = _host_of(entry)
    if parts.scheme.lower() != "https":
        bad("must be an https origin.")
        return out
    if (parts.path not in ("",)) or parts.query or parts.fragment:
        bad("has a path, query or trailing slash; write the bare origin. Claude treats other forms as undeclared.")
    host = (parts.hostname or "").lower()
    wild = host.startswith("*.")
    base = host[2:] if wild else host
    try:
        ipaddress.ip_address(base)
        bad("is an IP address; Claude refuses those.")
        return out
    except ValueError:
        pass
    if "." not in base or base.endswith(PRIVATE_SUFFIXES) or base == "localhost":
        bad("is a private-network name; Claude refuses those.")
    if base == "claudemcpcontent.com" or (wild and base.endswith("claudemcpcontent.com")):
        bad("is a wildcard over claudemcpcontent.com; other connectors' apps could then frame your site. List the exact sandbox host.")
    elif any(base == s or base.endswith("." + s) for s in FRAME_REFUSED_SUFFIXES):
        bad("is an Anthropic domain; Claude refuses those.")
    if wild and (base in SHARED_SUFFIXES or base.count(".") == 0):
        bad("is a wildcard over a suffix unrelated parties share; Claude refuses it.")
    return out


def check_view(uri, item, url_for_domain):
    """AM002-AM007 and the html checks for one resources/read content item."""
    out = []
    where = uri
    mime = item.get("mimeType")
    if mime != RESOURCE_MIME:
        out.append(Finding("AM002", "error", where, f"mimeType is {mime!r}; it must be exactly {RESOURCE_MIME}."))
    html = None
    if isinstance(item.get("text"), str) and item["text"].strip():
        html = item["text"]
    elif isinstance(item.get("blob"), str) and item["blob"].strip():
        try:
            html = base64.b64decode(item["blob"], validate=False).decode("utf-8", "replace")
        except (ValueError, TypeError):
            out.append(Finding("AM002", "error", where, "blob is not valid base64."))
    if html is None or not html.strip():
        if not any(f.id == "AM002" and "base64" in f.message for f in out):
            out.append(Finding("AM002", "error", where, "content item has no non-empty text or blob."))
        html = ""
    meta = item.get("_meta") if isinstance(item.get("_meta"), dict) else {}
    ui = _ui(meta)
    csp = ui.get("csp")
    if "csp" in ui:
        out.extend(check_csp(csp, where))
    pb = ui.get("prefersBorder")
    if not isinstance(pb, bool):
        state = "not set" if "prefersBorder" not in ui else f"{pb!r}"
        out.append(Finding("AM005", "warn", where, f"_meta.ui.prefersBorder is {state}; set it to true or false (unset: borderless on web, bordered on mobile)."))
    if html and re.search(r"applyHostFonts|--font-sans", html):
        domains = csp.get("resourceDomains") if isinstance(csp, dict) else None
        listed = [d.rstrip("/") for d in domains if isinstance(d, str)] if isinstance(domains, list) else []
        if FONT_CSP_ORIGIN not in listed:
            out.append(Finding("AM006", "warn", where, f"the view uses host fonts but csp.resourceDomains lacks {FONT_CSP_ORIGIN}; Anthropic Sans will not load."))
    declared = ui.get("domain")
    if declared is not None:
        expected = compute_domain(url_for_domain)
        if declared != expected:
            local = (urllib.parse.urlsplit(url_for_domain).hostname or "") in ("localhost", "127.0.0.1", "::1")
            note = " (probing a local URL: hash the public connector URL with --connector-url; local stdio servers cannot use ui.domain)" if local else " (the hash is of the exact URL string; a trailing slash changes it)"
            out.append(Finding("AM007", "error", where, f"_meta.ui.domain is {declared!r}; expected {expected} for {url_for_domain}{note}."))
    if html:
        out.extend(lint_html(html, where, skip=("AH012",)))
    return out, html


def probe(client, connector_url=None):
    """Run the metadata checks against a live server. Returns findings."""
    tools = client.paged("tools/list", "tools")
    out = check_tools(tools)
    uris = []
    for t in tools:
        nested, flat = tool_resource_uri(t)
        for u in (nested, flat):
            if isinstance(u, str) and u.startswith("ui://") and u not in uris:
                uris.append(u)
    try:
        for r in client.paged("resources/list", "resources"):
            u = r.get("uri")
            if isinstance(u, str) and u.startswith("ui://") and u not in uris:
                uris.append(u)
    except (RpcError, HttpStatus):
        pass  # resources/list is optional
    fullscreen_by_uri = {}
    for uri in uris:
        try:
            res = client.call("resources/read", {"uri": uri}) or {}
        except RpcError as e:
            out.append(Finding("AM002", "error", uri, f"resources/read failed: {e}"))
            continue
        contents = [c for c in (res.get("contents") or []) if isinstance(c, dict)]
        item = next((c for c in contents if c.get("uri") == uri), contents[0] if contents else None)
        if item is None:
            out.append(Finding("AM002", "error", uri, "resources/read returned no contents."))
            continue
        found, html = check_view(uri, item, connector_url or client.url)
        out.extend(found)
        fullscreen_by_uri[uri] = bool(html and re.search(r"[\"']fullscreen[\"']", html))
    for t in tools:
        nested, _ = tool_resource_uri(t)
        oai = (t.get("_meta") or {}).get("openai/ui") if isinstance(t.get("_meta"), dict) else None
        entries = oai.get("entrypoints") if isinstance(oai, dict) else None
        is_entry = isinstance(entries, list) and any(isinstance(e, dict) and e.get("type") == "global" for e in entries)
        if is_entry and nested in fullscreen_by_uri and not fullscreen_by_uri[nested]:
            out.append(Finding("AM008", "info", f"tool {t.get('name', '?')}", "the view never mentions fullscreen; on the web an entry-point view that does not support fullscreen opens inside the conversation."))
    return out


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def summarise(findings):
    counts = {"error": 0, "warn": 0, "info": 0}
    for f in findings:
        counts[f.severity] += 1
    return counts


def report(findings, checks_run, as_json):
    counts = summarise(findings)
    if as_json:
        print(json.dumps({"checks_run": checks_run, "summary": counts, "findings": [f.as_dict() for f in findings]}, indent=2))
    else:
        for f in findings:
            print(f.as_line())
        eprint(f"{checks_run} checks run: {counts['error']} error, {counts['warn']} warn, {counts['info']} info")
    return 1 if counts["error"] else 0


def cmd_rules(args):
    if args.json:
        print(json.dumps([{"id": i, "severity": s, "assertion": a, "why": w, "limit": l} for i, s, a, w, l in RULES], indent=2))
        return 0
    for i, s, a, w, l in RULES:
        print(f"{i}  {s:<5}  {a}")
        print(f"       why: {w}")
        print(f"       limit: {l}")
    return 0


def cmd_html(args):
    findings = []
    for path in args.files:
        try:
            if path == "-":
                text = sys.stdin.read()
            else:
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
        except (OSError, UnicodeDecodeError) as e:
            eprint(f"appcheck: error: cannot read {path}: {e}")
            return 2
        findings.extend(lint_html(text, "<stdin>" if path == "-" else path))
    return report(findings, len(HTML_IDS) * len(args.files), args.json)


def cmd_meta(args):
    if not re.match(r"^https?://", args.url, re.I):
        eprint("appcheck: error: meta needs an http(s) URL (stdio servers cannot be probed here)")
        return 2
    client = McpClient(args.url, token=args.token, timeout=args.timeout, opener=args._opener)
    try:
        findings = probe(client, connector_url=args.connector_url)
    except ProbeError as e:
        eprint(f"appcheck: error: {e}")
        return 2
    except RpcError as e:
        eprint(f"appcheck: error: {e}")
        return 2
    return report(findings, len(ALL_IDS), args.json)


def cmd_domain(args):
    if not re.match(r"^https?://", args.url, re.I):
        eprint("appcheck: error: domain needs the connector's http(s) URL; stdio servers have no ui.domain")
        return 2
    print(compute_domain(args.url))
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="appcheck", description="Assert what Claude needs from an MCP App.")
    sub = p.add_subparsers(dest="cmd")
    r = sub.add_parser("rules", help="list every check")
    r.add_argument("--json", action="store_true")
    h = sub.add_parser("html", help="lint view HTML files")
    h.add_argument("files", nargs="+")
    h.add_argument("--json", action="store_true")
    m = sub.add_parser("meta", help="probe a server's tools and ui:// resources")
    m.add_argument("url")
    m.add_argument("--token")
    m.add_argument("--json", action="store_true")
    m.add_argument("--timeout", type=float, default=10.0)
    m.add_argument("--connector-url", help="URL to hash for the ui.domain check, when you probe a tunnel or local URL")
    d = sub.add_parser("domain", help="print the ui.domain Claude expects for a connector URL")
    d.add_argument("url")
    return p


def main(argv=None, opener=default_opener):
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as e:
        return 0 if e.code in (0, None) else 2
    if not args.cmd:
        parser.print_usage(sys.stderr)
        return 2
    args._opener = opener
    return {"rules": cmd_rules, "html": cmd_html, "meta": cmd_meta, "domain": cmd_domain}[args.cmd](args)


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
