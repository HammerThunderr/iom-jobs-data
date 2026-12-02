"""The Government of Jersey's A to Z of forms and online services (gov.je)."""

import os
import re
import sys
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

URL = "https://www.gov.je/forms/Pages/A-ZForms.aspx"
CATS = [
    ("Tax & money", r"\btax|\bgst|\bitis\b|income|payment|pay |debt|fine"),
    ("Driving & parking", r"driv|vehicle|parking|motor|licen[cs]e plate|taxi|bus\b|cycle"),
    ("Benefits & pensions", r"benefit|pension|income support|allowance|grant|contribution|social security|avc"),
    ("Health & care", r"health|screening|blood|vaccin|gp\b|care\b|carer|doctor|hospital|dental|alcohol|smok"),
    ("Births, deaths & marriage", r"birth|death|marriage|civil partner|registr(ar|y office)|funeral|bereave"),
    ("Housing & planning", r"hous|home|rent|planning|building|property|andium|bye.?law"),
    ("Work & business", r"business|trading|employ|work permit|licen[cs]|apprentic|career|job|company"),
    ("Education & children", r"school|education|student|child|nursery|university|library|book"),
    ("Environment & pets", r"dog|pet|animal|waste|recycl|bin|tree|water|pollution|beach"),
]
SKIP = re.compile(r"^(top|back to top|[a-z])$|skip to|accessib|translate|login|contacts|privacy|terms|sitemap|signvideo|cookie", re.I)


def main():
    res = common.get(URL)
    if not res:
        raise SystemExit("Couldn't load the A to Z of forms")
    html = res.text
    start = html.find('id="AToZFormsList"')
    end = html.find("In this section", start)
    body = html[start: end if end > start else None]
    out, seen = [], set()
    for href, text in re.findall(r"""<a[^>]+href=["']([^"'#]+)["'][^>]*>(.*?)</a>""", body, re.S | re.I):
        name = common.clean(text).replace("\n", " ").strip()
        link = urljoin(URL, href.replace("&amp;", "&"))
        if not name or SKIP.search(name) or link in seen or link.startswith("mailto"):
            continue
        seen.add(link)
        cat = next((c for c, rx in CATS if re.search(rx, name, re.I)), "Other")
        out.append({"name": name, "url": link, "category": cat, "online": not re.search(r"\.(pdf|docx?|xlsx?)$", link, re.I),
                    "pdf": bool(re.search(r"\.pdf$", link, re.I))})
    out.sort(key=lambda f: f["name"].lower())
    common.write_json("forms.json", {
        "success": True, "lastUpdated": common.now_iso(),
        "source": "Government of Jersey (gov.je)", "sourceUrl": URL, "forms": out,
    }, min_items=20, key="forms")


if __name__ == "__main__":
    main()
