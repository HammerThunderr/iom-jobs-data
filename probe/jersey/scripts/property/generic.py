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
     "index": [("https://huntestates.com/properties/type/rent/{pg}", "rent"),
               ("https://huntestates.com/properties/{pg}", "sale")],
     "link": r"^https://huntestates\.com/property/[^/?#]+/?$"},
    {"name": "Slomans", "url": "https://slomans.co.uk", "code": "slomans",
     "index": [("https://slomans.co.uk/buy?page={n}", "sale"), ("https://slomans.co.uk/rent?page={n}", "rent")],
     "link": r"^https://slomans\.co\.uk/property/[^/?#]+/?$"},
    {"name": "Gaudin & Co", "url": "https://www.gaudin.je", "code": "gaudin",
     "index": [("https://www.gaudin.je/property-for-rent?page={n}", "rent", r"\b(rent|let)"),
               ("https://www.gaudin.je/commercial-for-rent?page={n}", "rent", r"\b(rent|let)"),
               ("https://www.gaudin.je/property-for-sale?page={n}", "sale", r"\bsale\b"),
               ("https://www.gaudin.je/commercial-for-sale?page={n}", "sale", r"\bsale\b")],
     "link": r"^https://www\.gaudin\.je/property/[^/?#]+/\d+/?$"},
    {"name": "Huelin Homes", "url": "https://www.huelinhomes.com", "code": "huelin",
     "index": [("https://www.huelinhomes.com/sales/p{n}", "sale"), ("https://www.huelinhomes.com/lettings/p{n}", "rent")],
     "link": r"^https://www\.huelinhomes\.com/property/[^/?#]+/?$"},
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
    {"name": "Broadlands", "url": "https://broadlandsjersey.com", "code": "broadlands",
     "index": [("https://broadlandsjersey.com/lettings/property-to-rent?page={n}", "rent"),
               ("https://broadlandsjersey.com/sales/property-for-sale?page={n}", "sale")],
     "link": r"^https://broadlandsjersey\.com/properties/(?!property/)[^/?#]+/\d+$"},
    {"name": "Le Rossignol Estates", "url": "https://www.lerestates.com", "code": "lerossignol",
     "index": [("https://www.lerestates.com/rent", "rent"), ("https://www.lerestates.com/sale", "sale")],
     "link": r"^https://www\.lerestates\.com/(?:sale|rent)/[^/?#]+$"},
    {"name": "Property Store", "url": "https://propertystorejersey.com", "code": "propertystore",
     "index": [("https://propertystorejersey.com/properties/to-let/?prop_page={n}", "rent"),
               ("https://propertystorejersey.com/properties/for-sale/?prop_page={n}", "sale")],
     "link": r"^https://propertystorejersey\.com/(?:property|rentals)/[^/?#]+/\d+/?$"},
    {"name": "Fine & Country Jersey", "url": "https://www.fineandcountry.je", "code": "fineandcountry",
     "index": [("https://www.fineandcountry.je/lettings/property-to-rent/jersey&page={n}", "rent"),
               ("https://www.fineandcountry.je/sales/property-for-sale/jersey&page={n}", "sale")],
     "link": r"^https://www\.fineandcountry\.je/property-(?:sale|letting)/[^/?#]+/\d+$"},
    {"name": "Spiffy", "url": "https://spiffy.je", "code": "spiffy",
     "index": [("https://spiffy.je/property/{pg}?department=residential-lettings", "rent"),
               ("https://spiffy.je/property/{pg}?department=residential-sales", "sale")],
     # skip "property wanted" adverts
     "link": r"^https://spiffy\.je/property/(?!page/|feed/)(?![^/]*(?:wanted|required))[^/?#]+/?$"},
    {"name": "Advance Property Management", "url": "https://www.apm.je", "code": "apm",
     "index": [("https://www.apm.je/lettings/properties/?page={n}&propind=L&orderBy=LastPutOnMarket&orderDirection=DESC&businessCategoryId=1&sortBy=newest&searchType=grid", "rent"),
               ("https://www.apm.je/sales/properties/?page={n}&propind=S&orderBy=LastPutOnMarket&orderDirection=DESC&businessCategoryId=1&sortBy=newest&searchType=grid", "sale")],
     "link": r"^https://www\.apm\.je/(?:sales|lettings)/property/\d+/[^/?#]+/?$"},
    {"name": "Select Property", "url": "https://www.selectpropertyjersey.com", "code": "select",
     "index": [("https://www.selectpropertyjersey.com/index.php/search-results/", "rent")],
     "link": r"^https://www\.selectpropertyjersey\.com/index\.php/property/[^/?#]+/?$"},
    {"name": "Solo Property", "url": "https://solo.je", "code": "solo",
     "index": [("https://solo.je/rentals", "rent")],
     "link": r"^https://solo\.je/rentals/[^/?#]+$"},
    {"name": "Clyde-Smith Property Services", "url": "https://csps.je", "code": "csps",
     "index": [("https://csps.je/property-list/", "rent")],
     "link": r"^https://csps\.je/property/[^/?#]+/?$"},
    {"name": "Knight Frank Jersey", "url": "https://www.knightfrank.co.uk", "code": "knightfrank",
     "index": [("https://www.knightfrank.co.uk/property-for-sale/jersey", "sale")],
     "link": r"^https://www\.knightfrank\.co\.uk/properties/residential/for-sale/[^/?#]+/wils\d+$"},
]
ONLY = [c for c in os.environ.get("AGENT_ONLY", "").split(",") if c]
if ONLY:
    AGENTS = [a for a in AGENTS if a["code"] in ONLY]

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
    if "{pg}" in url:  # WordPress style: /list/, /list/page/2/, ...
        return [url.replace("{pg}", "")] + [url.replace("{pg}", f"page/{n}/") for n in range(2, 31)]
    if "{n}" in url:
        return [url.format(n=n) for n in range(1, 31)]
    if "{o20}" in url:
        return [url.replace("{o20}", str(i * 20)) for i in range(0, 30)]
    return [url]


