"""
scripts/cars/run.py — used cars for sale from island car dealers.

    python scripts/cars/run.py im     # Isle of Man  -> docs/cars.json
    python scripts/cars/run.py je     # Jersey       -> docs/cars.json

Each dealer is read from its own website: the stock list pages give the
links to each car, and each car's page gives the details. Most dealer sites
publish the details as schema.org data (Car / Vehicle); where they don't,
the spec table ("Mileage 35,000") and the title fill the gaps.

A dealer whose site fails keeps its cars from the last good run for up to
3 days, so one bad night doesn't empty the list. The same file is used by
Manx One (iom-jobs-data) and Jersey Now (jersey-data).
"""
import hashlib
import json
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from html import unescape
from urllib.parse import urljoin, urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# We say who we are. A dealer whose site turns this away is left out rather
# than visited in disguise.
UA_BY_ISLAND = {
    "im": "ManxOneBot/1.0 (+https://manxone.hammerlabs.app; hammerpunch786@gmail.com)",
    "je": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)",
}
UA = {"User-Agent": UA_BY_ISLAND["im"], "Accept-Language": "en-GB,en;q=0.9"}
MAX_PER_DEALER = 250
DOCS = os.environ.get("DOCS_DIR") or os.path.join(os.path.dirname(__file__), "..", "..", "docs")

# index: list pages; "{n}" is the page number (1, 2, ...) until a page adds nothing new.
# link: which links on those pages are cars.
DEALERS = {
    "im": [
        {"name": "Franklins", "code": "frk", "url": "https://www.franklins.co.im",
         "index": ["https://www.franklins.co.im/used/cars/port-erin/"],
         "link": r"^https://www\.franklins\.co\.im/cars/[^?#]+/\d+/$"},
        {"name": "Van Mossel Jacksons", "code": "vmj", "url": "https://www.vanmossel.im/jacksons",
         "index": ["https://www.vanmossel.im/jacksons/stock?type=used&page={n}"],
         "link": r"^https://www\.vanmossel\.im/jacksons/stock/\d+-[\w-]+$"},
        {"name": "Van Mossel Motor Mall", "code": "vmm", "url": "https://www.vanmossel.im/motormall",
         "index": ["https://www.vanmossel.im/motormall/stock?type=used&page={n}"],
         "link": r"^https://www\.vanmossel\.im/motormall/stock/\d+-[\w-]+$"},
        {"name": "BCC Cars", "code": "bcc", "url": "https://www.bcccars.im",
         "index": ["https://www.bcccars.im/usedcars?page={n}"],
         "link": r"^https://www\.bcccars\.im/used/[^?#]+/\d+$"},
        {"name": "Bespoke Vehicle Sales", "code": "bes", "url": "http://www.bespokegroup.im",
         "index": ["http://www.bespokegroup.im/cars-for-sale?page_cars-for-sale={n}"],
         "link": r"^https?://www\.bespokegroup\.im/car-for-sale-peel-isle-of-man/(?!reynolds)[\w-]+$"},
        {"name": "IM1 Car Centre", "code": "im1", "url": "https://www.im1.co.im",
         "index": ["https://www.im1.co.im/stock/"],
         "link": r"^https://www\.im1\.co\.im/our-cars/[\w-]+/$"},
        {"name": "Kingswood Honda", "code": "kwh", "url": "https://www.kingswood-honda.com",
         "index": ["https://www.kingswood-honda.com/pre-owned/page/{n}/"],
         "link": r"^https://www\.kingswood-honda\.com/preowned-cars/[\w-]+/$"},
        # Not included: Mylchreests and Mikes Motors turn automated visitors away;
        # Ocean Ford and BVS load their stock with scripts we can't read.
    ],
    "je": [
        {"name": "Rightcar Jersey", "code": "rcj", "url": "https://www.rightcarjersey.com",
         "index": ["https://www.rightcarjersey.com/used/cars/st.-helier/"],
         "link": r"^https://www\.rightcarjersey\.com/cars/[^?#]+/\d+/$"},
        {"name": "Castle Cars", "code": "cas", "url": "https://www.castlecarsjersey.com",
         "index": ["https://www.castlecarsjersey.com/results.php?stock=reset"],
         "link": r"^https://www\.castlecarsjersey\.com/cars/[^?#]+/\d+/$"},
        {"name": "Van Mossel Jacksons", "code": "vmj", "url": "https://www.vanmossel.je/jacksons",
         "index": ["https://www.vanmossel.je/jacksons/stock?type=used&page={n}"],
         "link": r"^https://www\.vanmossel\.je/jacksons/stock/\d+-[\w-]+$"},
        {"name": "Van Mossel Motor Mall", "code": "vmm", "url": "https://www.vanmossel.je/motormall",
         "index": ["https://www.vanmossel.je/motormall/stock?type=used&page={n}"],
         "link": r"^https://www\.vanmossel\.je/motormall/stock/\d+-[\w-]+$"},
        {"name": "TrustFord Jersey", "code": "tfj", "url": "https://www.trustfordjersey.co.uk",
         "index": ["https://www.trustfordjersey.co.uk/used-ford/Page-{n}/default/-1/-1.aspx"],
         "link": r"^https://www\.trustfordjersey\.co\.uk/used-car-details/[\w-]+/id-\d+/$"},
        {"name": "Bel Royal Motors", "code": "brm", "url": "https://belroyalmotors.com",
         "index": ["https://belroyalmotors.com/condition/used-car/page/{n}/"],
         "link": r"^https://belroyalmotors\.com/cars/[\w-]+/$"},
        {"name": "Carz", "code": "crz", "url": "https://carz.je",
         "shopify": "https://carz.je/collections/vehicles-1/products.json?limit=250"},
        {"name": "JJ Cars", "code": "jjc", "url": "https://jjcars.je",
         "index": ["https://jjcars.je/categories/signature-used-cars-for-sale-jersey-jjcars/", "https://jjcars.je/"],
         "link": r"^https://jjcars\.je/car/[\w-]+/$"},
        {"name": "Autocare", "code": "acj", "url": "https://www.autocarejersey.com",
         "index": ["https://www.autocarejersey.com/"],
         "link": r"^https://www\.autocarejersey\.com/vehicle/(?!we-buy)[\w-]+/$"},
        {"name": "Robert Linton Cars", "code": "rlc", "url": "https://robertlintoncars.co.uk",
         "index": ["https://robertlintoncars.co.uk/cars/listing"],
         "link": r"^https://(?:www\.)?robertlintoncars\.co\.uk/cars/\d{4}/[\w.-]+$"},
        # Not included: Apex Motor Group turns automated visitors away.
    ],
}

