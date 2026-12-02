"""Agents whose websites run on Acquaint CRM.

Each publishes every listing in an RSS feed (/images/<CODE>/rss.xml); the
listing page itself has the price, beds/baths, type, address, the Jersey
housing qualification and the status (e.g. "Qualified - Under Offer").
"""

import json
import re
from html import unescape

import common

AGENTS = [
    {"name": "Quemard Estates", "url": "https://www.quemard.je", "code": "QUEM"},
    {"name": "Prestige Properties", "url": "https://www.prestige.je", "code": "PRES"},
    {"name": "Keys Properties", "url": "https://www.keys.je", "code": "ADKP"},
    {"name": "Lyons Estates", "url": "https://www.lyonsestates.co.uk", "code": "LYON"},
    {"name": "Bridle Estates", "url": "https://www.bridle.je", "code": "BEST"},
    {"name": "Rockproperty", "url": "https://www.rockproperty.co.uk", "code": "ROCP"},
    {"name": "Mulberry Property Management", "url": "https://www.mulberry.co.je", "code": "MULB"},
]

# Jersey's Control of Housing and Work Law categories, as agents write them.
QUALIFICATIONS = [
    ("first time buyer", "First-time buyer"),
    ("first-time buyer", "First-time buyer"),
    ("entitled for work", "Entitled for work"),
    ("entitled", "Entitled"),
    ("qualified", "Entitled"),  # older name for Entitled
    ("licensed", "Licensed"),
    ("registered", "Registered"),
]

STATUSES = [
    ("sold stc", "Sold STC"), ("sold", "Sold"), ("under offer", "Under Offer"),
    ("let agreed", "Let Agreed"), ("let", "Let"), ("reserved", "Reserved"),
    ("available", "Available"),
]

COMMERCIAL = ("commercial", "office", "retail", "shop", "warehouse", "industrial",
              "restaurant", "hotel", "business", "storage", "unit")
LAND = ("land", "plot", "site", "field")


def _num(s):
    try:
        return float(re.sub(r"[^\d.]", "", s))
    except ValueError:
        return None


def _rss_items(agent):
    res = common.get(f"{agent['url']}/images/{agent['code']}/rss.xml")
    if not res:
        raise RuntimeError("feed unavailable")
    xml = res.content.decode("utf-8", "replace")
    items = []
    for it in re.findall(r"<item>(.*?)</item>", xml, re.S):
        title = unescape(re.search(r"<title>(.*?)</title>", it, re.S).group(1)).replace("Â£", "£")
        link = re.search(r"<link>(.*?)</link>", it, re.S).group(1).strip()
        items.append((title.strip(), link))
    return items


def _from_title(title):
    """'3 Bedroom Semi-Detached, St Saviour £498,000.00'."""
    m = re.match(r"(\d+) Bedroom ([^,]+),\s*(.*?)\s*£([\d,\.]+)\s*$", title)
    if not m:
        return {}
    return {"bedrooms": int(m.group(1)) or None, "type": m.group(2).strip(),
            "place": m.group(3).strip(), "price": _num(m.group(4))}


def _detail(url):
    res = common.get(url, delay=0.8)
    if not res:
        return {}
    t = res.text
    out = {}
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for node in data.get("@graph", [data]):
            if node.get("@type") == "Place":
                a = node.get("address") or {}
                out["street"] = a.get("streetAddress") or ""
                out["locality"] = a.get("addressLocality") or ""
                out["postcode"] = a.get("postalCode") or None
            if node.get("@type") == "Offer" and node.get("price"):
                out["price"] = _num(str(node["price"]))
    m = re.search(r'lblPropertyType">([^<]*)<', t)
    if m:
        out["typeLong"] = common.clean(m.group(1))
    for key, icon in (("bedrooms", "bedrooms"), ("bathrooms", "bathrooms")):
        m = re.search(rf'icon-{icon}"></i>\s*(\d+)', t)
        if m:
            out[key] = int(m.group(1)) or None
    m = re.search(r"<h2>\s*Price\s*(.*?)</h2>", t, re.S)
    if m:
        out["priceLine"] = common.clean(m.group(1))
    return out


def _category(type_text, title):
    low = f"{type_text} {title}".lower()
    if any(re.search(rf"\b{w}\b", low) for w in LAND) and "bedroom" not in low.replace("0 bedroom", ""):
        return "land"
    if any(re.search(rf"\b{w}\b", low) for w in COMMERCIAL):
        return "commercial"
    return "residential"


def scrape(agent):
    out = []
    items = _rss_items(agent)
    print(f"  {agent['name']}: {len(items)} in feed")
    for title, link in items:
        sale = "-for-sale-" in link.lower()
        rent = "-for-rent-" in link.lower()
        if not (sale or rent):
            continue
        t = _from_title(title)
        d = _detail(link)
        line = (d.get("priceLine") or "").lower()
        status = next((v for k, v in STATUSES if re.search(rf"\b{k}\b", line)), None)
        if status in ("Sold", "Let"):
            continue  # gone
        qual = next((v for k, v in QUALIFICATIONS if k in line), None) if sale else None
        price = d.get("price") or t.get("price")
        if price is not None and price < (100 if rent else 10000):
            price = None  # placeholder prices like £1
        type_text = d.get("typeLong") or t.get("type") or ""
        place = d.get("locality") or t.get("place") or ""
        address = ", ".join(x for x in (d.get("street"), place) if x)
        pid = re.search(r"pi-([A-Za-z]+\d+)", link)
        out.append({
            "id": f"{agent['code'].lower()}-{pid.group(1).lower() if pid else abs(hash(link))}",
            "agent": agent["name"],
            "url": link,
            "category": _category(type_text, title),
            "listingType": "rent" if rent else "sale",
            "price": int(price) if price else None,
            "priceQualifier": ("pcm" if rent else "asking") if price else "poa",
            "bedrooms": d.get("bedrooms") or t.get("bedrooms"),
            "bathrooms": d.get("bathrooms"),
            "propertyType": type_text.split(",")[0].strip().lower() or None,
            "address": address,
            "locality": place,
            "parish": common.parish_of(place, link, address),
            "postcode": d.get("postcode"),
            "qualification": qual,
            "status": status if status not in (None, "Available") else None,
        })
    return out
