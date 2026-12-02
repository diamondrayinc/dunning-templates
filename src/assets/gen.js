/* Dunning Templates generator. Runs entirely in the browser: no network requests, no storage, no cookies.
   Mirrors src/render.py; tests compare both outputs. */
(function () {
  "use strict";
  var DT = window.DT;
  if (!DT) return;
  var root = document.querySelector("[data-gen]");
  if (!root) return;
  function $(id) { return document.getElementById(id); }
  function days(w) {
    var q = Math.max(2, Math.floor(w * 0.25 + 0.5));
    var h = Math.max(q + 2, Math.floor(w * 0.6 + 0.5));
    return [0, q, h, w];
  }
  function fill(t, ctx) {
    for (var i = 0; i < 6; i++) {
      var n = t.replace(/\[\[(\w+)\]\]/g, function (m, k) { return Object.prototype.hasOwnProperty.call(ctx, k) ? ctx[k] : m; });
      if (n === t) break;
      t = n;
    }
    return t;
  }
  function context(slug, o) {
    var ind = DT.industries[slug], tone = DT.tones[o.tone], end = DT.ends[o.end];
    var biz = (o.biz || "").trim() || "{{business_name}}";
    return { biz: biz, plan: ind.plan, customer: ind.customer, access: ind.access, hint: ind.hint,
      lose_list: ind.lose.map(function (x) { return "- " + x; }).join("\n"),
      greeting: tone.greeting, signoff: tone.signoff, e1_open: tone.e1_open,
      e3_subject: end.e3_subject, end_effect: end.end_effect, final_subject: end.final_subject,
      final_effect: end.final_effect, after_line: end.after_line, ended: end.ended,
      footer_tx: DT.footerTx, footer_mkt: DT.footerMkt };
  }
  function surveyText(slug, o) {
    var ind = DT.industries[slug];
    var L = ["CANCEL SURVEY \u00b7 [[biz]]", "Show it on one screen in your cancel flow. Make every question optional and keep the cancel button visible.", "",
      "Question 1 (optional): What's the main reason you're cancelling?"];
    ind.reasons.forEach(function (r) { L.push("( ) " + r[0]); });
    L.push("( ) Something else: __________", "", "Question 2 (optional): Is there anything we could have done better?", "[ free text ]", "",
      "WHAT TO SHOW AFTER EACH ANSWER", "Show one offer at most, with a \u201cNo thanks, finish cancelling\u201d button that's just as easy to see.");
    ind.reasons.forEach(function (r) {
      var parts = [];
      if (r[2] && o[r[2]]) parts.push(DT.offers[r[2]]);
      if (r[3]) parts.push(r[3]);
      L.push("- " + r[0] + ": " + (parts.length ? parts.join(" ") : "Thank them and finish the cancellation."));
    });
    L.push("- Something else: Thank them and finish the cancellation.");
    L.push("", "CLOSEST STRIPE CUSTOMER PORTAL REASON", "If you use the Stripe customer portal's built-in reason list instead, these are the closest matches:");
    ind.reasons.forEach(function (r) { L.push("- " + r[0] + " \u2192 " + r[1]); });
    L.push("- Something else \u2192 " + DT.other);
    return L.join("\n");
  }
  function emailText(em, header, ctx) {
    return fill(header + "\nSubject: " + em.subject + "\nPreview text: " + em.preview + "\n\n" + em.body, ctx);
  }
  function blocks(slug, o) {
    var ctx = context(slug, o), d = days(parseInt(o.window, 10));
    var out = [{ id: "survey", title: "Cancel survey", text: fill(surveyText(slug, o), ctx) }];
    DT.emails.forEach(function (em) {
      var dl = em.n === 1 ? "Day 0, the day the payment fails" : ("Day " + d[em.n - 1] + (em.n === 4 ? ", the last retry" : ""));
      var hdr = "EMAIL " + em.n + " OF 4 \u00b7 Send on " + dl + " \u00b7 Transactional: about this payment only";
      out.push({ id: em.key, title: "Email " + em.n + " of 4 (" + dl.split(",")[0] + ")", text: emailText(em, hdr, ctx) });
    });
    if (o.winback) {
      var wh = "OPTIONAL WIN-BACK EMAIL \u00b7 Send 2 to 4 weeks after the [[plan]] [[ended]] \u00b7 Marketing: CAN-SPAM applies (accurate subject, ad disclosure, postal address, unsubscribe)";
      out.push({ id: "wb", title: "Optional win-back email (marketing)", text: emailText(DT.winback, wh, ctx) });
    }
    out.push({ id: "cc", title: "Cancellation confirmation email", text: emailText(DT.confirm, "CANCELLATION CONFIRMATION EMAIL \u00b7 Send right after a customer cancels \u00b7 Transactional", ctx) });
    var used = [];
    out.forEach(function (b) {
      var re = /\{\{(\w+)\}\}/g, m;
      while ((m = re.exec(b.text)) !== null) { if (used.indexOf(m[1]) < 0) used.push(m[1]); }
    });
    out.push({ id: "fields", title: "Placeholders to replace", text: "PLACEHOLDERS TO REPLACE\nSwap these for your email tool's merge tags or real values before sending.\n" +
      used.map(function (k) { return "{{" + k + "}}: " + (DT.mergeDesc[k] || k); }).join("\n") });
    return out;
  }
  function opts() {
    return { tone: $("g-tone").value, end: $("g-end").value, window: $("g-window").value, biz: $("g-biz").value,
      pause: $("g-pause").checked, downgrade: $("g-downgrade").checked, discount: $("g-discount").checked, winback: $("g-winback").checked };
  }
  function copy(text, btn) {
    function done(ok) {
      var old = btn.getAttribute("data-label") || btn.textContent;
      btn.setAttribute("data-label", old);
      btn.textContent = ok ? "Copied" : "Select the text and copy it";
      setTimeout(function () { btn.textContent = old; }, 1600);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
    } else { done(false); }
  }
  var current = [];
  function render() {
    var slug = $("g-industry").value;
    current = blocks(slug, opts());
    var out = $("g-out");
    while (out.firstChild) out.removeChild(out.firstChild);
    current.forEach(function (b) {
      var sec = document.createElement("section"); sec.className = "block"; sec.setAttribute("data-block", b.id);
      var head = document.createElement("div"); head.className = "blockhead";
      var h = document.createElement("h3"); h.textContent = b.title;
      var btn = document.createElement("button"); btn.type = "button"; btn.className = "btn ghost copy"; btn.textContent = "Copy";
      btn.addEventListener("click", function () { copy(b.text, btn); });
      head.appendChild(h); head.appendChild(btn);
      var pre = document.createElement("pre"); pre.className = "tpl"; pre.textContent = b.text;
      sec.appendChild(head); sec.appendChild(pre); out.appendChild(sec);
    });
  }
  ["g-industry", "g-tone", "g-end", "g-window", "g-pause", "g-downgrade", "g-discount", "g-winback"].forEach(function (id) {
    $(id).addEventListener("change", render);
  });
  $("g-biz").addEventListener("input", render);
  $("g-copyall").addEventListener("click", function () {
    copy(current.map(function (b) { return b.text; }).join("\n\n\n"), $("g-copyall"));
  });
  render();
  window.__dtBlocks = blocks; /* used by the automated check to compare with the build output */
})();
