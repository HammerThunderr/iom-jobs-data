"""The Government of Jersey's A to Z of forms and online services (gov.je)."""

import os
import re
import sys
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

URL = "https://www.gov.je/forms/Pages/A-ZForms.aspx"
SKIP = re.compile(r"^(top|back to top|[a-z])$|skip to|accessib|translate|login|contacts|privacy|terms|sitemap|signvideo|cookie", re.I)


def main():
    res = common.get(URL)
    if not res:
        raise SystemExit("Couldn't load the A to Z of forms")
    html = res.text
    start = html.find("Body Content") if "Body Content" in html else html.find("BodyContent")
    end = html.find("In this section", start)
    body = html[start: end if end > start else None]
    out, seen = [], set()
    for href, text in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', body, re.S | re.I):
        name = common.clean(text).replace("\n", " ").strip()
        link = urljoin(URL, href.replace("&amp;", "&"))
        if not name or SKIP.search(name) or link in seen or link.startswith("mailto"):
            continue
        seen.add(link)
        out.append({"name": name, "url": link, "online": bool(re.search(r"one\.gov\.je|services\.gov\.je|/service/", link))})
    out.sort(key=lambda f: f["name"].lower())
    common.write_json("forms.json", {
        "success": True, "lastUpdated": common.now_iso(),
        "source": "Government of Jersey (gov.je)", "sourceUrl": URL, "forms": out,
    }, min_items=20, key="forms")


if __name__ == "__main__":
    main()
