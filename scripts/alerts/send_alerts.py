"""
scripts/alerts/send_alerts.py — Manx One daily email alerts.

Once a day this compares the latest data with what was there at the last run,
finds what is NEW (jobs, government jobs, property listings, events), and
emails each subscriber the new items that match their interests.

Subscribers manage their own alerts on the website or in the app while signed
in to their Manx One account (verified email). Their settings live in
Firestore at alert_subscriptions/{uid}:

  {
    email, enabled,
    jobs:     { on, categories: [..], keywords: [..], gov },
    property: { on, type: 'sale'|'rent', cats: [..], areas: [..],
                minPrice, maxPrice, minBeds },
    events:   { on, categories: [..] },
    unsubToken   (added by this script)
  }

Unsubscribe links point at /alerts/unsubscribe/?t=<token>. That page creates
alert_unsubscribe/{token}; this script turns those subscriptions off.

Environment:
  FIREBASE_SERVICE_ACCOUNT  service-account JSON (secret)
  BREVO_API_KEY             Brevo transactional email key (secret)
  ALERTS_FROM               sender address, e.g. alerts@hammerlabs.app
  SITE_URL                  public website address
  ALERTS_DRY_RUN=1          log what would be sent, send nothing, keep state
  STATE_PATH                default state/alerts_state.json
"""

from __future__ import annotations

import html
import json
import os
import re
import secrets
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
STATE_PATH = Path(os.environ.get("STATE_PATH", ROOT / "state" / "alerts_state.json"))
SITE = os.environ.get("SITE_URL", "https://manxone-web.pages.dev").rstrip("/")
FROM = os.environ.get("ALERTS_FROM", "alerts@hammerlabs.app")
REPLY_TO = "hammerpunch786@gmail.com"
DRY = os.environ.get("ALERTS_DRY_RUN") == "1"
MAX_PER_SECTION = 10


def log(*a):
    print(*a, flush=True)


# ── data ──────────────────────────────────────────────────────────────────

def load(name):
    try:
        return json.loads((DOCS / name).read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        log(f"! could not read {name}: {e}")
        return None


def slugify(s: str) -> str:
    """Same as the website's slugify (web/src/lib/format.ts)."""
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:80]


def today_iso():
    return datetime.now(timezone.utc).date().isoformat()


def uk_date(s):
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", str(s or "").strip())
    return f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}" if m else None


def current_items():
    """Everything live right now, keyed by type then id."""
    out = {"jobs": {}, "gov": {}, "property": {}, "events": {}}
    today = today_iso()

    for j in (load("jobs.json") or {}).get("jobs", []):
        jid = str(j.get("jobId") or "")
        if not jid:
            continue
        closing = uk_date(j.get("closingDate")) or ""
        if closing and closing < today:
            continue
        out["jobs"][jid] = {
            "title": (j.get("title") or "Vacancy").strip(),
            "sub": (j.get("employer") or "").strip(),
            "category": j.get("category") or "",
            "extra": (j.get("hours") or "").strip(),
            "url": f"{SITE}/jobs/{slugify(j.get('title') or 'job')}-{jid}/",
        }

    for j in (load("gov_jobs.json") or {}).get("jobs", []):
        jid = str(j.get("jobId") or "")
        if not jid:
            continue
        out["gov"][jid] = {
            "title": j.get("title") or "Vacancy",
            "sub": j.get("department") or "",
            "extra": j.get("salary") or "",
            "url": f"{SITE}/gov-jobs/{slugify(j.get('title'))}-{jid}/",
        }

    for l in (load("property/properties.json") or {}).get("listings", []):
        lid = str(l.get("id") or l.get("url") or "")
        if not lid:
            continue
        status = str(l.get("status") or "").lower()
        if any(w in status for w in ("sold", "offer", "agreed", "let stc", "reserved")):
            continue
        out["property"][lid] = l

    used = set()
    for e in (load("events.json") or {}).get("events", []):
        slug = slugify(e.get("title")) or "event"
        if slug in used:
            slug = f"{slug}-{slugify(e.get('id') or e.get('startDate'))}"
        while slug in used:
            slug += "-x"
        used.add(slug)
        eid = str(e.get("id") or slug)
        end = e.get("endDate") or e.get("startDate") or ""
        occ = [o.get("date") for o in (e.get("occurrences") or []) if o.get("date")]
        if occ:
            end = max(occ)
        if end and end < today:
            continue
        tags = e.get("tags") if isinstance(e.get("tags"), list) else []
        out["events"][eid] = {
            "title": e.get("title") or "",
            "sub": e.get("venue") or "",
            "category": e.get("category") or (tags[0] if tags else "Other"),
            "tags": tags,
            "start": e.get("startDate") or "",
            "url": f"{SITE}/events/{slug}/",
        }
    return out


# ── matching ──────────────────────────────────────────────────────────────

def words(v):
    return [w.strip().lower() for w in (v or []) if str(w).strip()]


