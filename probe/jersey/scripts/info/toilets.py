"""Public toilets from the Government of Jersey's published list (freedom of
information response, June 2024, with map positions). Parish-owned toilets
aren't on it; the page says so."""

import io
import os
import re
import sys

import pdfplumber

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

PDF = "https://www.gov.je/freedom of information library/id foi 7535 jersey public toilet locations 20240627.pdf"
PAGE = "https://www.gov.je/government/freedomofinformation/pages/foi.aspx?ReportID=7535"


def yes(c):
    return bool(re.match(r"\s*yes", c or "", re.I))


def one(c):
    return re.sub(r"\s+", " ", c or "").strip()


def main():
    res = common.get(PDF)
    if not res:
        raise SystemExit("Couldn't load the toilets list")
    rows = []
    with pdfplumber.open(io.BytesIO(res.content)) as pdf:
        for p in pdf.pages:
            for t in p.extract_tables():
                rows += t
    out = []
    for r in rows:
        if len(r) < 17 or not r[6] or not re.match(r"-?\d", r[6] or ""):
            continue
        name = one(r[1]).replace("Public Toilet", "").strip() or one(r[0])
        out.append({
            "name": name,
            "address": ", ".join(x for x in (one(r[2]), one(r[3])) if x),
            "parish": common.parish_of(one(r[4])) or one(r[4]),
            "lat": round(float(r[7]), 6),
            "lng": round(float(r[6]), 6),
            "female": yes(r[10]), "male": yes(r[11]), "neutral": yes(r[12]),
            "shower": yes(r[13]), "babyChange": yes(r[14]), "accessible": yes(r[15]),
            "owner": one(r[16]),
        })
    out.sort(key=lambda x: (x["parish"], x["name"]))
    common.write_json("toilets.json", {
        "success": True, "lastUpdated": common.now_iso(), "listDate": "2024-06-27",
        "source": "Government of Jersey (freedom of information response, June 2024)", "sourceUrl": PAGE,
        "toilets": out,
    }, min_items=10, key="toilets")


if __name__ == "__main__":
    main()