# Model names that come without the make on some dealer sites.
MODEL_MAKE = {
    "up": "Volkswagen", "golf": "Volkswagen", "polo": "Volkswagen", "transporter": "Volkswagen", "caddy": "Volkswagen", "tiguan": "Volkswagen",
    "t-roc": "Volkswagen", "t-cross": "Volkswagen", "passat": "Volkswagen", "id.3": "Volkswagen", "id.4": "Volkswagen",
    "cx-3": "Mazda", "cx-30": "Mazda", "cx-5": "Mazda", "mx-5": "Mazda", "mazda2": "Mazda", "mazda3": "Mazda",
    "fiesta": "Ford", "focus": "Ford", "kuga": "Ford", "puma": "Ford", "transit": "Ford", "ranger": "Ford", "ecosport": "Ford",
    "corsa": "Vauxhall", "astra": "Vauxhall", "mokka": "Vauxhall", "crossland": "Vauxhall", "grandland": "Vauxhall",
    "yaris": "Toyota", "aygo": "Toyota", "rav4": "Toyota", "corolla": "Toyota", "c-hr": "Toyota", "hilux": "Toyota",
    "qashqai": "Nissan", "juke": "Nissan", "micra": "Nissan", "leaf": "Nissan", "x-trail": "Nissan", "note": "Nissan",
    "picanto": "Kia", "sportage": "Kia", "ceed": "Kia", "niro": "Kia", "rio": "Kia", "sorento": "Kia", "stonic": "Kia",
    "i10": "Hyundai", "i20": "Hyundai", "i30": "Hyundai", "tucson": "Hyundai", "kona": "Hyundai", "ioniq": "Hyundai",
    "clio": "Renault", "captur": "Renault", "megane": "Renault", "zoe": "Renault", "kangoo": "Renault",
    "208": "Peugeot", "2008": "Peugeot", "308": "Peugeot", "3008": "Peugeot", "5008": "Peugeot", "partner": "Peugeot",
    "c1": "Citroen", "c3": "Citroen", "c4": "Citroen", "berlingo": "Citroen",
    "jazz": "Honda", "civic": "Honda", "cr-v": "Honda", "hr-v": "Honda", "zr-v": "Honda",
    "swift": "Suzuki", "vitara": "Suzuki", "ignis": "Suzuki", "s-cross": "Suzuki",
    "fabia": "Skoda", "octavia": "Skoda", "kodiaq": "Skoda", "karoq": "Skoda", "superb": "Skoda",
    "500": "Fiat", "panda": "Fiat", "tipo": "Fiat", "countryman": "MINI", "clubman": "MINI",
}

