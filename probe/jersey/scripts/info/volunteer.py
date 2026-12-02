"""Organisations looking for volunteers through Volunteer.je (run by the
Bosdet Foundation), plus a few well-known ways to help."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

URL = "https://www.volunteer.je/our-partner-organisations/"


def main():
    res = common.get(URL)
    if not res:
        raise SystemExit("Couldn't load volunteer.je")
    html = res.text.split("Our Partner Organisations</h1>", 1)[-1]
    names = []
    for c in re.findall(r"<td[^>]*>(.*?)</td>", html, re.S | re.I):
        n = common.clean(c).replace("\n", " ").strip()
        if n and len(n) < 90 and n not in names:
            names.append(n)
    common.write_json("volunteer.json", {
        "success": True, "lastUpdated": common.now_iso(),
        "source": "Volunteer.je", "sourceUrl": URL,
        "register": "https://www.vcconnectsystem.org.uk/BosdetVMS2/VolunteerProfile/Register?opportunityID=0&opportunitySearch=False&km=False",
        "organisations": names,
    }, min_items=20, key="organisations")


if __name__ == "__main__":
    main()
