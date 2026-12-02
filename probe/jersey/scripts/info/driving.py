"""Approved driving instructors (ADIs) from the Government of Jersey's list
on gov.je, published by Driver and Vehicle Standards (DVS)."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

URL = "https://www.gov.je/Travel/Motoring/LearnerNewDrivers/Pages/DrivingInstructors.aspx"


def main():
    res = common.get(URL)
    if not res:
        raise SystemExit("Couldn't load the instructors page")
    html = res.text
    table = max(re.findall(r"<table.*?</table>", html, re.S | re.I), key=lambda t: t.count("<tr"), default="")
    out = []
    for row in re.findall(r"<tr.*?</tr>", table, re.S | re.I):
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S | re.I)
        if len(cells) < 3:
            continue
        name = common.clean(cells[0]).replace("\n", " ").strip()
        if not name or name.lower().startswith("name"):
            continue
        contact_html = cells[1]
        contact = common.clean(contact_html)
        site = next((h for h, t in re.findall(r'href="(https?://[^"]+)"[^>]*>(.*?)</a>', contact_html, re.S) if "mailto" not in h), "")
        emails = sorted(set(e.lower() for e in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", contact.replace(" ", ""))))
        phones = []
        for m in re.finditer(r"(?:([A-Z][a-z]+)\s*:?\s*)?(\+44\s*\(0\)\s*[\d ]{9,14}\d)", contact):
            num = re.sub(r"\s+", " ", m.group(2).replace("+44 (0)", "0").replace("+44(0)", "0")).strip()
            num = re.sub(r"^0\s*", "0", num)
            phones.append({"name": m.group(1) if m.group(1) not in (None, "Call") else "", "number": num})
        out.append({
            "name": name,
            "website": site,
            "emails": emails,
            "phones": phones,
            "vehicles": common.clean(cells[2]).replace("\n", " ").strip(),
        })
    common.write_json("driving.json", {
        "success": True, "lastUpdated": common.now_iso(),
        "source": "Government of Jersey – Driver and Vehicle Standards", "sourceUrl": URL,
        "dvs": {"phone": "01534 448600", "email": "dvsinfo@gov.je", "hours": "Monday to Friday 8.30am to 4pm",
                "address": "La Route de Veulle, La Collette, St Helier, JE1 3UE",
                "bookTest": "https://www.gov.je/dvs/Pages/Bookyourtestonline.aspx",
                "learnToDrive": "https://www.gov.je/Travel/Motoring/LearnerNewDrivers/Pages/DrivingTestsLearningToDrive.aspx"},
        "instructors": out,
    }, min_items=5, key="instructors")


if __name__ == "__main__":
    main()