def match_jobs(pref, items, gov_items):
    if not pref or not pref.get("on"):
        return [], []
    cats = set(pref.get("categories") or [])
    kws = words(pref.get("keywords"))
    hit = lambda text: not kws or any(k in text.lower() for k in kws)  # noqa: E731
    jobs = [j for j in items if (not cats or j["category"] in cats) and hit(f"{j['title']} {j['sub']}")]
    gov = [g for g in gov_items if pref.get("gov") and hit(f"{g['title']} {g['sub']}")] if pref.get("gov") else []
    return jobs, gov


def norm_place(s):
    """"Port St. Mary" == "Port St Mary", "St John's" == "St Johns" (as the website)."""
    return re.sub(r"\s+", " ", re.sub(r"[.']", "", str(s or "").lower())).strip()


def place_of(l):
    return {norm_place(l.get("locality")), norm_place(l.get("parish"))} - {""}


def match_property(pref, items):
    if not pref or not pref.get("on"):
        return []
    ptype = pref.get("type") or "sale"
    cats = set(pref.get("cats") or ["residential"])
    areas = {norm_place(a) for a in (pref.get("areas") or [])}
    lo, hi, beds = pref.get("minPrice"), pref.get("maxPrice"), pref.get("minBeds")
    out = []
    for l in items:
        if l.get("listingType") != ptype or l.get("category") not in cats:
            continue
        if areas and not (place_of(l) & areas):
            continue
        price = l.get("price")
        if lo and (price is None or price < lo):
            continue
        if hi and price is not None and price > hi:
            continue
        if beds and (l.get("bedrooms") or 0) < beds:
            continue
        out.append(l)
    return out


def match_events(pref, items):
    if not pref or not pref.get("on"):
        return []
    cats = set(pref.get("categories") or [])
    return [e for e in items if not cats or e["category"] in cats or cats & set(e["tags"])]


# ── email ─────────────────────────────────────────────────────────────────

def money(n):
    return f"£{round(n):,}" if n is not None else ""


def prop_line(l):
    price = money(l.get("price")) or (l.get("priceNote") or "POA")
    if l.get("price") is not None and l.get("listingType") == "rent":
        price += " pcm"
    beds = f"{l['bedrooms']} bed " if l.get("bedrooms") else ""
    ptype = (l.get("propertyType") or l.get("category") or "property").replace("-", " ")
    place = l.get("locality") or l.get("parish") or ""
    return {
        "title": f"{price} · {beds}{ptype}",
        "sub": ", ".join(x for x in (l.get("address"), place) if x),
        "extra": l.get("agent") or "",
        "url": l.get("url") or f"{SITE}/property/",
    }


def section_html(title, rows, more_url):
    if not rows:
        return ""
    shown = rows[:MAX_PER_SECTION]
    items = "".join(
        f'<tr><td style="padding:10px 0;border-bottom:1px solid #e2e8f0">'
        f'<a href="{html.escape(r["url"])}" style="color:#1565c0;font-weight:700;text-decoration:none;font-size:15px">{html.escape(r["title"])}</a>'
        f'<div style="color:#5a6478;font-size:13px">{html.escape(r.get("sub") or "")}'
        f'{(" · " + html.escape(r["extra"])) if r.get("extra") else ""}</div></td></tr>'
        for r in shown
    )
    more = (
        f'<p style="margin:8px 0 0"><a href="{more_url}" style="color:#1565c0">See all {len(rows)} new →</a></p>'
        if len(rows) > MAX_PER_SECTION else ""
    )
    return (
        f'<h2 style="font-size:17px;margin:24px 0 4px;color:#1a1a2e">{html.escape(title)} '
        f'<span style="color:#5a6478;font-weight:400">({len(rows)} new)</span></h2>'
        f'<table role="presentation" width="100%" cellspacing="0" cellpadding="0">{items}</table>{more}'
    )


def section_text(title, rows):
    if not rows:
        return ""
    lines = [f"{title} ({len(rows)} new)", "-" * 30]
    for r in rows[:MAX_PER_SECTION]:
        lines.append(f"* {r['title']}")
        if r.get("sub"):
            lines.append(f"  {r['sub']}")
        lines.append(f"  {r['url']}")
    if len(rows) > MAX_PER_SECTION:
        lines.append(f"  …and {len(rows) - MAX_PER_SECTION} more")
    return "\n".join(lines) + "\n\n"


