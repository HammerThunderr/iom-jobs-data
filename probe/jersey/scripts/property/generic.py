"""Agents with their own websites (not Acquaint).

Each agent is described by the pages that list its sales and lettings and the
shape of its listing links. Listing pages are then read for the facts, from
structured data where the site provides it (JSON-LD, Open Graph) and from the
page text otherwise.
"""

import json
import os
import re
from html import unescape
from urllib.parse import urljoin

import common

LIMIT = int(os.environ.get("AGENT_LIMIT", "0"))  # test runs: listings per agent
SAVE = os.environ.get("SAVE_PAGES")  # test runs: folder to keep pages in

# index: [(url, "sale"|"rent")]; "{n}" in a url is the page number (1, 2, …)
AGENTS = [
    {"name": "Indigo Estates", "url": "https://indigo.je", "code": "indigo",
     "index": [("https://indigo.je/property-search/page/{n}/?department=residential-sales", "sale"),
               ("https://indigo.je/property-search/page/{n}/?department=residential-lettings", "rent")],
     "link": r"^https://indigo\.je/property/[^/?#]+/?$"},
    {"name": "Hunt Estates", "url": "https://huntestates.com", "code": "hunt",
     # rentals first: the main list mixes both, and the first kind seen wins
     "index": [("https://huntestates.com/properties/type/rent/page/{n}/", "rent"),
               ("https://huntestates.com/properties/page/{n}/", "sale")],
     "link": r"^https://huntestates\.com/property/[^/?#]+/?$"},
    {"name": "Slomans", "url": "https://slomans.co.uk", "code": "slomans",
     "index": [("https://slomans.co.uk/buy?page={n}", "sale"), ("https://slomans.co.uk/rent?page={n}", "rent")],
     "link": r"^https://slomans\.co\.uk/property/[^/?#]+/?$"},
    {"name": "Gaudin & Co", "url": "https://www.gaudin.je", "code": "gaudin",
     "index": [("https://www.gaudin.je/property-for-sale?page={n}", "sale"),
               ("https://www.gaudin.je/property-for-rent?page={n}", "rent"),
               ("https://www.gaudin.je/commercial-for-sale?page={n}", "sale"),
               ("https://www.gaudin.je/commercial-for-rent?page={n}", "rent")],
     "link": r"^https://www\.gaudin\.je/property/[^/?#]+/\d+/?$"},
    {"name": "Huelin Homes", "url": "https://www.huelinhomes.com", "code": "huelin",
     "index": [("https://www.huelinhomes.com/sales/p{n}", "sale"), ("https://www.huelinhomes.com/lettings/p{n}", "rent")],
     "link": r"^https://www\.huelinhomes\.com/property/[^/?#]+/?$"},
    {"name": "Reside Estates", "url": "https://reside.je", "code": "reside",
     "index": [("https://reside.je/properties/?status=for-sale&paged={n}", "sale"),
               ("https://reside.je/properties/?status=to-let&paged={n}", "rent")],
     "link": r"^https://reside\.je/properties/[^/?#]+/?$"},
    {"name": "Red Properties", "url": "https://www.redproperties.je", "code": "red",
     "index": [("https://www.redproperties.je/properties-for-sale?start={o20}", "sale"),
               ("https://www.redproperties.je/properties-to-let?start={o20}", "rent")],
     "link": r"^https://www\.redproperties\.je/properties-(?:for-sale|to-let)/property/[^/?#]+$"},
    {"name": "Watson Homes", "url": "https://www.watsonhomes.je", "code": "watson",
     "index": [("https://www.watsonhomes.je/properties-for-sale?start={o20}", "sale"),
               ("https://www.watsonhomes.je/properties-to-let?start={o20}", "rent")],
     "link": r"^https://www\.watsonhomes\.je/properties-(?:for-sale|to-let)/property/[^/?#]+$"},
    {"name": "Finders Keepers", "url": "https://www.finderskeepers.je", "code": "finders",
     "index": [("https://www.finderskeepers.je/sales/", "sale"), ("https://www.finderskeepers.je/lettings/", "rent")],
     "link": r"^https://www\.finderskeepers\.je/property/[^/?#]+/?$"},
    {"name": "ND Estates", "url": "https://ndestates.com", "code": "nd",
     "index": [("https://ndestates.com/properties/for-sale?page={n}", "sale"),
               ("https://ndestates.com/properties/for-rent?page={n}", "rent")],
     "link": r"^https://ndestates\.com/properties/(?!for-sale$|for-rent$|featured|compare$|sold$|let$)[^/?#]+$"},
    {"name": "Dandara Living", "url": "https://dandararentals.com", "code": "dandara",
     "index": [("https://dandararentals.com/location/jersey/", "rent")],
     "link": r"^https://dandararentals\.com/property-to-rent/jersey-[^/?#]+/?$"},
    {"name": "Pinnacle Estates", "url": "https://www.pinnacle.je", "code": "pinnacle",
     "index": [("https://www.pinnacle.je/property-listings", "sale")],
     "link": r"^https://www\.pinnacle\.je/property-listings/property-\d+$"},
]

