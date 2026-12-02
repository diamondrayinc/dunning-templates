"""Template renderer. assets/gen.js implements the same steps in the browser; tests/check.py compares the two outputs."""
import json, re
from content import *

MERGE_DESC = {
    "first_name": "Customer's first name", "business_name": "Your business name", "amount": "Amount that failed, with currency",
    "failed_date": "Date the payment failed", "update_link": "Link where the customer updates their payment method",
    "support_email": "Your support email address", "physical_address": "Your valid physical postal address",
    "end_date": "Date the plan will be cancelled or paused", "rejoin_link": "Link to restart or rejoin",
    "unsubscribe_link": "Working unsubscribe link for marketing email", "access_end_date": "Last day of access after cancelling",
    "pause_length": "How long a pause can last", "cheaper_plan": "Name of your lower-priced plan", "cheaper_price": "Price of that plan",
    "discount_offer": "The discount, e.g. 20% off", "discount_months": "How many months the discount lasts",
}

def days(w):
    q = max(2, int(w * 0.25 + 0.5))
    h = max(q + 2, int(w * 0.6 + 0.5))
    return [0, q, h, w]

def fill(t, ctx):
    for _ in range(6):
        n = re.sub(r"\[\[(\w+)\]\]", lambda m: ctx.get(m.group(1), m.group(0)), t)
        if n == t: break
        t = n
    return t

def context(slug, o):
    ind, tone, end = INDUSTRIES[slug], TONES[o["tone"]], ENDS[o["end"]]
    biz = (o.get("biz") or "").strip() or "{{business_name}}"
    return {"biz": biz, "plan": ind["plan"], "customer": ind["customer"], "access": ind["access"], "hint": ind["hint"],
            "lose_list": "\n".join("- " + x for x in ind["lose"]),
            "greeting": tone["greeting"], "signoff": tone["signoff"], "e1_open": tone["e1_open"],
            "e3_subject": end["e3_subject"], "end_effect": end["end_effect"], "final_subject": end["final_subject"],
            "final_effect": end["final_effect"], "after_line": end["after_line"], "ended": end["ended"],
            "footer_tx": FOOTER_TX, "footer_mkt": FOOTER_MKT}

def survey_text(slug, o):
    ind = INDUSTRIES[slug]
    L = ["CANCEL SURVEY \u00b7 [[biz]]", "Show it on one screen in your cancel flow. Make every question optional and keep the cancel button visible.", "",
         "Question 1 (optional): What's the main reason you're cancelling?"]
    L += ["( ) " + r[0] for r in ind["reasons"]] + ["( ) Something else: __________", "",
          "Question 2 (optional): Is there anything we could have done better?", "[ free text ]", "",
          "WHAT TO SHOW AFTER EACH ANSWER", "Show one offer at most, with a \u201cNo thanks, finish cancelling\u201d button that's just as easy to see."]
    for label, _, offer, follow in ind["reasons"]:
        parts = []
        if offer and o.get(offer): parts.append(OFFERS[offer])
        if follow: parts.append(follow)
        L.append("- " + label + ": " + (" ".join(parts) if parts else "Thank them and finish the cancellation."))
    L.append("- Something else: Thank them and finish the cancellation.")
    L += ["", "CLOSEST STRIPE CUSTOMER PORTAL REASON", "If you use the Stripe customer portal's built-in reason list instead, these are the closest matches:"]
    L += ["- " + r[0] + " \u2192 " + r[1] for r in ind["reasons"]] + ["- Something else \u2192 " + OTHER]
    return "\n".join(L)

def email_text(em, header, ctx):
    return fill(header + "\nSubject: " + em["subject"] + "\nPreview text: " + em["preview"] + "\n\n" + em["body"], ctx)

def blocks(slug, o):
    ctx = context(slug, o)
    d = days(int(o["window"]))
    out = [{"id": "survey", "title": "Cancel survey", "text": fill(survey_text(slug, o), ctx)}]
    for em in EMAILS:
        dl = "Day 0, the day the payment fails" if em["n"] == 1 else ("Day " + str(d[em["n"] - 1]) + (", the last retry" if em["n"] == 4 else ""))
        hdr = "EMAIL " + str(em["n"]) + " OF 4 \u00b7 Send on " + dl + " \u00b7 Transactional: about this payment only"
        out.append({"id": em["key"], "title": "Email " + str(em["n"]) + " of 4 (" + dl.split(",")[0] + ")", "text": email_text(em, hdr, ctx)})
    if o.get("winback"):
        hdr = "OPTIONAL WIN-BACK EMAIL \u00b7 Send 2 to 4 weeks after the [[plan]] [[ended]] \u00b7 Marketing: CAN-SPAM applies (accurate subject, ad disclosure, postal address, unsubscribe)"
        out.append({"id": "wb", "title": "Optional win-back email (marketing)", "text": email_text(WINBACK, hdr, ctx)})
    hdr = "CANCELLATION CONFIRMATION EMAIL \u00b7 Send right after a customer cancels \u00b7 Transactional"
    out.append({"id": "cc", "title": "Cancellation confirmation email", "text": email_text(CONFIRM, hdr, ctx)})
    used = []
    for b in out:
        for m in re.findall(r"\{\{(\w+)\}\}", b["text"]):
            if m not in used: used.append(m)
    out.append({"id": "fields", "title": "Placeholders to replace", "text": "PLACEHOLDERS TO REPLACE\nSwap these for your email tool's merge tags or real values before sending.\n" +
                "\n".join("{{" + m + "}}: " + MERGE_DESC.get(m, m) for m in used)})
    return out

def all_text(slug, o):
    return "\n\n\n".join(b["text"] for b in blocks(slug, o))

def data_js():
    data = {"industries": {s: {k: INDUSTRIES[s][k] for k in ("name", "title", "customer", "plan", "access", "lose", "hint", "reasons")} for s in IND_ORDER},
            "order": IND_ORDER, "tones": TONES, "ends": ENDS, "emails": EMAILS, "winback": WINBACK, "confirm": CONFIRM, "offers": OFFERS,
            "footerTx": FOOTER_TX, "footerMkt": FOOTER_MKT, "other": OTHER, "defaults": DEFAULTS, "windows": WINDOWS, "mergeDesc": MERGE_DESC}
    return ("/* Generated by build.py from original templates by " + OPERATOR + ", checked " + CHECKED + ". Not legal advice. */\nwindow.DT = " +
            json.dumps(data, ensure_ascii=False) + ";\n")
