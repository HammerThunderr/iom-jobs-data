"""Builds docs/home.json: one small file with everything the home page needs
(latest jobs, events this week, newest homes, road closures today, the next
school date, webcam count, Douglas tides and pharmacy opening hours), so the
app and website home pages load ~10 KB instead of several MB.

Runs hourly and after the main scrapers. Reads only files already in docs/.
"""

import json
import os
import re
from datetime import date, datetime, timedelta, timezone

DOCS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "docs")


def load(name):
    try:
        with open(os.path.join(DOCS, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # a missing feed just leaves that block empty
        print(f"  ! {name}: {e}")
        return None


def clean(s):
    return re.sub(r"\s+", " ", (s or "").strip())


def salary(s):
    """The job board cuts salaries short ("£29,336 - £35,386 per a"); tidy the ends."""
    s = clean((s or "").split("\n")[0])
    if "£" not in s:
        return ""
    s = re.sub(r"\s+per\s+a(nn?u?m?)?$", " a year", s)
    s = re.sub(r"\s+per$", "", s)
    return s.replace(" - ", " to ")


TIME = re.compile(r"(\d{1,2})(?::(\d\d))?\s*(am|pm)\s*to\s*(\d{1,2})(?::(\d\d))?\s*(am|pm)", re.I)


def mins(h, m, ap):
    h = int(h) % 12 + (12 if ap.lower() == "pm" else 0)
    return h * 60 + int(m or 0)


def slots(text):
    """'9am to 1pm and 2pm to 6pm' -> [[540, 780], [840, 1080]] (minutes)."""
    text = re.sub(r"\b12\s*noon\b|\bnoon\b", "12pm", text or "", flags=re.I)
    return [[mins(a, b, c), mins(d, e, f)] for a, b, c, d, e, f in TIME.findall(text or "")]


def main():
    today = date.today()
    t = today.isoformat()
    week = (today + timedelta(days=7)).isoformat()
    out = {"generated": datetime.now(timezone.utc).isoformat()}

    j = load("jobs.json") or {}

    # The job boards don't give a posting date, so remember the day each job
    # first appeared. The website uses it for Google's datePosted and sitemap.
    seen = load("seen.json") or {}
    for key, src in (("jobs", j), ("govJobs", load("gov_jobs.json") or {})):
        ids = {str(x.get("jobId")) for x in src.get("jobs") or [] if x.get("jobId")}
        if not ids:
            continue
        old = seen.get(key) or {}
        seen[key] = {i: old.get(i, t) for i in sorted(ids)}
    with open(os.path.join(DOCS, "seen.json"), "w", encoding="utf-8") as f:
        json.dump(seen, f, separators=(",", ":"))

    jobs = sorted(j.get("jobs") or [], key=lambda x: int(x.get("jobId") or 0), reverse=True)
    out["jobs"] = {
        "total": len(j.get("jobs") or []),
        "latest": [{"jobId": x.get("jobId"), "title": clean(x.get("title")), "employer": clean(x.get("employer")),
                    "salary": salary(x.get("salary")), "category": x.get("category") or ""} for x in jobs[:6]],
    }

    ev = (load("events.json") or {}).get("events") or []
    soon = [e for e in ev if (e.get("endDate") or e.get("startDate") or "") >= t
            and (e.get("startDate") or "") <= week and (e.get("duration") or 0) <= 14
            and "sold out" not in (e.get("title") or "").lower()]
    soon.sort(key=lambda e: e.get("startDate") or "")
    out["events"] = {"total": len(ev), "week": [
        {"id": e.get("id") or "", "title": clean(e.get("title")), "venue": clean((e.get("venue") or "").split(",")[0]),
         "start": e.get("startDate") or "", "end": e.get("endDate") or ""} for e in soon[:6]]}

    p = load("property/properties.json") or {}
    homes = [l for l in p.get("listings") or [] if l.get("category") == "residential"
             and l.get("status") in (None, "for_sale", "updated") and l.get("propertyType") != "land" and l.get("firstSeen")]
    homes.sort(key=lambda l: l["firstSeen"], reverse=True)
    out["homes"] = {"total": len(p.get("listings") or []), "latest": [
        {k: l.get(k) for k in ("id", "url", "listingType", "price", "priceQualifier", "bedrooms", "propertyType", "locality", "address", "agent", "firstSeen")}
        for l in homes[:6]]}

    rc = load("road_closures.json") or {}
    active = [i for i in rc.get("items") or [] if (i.get("startDate") or "") <= t <= (i.get("endDate") or "")]
    out["roads"] = {"today": len(active), "top": [
        {k: i.get(k) for k in ("road", "area", "reason", "endDate", "type")} for i in active[:3]]}

    st = load("school_terms.json") or {}
    nxt = None
    for y in st.get("years") or []:
        for term in y.get("terms") or []:
            for e in term.get("events") or []:
                if e.get("type") in ("term_end", "term_start", "half_term") and (e.get("start") or "") > t:
                    if not nxt or e["start"] < nxt["date"]:
                        nxt = {"date": e["start"], "type": e["type"], "label": e.get("label") or ""}
    out["schools"] = {"next": nxt}

    wc = load("webcams.json") or {}
    out["webcams"] = {"count": len(wc.get("webcams") or [])}

    td = load("tides.json") or {}
    douglas = next((pt for pt in td.get("ports") or [] if pt.get("name") == "Douglas"), None)
    out["tides"] = {"port": "Douglas", "days": [d for d in (douglas or {}).get("days") or [] if d.get("date", "") >= t][:2]}

    ph = (load("pharmacies.json") or {}).get("pharmacies") or []
    out["pharmacies"] = [{
        "name": x.get("name"), "area": x.get("area"),
        "monFri": slots(x["hours"].get("monFri")), "sat": slots(x["hours"].get("sat")),
        "sun": [] if "rota" in (x["hours"].get("sun") or "").lower() else slots(x["hours"].get("sun")),
        "sunRota": "rota" in (x["hours"].get("sun") or "").lower(),
    } for x in ph]

    # Sundays and bank holidays run on a duty rota instead of normal hours.
    soon = (today + timedelta(days=9)).isoformat()
    rota = []
    for a in (load("pharmacy.json") or {}).get("areas") or []:
        for e in a.get("entries") or []:
            if t <= (e.get("date") or "") <= soon:
                ph_ = e.get("pharmacy") or {}
                rota.append({"date": e["date"], "area": a.get("name"), "name": ph_.get("name") or "",
                             "slots": slots(ph_.get("hours")), "note": e.get("note") or ""})
    out["pharmacyRota"] = rota
    bh = load("bank_holidays.json") or {}
    out["bankHolidays"] = [h["date"] for y in bh.get("years") or [] for h in y.get("holidays") or []
                           if t <= h.get("date", "") <= soon]

    # Keep the old timestamp when nothing else changed, so the hourly run
    # doesn't make a commit just for the time.
    old = load("home.json") or {}
    if {k: v for k, v in old.items() if k != "generated"} == {k: v for k, v in out.items() if k != "generated"}:
        out["generated"] = old.get("generated", out["generated"])

    with open(os.path.join(DOCS, "home.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("Wrote home.json", os.path.getsize(os.path.join(DOCS, "home.json")), "bytes")


if __name__ == "__main__":
    main()
