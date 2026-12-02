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


def parish_of(*texts):
    """First Jersey parish named in any of the texts ("St. Helier" and
    "Saint Helier" count)."""
    for t in texts:
        low = re.sub(r"\bsaint\b", "st", (t or "").lower()).replace("st.", "st")
        low = re.sub(r"[-_]", " ", low)
        for p in PARISHES:
            if re.search(r"\b" + re.escape(p.lower()) + r"\b", low):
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
