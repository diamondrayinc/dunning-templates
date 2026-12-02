#!/usr/bin/env python3
"""Static site builder for Dunning Templates (traffic build #7). Output: ../dist. No Functions, no env vars at runtime."""
import json, os, shutil, html as H
from content import *
import render as R

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "..", "dist")
BASE = os.environ.get("SITE_BASE", "https://dunning-templates.pages.dev").rstrip("/")
SITE = "Dunning Templates"
UPDATED, UPDATED_TXT = CHECKED, CHECKED_TXT
e = H.escape
PAGES = []
ORG = {"@type": "Organization", "name": OPERATOR, "email": EMAIL, "url": BASE + "/"}
HOOK = "The 4-email sequence that wins back failed cards"
DEFAULT_IND = "other-subscriptions"

def write(path, content):
    fp = os.path.join(DIST, path.lstrip("/"))
    if path.endswith("/"): fp = os.path.join(fp, "index.html")
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, "w", encoding="utf-8").write(content)

def ld(o): return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False).replace("</", "<\\/") + "</script>"
def crumbs_ld(c):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + p} for i, (n, p) in enumerate(c)]}
def faq_ld(qas):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qas]}
def article_ld(path, title, desc, cites=()):
    o = {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc, "mainEntityOfPage": BASE + path,
         "datePublished": UPDATED, "dateModified": UPDATED, "author": ORG, "publisher": ORG, "image": BASE + "/og/og-default.png", "inLanguage": "en-US"}
    if cites: o["citation"] = sorted(set(cites))
    return o
def howto_ld(name, desc, steps, path):
    return {"@context": "https://schema.org", "@type": "HowTo", "name": name, "description": desc, "url": BASE + path, "inLanguage": "en-US",
            "estimatedCost": {"@type": "MonetaryAmount", "currency": "USD", "value": "0"},
            "step": [{"@type": "HowToStep", "position": i + 1, "name": n, "text": t} for i, (n, t) in enumerate(steps)]}
def app_ld(path, name, desc):
    return {"@context": "https://schema.org", "@type": "WebApplication", "name": name, "description": desc, "url": BASE + path,
            "applicationCategory": "BusinessApplication", "operatingSystem": "Any (runs in the browser)", "browserRequirements": "Requires JavaScript",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "publisher": ORG}

def faq_html(qas): return "<h2>Questions</h2>" + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in qas)
def honest(): return f'<p class="note"><strong>Not legal advice.</strong> {e(DISCLAIMER)}</p>'
def checked(): return f'<p class="small">Facts checked against the linked official sources on {UPDATED_TXT}. Laws and Stripe\'s products change; follow the links for the current version.</p>'
def cite(ids):
    return '<span class="src">Source: ' + "; ".join(f'<a href="{e(SRC[i][1])}" rel="noopener">{e(SRC[i][0])}</a> ({e(SRC[i][2])})' for i in ids) + "</span>"
def facts(lst): return '<ul class="facts">' + "".join(f"<li>{e(t)} {cite(ids)}</li>" for t, ids in lst) + "</ul>"

def bf_box():
    return f"""<aside class="shop" aria-label="BuckFix"><h2>Rather not send these by hand?</h2>
<p><strong>BuckFix</strong> watches for failed subscription invoices on a Stripe account, emails your customer a card-update link branded as you, and retries after Stripe's own Smart Retries have had a chance to work. You pay 10&ndash;15% only when the customer used that BuckFix link and the invoice was then paid within 30 days. A free 90-day scan shows your recent failed-invoice volume. Estimates are illustrative, not a guarantee of results.</p>
<p>The ladder: free templates here &rarr; BuckFix sends and tracks the sequence for you.</p>
<div class="btns"><a class="btn" href="{BUCKFIX}/signup" rel="noopener">Try the free BuckFix scan</a><a class="btn ghost" href="{BUCKFIX}/#pricing" rel="noopener">How BuckFix pricing works</a></div>
<p class="small">BuckFix is run by {OPERATOR}, the same company that runs {SITE}. It's our own product, not an affiliate link. See our <a href="/disclosure/">disclosure</a> and the <a href="{BUCKFIX}/terms" rel="noopener">BuckFix terms</a>.</p></aside>"""
def bf_light():
    return f"""<aside class="shop" aria-label="BuckFix"><p><strong>Want the sequence sent for you?</strong> <a href="{BUCKFIX}/" rel="noopener">BuckFix</a> emails a branded card-update link after a failed Stripe invoice and charges only on recoveries that came through that link. Run by {OPERATOR}, which also runs {SITE}; our own product, not an affiliate link.</p></aside>"""
def decoder_box():
    links = ", ".join(f'<a href="{DECODER}/decline-codes/{p}/" rel="noopener"><code>{c}</code></a>' for c, p in DECODER_CODES)
    return f"""<p class="note">Why did the card fail? The decline code changes what email 2 should say. Look it up on <a href="{DECODER}/" rel="noopener">Decline Decoder</a>, our free sister site (also run by {OPERATOR}): {links}. It also has a <a href="{DECODER}/failed-payment-calculator/" rel="noopener">failed-payment calculator</a>.</p>"""

