#!/usr/bin/env python3
"""Browser check for the generator: the JS output must equal the Python build output (src/render.py) for every industry and
for a non-default option set; no console errors; no requests to other hosts; the copy button copies the text.
Usage: python3 tests/gen_check.py [base_url]  (default http://127.0.0.1:8798)"""
import os, sys
from urllib.parse import urlparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import render as R
from content import IND_ORDER
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8798").rstrip("/")
host = urlparse(BASE).netloc
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = b.new_context(permissions=["clipboard-read", "clipboard-write"])
    pg = ctx.new_page()
    errs, foreign = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda ex: errs.append(str(ex)))
    pg.on("request", lambda r: foreign.append(r.url) if urlparse(r.url).netloc != host else None)
    def got(): return pg.eval_on_selector_all("#g-out pre.tpl", "els => els.map(e => e.textContent)")
    for s in IND_ORDER:
        pg.goto(f"{BASE}/templates/{s}/"); pg.wait_for_selector("#g-out button.copy")
        want = [x["text"] for x in R.blocks(s, R.DEFAULTS)]
        if got() != want: fails.append(f"JS != build output on /templates/{s}/")
    pg.goto(f"{BASE}/generator/"); pg.wait_for_selector("#g-out button.copy")
    o = dict(R.DEFAULTS, tone="direct", end="pause", window=28, discount=True, winback=False, pause=False, biz="Acme Fitness")
    pg.select_option("#g-industry", "gyms"); pg.select_option("#g-tone", "direct"); pg.select_option("#g-end", "pause"); pg.select_option("#g-window", "28")
    pg.check("#g-discount"); pg.uncheck("#g-winback"); pg.uncheck("#g-pause"); pg.fill("#g-biz", "Acme Fitness")
    want = [x["text"] for x in R.blocks("gyms", o)]
    g = got()
    if g != want: fails.append("JS != build output for custom options")
    if any("{{business_name}}" in t for t in g): fails.append("business name not filled")
    if any("[[" in t for t in g): fails.append("unfilled [[token]] in output")
    pg.click("#g-out section[data-block='e1'] button.copy")
    clip = pg.evaluate("navigator.clipboard.readText()")
    if clip != want[1]: fails.append("copy button did not copy email 1")
    if errs: fails.append(f"console errors: {errs[:3]}")
    if foreign: fails.append(f"requests to other hosts: {foreign[:3]}")
    b.close()
print("gen_check:", "PASS" if not fails else "FAIL"); [print("  -", f) for f in fails]
sys.exit(1 if fails else 0)