MAKES = ["Abarth", "Alfa Romeo", "Alpine", "Aston Martin", "Audi", "Bentley", "BMW", "BYD", "Citroen", "Citroën", "Cupra",
         "Dacia", "DFSK", "DS", "Ferrari", "Fiat", "Ford", "Genesis", "GWM", "Honda", "Hyundai", "Ineos", "Isuzu", "Jaecoo",
         "Jaguar", "Jeep", "Kia", "Lamborghini", "Land Rover", "Lexus", "Lotus", "Maserati", "Mazda", "McLaren",
         "Mercedes-Benz", "Mercedes", "MG", "MINI", "Mitsubishi", "Morgan", "Nissan", "Omoda", "Peugeot", "Polestar",
         "Porsche", "Range Rover", "Renault", "Rolls-Royce", "Seat", "SEAT", "Skoda", "Škoda", "Smart", "SsangYong", "Subaru",
         "Suzuki", "Tesla", "Toyota", "Vauxhall", "Volkswagen", "VW", "Volvo", "Xpeng", "Leapmotor", "KGM"]
MAKE_FIX = {"vw": "Volkswagen", "mercedes": "Mercedes-Benz", "citroën": "Citroen", "škoda": "Skoda", "range rover": "Land Rover",
            "mini": "MINI", "seat": "SEAT", "bmw": "BMW", "mg": "MG", "byd": "BYD", "ds": "DS", "kgm": "KGM", "gwm": "GWM", "dfsk": "DFSK"}
FUELS = [("plug-in hybrid", "Plug-in hybrid"), ("phev", "Plug-in hybrid"), ("electric+petrol", "Plug-in hybrid"), ("hybird", "Hybrid"),
         ("petrol/plugin", "Plug-in hybrid"), ("hybrid", "Hybrid"), ("hev", "Hybrid"), ("electric", "Electric"),
         ("bev", "Electric"), ("ev", "Electric"), ("diesel", "Diesel"), ("petrol", "Petrol"), ("lpg", "LPG")]


def clean(s):
    s = re.sub(r"<br\s*/?>|</(?:p|div|li|tr|td|th|dt|dd|h\d|span|label|strong|b)>", "\n", s or "", flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = unescape(unescape(s)).replace("\xa0", " ")
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r"\s*\n\s*", "\n", s).strip()


def num(v):
    try:
        return float(re.sub(r"[^\d.]", "", str(v)) or "x")
    except ValueError:
        return None


def get(session, url):
    r = session.get(url, headers=UA, timeout=(15, 40))
    r.raise_for_status()
    return r