DESC_TAILS = [" Free, copy-paste, runs in your browser.", " Free and copy-paste.", " Free."]
def pad_desc(desc, path):
    if path == "/404.html" or len(desc) >= 120: return desc
    for tail in DESC_TAILS:
        if len(desc) + len(tail) <= 160: return desc + tail
    return desc

def page(path, title, desc, body, crumbs=None, schema=None, priority="0.6", scripts=(), ogtype="article"):
    desc = pad_desc(desc, path)
    crumbs = crumbs or [("Home", "/")]
    PAGES.append((path, priority))
    url = BASE + path
    blocks = ([crumbs_ld(crumbs)] if len(crumbs) > 1 else []) + (schema or [])
    ch = ""
    if len(crumbs) > 1:
        ch = '<nav class="crumbs" aria-label="Breadcrumb">' + " &rsaquo; ".join(
            (f'<a href="{p}">{e(n)}</a>' if i < len(crumbs) - 1 else e(n)) for i, (n, p) in enumerate(crumbs)) + "</nav>"
    sc = "".join(f'<script src="{s}" defer></script>' for s in scripts)
    full = title if (SITE in title or len(title) + len(SITE) + 3 > 65) else f"{title} | {SITE}"
    og = BASE + "/og/og-default.png"
    write(path, f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:site_name" content="{SITE}">
<meta property="og:type" content="{ogtype}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(title)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{og}">
<meta name="theme-color" content="#23304a">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css">
{"".join(ld(b) for b in blocks)}
{sc}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site"><div class="wrap">
<a class="brand" href="/">Dunning <span>Templates</span></a>
<nav class="top" aria-label="Main"><a href="/generator/">Generator</a><a href="/templates/">By industry</a><a href="/failed-payment-email-sequence/">4-email sequence</a><a href="/cancel-survey-questions/">Cancel survey</a><a href="/can-spam-dunning-emails/">CAN-SPAM</a></nav>
</div></header>
<main id="main"><div class="wrap">
{ch}
{body}
</div></main>
<footer class="site"><div class="wrap">
<p><a href="/about/">About</a><a href="/privacy/">Privacy</a><a href="/terms/">Terms</a><a href="/disclosure/">Disclosure</a><a href="/how-we-write/">How we write these</a><a href="mailto:{EMAIL}">{EMAIL}</a></p>
<p>&copy; 2026 {OPERATOR}. {SITE} is run by {OPERATOR}. {e(AFFIL)} General information, not legal advice; see our <a href="/terms/">terms</a>. No cookies, no tracking.</p>
</div></footer>
</body>
</html>
""")

# ------------------------------------------------------------------ generator
def gen_widget(slug):
    o = R.DEFAULTS
    ind_opts = "".join(f'<option value="{s}"{" selected" if s == slug else ""}>{e(INDUSTRIES[s]["name"])}</option>' for s in IND_ORDER)
    tone_opts = "".join(f'<option value="{k}"{" selected" if k == o["tone"] else ""}>{e(v["label"])}</option>' for k, v in TONES.items())
    end_opts = "".join(f'<option value="{k}"{" selected" if k == o["end"] else ""}>{e(v["label"])}</option>' for k, v in ENDS.items())
    win_opts = "".join(f'<option value="{w}"{" selected" if w == o["window"] else ""}>{w} days</option>' for w in WINDOWS)
    def cb(i, label, on): return f'<label class="cb"><input type="checkbox" id="g-{i}"{" checked" if on else ""}> {e(label)}</label>'
    pre = "".join(f'<section class="block" data-block="{b["id"]}"><div class="blockhead"><h3>{e(b["title"])}</h3></div><pre class="tpl">{e(b["text"])}</pre></section>'
                  for b in R.blocks(slug, o))
    return f"""<section class="gen" id="generator" data-gen aria-labelledby="gen-h">
<h2 id="gen-h">Template generator</h2>
<p class="small">Pick your options and copy the text. Everything is generated in your browser; nothing you type is sent anywhere or saved. Merge fields like <code>{{{{first_name}}}}</code> stay in the text for your email tool to fill.</p>
<div class="genopts">
<div><label for="g-industry">Business type</label><select id="g-industry">{ind_opts}</select></div>
<div><label for="g-biz">Business name (optional)</label><input type="text" id="g-biz" maxlength="60" autocomplete="off" placeholder="e.g. Northside Fitness"></div>
<div><label for="g-tone">Tone</label><select id="g-tone">{tone_opts}</select></div>
<div><label for="g-window">Retry window (last email on this day)</label><select id="g-window">{win_opts}</select></div>
<div><label for="g-end">When retries run out</label><select id="g-end">{end_opts}</select></div>
<div><span class="lbl">Cancel-survey offers you actually have</span>{cb("pause", "Pause", o["pause"])}{cb("downgrade", "Cheaper plan", o["downgrade"])}{cb("discount", "Discount", o["discount"])}</div>
<div><span class="lbl">Extras</span>{cb("winback", "Include a win-back email (marketing)", o["winback"])}</div>
</div>
<div class="btns"><button type="button" class="btn" id="g-copyall">Copy everything</button></div>
<div id="g-out" aria-live="polite">{pre}</div>
<p class="small">Edit anything that doesn't match how your business works, especially the \u201cwhat you'd lose\u201d list and any offer. {e(NO_STATS)}</p>
</section>"""
GEN_SCRIPTS = ("/assets/templates-data.js", "/assets/gen.js")

def seq_table(w=14):
    d = R.days(w)
    rows = [("1", "Day 0", "The payment failed. Here's the link to fix it.", "Transactional"),
            ("2", f"Day {d[1]}", "Still failing. Here are the usual fixes.", "Transactional"),
            ("3", f"Day {d[2]}", "What changes, and on what date, if it isn't fixed.", "Transactional"),
            ("4", f"Day {d[3]}", "Final notice on the last retry. Then stop.", "Transactional"),
            ("+", "2\u20134 weeks later", "Optional win-back with an unsubscribe link.", "Marketing")]
    return ('<div class="tablewrap"><table><thead><tr><th>Email</th><th>When (14-day window)</th><th>What it says</th><th>Type</th></tr></thead><tbody>' +
            "".join(f"<tr><td>{a}</td><td>{b}</td><td>{e(c)}</td><td>{t}</td></tr>" for a, b, c, t in rows) + "</tbody></table></div>")

# ------------------------------------------------------------------ pages
def build_home():
    cards = "".join(f'<a class="card" href="/templates/{s}/"><h3>{e(INDUSTRIES[s]["name"])}</h3><p>{e(INDUSTRIES[s]["title"])} templates</p></a>' for s in IND_ORDER)
    body = f"""<h1>{HOOK}</h1>
<p class="lede">Free, copy-paste failed-payment emails and a cancel-reason survey for subscription businesses. Pick your business type, copy the text, and paste it into Stripe automations or any email or billing tool.</p>
<p class="hook">Four short emails across your retry window, each written to get one thing done: an updated card. Plus a cancel survey that maps to Stripe's built-in cancellation reasons, and the CAN-SPAM placeholders already in place.</p>
<div class="btns"><a class="btn" href="/generator/">Open the generator</a><a class="btn ghost" href="/templates/">Templates by industry</a></div>
<h2>Pick your business type</h2><div class="grid">{cards}</div>
<h2>The sequence at a glance</h2>{seq_table()}
<p>Timed to finish with your payment retries. Stripe says its Smart Retries default for new accounts is up to 8 retries within 2 weeks. {cite(["stripe_retries"])}</p>
<p>{e(NO_STATS)}</p>
{decoder_box()}
{bf_box()}
{faq_html(GENERAL_FAQ)}
{honest()}"""
    page("/", "Free Dunning Email Templates: The 4-Email Sequence", "Free failed-payment (dunning) email templates and cancel-survey questions for gyms, car washes, SaaS, newsletters and more. Copy-paste, generated in your browser.",
         body, None, [{"@context": "https://schema.org", "@type": "WebSite", "name": SITE, "url": BASE + "/", "publisher": ORG, "inLanguage": "en-US"},
                      {**ORG, "@context": "https://schema.org"}, faq_ld(GENERAL_FAQ)], priority="1.0", ogtype="website")

def build_generator():
    body = f"""<h1>Dunning email and cancel survey generator</h1>
<p class="lede">Choose a business type and a few settings, then copy a cancel-reason survey and a 4-email failed-payment sequence. Free, no sign-up, and nothing leaves your browser.</p>
{gen_widget(DEFAULT_IND)}
<h2>How to use the text</h2><ol class="steps">
<li>Replace each <code>{{{{merge_field}}}}</code> with your email tool's merge tags, or with real values.</li>
<li>Line the send days up with your payment retry schedule, so the last email goes out with the last retry.</li>
<li>If Stripe already sends its own failed-payment emails for you, turn those off or skip these, so customers don't get two of each.</li>
<li>Put your real postal address in the footer. The win-back email is marketing, so it needs a working unsubscribe link too.</li></ol>
<p>Want industry-specific notes? See <a href="/templates/">templates by industry</a>.</p>
{decoder_box()}{bf_box()}{honest()}"""
    desc = "Free generator for failed-payment (dunning) emails and a cancel-reason survey. Pick a business type and tone, copy the text. Runs only in your browser."
    page("/generator/", "Dunning Email and Cancel Survey Generator", desc, body, [("Home", "/"), ("Generator", "/generator/")],
         [app_ld("/generator/", "Dunning email and cancel survey generator", desc)], priority="0.9", scripts=GEN_SCRIPTS, ogtype="website")

def build_templates_index():
    rows = "".join(f'<tr><td><a href="/templates/{s}/">{e(INDUSTRIES[s]["name"])}</a></td><td>{e(INDUSTRIES[s]["customer"])}</td><td>{e(INDUSTRIES[s]["plan"])}</td><td>{len(INDUSTRIES[s]["reasons"]) + 1}</td></tr>' for s in IND_ORDER)
    body = f"""<h1>Dunning email templates by industry</h1>
<p class="lede">Each page has a 4-email failed-payment sequence, a cancel-reason survey with that industry's real reasons, a cancellation confirmation email and an optional win-back email. All free to copy.</p>
<div class="tablewrap"><table><thead><tr><th>Business type</th><th>Customer</th><th>Plan</th><th>Survey answers</th></tr></thead><tbody>{rows}</tbody></table></div>
{bf_light()}{honest()}"""
    page("/templates/", "Dunning Email Templates by Industry", "Failed-payment email sequences and cancel surveys for gyms, studios, car washes, SaaS, newsletters, courses, boxes, coworking and more.",
         body, [("Home", "/"), ("By industry", "/templates/")],
         [{"@context": "https://schema.org", "@type": "ItemList", "name": "Dunning email templates by industry", "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/templates/{s}/", "name": INDUSTRIES[s]["name"]} for i, s in enumerate(IND_ORDER)]}], priority="0.8", ogtype="website")

def build_industry(slug):
    ind = INDUSTRIES[slug]
    t = ind["title"]
    h1 = f"{t} failed-payment emails and cancel survey"
    others = "".join(f'<li><a href="/templates/{s}/">{e(INDUSTRIES[s]["name"])}</a></li>' for s in IND_ORDER if s != slug)
    qas = ind["faq"] + GENERAL_FAQ[:3]
    steps = [("Pick your options", f"Choose {ind['name']}, your tone, retry window and the offers you actually have."),
             ("Copy the cancel survey", "Add it to your cancel flow as one optional screen."),
             ("Copy the four emails", "Paste them into your email tool or billing automation and line up the send days with your retries."),
             ("Replace the placeholders", "Swap merge fields for your tool's tags and add your real postal address.")]
    body = f"""<h1>{e(h1)}</h1>
<p class="lede">{e(ind['lede'])}</p>
<p class="hook">{HOOK}: written for a {e(ind['customer'])}'s {e(ind['plan'])}, ready to copy.</p>
{gen_widget(slug)}
<p><a href="/downloads/{slug}-templates.txt">Download these templates as a plain-text file</a> (default settings).</p>
<h2>Notes for {e(ind['name'].lower())}</h2><ul>{"".join(f"<li>{e(x)}</li>" for x in ind['tips'])}</ul>
<h2>Before you send</h2><ul>
<li>Keep the four payment emails about the payment only. If you add promotions, the FTC may treat the email as commercial. {cite(["ftc_canspam"])}</li>
<li>Commercial email, like the optional win-back, needs a valid physical postal address and a clear way to opt out, honored within 10 business days. {cite(["ftc_canspam"])}</li>
<li>If you use the Stripe customer portal's built-in cancellation reasons, the survey above shows the closest of Stripe's eight reasons for each answer. {cite(["stripe_cancel"])}</li></ul>
{decoder_box()}
{bf_box()}
{faq_html(qas)}
<h2>Other business types</h2><ul class="links">{others}</ul>
{checked()}{honest()}"""
    path = f"/templates/{slug}/"
    desc = f"Free {t.lower()} dunning emails: a 4-email failed-payment sequence plus a cancel-reason survey, ready to paste into Stripe or any email tool."
    ptitle = f"{t} Dunning Emails and Cancel Survey"
    if len(ptitle) > 60: ptitle = f"{t} Dunning Emails"
    page(path, ptitle, desc, body, [("Home", "/"), ("By industry", "/templates/"), (ind["name"], path)],
         [article_ld(path, h1, desc, [SRC["ftc_canspam"][1], SRC["stripe_cancel"][1]]), howto_ld(f"Set up {t.lower()} failed-payment emails", desc, steps, path), faq_ld(qas)],
         priority="0.8", scripts=GEN_SCRIPTS)

def build_sequence():
    qas = [("How many dunning emails should I send?", "We suggest four across your retry window, then stop, plus an optional win-back later. Keep each one short. If your own results show a different number works better for your customers, use that."),
           ("Should every email include the update link?", "Yes. One clear link in every email, as early as possible."),
           ("What if the decline is a hard decline?", "Stripe won't retry hard declines such as a lost or stolen card until the customer adds a new payment method, so the emails are the only way back. Say plainly that a new card is needed.")]
    body = f"""<h1>{HOOK}</h1>
<p class="lede">A failed card is often an accident: an expired card, a replaced card, a bank being careful. The job of a dunning sequence is to make the fix obvious and fast, then stop.</p>
{seq_table()}
<h2>What each email does</h2><ol class="steps">
<li><strong>Day 0: the facts and the link.</strong> Say what failed, for how much, and where to fix it. No threats. The plan is still active.</li>
<li><strong>A few days later: the usual fixes.</strong> New card, a bank block, or another way to pay. Add a line that fits your business.</li>
<li><strong>Past halfway: the consequence and the date.</strong> What stops, and when. List only what's really true for your business.</li>
<li><strong>Last retry: final notice.</strong> One last link and a graceful way out. Then stop emailing about this payment.</li></ol>
<p>The win-back email is optional and different: it's marketing, so CAN-SPAM's requirements apply. See <a href="/can-spam-dunning-emails/">CAN-SPAM for dunning emails</a>.</p>
<h2>Line the emails up with your retries</h2>{facts(FACT_STRIPE_RETRY)}
<p>Our generator lets you pick a 7, 14, 21 or 28-day window and spaces the emails across it.</p>
{decoder_box()}
<div class="btns"><a class="btn" href="/generator/">Generate your sequence</a></div>
{bf_box()}{faq_html(qas)}{checked()}{honest()}"""
    desc = "A plain, 4-email failed-payment (dunning) sequence timed to your payment retries, with what each email should say. Free templates by industry."
    page("/failed-payment-email-sequence/", "The 4-Email Failed-Payment Sequence", desc, body, [("Home", "/"), ("4-email sequence", "/failed-payment-email-sequence/")],
         [article_ld("/failed-payment-email-sequence/", HOOK, desc, [SRC[i][1] for i in ("stripe_retries", "stripe_emails", "stripe_recovery")]), faq_ld(qas)], priority="0.9")

def build_survey():
    rows = "".join(f"<tr><td>{e(r)}</td><td>{e(x)}</td></tr>" for r, x in [
        (PORTAL_REASONS[0], "Price, budget, \u201ccosts more than I want to spend\u201d"), (PORTAL_REASONS[1], "A missing feature"),
        (PORTAL_REASONS[2], "Switched to a competitor or a cheaper option"), (PORTAL_REASONS[3], "Not using it enough, finished, project ended"),
        (PORTAL_REASONS[4], "Staff, support, billing help"), (PORTAL_REASONS[5], "Hard to use, hard to book, long lines"),
        (PORTAL_REASONS[6], "Results, cleanliness, content, bugs"), (PORTAL_REASONS[7], "Moving, health, changed vehicle, anything else")])
    qas = [("Should a cancel survey be required?", "No. Make every question optional and keep the cancel button visible. A survey that blocks cancellation frustrates customers, and cancellation rules in some places may restrict it; check the rules that apply to you."),
           ("How many questions should it have?", "One main question with a short list of reasons, plus an optional free-text box. Ask more by email later if you need to."),
           ("Should every answer get an offer?", "No. Only offer what fits the reason and what you actually sell, and show at most one offer before letting the customer finish.")]
    body = f"""<h1>Cancel survey questions that map to Stripe's reasons</h1>
<p class="lede">A good cancel survey is one optional screen: a short list of reasons in your customers' own words, an optional comment box, and at most one offer that fits the answer.</p>
<h2>What Stripe's customer portal can do</h2>{facts(FACT_STRIPE_CANCEL)}
<h2>Stripe's eight reasons and what they usually mean</h2>
<p>Our industry surveys use specific answers (\u201cI sold the car on my plan\u201d) and show the closest Stripe reason for each, so you can compare results either way.</p>
<div class="tablewrap"><table><thead><tr><th>Stripe portal reason</th><th>Industry answers we map to it</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="small">Reason wording from Stripe's documentation. {cite(["stripe_cancel"])}</p>
<h2>Rules we follow in every survey</h2><ul>
<li>Every question is optional.</li><li>The cancel button stays visible on the same screen.</li>
<li>At most one offer per answer, and only offers you tick as available in the generator.</li>
<li>No questions that ask for medical or other sensitive details.</li></ul>
<div class="btns"><a class="btn" href="/generator/">Generate a survey for your business</a></div>
{bf_light()}{faq_html(qas)}{checked()}{honest()}"""
    desc = "Cancel-reason survey questions by industry, mapped to the eight cancellation reasons in Stripe's customer portal. Optional, one screen, one offer at most."
    page("/cancel-survey-questions/", "Cancel Survey Questions Mapped to Stripe Reasons", desc, body, [("Home", "/"), ("Cancel survey", "/cancel-survey-questions/")],
         [article_ld("/cancel-survey-questions/", "Cancel survey questions that map to Stripe's reasons", desc, [SRC["stripe_portal"][1], SRC["stripe_cancel"][1]]), faq_ld(qas)], priority="0.8")

def build_canspam():
    qas = [("Do failed-payment emails need an unsubscribe link?", "A message that only deals with an existing subscription's payment is generally transactional or relationship content, which the FTC says is exempt from most of CAN-SPAM. Adding promotions can change that. A win-back email to a former customer is marketing and needs an opt-out."),
           ("Do I need my postal address in a transactional email?", "CAN-SPAM's postal address rule is for commercial email. We include an address placeholder in every template anyway, because it costs nothing and keeps you covered if an email drifts into promotion."),
           ("Does this cover customers outside the US?", "No. Other countries have their own rules, such as Canada's CASL. Check the law where your customers are.")]
    body = f"""<h1>CAN-SPAM for dunning and win-back emails</h1>
<p class="lede">Failed-payment emails and win-back emails look alike but are treated differently. Here's what the FTC says, and how our templates handle it.</p>
<h2>What the FTC says</h2>{facts(FACT_CANSPAM)}
<h2>How our templates handle it</h2><ul>
<li>The four payment emails and the cancellation confirmation stick to the account and the payment, with the transactional content first and no promotions.</li>
<li>Every template has a <code>{{{{physical_address}}}}</code> placeholder in the footer and an accurate subject line.</li>
<li>The optional win-back email is labeled as a promotional email from your business, includes your postal address and an <code>{{{{unsubscribe_link}}}}</code>, and uses a subject line that says what it is.</li>
<li>Send from a real address that accepts replies, with accurate From and Reply-To details.</li></ul>
<h2>Checklist before you send</h2><ul class="check">
<li>Subject line matches the content.</li><li>From and Reply-To are accurate.</li><li>Payment information comes first; no promotions in the payment emails.</li>
<li>Your real postal address is in the footer.</li><li>Marketing emails have a working unsubscribe link, honored within 10 business days.</li>
<li>Checked the rules for customers outside the US.</li><li>A lawyer has reviewed your final emails.</li></ul>
{bf_light()}{faq_html(qas)}{checked()}{honest()}"""
    desc = "What the FTC's CAN-SPAM guide says about transactional vs. marketing email, and how to keep failed-payment and win-back emails on the right side."
    page("/can-spam-dunning-emails/", "CAN-SPAM for Dunning and Win-Back Emails", desc, body, [("Home", "/"), ("CAN-SPAM", "/can-spam-dunning-emails/")],
         [article_ld("/can-spam-dunning-emails/", "CAN-SPAM for dunning and win-back emails", desc, [SRC["ftc_canspam"][1], SRC["ised_casl"][1]]), faq_ld(qas)], priority="0.8")

def build_method():
    rows = "".join(f'<tr><td><a href="{e(u)}" rel="noopener">{e(t)}</a></td><td>{e(p)}</td><td>{UPDATED_TXT}</td></tr>' for t, u, p in SRC.values())
    body = f"""<h1>How we write these templates</h1><ul>
<li>Every template is original writing by {OPERATOR}. We don't copy other companies' emails.</li>
<li>Every statement about the law or about Stripe links to the official source, checked on the date shown below.</li>
<li>We don't publish recovery rates or open rates. We couldn't verify any from an official source, so we leave them out. {e(NO_STATS)}</li>
<li>The generator runs in your browser. It has no server, no account, no cookies and makes no network requests.</li>
<li>We mention Stripe only to describe where the templates can be used. We're not affiliated with Stripe, and there are no Stripe logos here.</li>
<li>Found an error? Email <a href="mailto:{EMAIL}">{EMAIL}</a> with the official link.</li></ul>
<h2>Sources</h2><div class="tablewrap"><table><thead><tr><th>Source</th><th>Publisher</th><th>Checked</th></tr></thead><tbody>{rows}</tbody></table></div>
{honest()}"""
    page("/how-we-write/", "How We Write and Check These Templates", f"How {SITE} writes original dunning templates and checks every legal or Stripe fact against official sources.", body,
         [("Home", "/"), ("How we write these", "/how-we-write/")], None, priority="0.3")

def build_about():
    body = f"""<h1>About {SITE}</h1><p>{SITE} gives subscription businesses free, original failed-payment emails and cancel surveys, by industry, generated in the browser. It is run by {OPERATOR}.</p>
<h2>Independence</h2><p>{e(AFFIL)} Some pages link to BuckFix and Decline Decoder, also run by {OPERATOR}. See our <a href="/disclosure/">disclosure</a>.</p>
<h2>Accuracy</h2><p>{e(DISCLAIMER)} See <a href="/how-we-write/">how we write these</a>.</p><h2>Contact</h2><p><a href="mailto:{EMAIL}">{EMAIL}</a></p>{bf_light()}"""
    page("/about/", "About", f"About {SITE}: free dunning email templates and cancel surveys, run by {OPERATOR}.", body, [("Home", "/"), ("About", "/about/")],
         [{"@context": "https://schema.org", "@type": "AboutPage", "name": "About", "url": BASE + "/about/", "publisher": ORG}], priority="0.3", ogtype="website")

def build_disclosure():
    body = f"""<h1>Disclosure</h1><p class="small">Effective {UPDATED_TXT}.</p>
<p>{SITE} is run by {OPERATOR}. {OPERATOR} also runs <a href="{BUCKFIX}/" rel="noopener">BuckFix</a>, a failed-payment recovery service for Stripe accounts, and <a href="{DECODER}/" rel="noopener">Decline Decoder</a>, a free decline-code reference. Pages on this site link to both.</p>
<ul><li>Each BuckFix link is a link to our own product, not an affiliate link, and no one pays us to place it.</li><li>We may earn money if you use BuckFix: it charges a percentage of recoveries that came through its card-update link, as described on its pricing section.</li>
<li>The templates here are the same whether or not you use BuckFix.</li><li>We link to the FTC, Stripe's documentation and other official pages only as sources. We have no relationship with them.</li></ul>
<p>Questions: <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>"""
    page("/disclosure/", "Disclosure", f"How {SITE} relates to BuckFix and Decline Decoder: all run by {OPERATOR}. Our own-product links, not affiliate links.", body, [("Home", "/"), ("Disclosure", "/disclosure/")], None, priority="0.2", ogtype="website")

def build_privacy():
    body = f"""<h1>Privacy Policy</h1><p class="small">Effective {UPDATED_TXT}.</p>
<p>This policy covers {SITE} (the "site"), run by {OPERATOR} ("we", "us"). It is written to meet the California Consumer Privacy Act (as amended by the CPRA) and the California Online Privacy Protection Act.</p>
<h2>The short version</h2><ul><li>No accounts, no forms, no email collection.</li><li><strong>No cookies</strong>, no analytics, no ad pixels, no tracking. That's why there's no cookie banner.</li><li>The template generator runs entirely in your browser. The business name and options you enter are not sent to us or stored.</li><li>We don't sell or share personal information or use it for targeted ads.</li></ul>
<h2>What is collected</h2><p>Our host (Cloudflare) receives standard technical data whenever any website is visited, such as IP address, browser type, the page requested and the time, to deliver pages and protect against abuse. We don't use it to identify or profile you. CCPA categories: identifiers (IP address) and internet activity (pages requested), for security and operating the site only.</p>
<h2>Email</h2><p>We don't collect emails. If we add updates by email, we'll update this policy first and ask for clear, confirmed opt-in.</p>
<h2>Links</h2><p>Pages link to official sources and to BuckFix and Decline Decoder, which are run by {OPERATOR} under their own privacy policies.</p>
<h2>Children</h2><p>The site is for adults and businesses and is not directed to children under 13. We don't knowingly collect personal information from children under 13 (COPPA). If you believe a child has sent us personal information, email us and we'll delete it.</p>
<h2>Your California rights</h2><p>California residents may ask to know, delete or correct personal information we hold, and to opt out of sale or sharing (we do neither). We won't treat you differently for asking. Email <a href="mailto:{EMAIL}">{EMAIL}</a>; an authorized agent may ask for you, and we may need to verify the request. We don't track, so Do Not Track and Global Privacy Control signals have nothing to switch off.</p>
<h2>Changes</h2><p>We'll post changes here with a new effective date.</p><h2>Contact</h2><p>{OPERATOR}, <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>"""
    page("/privacy/", "Privacy Policy", f"Privacy policy for {SITE}: no forms, no cookies, no tracking; the generator runs in your browser. CCPA and COPPA details.", body, [("Home", "/"), ("Privacy", "/privacy/")], None, priority="0.2", ogtype="website")

def build_terms():
    body = f"""<h1>Terms of Use</h1><p class="small">Effective {UPDATED_TXT}.</p>
<p>These terms apply to {SITE} (the "site"), run by {OPERATOR}. By using the site you agree to them.</p>
<h2>Not legal advice: no reliance</h2><p>Everything on the site, including the generator, templates and downloads, is general information, not legal advice, and no attorney-client relationship is formed. {e(DISCLAIMER)} You are responsible for the emails and cancel flows you send and run. Don't rely on the site as proof that an email complies with any law.</p>
<h2>Accuracy</h2><p>We try to keep content accurate but make no promise that it is complete, current or error-free. {e(NO_STATS)} We may change or remove content at any time.</p>
<h2>Acceptable use</h2><p>Use the templates only for customers who have a real relationship with your business. Don't use them for spam, phishing or to impersonate another business. Please don't overload the hosted site.</p>
<h2>Not affiliated</h2><p>{e(AFFIL)}</p>
<h2>Your use of the templates</h2><p>You may copy, edit and send the generated templates in your own business's emails and cancel flows, without attribution. The source code and our own compilation behind this site are released under the MIT license in the project&rsquo;s public repository, so you may reuse, modify and redistribute them under that license (it comes with no warranty). The accuracy and no-reliance disclaimers on this site still apply to everything here. </p>
<h2>Our products</h2><p>Some links go to BuckFix and Decline Decoder, run by {OPERATOR}, which have their own terms. See our <a href="/disclosure/">disclosure</a>.</p>
<h2>Disclaimer and limits</h2><p>The site is provided "as is" and "as available," without warranties of any kind, to the extent the law allows. To the extent the law allows, {OPERATOR} is not liable for any indirect, incidental or consequential loss, fine, penalty, lost revenue, or loss arising from reliance on site content or templates. Our total liability for any claim about this free site is limited to $0, or the lowest amount the law allows.</p>
<h2>Law</h2><p>These terms are governed by the laws of the State of California, without regard to conflict-of-law rules.</p><h2>Contact</h2><p><a href="mailto:{EMAIL}">{EMAIL}</a>.</p>"""
    page("/terms/", "Terms of Use", f"Terms of use for {SITE}: general information, not legal advice, no reliance, not affiliated with Stripe.", body, [("Home", "/"), ("Terms", "/terms/")], None, priority="0.2", ogtype="website")

def build_404():
    global PAGES
    keep = list(PAGES)
    page("/404.html", "Page not found", "This page could not be found.", '<h1>Page not found</h1><p>Try the <a href="/generator/">generator</a> or <a href="/templates/">templates by industry</a>.</p>')
    PAGES = keep
    fp = os.path.join(DIST, "404.html"); s = open(fp).read().replace('content="index,follow,max-image-preview:large"', 'content="noindex"'); open(fp, "w").write(s)

HEADERS = """/*
  Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'; upgrade-insecure-requests
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=(), browsing-topics=(), interest-cohort=()
  Cross-Origin-Opener-Policy: same-origin

/404.html
  X-Robots-Tag: noindex

/404
  X-Robots-Tag: noindex

/assets/*
  Cache-Control: public, max-age=3600

/og/*
  Cache-Control: public, max-age=86400

/downloads/*
  Cache-Control: public, max-age=3600

/downloads/*.txt
  Content-Type: text/plain; charset=utf-8

/llms.txt
  Content-Type: text/plain; charset=utf-8

https://:version.{proj}.pages.dev/*
  X-Robots-Tag: noindex
"""

def build_static():
    os.makedirs(os.path.join(DIST, "assets"), exist_ok=True)
    for f in ("style.css", "gen.js"):
        shutil.copy(os.path.join(ROOT, "assets", f), os.path.join(DIST, "assets", f))
    open(os.path.join(DIST, "assets", "templates-data.js"), "w", encoding="utf-8").write(R.data_js())
    os.makedirs(os.path.join(DIST, "downloads"), exist_ok=True)
    for s in IND_ORDER:
        head = (f"{INDUSTRIES[s]['title']} dunning emails and cancel survey\nFree from {SITE} ({BASE}/templates/{s}/), run by {OPERATOR}, {EMAIL}. Generated {UPDATED_TXT} with default settings.\n"
                f"{DISCLAIMER}\n{AFFIL}\n{NO_STATS}\n\n\n")
        open(os.path.join(DIST, "downloads", f"{s}-templates.txt"), "w", encoding="utf-8").write(head + R.all_text(s, R.DEFAULTS) + "\n")
    open(os.path.join(DIST, "favicon.svg"), "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#23304a"/><rect x="12" y="18" width="40" height="28" rx="4" fill="none" stroke="#f2c14e" stroke-width="4"/><path d="M12 22l20 14 20-14" fill="none" stroke="#f2c14e" stroke-width="4" stroke-linejoin="round"/><path d="M38 44l5 5 9-10" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    proj = BASE.split("//")[1].split(".")[0]
    open(os.path.join(DIST, "_headers"), "w").write(HEADERS.replace("{proj}", proj))
    open(os.path.join(DIST, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    urls = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{UPDATED}</lastmod><priority>{pr}</priority></url>\n" for p, pr in PAGES)
    open(os.path.join(DIST, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
    llms = [f"# {SITE}", "", f"> Free, original failed-payment (dunning) email templates and cancel-reason surveys for subscription businesses, by industry, generated in the browser. Legal and Stripe facts cite official sources. Not legal advice. Run by {OPERATOR}.", "",
            "## Industries", ""] + [f"- [{INDUSTRIES[s]['name']}]({BASE}/templates/{s}/): plain text at {BASE}/downloads/{s}-templates.txt" for s in IND_ORDER] + ["", "## Guides", "",
            f"- [The 4-email failed-payment sequence]({BASE}/failed-payment-email-sequence/)", f"- [Cancel survey questions mapped to Stripe reasons]({BASE}/cancel-survey-questions/)",
            f"- [CAN-SPAM for dunning emails]({BASE}/can-spam-dunning-emails/)", f"- [Generator]({BASE}/generator/)", "", "## Optional", "",
            f"- [How we write these]({BASE}/how-we-write/)", f"- [About]({BASE}/about/)", f"- [Privacy]({BASE}/privacy/)", f"- [Terms]({BASE}/terms/)", ""]
    open(os.path.join(DIST, "llms.txt"), "w").write("\n".join(llms))

def main():
    if os.path.isdir(DIST): shutil.rmtree(DIST)
    os.makedirs(DIST)
    build_home(); build_generator(); build_templates_index()
    for s in IND_ORDER: build_industry(s)
    build_sequence(); build_survey(); build_canspam()
    build_method(); build_about(); build_disclosure(); build_privacy(); build_terms(); build_404(); build_static()
    print(f"built {len(PAGES)} pages into {os.path.abspath(DIST)}")

if __name__ == "__main__":
    main()
