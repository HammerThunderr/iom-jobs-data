"""Private-sector jobs from gov.je (the Government of Jersey's "Jobs in
Jersey" board, where employers post their vacancies).

Category pages give title, contract, salary, employer and date posted; the
jobs RSS feed adds the description. Every job links back to gov.je.
"""

import os
import re
import sys
from collections import Counter
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

BASE = "https://www.gov.je/Working/JobCareerAdvice/Pages/"
INDEX = BASE + "Jobs.aspx"
RSS = "https://www.gov.je/RSSFeeds/RSSJobs.rss"


def categories(html):
    """[(JobTypeID, name)] from the Jobs in Jersey page."""
    out = []
    for m in re.finditer(r'href="JobsByCategory\.aspx\?JobTypeID=(\d+)"[^>]*>(.*?)</a>', html, re.S):
        name = re.sub(r"\s*\(\d+\)\s*$", "", common.clean(m.group(2)))
        if name and "government" not in name.lower():
            out.append((m.group(1), name))
    return list(dict.fromkeys(out))


def parse_category(html, category):
    jobs = []
    for li in re.findall(r"<li>\s*<h2 class=\"title\">(.*?)</li>", html, re.S):
        a = re.search(r'href="(JobDetails\.aspx\?JobID=(\d+)[^"]*)"[^>]*>(.*?)</a>', li, re.S)
        if not a:
            continue
        fields = {common.clean(k).lower(): common.clean(v)
                  for k, v in re.findall(r"<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", li, re.S)}
        contract = fields.get("contract type", "")
        jobs.append({
            "jobId": a.group(2),
            "title": common.clean(a.group(3)),
            "employer": fields.get("employer", ""),
            "category": category,
            "contract": contract,
            "hours": "Part time" if "part time" in contract.lower() else
                     ("Full time" if "full time" in contract.lower() else ""),
            "salary": fields.get("salary", ""),
            "posted": common.parse_date(fields.get("date posted", "")),
            "url": urljoin(BASE, common.clean(a.group(1))).split("&JobTypeID")[0],
        })
    return jobs


def rss_descriptions(xml):
    out = {}
    for item in re.findall(r"<item>(.*?)</item>", xml, re.S):
        link = re.search(r"JobID=(\d+)", item)
        desc = re.search(r"<description>(.*?)</description>", item, re.S)
        if link and desc:
            text = common.clean(desc.group(1).replace("<![CDATA[", "").replace("]]>", ""))
            out[link.group(1)] = text[:4000]
    return out


def main():
    res = common.get(INDEX)
    if not res:
        raise SystemExit("Jobs index unavailable")
    cats = categories(res.text)
    print(f"{len(cats)} categories")

    jobs = {}
    for type_id, name in cats:
        r = common.get(f"{BASE}JobsByCategory.aspx?JobTypeID={type_id}")
        if not r:
            continue
        found = parse_category(r.text, name)
        print(f"  {name}: {len(found)}")
        for j in found:
            jobs.setdefault(j["jobId"], j)  # a job can sit in two categories

    rss = common.get(RSS)
    descs = rss_descriptions(rss.text) if rss else {}
    for j in jobs.values():
        j["description"] = descs.get(j["jobId"], "")

    out = sorted(jobs.values(), key=lambda j: (j["posted"], j["jobId"]), reverse=True)
    common.write_json("jobs.json", {
        "success": True,
        "lastUpdated": common.now_iso(),
        "source": "gov.je Jobs in Jersey (private sector)",
        "sourceUrl": INDEX,
        "totalCount": len(out),
        "categories": dict(sorted(Counter(j["category"] for j in out).items())),
        "jobs": out,
    }, min_items=20, key="jobs")


if __name__ == "__main__":
    main()
