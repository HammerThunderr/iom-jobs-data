"""Community pharmacies and their opening hours, from gov.je."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

URL = "https://www.gov.je/Health/DoctorDentist/PharmacistsChemists/Pages/PharmacyOpeningHours.aspx"
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def _t(s):
    """'8.30am' -> '08:30', '6pm' -> '18:00', '12 noon' -> '12:00'."""
    s = s.strip().lower().replace("noon", "pm").replace(" ", "")
    m = re.match(r"(\d{1,2})(?:[.:](\d{2}))?(am|pm)?", s)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ap == "pm" and h != 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    return f"{h:02d}:{mi:02d}"


def hours(lines):
    """{'monday': [['08:30','18:00']], ..., 'sunday': []} from lines like
    'Monday to Saturday: 8.30am to 6pm' or 'Sunday: Closed'."""
    out = {d: None for d in DAYS}
    text = " ".join(lines)
    # one entry per "Day(s): times" (some cells run them together or split
    # the times onto the next line)
    entries = [e.strip() for e in re.split(r"(?<!to )(?<!and )(?=\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b[^:]{0,40}:)", text) if e.strip()]
    for line in entries:
        m = re.match(r"\s*([A-Za-z ]+?)\s*:\s*(.+)$", line)
        if not m:
            continue
        span, times = m.group(1).lower(), m.group(2).lower()
        days = []
        r = re.match(r"(\w+)\s+to\s+(\w+)", span)
        if r and r.group(1) in DAYS and r.group(2) in DAYS:
            a, b = DAYS.index(r.group(1)), DAYS.index(r.group(2))
            days = DAYS[a:b + 1]
        else:
            days = [d for d in DAYS if d in span]
            if "bank holiday" in span:
                days.append("bankholiday")
        slots = []
        lunch = re.search(r"\(closed\s+(.+?)\s+to\s+(.+?)\)", times)
        times = re.sub(r"\(.*?\)", "", times)
        if not times.strip().startswith("closed"):
            for a, b in re.findall(r"(\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm|noon)?)\s*(?:to|-|–)\s*(\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm|noon)?)", times):
                ta, tb = _t(a), _t(b)
                if ta and tb:
                    slots.append([ta, tb])
        if lunch and len(slots) == 1 and _t(lunch.group(1)) and _t(lunch.group(2)):
            slots = [[slots[0][0], _t(lunch.group(1))], [_t(lunch.group(2)), slots[0][1]]]
        for d in days:
            out[d] = (out.get(d) or []) + slots
    return out


def parse(html):
    out = []
    for row in re.findall(r"<tr class=\"govstyleTable(?:Odd|Even)Row[^\"]*\">(.*?)</tr>", html, re.S):
        cells = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)
        if len(cells) < 4:
            continue
        lines = [[common.clean(x) for x in re.split(r"<br\s*/?>", c) if common.clean(x)] for c in cells]
        name = " – ".join(lines[0]) if lines[0] else ""
        if not name:
            continue
        out.append({
            "name": name,
            "address": ", ".join(lines[1]),
            "parish": common.parish_of(*lines[1], name),
            "phone": " ".join(lines[2]),
            "hoursText": lines[3],
            "hours": hours(lines[3]),
        })
    return out


def main():
    res = common.get(URL)
    if not res:
        raise SystemExit("pharmacy page unavailable")
    items = parse(res.text)
    print(f"{len(items)} pharmacies")
    common.write_json("pharmacies.json", {
        "success": True,
        "lastUpdated": common.now_iso(),
        "source": "Government of Jersey",
        "sourceUrl": URL,
        "pharmacies": items,
    }, min_items=5, key="pharmacies")


if __name__ == "__main__":
    main()
