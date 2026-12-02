#!/usr/bin/env python3
"""Build the site, then render the free swipe-file PDF and the OG image with Playwright + system Chrome.
Output: ../dist/downloads/dunning-swipe-file.pdf, ../dist/og/og-default.png."""
import os, tempfile, html as H
import build, render as R
from content import *

DIST = os.path.abspath(build.DIST); TMP = tempfile.mkdtemp(prefix="dt-")
e = H.escape
CSS = """@page{size:Letter;margin:0.6in 0.6in 0.7in}body{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1b2230;font-size:10.5pt;line-height:1.42}
h1{font-size:19pt;color:#23304a;margin:0 0 4px}h2{font-size:12.5pt;color:#23304a;margin:14px 0 4px;border-bottom:1.5px solid #2d5bb9;padding-bottom:2px}
.sub{color:#5a6272;margin:0 0 8px}.note{background:#eef1f7;border-left:4px solid #2d5bb9;padding:6px 10px;font-size:9pt}
pre{white-space:pre-wrap;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:8.6pt;background:#f6f7fa;border:1px solid #d6dae3;padding:8px 10px;border-radius:6px;break-inside:avoid-page}
ul{margin:4px 0;padding-left:16px}li{margin:3px 0}.src{color:#5a6272;font-size:8pt;word-break:break-all}
.box li{list-style:none;margin:5px 0}.box li::before{content:'\\2610';margin-right:8px;color:#2d5bb9;font-size:12pt}.box{padding-left:0}.foot{margin-top:12px;font-size:8pt;color:#5a6272}"""

def swipe_html():
    bl = R.blocks("other-subscriptions", R.DEFAULTS)
    pres = "".join(f"<h2>{e(b['title'])}</h2><pre>{e(b['text'])}</pre>" for b in bl)
    canspam = "".join(f"<li>{e(t)}<div class='src'>{e(SRC[i[0]][0])}, {e(SRC[i[0]][2])}: {e(SRC[i[0]][1])}</div></li>" for t, i in FACT_CANSPAM[:6])
    return f"""<h1>{e(build.HOOK)}</h1>
<p class="sub">Dunning swipe file: a 4-email failed-payment sequence, a cancel survey, a cancellation confirmation and an optional win-back email &middot; {CHECKED_TXT}</p>
<p class="note"><strong>Not legal advice.</strong> {e(DISCLAIMER)} {e(NO_STATS)}</p>
<h2>Before you send</h2><ul class="box">
<li>Replace every {{{{merge_field}}}} with your email tool's merge tags or real values.</li>
<li>Line up the send days with your payment retry schedule.</li>
<li>Turn off duplicate failed-payment emails from your billing tool, or skip these.</li>
<li>Put your real postal address in every footer. Add a working unsubscribe link to the win-back email.</li>
<li>Delete anything in "what you'd lose" that isn't true for your business.</li>
<li>Have a lawyer review the final emails and cancel flow.</li></ul>
<h2>What the FTC's CAN-SPAM guide says</h2><ul>{canspam}</ul>
{pres}
<p>Versions for gyms, studios, car washes, SaaS, newsletters and more, plus a generator: {e(build.BASE)}/templates/</p>
<p class="foot">Free from {build.SITE} ({e(build.BASE)}), run by {OPERATOR}, {EMAIL}. Original templates &copy; {OPERATOR}; you may copy and edit them for your own business emails. {e(AFFIL)}</p>"""

def main():
    from playwright.sync_api import sync_playwright
    os.makedirs(os.path.join(DIST, "og"), exist_ok=True); os.makedirs(os.path.join(DIST, "downloads"), exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        f = os.path.join(TMP, "swipe.html")
        open(f, "w", encoding="utf-8").write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Dunning swipe file</title><style>{CSS}</style></head><body>{swipe_html()}</body></html>')
        pg = b.new_page(); pg.goto("file://" + f); pg.emulate_media(media="print")
        pg.pdf(path=os.path.join(DIST, "downloads", "dunning-swipe-file.pdf"), format="Letter", print_background=True, prefer_css_page_size=True); pg.close()
        f = os.path.join(TMP, "og.html")
        open(f, "w").write("""<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;width:1200px;height:630px}body{background:#23304a;display:flex;align-items:center;justify-content:center;font-family:system-ui,sans-serif}
.c{width:1120px;height:550px;background:#f6f7fa;border-radius:28px;border:10px solid #f2c14e;box-sizing:border-box;padding:56px;display:flex;flex-direction:column;justify-content:center}
.k{color:#2d5bb9;font-size:30px;margin:0 0 18px;font-weight:600}.t{font-size:66px;color:#23304a;font-weight:800;margin:0 0 20px;line-height:1.1}.s{font-size:30px;color:#1b2230;margin:0 0 28px}.g{color:#5a6272;font-size:24px;letter-spacing:2px}</style></head>
<body><div class="c"><p class="k">failed payments &middot; cancel surveys &middot; copy-paste</p><p class="t">The 4-email sequence that wins back failed cards</p><p class="s">Free dunning templates for gyms, car washes, SaaS, newsletters and more</p><p class="g">DUNNING TEMPLATES &middot; FREE &middot; RUNS IN YOUR BROWSER</p></div></body></html>""")
        pg = b.new_page(viewport={"width": 1200, "height": 630}); pg.goto("file://" + f); pg.screenshot(path=os.path.join(DIST, "og", "og-default.png")); pg.close()
        b.close()
    print("pdf + og ok:", sorted(os.listdir(os.path.join(DIST, "downloads"))))

if __name__ == "__main__":
    build.main(); main()