PROPERTY_TYPES = ["detached bungalow", "semi-detached", "semi detached", "terraced", "townhouse",
                  "town house", "penthouse", "apartment", "flat", "bungalow", "cottage", "farmhouse",
                  "studio", "maisonette", "duplex", "detached", "house", "office", "retail",
                  "warehouse", "land", "plot"]
QUALIFICATIONS = [
    ("first time buyer", "First-time buyer"), ("first-time buyer", "First-time buyer"), ("ftb", "First-time buyer"),
    ("entitled for work", "Entitled for work"), ("entitled", "Entitled"), ("qualified", "Entitled"),
    ("licensed", "Licensed"), ("registered", "Registered"),
]
STATUSES = [("sold stc", "Sold STC"), ("sold subject to contract", "Sold STC"), ("under offer", "Under Offer"),
            ("let agreed", "Let Agreed"), ("reserved", "Reserved")]
GONE = re.compile(r"\b(this property (?:has been|is) (?:sold|let)|no longer available)\b", re.I)


def _abs(base, href):
    return urljoin(base + "/", unescape(href)).split("#", 1)[0]


def _pages(url):
    if "{n}" in url:
        return [url.format(n=n) for n in range(1, 31)]
    if "{o20}" in url:
        return [url.replace("{o20}", str(i * 20)) for i in range(0, 30)]
    return [url]


def discover(agent):
    found = {}
    pat = re.compile(agent["link"])
    for index, kind in agent["index"]:
        seen_here = set()
        for page in _pages(index):
            res = common.get(page)
            if not res:
                break
            links = {_abs(agent["url"], h) for h in re.findall(r'href=["\']([^"\']+)["\']', res.text)}
            links = {l.rstrip("/") + ("/" if agent["link"].endswith("/?$") else "") for l in links if pat.match(l)}
            fresh = links - seen_here
            if not fresh:
                break
            seen_here |= fresh
            for l in fresh:
                found.setdefault(l, kind)
            if LIMIT and len(found) >= LIMIT * 2:
                break
        print(f"  {kind}: {len(seen_here)} from {index.split('?')[0]}")
    return found


def _jsonld(html):
    out = []
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(block.strip())
        except ValueError:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                out.append(node)
                stack.extend(v for v in node.values() if isinstance(v, (dict, list)))
            elif isinstance(node, list):
                stack.extend(node)
    return out


def _meta(html, prop):
    m = re.search(rf'<meta[^>]+(?:property|name)=["\']{re.escape(prop)}["\'][^>]+content=["\']([^"\']*)', html, re.I) or \
        re.search(rf'<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:property|name)=["\']{re.escape(prop)}["\']', html, re.I)
    return unescape(m.group(1)).strip() if m else ""


def _num(s):
    try:
        return float(re.sub(r"[^\d.]", "", str(s)))
    except ValueError:
        return None