def ld_nodes(html):
    out = []
    for block in re.findall(r"<script[^>]+application/ld\+json[^>]*>(.*?)</script>", html, re.S | re.I):
        try:
            data = json.loads(re.sub(r"[\x00-\x1f]", " ", block.strip()))
        except ValueError:
            continue
        stack = [data]
        while stack:
            x = stack.pop()
            if isinstance(x, list):
                stack += x
                continue
            if not isinstance(x, dict):
                continue
            t = x.get("@type")
            types = t if isinstance(t, list) else [t]
            if any(tt in ("Car", "Vehicle", "MotorVehicle", "Product") for tt in types if isinstance(tt, str)):
                out.append(x)
            stack += [v for k, v in x.items() if isinstance(v, (dict, list)) and k != "offers"]
    # a Car/Vehicle beats a generic Product
    out.sort(key=lambda n: 0 if n.get("@type") in ("Car", "Vehicle", "MotorVehicle") else 1)
    return out


def meta(html, prop):
    m = re.search(rf'<meta[^>]+(?:property|name)=["\']{re.escape(prop)}["\'][^>]+content=["\']([^"\']*)', html, re.I) or \
        re.search(rf'<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:property|name)=["\']{re.escape(prop)}["\']', html, re.I)
    return unescape(m.group(1)).strip() if m else ""


LABELS = {
    "mileage": r"mileage|odometer|miles",
    "year": r"year|reg(?:istration)?\.?\s*(?:date|year)?|first regist(?:ered|ration)|model year|manufactured",
    "fuel": r"fuel(?:\s*type)?",
    "transmission": r"transmission|gearbox",
    "body": r"body(?:\s*(?:type|style))?",
    "colour": r"colou?r|exterior(?:\s*colou?r)?",
    "engine": r"engine(?:\s*size)?",
    "condition": r"sales condition|sale type|condition",
    "make": r"make|manufacturer",
}
GENERIC_TITLE = re.compile(r"^(car details|car picker|vehicle details|used cars?|car sales|stock|our (?:cars|stock|vehicles)|details|isle of man|jersey)$", re.I)


LABEL_WORD = re.compile(r"(?:trim|price|colou?r|mileage|fuel(?: type)?|year|registration(?: year)?|vehicle|image|doors|seats|engine|"
                        r"transmission|gearbox|body(?: type)?|owners|location|make|model)\s*:?", re.I)


def miles_in(*texts):
    """The first plain "23,000 miles" in the texts (not a warranty or a service interval)."""
    for t in texts:
        for m in re.finditer(r"(?<![\d£.,])(\d{1,3}(?:,\d{3})+|\d{2,6})\s*(?:miles|mls)\b", t or "", re.I):
            before = (t[max(0, m.start() - 30):m.start()]).lower()
            if re.search(r"every|within|warranty|servic|up to|range|interval|cover|per year|a year|annual", before):
                continue
            v = num(m.group(1))
            if v is not None and v < 400_000:
                return v
    return None


def spec_table(text):
    """Values from "Label\\nValue" or "Label: Value" lines in the page."""
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    found = {}
    for i, line in enumerate(lines):
        for key, pat in LABELS.items():
            if key in found:
                continue
            m = re.fullmatch(rf"(?:{pat})\s*(?::\s*(.*)|\s+(\d[\d,./ ]*(?:miles|km|mi)?)|$)", line, re.I)
            if not m:
                continue
            val = (m.group(1) or m.group(2) or "").strip() or (lines[i + 1] if i + 1 < len(lines) else "")
            if val and len(val) < 40 and "{{" not in val and not LABEL_WORD.fullmatch(val) \
                    and not re.fullmatch(rf"(?:{'|'.join(LABELS.values())})\s*:?", val, re.I):
                found[key] = val
    return found


def norm_fuel(s):
    low = (s or "").lower()
    for k, v in FUELS:
        if re.search(rf"\b{re.escape(k)}\b", low):
            return v
    return None


def norm_trans(s):
    low = (s or "").lower()
    if re.search(r"\b(auto|automatic|dsg|cvt|s.?tronic|pdk|tiptronic|steptronic|dct|edc|eat\d|powershift|geartronic|tronic|e-cvt)\b", low):
        return "Automatic"
    if re.search(r"\bmanual\b", low):
        return "Manual"
    return None


def norm_make(s):
    s = (s or "").strip()
    if not s:
        return None
    low = s.lower()
    for m in sorted(MAKES, key=len, reverse=True):
        if low == m.lower() or low.startswith(m.lower() + " "):
            return MAKE_FIX.get(m.lower(), m)
    return MAKE_FIX.get(low, s.title() if s.isupper() or s.islower() else s)


