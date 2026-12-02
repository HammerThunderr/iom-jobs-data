"""Jersey news headlines from local publishers' public RSS feeds. Only the
headline, a one-line summary, the time and a link to the full story are
kept — readers go to the publisher to read it."""

import os
import re
import sys
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

FEEDS = [
    {"source": "BBC News", "url": "https://feeds.bbci.co.uk/news/world/europe/jersey/rss.xml"},
    {"source": "Jersey Evening Post", "url": "https://jerseyeveningpost.com/news/feed/"},
    {"source": "Bailiwick Express", "url": "https://www.bailiwickexpress.com/feed/",
     # covers both islands: keep Jersey stories only
     "keep": lambda link, cats: "-je/" in link or "jsy" in " ".join(cats).lower() or "jersey" in " ".join(cats).lower(),
     "drop": lambda link, cats: "-ge/" in link},
    {"source": "Channel 103", "url": "https://www.channel103.com/news/jersey/feed.xml"},
    {"source": "Government of Jersey", "url": "https://www.gov.je/RSSFeeds/RSSNews.rss"},
]
KEEP_DAYS = 10
MAX_ITEMS = 200


def _tag(item, name):
    m = re.search(rf"<{name}[^>]*>(.*?)</{name}>", item, re.S)
    if not m:
        return ""
    return m.group(1).replace("<![CDATA[", "").replace("]]>", "").strip()


def _image(item):
    m = re.search(r'<media:(?:thumbnail|content)[^>]+url="([^"]+)"', item) or \
        re.search(r'<enclosure[^>]+url="([^"]+)"[^>]+type="image', item) or \
        re.search(r'<img[^>]+src="(https://[^"]+)"', _tag(item, "description") + _tag(item, "content:encoded"))
    return m.group(1).replace("&amp;", "&") if m else ""


def read(feed):
    res = common.get(feed["url"])
    if not res:
        return []
    xml = res.content.decode("utf-8", "replace")
    out = []
    for item in re.findall(r"<item[ >](.*?)</item>", xml, re.S):
        link = common.clean(_tag(item, "link")).split("?utm_")[0]
        title = common.clean(_tag(item, "title"))
        cats = [common.clean(c.replace("<![CDATA[", "").replace("]]>", "")) for c in re.findall(r"<category[^>]*>(.*?)</category>", item, re.S)]
        if not link or not title:
            continue
        if feed.get("drop") and feed["drop"](link, cats):
            continue
        if feed.get("keep") and not feed["keep"](link, cats):
            continue
        try:
            when = parsedate_to_datetime(_tag(item, "pubDate")).astimezone(timezone.utc)
        except (TypeError, ValueError):
            when = datetime.now(timezone.utc)
        summary = common.clean(_tag(item, "description"))
        summary = re.sub(r"\s*The post .* appeared first on .*$", "", summary).strip()
        out.append({
            "title": title,
            "summary": summary[:280],
            "link": link,
            "source": feed["source"],
            "published": when.replace(microsecond=0).isoformat(),
            "image": _image(item),
        })
    print(f"  {feed['source']}: {len(out)}")
    return out


def _key(title):
    return re.sub(r"[^a-z0-9 ]", "", title.lower().replace("watch:", "").replace("listen:", "")).strip()[:70]


def main():
    cutoff = datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)
    items, seen, sources = [], set(), []
    for feed in FEEDS:
        got = read(feed)
        sources.append({"source": feed["source"], "count": len(got)})
        items += got
    items.sort(key=lambda i: i["published"], reverse=True)
    out = []
    for i in items:
        k = _key(i["title"])
        if k in seen or i["published"] < cutoff.isoformat():
            continue
        seen.add(k)
        out.append(i)
    common.write_json("news.json", {
        "success": True,
        "lastUpdated": common.now_iso(),
        "sources": sources,
        "items": out[:MAX_ITEMS],
    }, min_items=5, key="items")


if __name__ == "__main__":
    main()
