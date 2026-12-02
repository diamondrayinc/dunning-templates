#!/usr/bin/env python3
"""Checks for Dunning Templates: crawl + headers + SEO + JSON-LD + CSP-safety + banned-term/secret scan +
official-source, BuckFix funnel and Decline Decoder reachability + disclaimers. Browser test of the generator: tests/gen_check.py.
Usage: python3 tests/check.py [base_url] [--prod https://<project>.pages.dev]
Default base http://127.0.0.1:8798 (npx wrangler pages dev dist --port 8798, which applies _headers)."""
import glob, json, os, re, sys, urllib.request, urllib.error
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from content import BUCKFIX, DECODER, IND_ORDER
BOT_BLOCKED_HOSTS = set()  # none needed for this build; every official source answered 200 to normal requests

args = [a for a in sys.argv[1:] if not a.startswith("--")]
BASE = (args[0] if args else "http://127.0.0.1:8798").rstrip("/")
PROD = os.environ.get("SITE_BASE", "https://dunning-templates.pages.dev").rstrip("/")
DIST = os.path.join(os.path.dirname(__file__), "..", "dist")
fails, notes = [], []
def fail(m): fails.append(m)

def get(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": "Mozilla/5.0 (dunning-templates linkcheck; support@liteflow.app)"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, dict((k.lower(), v) for k, v in r.headers.items()), (r.read() if method == "GET" else b"")
    except urllib.error.HTTPError as ex:
        return ex.code, dict((k.lower(), v) for k, v in ex.headers.items()), b""

class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.links = []; s.scripts = []; s.meta = {}; s.canon = None; s.title = ""; s._t = False; s._ld = False; s.ld = []; s.styleattr = 0; s.handlers = 0; s.h1 = 0; s.forms = 0
    def handle_starttag(s, tag, a):
        a = dict(a)
        if "style" in a: s.styleattr += 1
        if any(k.startswith("on") for k in a): s.handlers += 1
        if tag == "form": s.forms += 1
        if tag == "a" and a.get("href"): s.links.append(a["href"])
        if tag == "link" and a.get("href"):
            s.links.append(a["href"])
            if a.get("rel") == "canonical": s.canon = a["href"]
        if tag == "script":
            if a.get("type") == "application/ld+json": s._ld = True
            elif a.get("src"): s.links.append(a["src"])
            else: s.scripts.append("inline")
        if tag == "img" and a.get("src"): s.links.append(a["src"])
        if tag == "meta": s.meta[a.get("property") or a.get("name")] = a.get("content")
        if tag == "title": s._t = True
        if tag == "h1": s.h1 += 1
    def handle_endtag(s, tag):
        if tag == "title": s._t = False
        if tag == "script": s._ld = False
    def handle_data(s, d):
        if s._t: s.title += d
        if s._ld: s.ld.append(d)

REQ_HEADERS = {"content-security-policy": "frame-ancestors 'none'", "strict-transport-security": "max-age=31536000; includeSubDomains",
               "x-content-type-options": "nosniff", "referrer-policy": "strict-origin-when-cross-origin", "permissions-policy": "camera=()",
               "x-frame-options": "DENY", "cross-origin-opener-policy": "same-origin"}

# 1. sitemap + robots
st, h, body = get(BASE + "/sitemap.xml")
locs = re.findall(r"<loc>([^<]+)</loc>", body.decode())
if st != 200 or not locs: fail("sitemap missing")
if any(not l.startswith(PROD + "/") for l in locs): fail("sitemap has URLs outside " + PROD)
st, h, rb = get(BASE + "/robots.txt"); rb = rb.decode()
if [l for l in rb.splitlines() if l.lower().startswith("disallow") and l.strip() != "Disallow:"]: fail("robots has a Disallow (should list no private paths)")
if f"Sitemap: {PROD}/sitemap.xml" not in rb: fail("robots sitemap line")

pages = [l.replace(PROD, BASE) for l in locs]
seen, ext, titles, checked = set(), set(), {}, 0
queue = list(pages)
while queue:
    u = queue.pop(0)
    if u in seen: continue
    seen.add(u)
    st, h, b = get(u)
    checked += 1
    if st != 200: fail(f"{st} {u}"); continue
    for k, must in REQ_HEADERS.items():
        if must not in h.get(k, ""): fail(f"header {k} missing/weak on {u}")
    if "x-powered-by" in h: fail(f"x-powered-by on {u}")
    if "set-cookie" in h: fail(f"cookie set on {u}")
    ctype = h.get("content-type", "")
    if u.endswith(".pdf"):
        if "pdf" not in ctype or not b.startswith(b"%PDF"): fail(f"bad pdf {u} {ctype}")
        continue
    if "text/html" not in ctype: continue
    p = P(); p.feed(b.decode("utf-8"))
    path = urlparse(u).path
    if p.scripts: fail(f"inline script on {path}")
    if p.styleattr: fail(f"style attr on {path}")
    if p.handlers: fail(f"inline handler on {path}")
    if p.forms: fail(f"<form> on {path}")
    if p.h1 != 1: fail(f"h1 count {p.h1} on {path}")
    for m in ("description", "og:title", "og:description", "og:image", "og:url", "twitter:card"):
        if not p.meta.get(m): fail(f"missing meta {m} on {path}")
    if p.meta.get("og:image") != PROD + "/og/og-default.png": fail(f"og:image base on {path}")
    if p.canon != PROD + path: fail(f"canonical {p.canon} on {path}")
    if not (20 <= len(p.title) <= 65): notes.append(f"title length {len(p.title)} on {path}: {p.title}")
    if p.title in titles: fail(f"duplicate title {p.title}: {path} & {titles[p.title]}")
    titles[p.title] = path
    if len(p.meta.get("description", "")) > 170: notes.append(f"description {len(p.meta['description'])} chars on {path}")
    for blk in p.ld:
        try: json.loads(blk)
        except Exception as ex: fail(f"bad JSON-LD on {path}: {ex}")
    if path != "/" and not any('"BreadcrumbList"' in x for x in p.ld): fail(f"no breadcrumb LD on {path}")
    for l in p.links:
        if l.startswith(("mailto:", "#", "data:")): continue
        full = urljoin(u, l)
        if full.startswith(PROD): full = full.replace(PROD, BASE)
        if full.startswith(BASE):
            full = full.split("#")[0]
            if full not in seen: queue.append(full)
        else:
            ext.add(full)

for a in ("/og/og-default.png", "/favicon.svg", "/assets/style.css", "/assets/gen.js", "/assets/templates-data.js", "/llms.txt", "/downloads/dunning-swipe-file.pdf") + tuple(f"/downloads/{s}-templates.txt" for s in IND_ORDER):
    st, h, b = get(BASE + a)
    if st != 200: fail(f"{st} {a}")

# 2. external links: official sources + the Local Rules funnel must answer 200 (bot-blocking boards noted)
ext_ok = {}
def get_ext(x):
    last = None
    for _ in range(3):
        try: return get(x)[0]
        except Exception as ex: last = ex
    return f"error {last}"
for x in sorted({u.split("#")[0] for u in ext}):
    st = get_ext(x); ext_ok[x] = st
    if st != 200:
        if st in (403, 429, 500) and urlparse(x).hostname in BOT_BLOCKED_HOSTS: notes.append(f"external {st} (board blocks scripts; read via fetcher on check date) {x}")
        else: fail(f"external {st} {x}")
for must in (BUCKFIX + "/", BUCKFIX + "/signup", BUCKFIX + "/terms", DECODER + "/", DECODER + "/failed-payment-calculator/"):
    if get_ext(must) != 200: fail(f"funnel/cross-link not 200: {must}")
if any("buckfix" in x and "liteflow.app" not in x for x in ext): fail("BuckFix linked on a host other than buckfix.liteflow.app")
if any("rules.liteflow.app" in x for x in ext): fail("links to rules.liteflow.app (no public DNS)")

# 3. 404s and exposed files
for pth in ("/nope-does-not-exist/", "/.git/HEAD", "/.git/config", "/package.json", "/package-lock.json", "/.env", "/.env.local", "/.dev.vars", "/wrangler.toml",
            "/src/build.py", "/src/content.py", "/tests/check.py", "/src/render.py", "/research/notes.md", "/REPORT.md", "/marketing/", "/marketing/social-drafts.md", "/assets/gen.js.map", "/node_modules/"):
    st, h, b = get(BASE + pth)
    if st != 404: fail(f"{pth} returned {st}")
st, h, b = get(BASE + "/404.html")
if "noindex" not in h.get("x-robots-tag", ""): fail("no X-Robots-Tag noindex on /404.html")

# 4. static scans of dist
bad_words = [r"sk_live_", r"sk_test_", r"whsec_", r"sb_secret_", r"service_role", r"eyJhbGci", r"rules\.liteflow\.app",
             r"google-analytics", r"gtag\(", r"document\.cookie", r"localstorage", r"sessionstorage", r"innerhtml", r"fetch\(", r"xmlhttprequest", r"sourcemappingurl",
             r"guarantee[sd]? (you|your|recovery|results)", r"guaranteed", r"recover(s|y|ed)? (up to |over |about )?\d+ ?%", r"\d+ ?% (of )?(failed|recover|open rate)", r"open rate of", r"stripe (partner|verified|approved|certified)", r"official stripe", r"endorsed by stripe", r"lawyer-approved", r"cancel-reasons", r"cancel[- ]reasons? (pack|add-on)", r"<img[^>]+stripe"]
for root, _, files in os.walk(DIST):
    for f in files:
        fp = os.path.join(root, f)
        if f.endswith((".png",)): continue
        try: t = open(fp, encoding="utf-8").read().lower()
        except UnicodeDecodeError: t = open(fp, "rb").read().decode("latin-1").lower()
        for w in bad_words:
            if re.search(w, t): fail(f"banned term /{w}/ in {os.path.relpath(fp, DIST)}")
        if f.endswith(".map"): fail(f"source map shipped: {f}")

# 5. disclaimers + funnel + honesty copy
for fp in glob.glob(os.path.join(DIST, "**", "*.html"), recursive=True):
    t = open(fp, encoding="utf-8").read(); rel = os.path.relpath(fp, DIST)
    if "Diamond Ray Inc" not in t: fail(f"no operator on {rel}")
    if "support@liteflow.app" not in t: fail(f"no contact on {rel}")
    if "Not affiliated with, endorsed by or sponsored by Stripe" not in t: fail(f"no Stripe affiliation disclaimer in {rel}")
    if "not legal advice" not in t.lower(): fail(f"no not-legal-advice line in {rel}")
    if "buckfix.liteflow.app" in t and "not an affiliate link" not in t: fail(f"BuckFix link without own-product disclosure in {rel}")
    if "decline-decoder.pages.dev" in t and "Diamond Ray Inc" not in t: fail(f"Decline Decoder link without disclosure in {rel}")
    if rel not in ("404.html", "privacy/index.html", "terms/index.html", "how-we-write/index.html") and "buckfix.liteflow.app" not in t: fail(f"no BuckFix funnel on {rel}")
    if 'type="email"' in t: fail(f"email input on {rel}")
    if "data-gen" in t and ("/assets/gen.js" not in t or "/assets/templates-data.js" not in t): fail(f"generator without scripts on {rel}")
for s in IND_ORDER:
    rel = f"templates/{s}/index.html"; t = open(os.path.join(DIST, rel), encoding="utf-8").read()
    if '"FAQPage"' not in t or '"HowTo"' not in t: fail(f"no FAQ/HowTo LD on {rel}")
    if t.count('class="src"') < 2: fail(f"too few cited facts on {rel}")
    if "Facts checked against the linked official sources on" not in t: fail(f"no checked date on {rel}")
    if 'id="generator"' not in t or f'value="{s}" selected' not in t: fail(f"generator not preset on {rel}")
    if f"/downloads/{s}-templates.txt" not in t: fail(f"no txt link on {rel}")
    if "decline-decoder.pages.dev" not in t: fail(f"no Decline Decoder cross-link on {rel}")
    for need in ("{{physical_address}}", "{{unsubscribe_link}}", "promotional email from", "EMAIL 4 OF 4", "CANCEL SURVEY"):
        if need not in t: fail(f"template missing {need} on {rel}")
for s in IND_ORDER:
    tx = open(os.path.join(DIST, "downloads", f"{s}-templates.txt"), encoding="utf-8").read()
    if "{{physical_address}}" not in tx or "{{unsubscribe_link}}" not in tx or "not legal advice" not in tx.lower(): fail(f"txt download incomplete: {s}")
pv = open(os.path.join(DIST, "privacy", "index.html"), encoding="utf-8").read()
for w in ("No cookies", "COPPA", "California Consumer Privacy Act", "under 13"):
    if w not in pv: fail(f"privacy page missing {w}")
tm = open(os.path.join(DIST, "terms", "index.html"), encoding="utf-8").read()
for w in ("no reliance", "Accuracy", "Acceptable use", "not legal"):
    if w not in tm: fail(f"terms page missing {w}")
if "not an affiliate link" not in open(os.path.join(DIST, "disclosure", "index.html")).read(): fail("disclosure page wording")
cs = open(os.path.join(DIST, "can-spam-dunning-emails", "index.html"), encoding="utf-8").read()
for w in ("physical postal address", "10 business days", "primary purpose", "CASL"):
    if w not in cs: fail(f"CAN-SPAM page missing {w}")
hd = open(os.path.join(DIST, "_headers")).read()
if "https://:version." not in hd or "X-Robots-Tag: noindex" not in hd: fail("_headers missing preview noindex")
if os.path.isdir(os.path.join(DIST, "functions")) or os.path.exists(os.path.join(DIST, "_worker.js")): fail("Functions/worker present; site must be static")

print(f"checked {checked} internal URLs ({len(pages)} in sitemap), {len(ext)} external links")
for x, s in ext_ok.items(): print(f"  ext {s} {x}")
for n in notes: print("  note:", n)
if fails:
    print(f"FAIL ({len(fails)})"); [print("  -", f) for f in fails]; sys.exit(1)
print("PASS")
