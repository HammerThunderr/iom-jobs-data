"""Shared helpers for the Jersey Now scrapers."""

import json
import os
import re
import time
from datetime import datetime, timezone
from html import unescape

import requests

USER_AGENT = "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)"
HEADERS = {"User-Agent": USER_AGENT, "Accept-Language": "en-GB,en;q=0.9"}
TIMEOUT = 30
RETRY_WAITS = (10, 30)

DOCS = os.environ.get("DOCS_DIR") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")

PARISHES = [
    "St Helier", "St Saviour", "St Brelade", "St Clement", "Grouville", "St Martin",
    "St Lawrence", "St John", "St Mary", "St Ouen", "St Peter", "Trinity",
]


def get(url, delay=1.0, **kw):
    """GET with polite delay and a couple of retries for busy/timeouts."""
    for attempt in range(len(RETRY_WAITS) + 1):
        try:
            res = requests.get(url, headers=HEADERS, timeout=TIMEOUT, **kw)
            time.sleep(delay)
            if res.status_code == 200:
                return res
            print(f"  ! HTTP {res.status_code} {url}")
            if res.status_code != 429 and res.status_code < 500:
                return None
        except requests.RequestException as exc:
            print(f"  ! {url} -> {exc}")
        if attempt < len(RETRY_WAITS):
            time.sleep(RETRY_WAITS[attempt])
    return None


def clean(s):
    """Strip tags, decode entities, collapse whitespace."""
    s = re.sub(r"<br\s*/?>", "\n", s or "", flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = unescape(unescape(s)).replace("\xa0", " ")
    s = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\s*\n\s*", "\n", s)
    return s.strip()


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def parse_date(s, fmts=("%d %b %Y", "%d %B %Y", "%a, %d %b %Y %H:%M:%S %Z")):
    s = (s or "").strip()
    for f in fmts:
        try:
            return datetime.strptime(s, f).date().isoformat()
        except ValueError:
            pass
    return ""


# Well-known places and the parish they're in.
PLACES = {
    "castle quay": "St Helier", "havre des pas": "St Helier", "first tower": "St Helier",
    "west hill": "St Helier", "la pouquelaye": "St Helier", "town": None,
    "st aubin": "St Brelade", "les quennevais": "St Brelade", "red houses": "St Brelade",
    "la haule": "St Brelade", "noirmont": "St Brelade", "corbiere": "St Brelade", "la pulente": "St Brelade",
    "portelet": "St Brelade", "ouaisne": "St Brelade", "beaumont": "St Peter",
    "millbrook": "St Lawrence", "bel royal": "St Lawrence", "carrefour selous": "St Lawrence",
    "gorey village": "Grouville", "la rocque": "Grouville", "gorey": "Grouville",
    "rozel": "St Martin", "faldouet": "St Martin", "anne port": "St Martin",
    "five oaks": "St Saviour", "maufant": "St Saviour", "longueville": "St Saviour", "grands vaux": "St Saviour",
    "samares": "St Clement", "le hocq": "St Clement", "pontac": "St Clement", "green island": "St Clement",
    "bouley bay": "Trinity", "victoria village": "Trinity", "bonne nuit": "St John", "sion": "St John",
    "val plaisant": "St Helier", "rouge bouillon": "St Helier", "midvale road": "St Helier",
    "gloucester street": "St Helier", "westmount": "St Helier", "kensington place": "St Helier",
    "colomberie": "St Helier", "bath street": "St Helier", "queen street": "St Helier", "king street": "St Helier",
    "la motte street": "St Helier", "hope street": "St Helier", "new street": "St Helier", "great union road": "St Helier",
    "st saviours road": "St Helier", "st marks road": "St Helier", "trinity road": "St Helier", "brighton road": "St Helier",
    "la moye": "St Brelade", "st brelades bay": "St Brelade", "st brelade's bay": "St Brelade", "le hocq": "St Clement",
    "greve de lecq": "St Mary", "l'etacq": "St Ouen", "plemont": "St Ouen", "st peters valley": "St Peter",
}


def _norm(t):
    low = re.sub(r"\bsaint\b", "st", (t or "").lower())
    low = re.sub(r"\bst\.\s*", "st ", low)
    return re.sub(r"\s+", " ", re.sub(r"[-_,`]", " ", low))


def parish_of(*texts):
    """First Jersey parish named in any of the texts ("St. Helier" and
    "Saint Helier" count), else a well-known place within a parish."""
    for t in texts:
        low = _norm(t)
        for p in PARISHES:
            if re.search(r"\b" + re.escape(p.lower()) + r"\b", low):
                return p
    for t in texts:
        low = _norm(t)
        for place, p in PLACES.items():
            if p and re.search(r"\b" + re.escape(place) + r"\b", low):
                return p
    return None


def write_json(name, data, min_items=None, key=None):
    """Write docs/<name>. Refuse to overwrite a good file with an empty or
    much smaller one (a sign the source broke), unless FORCE=1."""
    path = os.path.join(DOCS, name)
    if key and min_items is not None and os.environ.get("FORCE") != "1":
        n = len(data.get(key) or [])
        old = 0
        if os.path.exists(path):
            try:
                old = len(json.load(open(path)).get(key) or [])
            except Exception:
                old = 0
        if n < min_items or (old and n < old * 0.5):
            raise SystemExit(f"Refusing to write {name}: {n} {key} (was {old}).")
    os.makedirs(DOCS, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"Wrote {path}")