def build_email(sections, token):
    manage = f"{SITE}/my/#alerts"
    unsub = f"{SITE}/alerts/unsubscribe/?t={token}"
    total = sum(len(rows) for _, rows, _ in sections)
    parts = [t for t, rows, _ in sections if rows]
    subject = f"Manx One: {total} new " + (" & ".join(p.lower() for p in parts[:2]) + (" and more" if len(parts) > 2 else "")) + " for you"
    body_html = "".join(section_html(t, rows, more) for t, rows, more in sections)
    html_doc = f"""<!doctype html><html><body style="margin:0;background:#f4f7fa;font-family:Arial,Helvetica,sans-serif">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center" style="padding:20px 12px">
<table role="presentation" width="100%" style="max-width:600px;background:#ffffff;border-radius:14px;border:1px solid #e2e8f0" cellspacing="0" cellpadding="0">
<tr><td style="background:#cf1020;border-radius:14px 14px 0 0;padding:18px 22px;color:#fff;font-size:20px;font-weight:800">Manx One</td></tr>
<tr><td style="padding:8px 22px 22px;color:#1a1a2e">
<p style="font-size:15px">Here's what's new on the Isle of Man today that matches your interests.</p>
{body_html}
<p style="margin-top:28px;font-size:12px;color:#5a6478">You're getting this because you turned on email alerts in Manx One.
<a href="{manage}" style="color:#5a6478">Change what you get</a> · <a href="{unsub}" style="color:#5a6478">Unsubscribe</a></p>
</td></tr></table></td></tr></table></body></html>"""
    text = (
        "Here's what's new on the Isle of Man today that matches your interests.\n\n"
        + "".join(section_text(t, rows) for t, rows, _ in sections)
        + f"Change what you get: {manage}\nUnsubscribe: {unsub}\n"
    )
    return subject, html_doc, text, unsub


def send(to, subject, html_doc, text, unsub):
    if DRY:
        log(f"  [dry run] would send '{subject}' to {to}")
        return True
    r = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={"api-key": os.environ["BREVO_API_KEY"], "accept": "application/json", "content-type": "application/json"},
        json={
            "sender": {"name": "Manx One", "email": FROM},
            "to": [{"email": to}],
            "replyTo": {"email": REPLY_TO},
            "subject": subject,
            "htmlContent": html_doc,
            "textContent": text,
            "headers": {"List-Unsubscribe": f"<{unsub}>"},
            "tags": ["daily-alerts"],
        },
        timeout=30,
    )
    if r.status_code >= 300:
        log(f"  ! Brevo {r.status_code}: {r.text[:300]}")
        return False
    return True


# ── main ──────────────────────────────────────────────────────────────────

def firestore():
    import firebase_admin
    from firebase_admin import credentials, firestore as fs

    info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
    firebase_admin.initialize_app(credentials.Certificate(info))
    return fs.client()


def main():
    now = current_items()
    counts = {k: len(v) for k, v in now.items()}
    log("live items:", counts)
    # A near-empty feed means a scraper failed today, not that everything is new.
    for k in ("jobs", "property", "events"):
        if counts[k] == 0:
            sys.exit(f"ABORT: no {k} in the data — not sending.")

    state = json.loads(STATE_PATH.read_text()) if STATE_PATH.exists() else None
    new = {k: [] for k in now}
    if state:
        for k, items in now.items():
            seen = set(state.get("seen", {}).get(k, []))
            new[k] = [items[i] for i in items if i not in seen]
    log("new since last run:", {k: len(v) for k, v in new.items()})

    if not state:
        log("First run: recording what's live now. Alerts start from the next run.")
    elif not os.environ.get("FIREBASE_SERVICE_ACCOUNT"):
        log("No FIREBASE_SERVICE_ACCOUNT secret — nothing sent.")
    elif not DRY and not os.environ.get("BREVO_API_KEY"):
        log("No BREVO_API_KEY secret — nothing sent.")
    else:
        db = firestore()
        sent = skipped = 0
        for doc in db.collection("alert_subscriptions").where("enabled", "==", True).stream():
            sub = doc.to_dict() or {}
            email = (sub.get("email") or "").strip()
            if not email:
                continue
            token = sub.get("unsubToken")
            if not token:
                token = secrets.token_urlsafe(24)
                doc.reference.update({"unsubToken": token})
            elif db.collection("alert_unsubscribe").document(token).get().exists:
                # A fresh token, so turning alerts back on later isn't undone
                # by the old unsubscribe link.
                doc.reference.update({"enabled": False, "unsubscribedAt": datetime.now(timezone.utc),
                                      "unsubToken": secrets.token_urlsafe(24)})
                log(f"- {doc.id}: unsubscribed")
                continue
            jobs, gov = match_jobs(sub.get("jobs"), new["jobs"], new["gov"])
            props = [prop_line(l) for l in match_property(sub.get("property"), new["property"])]
            events = sorted(match_events(sub.get("events"), new["events"]), key=lambda e: e["start"])
            sections = [
                ("Jobs", jobs, f"{SITE}/jobs/"),
                ("Government jobs", gov, f"{SITE}/gov-jobs/"),
                ("Property", props, f"{SITE}/property/"),
                ("Events", events, f"{SITE}/events/"),
            ]
            if not any(rows for _, rows, _ in sections):
                skipped += 1
                continue
            subject, html_doc, text, unsub = build_email(sections, token)
            if send(email, subject, html_doc, text, unsub):
                sent += 1
            time.sleep(0.3)
        log(f"sent {sent}, nothing new for {skipped}")

    if DRY and state:
        log("Dry run: state not updated.")
        return
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps({
        "lastRun": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seen": {k: sorted(v.keys()) for k, v in now.items()},
    }, separators=(",", ":")))
    log("state saved")


if __name__ == "__main__":
    main()