def make_from_title(title):
    low = f" {title.lower()} "
    for m in sorted(MAKES, key=len, reverse=True):
        if f" {m.lower()} " in low:
            return MAKE_FIX.get(m.lower(), m)
    return None


def first_photo(html):
    """A gallery photo when the page has no og:image: the first linked or
    shown picture that isn't a logo or icon."""
    for m in re.finditer(r'(?:href|data-src|data-lazy-src|src)=["\']([^"\']+\.(?:jpe?g|png|webp)(?:\?[^"\']*)?)["\']', html, re.I):
        u = m.group(1)
        if not re.search(r"logo|icon|sprite|flag|placeholder|badge|award|banner|favicon|payment|social", u, re.I):
            return u
    return ""


def tidy_caps(title):
    """"Ford FIESTA 1.0 ..." -> "Ford Fiesta 1.0 ..." when only some words shout."""
    words = title.split()
    lower = sum(1 for w in words if any(c.islower() for c in w))
    if lower < 2:
        return title
    return " ".join(w.capitalize() if (len(w) >= 4 and w.isalpha() and w.isupper() and w not in SMALL_UPPER) else w for w in words)


def pick_title(cands, dealer_name):
    """The car's name from the candidates: split off site names ("X | Dealer"),
    skip generic headings, prefer a part that names a make."""
    first = dealer_name.split()[0].lower()
    parts = []
    for c in cands:
        for seg in re.split(r"\s+\|\s+|\s+[–—]\s+", c or ""):
            seg = re.sub(r"\*[^*]{0,40}\*", " ", seg).strip()             # *Christmas Cracker*
            seg = re.sub(r"\s+for sale\b.*$", "", seg, flags=re.I)
            seg = re.split(r"\s£\s?\d", seg)[0]                               # "... (2015) £8,995 Print ..."
            seg = re.sub(r"\s*\((?:19|20)\d\d\)\s*$", "", seg)
            seg = re.sub(r"^used\s+", "", seg, flags=re.I)
            seg = re.sub(r"^\d{4}\s*\(\d{2}\)\s*", "", seg)                # 2022 (22) Audi ...
            seg = re.sub(r"^(?:19|20)\d\d\s+(?=[A-Z])", "", seg)            # 2020 BMW 118i
            seg = re.sub(r"\s+-\s+\d{4}\s*\(\d{2}\)\s*$", "", seg)
            seg = re.sub(r"\s+(New|Used)$", "", seg)
            seg = re.sub(rf"\s+-\s+[^-]*\b(?:{re.escape(first)}|used cars?)\b[^-]*$", "", seg, flags=re.I)  # "... - iM1 Car Centre"
            seg = tidy_shouty(seg)
            seg = re.sub(r"\s+(?:19|20)\d\d$", "", seg)                       # "... Cabriolet 1991"
            seg = re.sub(r"\s+", " ", seg).strip(" -*")
            if seg and not GENERIC_TITLE.match(seg) and not seg.lower().startswith(first) and len(seg) > 3:
                parts.append(seg)
    for seg in parts:
        if make_from_title(seg):
            return seg
    return parts[0] if parts else ""


SALES_WORDS = re.compile(r"\s*\b(?:our price|now only|now on|now\b|was originally|was\b|only \d[\d,]* miles|cost £|just (?:fully )?serviced|"
                         r"recently serviced|fully serviced|full (?:\w+ )?history|zero emission|£\s?\d).*$", re.I)
SMALL_UPPER = {"TDI", "TSI", "TFSI", "AWD", "4WD", "FWD", "GT", "GTI", "AMG", "SE", "ST", "RS", "SUV", "DSG", "CVT", "HEV", "PHEV", "EV", "BMW",
               "VW", "MG", "DS", "BYD", "LE", "SR", "SRI", "TDCI", "HDI", "DCI", "CRDI", "GDI", "T-GDI", "M", "S", "R", "X", "XDRIVE", "QUATTRO"}


