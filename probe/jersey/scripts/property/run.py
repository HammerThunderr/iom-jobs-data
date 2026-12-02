"""Jersey property listings from estate agents' own websites.

FACTS ONLY: price, beds, baths, type, address, parish, housing
qualification, status, agent and a link back to the agent. No descriptions
or photos are stored.

Agents are grouped by the website system they use, so one parser covers
several agents. More systems are added in agents/ as they're written.
"""

import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import common  # noqa: E402
import acquaint  # noqa: E402
import generic  # noqa: E402

DISCLAIMER = (
    "Listings collected from Jersey estate agents' websites. Always confirm price, "
    "status, housing qualification and availability with the agent. Jersey Now is "
    "not an estate agent and is not affiliated with any agency listed."
)

SYSTEMS = [acquaint, generic]


def main():
    path = os.path.join(common.DOCS, "property.json")
    old = {}
    if os.path.exists(path):
        try:
            old = {l["id"]: l for l in json.load(open(path)).get("listings", [])}
        except Exception:
            old = {}

    today = date.today().isoformat()

    def one(system, agent):
        try:
            found = system.scrape(agent)
            status = "ok" if found else "empty"
        except Exception as exc:  # one broken agent mustn't stop the rest
            print(f"  ! {agent['name']} failed: {exc}")
            found, status = [], f"error: {type(exc).__name__}"
        # Keep the last listings for an agent whose site is down today.
        if not found:
            found = [l for l in old.values() if l.get("agent") == agent["name"]]
            if found:
                status += " (kept previous)"
        print(f"== {agent['name']}: {len(found)} ({status})")
        return found, {"agent": agent["name"], "url": agent["url"], "count": len(found),
                       "withPrice": sum(1 for l in found if l.get("price")), "status": status}

    # Agents are read side by side (each site is still asked one page at a
    # time), so the whole run takes minutes rather than an hour.
    jobs = [(system, agent) for system in SYSTEMS for agent in system.AGENTS]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda ja: one(*ja), jobs))
    listings, sources = [], []
    for found, source in results:
        listings += found
        sources.append(source)

    seen = set()
    out = []
    for l in listings:
        # Same agent, address, price and beds listed twice (some sites repeat a
        # listing under a second link).
        twin = (l["agent"], (l.get("address") or "").lower(), l.get("price"), l.get("bedrooms"), l["listingType"])
        if l["id"] in seen or twin in seen:
            continue
        seen.add(l["id"])
        seen.add(twin)
        prev = old.get(l["id"])
        l["firstSeen"] = (prev or {}).get("firstSeen") or today
        l["lastSeen"] = today
        if prev and prev.get("price") and l.get("price") and prev["price"] != l["price"]:
            l["previousPrice"] = prev["price"]
        elif prev and prev.get("previousPrice"):
            l["previousPrice"] = prev["previousPrice"]
        out.append(l)

    parishes = sorted({l["parish"] for l in out if l.get("parish")})
    common.write_json("property.json", {
        "meta": {
            "generated": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "sources": sources,
            "parishes": parishes,
            "disclaimer": DISCLAIMER,
        },
        "listings": out,
    }, min_items=20, key="listings")


if __name__ == "__main__":
    main()