def _main_text(html):
    html = re.sub(r"<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<(header|footer|nav)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    return common.clean(html)


BAD_ADDRESS = re.compile(r"^(£|\d[\d,]*$|key details|sold by|property (details|search)|home$)|\b(for sale|to rent|to let)\b", re.I)


def _address(street, h1, title, url, agent=""):
    """The best short address: structured street, else the heading or page
    title, else the words of the listing's link."""
    cands = [street, h1, title.split("|")[0], title.split(" - ")[0]]
    for c in cands:
        c = re.sub(r"\s*\n\s*", ", ", (c or "").strip())
        c = c.split(", Asking")[0].split(", Per month")[0]
        c = re.sub(r"\s*[|–-]\s*[^|–-]*(estates?|properties|homes|agents?|& co)\s*$", "", c, flags=re.I).strip(" ,")
        first = agent.split()[0].lower() if agent else "\0"
        if c and re.search(r"[a-z]{3}", c, re.I) and not BAD_ADDRESS.search(c) and len(c) < 160 \
                and not c.lower().startswith(first) and len(c.split()) >= 2:
            return c
    slug = url.rstrip("/").rsplit("/", 1)[-1]
    slug = re.sub(r"-\d{4,}$", "", slug)
    small = {"de", "la", "du", "des", "le", "les", "of", "and", "l", "d"}
    words = " ".join(w if w in small else w.capitalize() for w in slug.split("-"))
    return "" if re.match(r"(?i)property( \d+)?$", words) else words


def parse(html, url, kind, agent=""):
    """Facts from one listing page."""
    title = _meta(html, "og:title") or common.clean((re.search(r"<title>(.*?)</title>", html, re.S) or [None, ""])[1])
    h1 = common.clean((re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S) or [None, ""])[1])
    text = _main_text(html)
    head = f"{h1} {title}"
    info = {"price": None, "beds": None, "baths": None, "street": "", "locality": "", "postcode": None}

    for node in _jsonld(html):
        types = node.get("@type")
        types = " ".join(types) if isinstance(types, list) else str(types or "")
        if re.search(r"Organization|Agent|LocalBusiness|WebSite|WebPage|Person|Breadcrumb|ImageObject|SearchAction", types):
            continue  # the agent's own office address etc., not the listing
        offers = node.get("offers")
        for o in (offers if isinstance(offers, list) else [offers]):
            if isinstance(o, dict) and o.get("price") and not info["price"]:
                info["price"] = _num(o["price"])
        if node.get("@type") == "Offer" and node.get("price") and not info["price"]:
            info["price"] = _num(node["price"])
        a = node.get("address")
        if isinstance(a, dict) and not info["street"]:
            info["street"] = a.get("streetAddress") or ""
            info["locality"] = a.get("addressLocality") or ""
            info["postcode"] = a.get("postalCode") or None
        for k in ("numberOfBedrooms", "numberOfRooms"):
            if node.get(k) and not info["beds"]:
                info["beds"] = int(_num(node[k]) or 0) or None
        if node.get("numberOfBathroomsTotal") and not info["baths"]:
            info["baths"] = int(_num(node["numberOfBathroomsTotal"]) or 0) or None

    if not info["price"]:
        # the first £ amount near the top of the page that looks like a price
        lo = 300 if kind == "rent" else 20000
        for m in re.finditer(r"£\s?([\d,]{3,}(?:\.\d\d)?)", f"{head} {text[:3000]}"):
            v = _num(m.group(1))
            if v and lo <= v <= (50000 if kind == "rent" else 60_000_000):
                info["price"] = v
                break
    low = f"{head} {text[:2500]}".lower()
    if not info["beds"]:
        m = re.search(r"(\d+)\s*(?:double\s+)?bed(?:room)?s?\b", low)
        info["beds"] = int(m.group(1)) if m and 0 < int(m.group(1)) < 20 else None
    if not info["baths"]:
        m = re.search(r"(\d+)\s*bath(?:room)?s?\b", low)
        info["baths"] = int(m.group(1)) if m and 0 < int(m.group(1)) < 15 else None

    ptype = next((t for t in PROPERTY_TYPES if re.search(rf"\b{t}\b", head.lower())), None) or \
        next((t for t in PROPERTY_TYPES if re.search(rf"\b{t}\b", low)), None)
    # Housing status and sale status: only close to the title or the price, so
    # a site-wide search filter ("First time buyer") isn't mistaken for it.
    near = head.lower()
    pm = re.search(r"£\s?[\d,]{3,}", text)
    if pm:
        near += " " + text[max(0, pm.start() - 250):pm.end() + 350].lower()
    qual = next((v for k, v in QUALIFICATIONS if re.search(rf"\b{k}\b", near)), None) if kind == "sale" else None
    status = next((v for k, v in STATUSES if k in near), None)
    address = _address(info["street"], h1, title, url, agent)
    parish = common.parish_of(info["locality"], address, h1, title, url)
    category = "residential"
    if ptype in ("office", "retail", "warehouse") or re.search(r"\b(commercial|offices?|retail|shop|warehouse|industrial)\b", head.lower()):
        category = "commercial"
    elif ptype in ("land", "plot") and not info["beds"]:
        category = "land"
    return {
        "price": int(info["price"]) if info["price"] else None,
        "bedrooms": info["beds"], "bathrooms": info["baths"],
        "propertyType": ("semi-detached" if ptype == "semi detached" else ptype),
        "address": address[:140], "locality": info["locality"] or parish or "",
        "parish": parish, "postcode": info["postcode"],
        "qualification": qual, "status": status, "category": category,
        "gone": bool(GONE.search(text[:3000])),
        "jersey": "jersey" in low or bool(parish),
    }


def scrape(agent):
    links = discover(agent)
    out = []
    for i, (url, kind) in enumerate(sorted(links.items())):
        if LIMIT and i >= LIMIT:
            break
        res = common.get(url, delay=0.8)
        if not res:
            continue
        if SAVE:
            os.makedirs(SAVE, exist_ok=True)
            open(os.path.join(SAVE, f"{agent['code']}-{i}.html"), "w").write(res.text)
        f = parse(res.text, url, kind, agent["name"])
        if not f["address"]:
            f["address"] = f["parish"] or "Jersey"
        if f.pop("gone") or not f.pop("jersey"):
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", url.lower().rstrip("/").rsplit("/", 1)[-1])[:60]
        out.append({
            "id": f"{agent['code']}-{slug}",
            "agent": agent["name"],
            "url": url,
            "listingType": kind,
            "priceQualifier": ("pcm" if kind == "rent" else "asking") if f["price"] else "poa",
            **f,
        })
    return out
