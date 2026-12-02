"""Places to eat, drink and stay, and things to see and do, from Visit
Jersey's public listings (jersey.com). Writes docs/places.json (food and
drink, accommodation) and docs/visitor.json (attractions, activities,
points of interest such as beaches and headlands). Every entry links back
to its Visit Jersey listing."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

API = "https://www.jersey.com/wp-json/wp/v2/"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "events"))
from visit_jersey import _image  # noqa: E402

PARISH_SLUGS = {p.lower().replace(" ", "-"): p for p in common.PARISHES}


def _labels(v):
    if isinstance(v, dict):
        v = [v]
    return [x.get("label") for x in (v or []) if isinstance(x, dict) and x.get("label")]


def _num(v):
    try:
        return float(v) if v is not None and str(v).strip() not in ("", "0") else None
    except (TypeError, ValueError):
        return None


def convert(e, kind):
    a = e.get("acf") or {}
    title = common.clean(a.get("title") or e["title"]["rendered"])
    addr = a.get("address") if isinstance(a.get("address"), dict) else {}
    loc = a.get("map_location") if isinstance(a.get("map_location"), dict) else {}
    par = a.get("parish") if isinstance(a.get("parish"), dict) else {}
    address = ", ".join(x.strip() for x in (addr.get("address_line_1"), addr.get("address_line_2"), addr.get("postcode"))
                        if x and x.strip() and x.strip().lower() != "jersey")
    parish = PARISH_SLUGS.get(str(par.get("value") or "").replace("st-", "st-")) or common.parish_of(
        par.get("label"), loc.get("state"), address, loc.get("address"), title)
    tel = a.get("telephone_number") if isinstance(a.get("telephone_number"), dict) else {}
    phone = (tel.get("formatted") or "").replace("+1 (0) ", "+44 (0) ")
    out = {
        "id": str(e["id"]),
        "kind": kind,
        "name": title,
        "summary": common.clean(a.get("short_description") or "")[:500],
        "types": _labels(a.get("type")),
        "subTypes": _labels(a.get("sub_type")),
        "facilities": _labels(a.get("key_facilities")),
        "location": _labels(a.get("location")),
        "address": address,
        "parish": parish,
        "lat": _num(a.get("map_location_lat")),
        "lng": _num(a.get("map_location_lng")),
        "phone": phone,
        "website": (a.get("website") or "").strip(),
        "priceFrom": _num(a.get("price_from") or a.get("low_season_rate")),
        "priceTo": _num(a.get("price_to") or a.get("high_season_rate")),
        "freeEntry": "free-entry" in [x.get("value") for x in (a.get("booking_information") or []) if isinstance(x, dict)],
        "image": _image(a),
        "url": e["link"],
    }
    if kind == "food":
        out["cuisine"] = _labels(a.get("cuisine"))
        out["meals"] = _labels(a.get("meal_type"))
    if kind == "stay":
        out["style"] = _labels(a.get("style"))
        rating = a.get("aa_rating") if isinstance(a.get("aa_rating"), dict) else {}
        out["rating"] = "" if (rating.get("label") or "").lower().startswith("no") else (rating.get("label") or "")
    return out


def fetch(post_type, kind):
    items = []
    for page in range(1, 30):
        res = common.get(f"{API}{post_type}?per_page=100&page={page}&lang=en")
        if not res:
            break
        batch = res.json()
        if not isinstance(batch, list) or not batch:
            break
        items += [convert(e, kind) for e in batch if e.get("lang", "en") == "en"]
        if page >= int(res.headers.get("X-WP-TotalPages") or 1):
            break
    print(f"{post_type}: {len(items)}")
    return items


def main():
    places = fetch("food-and-drink", "food") + fetch("accommodation", "stay")
    places.sort(key=lambda p: p["name"].lower())
    common.write_json("places.json", {
        "success": True, "lastUpdated": common.now_iso(),
        "source": "Visit Jersey (jersey.com)", "sourceUrl": "https://www.jersey.com/",
        "totalCount": len(places), "places": places,
    }, min_items=50, key="places")
    visitor = fetch("attractions", "attraction") + fetch("activities", "activity") + fetch("points-of-interest", "poi")
    visitor.sort(key=lambda p: p["name"].lower())
    common.write_json("visitor.json", {
        "success": True, "lastUpdated": common.now_iso(),
        "source": "Visit Jersey (jersey.com)", "sourceUrl": "https://www.jersey.com/things-to-do/",
        "totalCount": len(visitor), "items": visitor,
    }, min_items=30, key="items")


if __name__ == "__main__":
    main()
