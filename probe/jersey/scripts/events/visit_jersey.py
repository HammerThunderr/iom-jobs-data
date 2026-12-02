"""What's on in Jersey, from Visit Jersey's public events listings
(jersey.com). Visit Jersey collects events from venues, parishes, charities
and organisers across the island. Every event links back to its listing."""

import json
import os
import re
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

API = "https://www.jersey.com/wp-json/wp/v2/events"


def _d(s):
    s = str(s or "")
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if re.fullmatch(r"\d{8}", s) else ""


def _image(acf):
    for key in ("header_image_data", "gallery_images_data"):
        try:
            imgs = json.loads(acf.get(key) or "[]")
        except ValueError:
            imgs = []
        for i in imgs:
            url = (i or {}).get("url", "")
            if url.startswith("https://"):
                # a smaller copy from the same image service
                return url.replace("/image/upload/", "/image/upload/c_fill,w_800,h_450,q_auto,f_auto/")
    return ""


def convert(e, today):
    a = e.get("acf") or {}
    dates = sorted(
        ({"date": _d(x.get("date")), "start": (x.get("start_time") or "")[:5], "end": (x.get("end_time") or "")[:5]}
         for x in (a.get("event_dates") or []) if isinstance(x, dict) and _d(x.get("date"))),
        key=lambda x: (x["date"], x["start"]),
    )
    if not dates or dates[-1]["date"] < today:
        return None
    addr = a.get("address") or {}
    loc = a.get("map_location") or {}
    venue = (addr.get("place_name") or a.get("display_name") or loc.get("name") or "").strip()
    address = ", ".join(x.strip() for x in (addr.get("address_line_1"), addr.get("postcode")) if x and x.strip())
    price_from = a.get("from_price")
    try:
        price_from = float(price_from) if str(price_from).strip() != "" else None
    except ValueError:
        price_from = None
    try:
        price_to = float(a.get("price_to")) if str(a.get("price_to") or "").strip() else None
    except ValueError:
        price_to = None
    title = common.clean(a.get("title") or e["title"]["rendered"])
    return {
        "id": str(e["id"]),
        "slug": e["slug"],
        "title": title,
        "summary": common.clean(a.get("short_description") or "")[:600],
        "categories": [t.get("label") for t in (a.get("type") or []) if isinstance(t, dict) and t.get("label")],
        "dates": dates,
        "start": dates[0]["date"],
        "end": dates[-1]["date"],
        "venue": venue,
        "address": address,
        "parish": common.parish_of(loc.get("state"), loc.get("city_short"), venue, address, loc.get("address")),
        "lat": float(a["map_location_lat"]) if a.get("map_location_lat") else None,
        "lng": float(a["map_location_lng"]) if a.get("map_location_lng") else None,
        "priceFrom": price_from,
        "priceTo": price_to,
        "booking": any((b or {}).get("value") == "booking-needed" for b in (a.get("booking_information") or [])),
        "website": a.get("website") or "",
        "organiser": (a.get("display_name") or "").strip(),
        "phone": ((a.get("telephone_number") or {}).get("formatted") or ""),
        "bus": [str(b.get("value")).upper() for b in (a.get("bus_routes") or []) if isinstance(b, dict) and b.get("value")],
        "facilities": [f.get("label") for f in (a.get("key_facilities") or []) if isinstance(f, dict) and f.get("label")],
        "image": _image(a),
        "url": e["link"],
    }


def main():
    today = date.today().isoformat()
    events = []
    for page in range(1, 20):
        res = common.get(f"{API}?per_page=100&page={page}")
        if not res:
            break
        batch = res.json()
        if not batch:
            break
        for e in batch:
            ev = convert(e, today)
            if ev:
                events.append(ev)
        if page >= int(res.headers.get("X-WP-TotalPages") or 1):
            break
    events.sort(key=lambda e: (e["start"], e["dates"][0]["start"], e["title"]))
    common.write_json("events.json", {
        "success": True,
        "lastUpdated": common.now_iso(),
        "source": "Visit Jersey (jersey.com)",
        "sourceUrl": "https://www.jersey.com/things-to-do/events/listings/",
        "totalCount": len(events),
        "events": events,
    }, min_items=5, key="events")


if __name__ == "__main__":
    main()