def tidy_shouty(seg):
    """Dealer headlines like "LATE DEAL 2021 PORSCHE MACAN ... NOW ONLY £38,950"
    become "Porsche Macan ..."."""
    seg = SALES_WORDS.sub("", seg)
    seg = re.sub(r"^(?:late deal|part-?ex(?:change)? clearance|ex-?hire|special offer|reduced|just arrived|new in)\s+", "", seg, flags=re.I)
    seg = re.sub(r"^(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)\s+)?(?:19|20)\d\d\s+", "", seg, flags=re.I)
    letters = [c for c in seg if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.7:
        plain = {"NEW", "AND", "THE", "VAN", "CAR", "FOR", "WITH", "ONE", "TWO"}
        seg = " ".join(w if (w.upper() in SMALL_UPPER or any(ch.isdigit() for ch in w) or (len(w) <= 3 and w.upper() not in plain))
                       else "-".join(p.capitalize() if p.upper() not in SMALL_UPPER else p for p in w.split("-")) for w in seg.split())
        seg = re.sub(r"\bMerc(?:-Benz)?\b", "Mercedes-Benz", seg, flags=re.I)
        seg = re.sub(r"\bVw\b", "VW", seg)
    return seg.strip(" -,")


def find_price(text):
    """The asking price near the top of the page. "£21,995 £19,995" (was /
    now) gives the lower one; "£4.991" is read as 4,991."""
    vals = []
    for m in re.finditer(r"£\s?(\d{1,3}(?:[,.]\d{3})+|\d{3,6})(?![\d,.])(?!\s*(?:p/?m\b|per month|pcm|deposit|/m\b|a month|monthly))", text[:6000]):
        v = num(m.group(1).replace(".", ","))
        if v and 300 <= v <= 900_000:
            vals.append((m.start(), v))
    if not vals:
        return None
    if len(vals) > 1 and vals[1][0] - vals[0][0] < 40 and vals[1][1] < vals[0][1]:
        return vals[1][1]
    return vals[0][1]


def parse_car(html, url, dealer):
    nodes = ld_nodes(html)
    n = nodes[0] if nodes else {}
    text = clean(re.sub(r"<(script|style|noscript|svg|nav|footer|header|form|select)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I))
    spec = spec_table(text)
    h1 = clean((re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S | re.I) or [None, ""])[1]).replace("\n", " ")
    tag = clean((re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I) or [None, ""])[1]).replace("\n", " ")
    title = pick_title([n.get("name") or "", h1, meta(html, "og:title"), tag], dealer["name"])

    brand = n.get("brand") or n.get("manufacturer")
    if isinstance(brand, dict):
        brand = brand.get("name")
    make = norm_make(brand) or norm_make(spec.get("make")) or make_from_title(title) or make_from_title(url.replace("-", " ").replace("/", " ")) \
        or next((m for w, m in MODEL_MAKE.items() if re.match(rf"{re.escape(w)}\b", title.lower())), None)
    if make and (len(title.split()) <= 1 or re.search(r"\bcar sales\b", title, re.I)):
        # "Toyota Car Sales": use the first line after the price that names the car
        pm = re.search(r"£\s?\d", text)
        after = text[pm.start():pm.start() + 1500] if pm else text[:1500]
        line = next((l for l in after.split("\n") if l.lower().startswith(make.lower() + " ") and len(l.split()) >= 3), "")
        if line:
            title = re.split(r"\s+with\s+|\.\s|,\s", line)[0][:90]
    if make and not make_from_title(title):
        title = f"{make} {title}"                                           # "Transporter 2.0 TDi" -> "Volkswagen Transporter ..."

    offers = n.get("offers") or {}
    if isinstance(offers, list):
        offers = offers[0] if offers else {}
    price = num(offers.get("price")) if isinstance(offers, dict) else None
    if not price:
        price = find_price(text)

    odo = n.get("mileageFromOdometer")
    mileage = num(odo.get("value")) if isinstance(odo, dict) else num(odo) if odo else None
    if isinstance(odo, dict) and str(odo.get("unitCode", "")).upper() in ("KMT", "KM"):
        mileage = mileage * 0.621371 if mileage else None
    if mileage is None and spec.get("mileage"):
        mileage = num(re.sub(r"\(.*?\)", "", spec["mileage"]))
        if mileage is not None and re.search(r"\bkm\b", spec["mileage"], re.I) and "mile" not in spec["mileage"].lower():
            mileage *= 0.621371
    if mileage is None:
        mileage = miles_in(meta(html, "og:title"), meta(html, "og:description"), text[:8000])

    year = None
    # The dealer's own data first: an imported car's "first registration" on the
    # island can be years after it was built.
    for v in (n.get("dateVehicleFirstRegistered"), n.get("productionDate"), n.get("vehicleModelDate"), n.get("modelDate"),
              spec.get("year"), title, n.get("name"), h1, meta(html, "og:title"), tag):
        m = re.search(r"\b(19[5-9]\d|20[0-3]\d)\b", str(v or ""))
        if m:
            year = int(m.group(1))
            break

    fuel = norm_fuel(n.get("fuelType")) or norm_fuel(spec.get("fuel")) or norm_fuel(title)
    trans = norm_trans(n.get("vehicleTransmission")) or norm_trans(spec.get("transmission")) or norm_trans(title)
    body = n.get("bodyType") or spec.get("body") or ""
    body = body if isinstance(body, str) else ""
    img = n.get("image")
    if isinstance(img, list):
        img = img[0] if img else ""
    if isinstance(img, dict):
        img = img.get("url") or img.get("contentUrl") or ""
    img = img or meta(html, "og:image") or first_photo(html)

    sold = bool(re.search(r"\b(sold|reserved|sale agreed)\b", f"{h1[:80]} {title}", re.I)) or \
        (isinstance(offers, dict) and "SoldOut" in str(offers.get("availability", "")))
    model = n.get("model") if isinstance(n.get("model"), str) else None
    config = n.get("vehicleConfiguration") if isinstance(n.get("vehicleConfiguration"), str) else ""
    if make and model and config and config.lower() not in title.lower() and len(title.split()) <= 5:
        title = f"{make} {model} {config}"                                    # "AUDI A3 2019 Grey" -> "Audi A3 1.5 TFSI ..."
    elif make and title.upper().startswith(make.upper() + " ") and title.split()[0].isupper() and make != title.split()[0]:
        title = make + title[len(make):]
    new = (spec.get("condition") or "").strip().lower() in ("new", "new car", "new cars") or \
        ("NewCondition" in str(n.get("itemCondition", "")) and mileage is not None and mileage < 100)

    return {
        "id": f"{dealer['code']}-{(re.search(r'(\d{5,})', url) or [None, hashlib.md5(url.encode()).hexdigest()[:10]])[1]}",
        "dealer": dealer["name"], "url": url,
        "title": tidy_caps(tidy_shouty(re.sub(r"\s+", " ", title)))[:120],
        "make": make, "model": model,
        "year": year,
        "price": int(price) if price else None,
        "mileage": int(round(mileage)) if mileage is not None else None,
        "fuel": fuel, "transmission": trans,
        "body": body.strip().title()[:30] or None,
        "colour": (n.get("color") or spec.get("colour") or "").strip()[:40] or None,
        "image": urljoin(url, img) if img else None,
        "sold": sold,
        "new": new,
    }


def scrape_shopify(session, dealer):
    """Dealers on Shopify publish their stock as products.json."""
    products = get(session, dealer["shopify"]).json().get("products", [])
    base = dealer["url"].rstrip("/")
    cars = []
    for p in products:
        if p.get("product_type") and p["product_type"].lower() not in ("car", "cars", "vehicle", "vehicles"):
            continue
        v = (p.get("variants") or [{}])[0]
        url = f"{base}/products/{p['handle']}"
        html = f"<h1>{p.get('title', '')}</h1>{p.get('body_html') or ''}"
        car = parse_car(html, url, dealer)
        car["id"] = f"{dealer['code']}-{p['id']}"
        car["price"] = int(float(v["price"])) if v.get("price") and float(v["price"]) >= 300 else car["price"]
        car["image"] = ((p.get("images") or [{}])[0]).get("src") or car["image"]
        cars.append(car)
    return [c["url"] for c in cars], cars


def scrape_dealer(session, dealer):
    if dealer.get("shopify"):
        links, cars = scrape_shopify(session, dealer)
        return links, [c for c in cars if not c["sold"] and c["title"]]
    pattern = re.compile(dealer["link"])
    links = []
    for tmpl in dealer["index"]:
        pages = [tmpl.replace("{n}", str(i)) for i in range(1, 31)] if "{n}" in tmpl else [tmpl]
        for page in pages:
            try:
                r = get(session, page)
            except requests.RequestException as e:
                if page == pages[0]:
                    print(f"    {page}: {e}")
                break
            found = [urljoin(r.url, unescape(h)).split("#")[0] for h in re.findall(r'href=["\']([^"\']+)', r.text)]
            new = [l for l in dict.fromkeys(found) if pattern.match(l) and l not in links]
            if not new:
                break
            links += new
            time.sleep(0.5)
        if links:
            break
    cars = []
    for url in links[:MAX_PER_DEALER]:
        try:
            car = parse_car(get(session, url).text, url, dealer)
        except requests.RequestException as e:
            print(f"    {url}: {e}")
            continue
        if car["sold"] or car["new"] or not car["title"] or not (car["price"] or car["year"] or car["mileage"]):
            continue
        cars.append(car)
        time.sleep(0.4)
    return links, cars


def main():
    island = sys.argv[1] if len(sys.argv) > 1 else "im"
    session = requests.Session()
    UA["User-Agent"] = UA_BY_ISLAND[island]
    # Some dealer sites drop the odd connection; try again a few times, slowly.
    retry = HTTPAdapter(max_retries=Retry(total=3, connect=3, backoff_factor=10, status_forcelist=(429, 502, 503, 504)))
    session.mount("https://", retry)
    session.mount("http://", retry)
    only = [c for c in os.environ.get("DEALER_ONLY", "").split(",") if c]
    path = os.path.join(DOCS, "cars.json")
    try:
        old = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    old_cars = {c["id"]: c for c in old.get("cars", [])}
    old_status = {d["code"]: d for d in old.get("dealers", [])}
    today = date.today().isoformat()

    cars, dealers = [], []
    for d in DEALERS[island]:
        if only and d["code"] not in only:
            keep = [c for c in old_cars.values() if c["dealer"] == d["name"]]
            cars += keep
            if d["code"] in old_status:
                dealers.append(old_status[d["code"]])
            continue
        print(f"  {d['name']} …")
        try:
            links, got = scrape_dealer(session, d)
        except Exception as e:  # one dealer must not stop the rest
            print(f"    failed: {e!r}")
            links, got = [], []
        status = {"name": d["name"], "code": d["code"], "url": d["url"], "count": len(got), "checked": today}
        if not got:
            # keep the last good list for a few days
            prev = old_status.get(d["code"], {})
            keep = [c for c in old_cars.values() if c["dealer"] == d["name"] and c.get("lastSeen", "") >= (date.today() - timedelta(days=3)).isoformat()]
            cars += keep
            status.update(count=len(keep), ok=False, lastOk=prev.get("lastOk"))
            print(f"    nothing found ({len(links)} links) - kept {len(keep)} from before")
        else:
            for c in got:
                prev = old_cars.get(c["id"], {})
                c["firstSeen"] = prev.get("firstSeen") or today
                c["lastSeen"] = today
                if prev.get("price") and c.get("price") and prev["price"] != c["price"]:
                    c["previousPrice"] = prev["price"]
                elif prev.get("previousPrice"):
                    c["previousPrice"] = prev["previousPrice"]
            cars += got
            status.update(ok=True, lastOk=today)
            print(f"    {len(got)} cars ({len(links)} links)")
        dealers.append(status)

    cars.sort(key=lambda c: (c.get("firstSeen", ""), c["id"]), reverse=True)
    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "island": island, "count": len(cars), "dealers": dealers, "cars": cars}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"cars.json: {len(cars)} cars from {sum(1 for d in dealers if d['count'])} dealers")


if __name__ == "__main__":
    main()