CARD_STATUS = re.compile(r"\b(sold stc|sold subject to contract|sold|under offer|let agreed|let stc|reserved)\b", re.I)


def _card_statuses(html, links, norm):
    """Status shown on each listing's card in a results page ("Sold",
    "Under Offer"), read from the stretch of page between it and its
    neighbours."""
    spots = []
    for m in re.finditer(r'href=["\']([^"\']+)["\']', html):
        l = norm(m.group(1))
        if l in links:
            spots.append((m.start(), l))
    # Each card runs from its listing's first link to the next listing's first
    # link (cards usually start with a linked photo, then the status badge).
    firsts = []
    for pos, link in spots:
        if link not in {l for _, l in firsts}:
            firsts.append((pos, link))
    out = {}
    for i, (pos, link) in enumerate(firsts):
        end = firsts[i + 1][0] if i + 1 < len(firsts) else pos + 1500
        text = common.clean(re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html[pos:end], flags=re.S | re.I))
        m = CARD_STATUS.search(text)
        out[link] = m.group(1).lower() if m else None
    return out


def discover(agent):
    """{listing url: (sale/rent, status on its card)}."""
    found = {}
    pat = re.compile(agent["link"])
    slash = agent["link"].endswith("/?$")

    def norm(h):
        l = _abs(agent["url"], h)
        return l.rstrip("/") + ("/" if slash else "") if pat.match(l) else None

    for entry in agent["index"]:
        index, kind = entry[0], entry[1]
        must = entry[2] if len(entry) > 2 else None
        seen_here = set()
        for page in _pages(index):
            res = common.get(page)
            if not res:
                break
            title = (re.search(r"<title>(.*?)</title>", res.text, re.S) or [None, ""])[1]
            if must and not re.search(must, title, re.I):
                break  # e.g. "page 2" quietly showing a different list
            links = {n for n in (norm(h) for h in re.findall(r'href=["\']([^"\']+)["\']', res.text)) if n}
            fresh = links - seen_here
            if not fresh:
                break
            seen_here |= fresh
            statuses = _card_statuses(res.text, links, norm)
            for l in fresh:
                found.setdefault(l, (kind, statuses.get(l)))
            if LIMIT and len(found) >= LIMIT * 2:
                break
        print(f"  {agent['name']} {kind}: {len(seen_here)} from {index.split('?')[0]}")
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
    html = re.sub(r"<(footer|nav)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    return common.clean(html)


BAD_ADDRESS = re.compile(r"^(£|\d[\d,]*$|key details|sold by|property (details|search)|home$|mortgage)|\b(for sale|to rent|to let)\b", re.I)


def _address(street, h1, title, url, agent=""):
    """The best short address: structured street, else the heading or page
    title, else the words of the listing's link."""
    cands = [street, h1, title.split("|")[0], title.split(" - ")[0]]
    for c in cands:
        c = re.sub(r"\s*\n\s*", ", ", (c or "").strip())
        c = re.split(r",\s*(?:Asking|Per month|£|Guide|Offers)", c)[0]
        m = re.search(r"\b(?:for sale|to rent|to let)\s+in\s+(.+)$", c, re.I)
        if m:
            c = m.group(1)
        c = re.sub(r"\s*[|–-]\s*[^|–-]*(estates?|properties|homes|agents?|& co)\s*$", "", c, flags=re.I).strip(" ,")
        first = agent.split()[0].lower() if agent else "\0"
        if c and re.search(r"[a-z]{3}", c, re.I) and not BAD_ADDRESS.search(c) and len(c) < 160 \
                and not c.lower().startswith(first) and len(c.split()) >= 2:
            return c
    parts = url.rstrip("/").split("/")
    slug = parts[-2] if parts[-1].isdigit() else parts[-1]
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
        desc = _meta(html, "og:description")
        for m in re.finditer(r"£\s?([\d,]{3,}(?:\.\d\d)?)", f"{head} {desc} {text[:6000]}"):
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
    for i, (url, (kind, card)) in enumerate(sorted(links.items())):
        if card in ("let",):
            continue  # already let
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
        if card and not f["status"]:
            f["status"] = {"sold": "Sold STC", "sold stc": "Sold STC", "sold subject to contract": "Sold STC",
                           "under offer": "Under Offer", "let agreed": "Let Agreed", "let stc": "Let Agreed",
                           "reserved": "Reserved"}.get(card)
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
