"""Roadworks, road closures and delays from the Government of Jersey's
roadworks list (m.gov.je/roadworks)."""

import os
import re
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

URL = "https://m.gov.je/roadworks/"


def _date(s):
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", s or "")
    if not m:
        return ""
    y = int(m.group(3))
    y = y + 2000 if y < 100 else y
    try:
        return datetime(y, int(m.group(2)), int(m.group(1))).date().isoformat()
    except ValueError:
        return ""


def parse(html):
    items = []
    when, kind = "current", ""
    # walk the page in order: section headings (h2), list headings (h3), items
    for m in re.finditer(r"<h2[^>]*>(.*?)</h2>|<h3[^>]*>(.*?)</h3>|<div class=\"roadworkItem\"[^>]*>(.*?)<!--", html, re.S):
        if m.group(1):
            when = "future" if "future" in common.clean(m.group(1)).lower() else "current"
        elif m.group(2):
            kind = common.clean(m.group(2))
        elif m.group(3):
            block = m.group(3)
            title = common.clean((re.search(r"<h4[^>]*>(.*?)</h4>", block, re.S) or [None, ""])[1])
            f = {common.clean(k).rstrip(":").lower(): common.clean(v)
                 for k, v in re.findall(r"<strong[^>]*>(.*?)</strong>(.*?)</p>", block, re.S)}
            parts = [p.strip() for p in re.split(r"\s+-\s+", title, maxsplit=2)]
            items.append({
                "title": title,
                "parish": common.parish_of(parts[0]) if parts else None,
                "road": parts[1] if len(parts) > 1 else title,
                "where": parts[2] if len(parts) > 2 else "",
                "type": kind,  # Road closures / Delays
                "when": when,  # current / future
                "start": _date(f.get("start date")),
                "end": _date(f.get("end date")),
                "traffic": f.get("traffic details", ""),
                "promoter": f.get("promoter", ""),
                "contractor": f.get("contractor", ""),
                "description": f.get("description", ""),
            })
    return items


def main():
    res = common.get(URL)
    if not res:
        raise SystemExit("roadworks page unavailable")
    items = parse(res.text)
    print(f"{len(items)} roadworks")
    common.write_json("roadworks.json", {
        "success": True,
        "lastUpdated": common.now_iso(),
        "source": "Government of Jersey roadworks list",
        "sourceUrl": URL,
        "items": items,
    }, min_items=1, key="items")


if __name__ == "__main__":
    main()
