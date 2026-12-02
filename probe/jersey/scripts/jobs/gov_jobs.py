"""Government of Jersey (public sector) vacancies from careers.gov.je."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402

BASE = "https://careers.gov.je"
SEARCH = BASE + "/search/?q=&locale=en_GB&startrow={}"


def parse(html):
    jobs = []
    for row in re.findall(r'<tr class="data-row">(.*?)</tr>', html, re.S):
        a = re.search(r'<a href="(/job/[^"]+/(\d+)/)" class="jobTitle-link">(.*?)</a>', row, re.S)
        if not a:
            continue
        span = lambda cls: common.clean((re.search(rf'<span class="{cls}">(.*?)</span>', row, re.S) or [None, ""])[1])
        jobs.append({
            "id": a.group(2),
            "title": common.clean(a.group(3)),
            "department": span("jobFacility"),
            "area": span("jobDepartment"),
            "posted": common.parse_date(span("jobDate")),
            "url": BASE + a.group(1),
        })
    return jobs


def main():
    jobs = {}
    for start in range(0, 600, 30):
        res = common.get(SEARCH.format(start))
        if not res:
            break
        found = parse(res.text)
        fresh = [j for j in found if j["id"] not in jobs]
        print(f"  startrow {start}: {len(fresh)}")
        for j in fresh:
            jobs[j["id"]] = j
        if len(found) < 30 or not fresh:
            break
    out = sorted(jobs.values(), key=lambda j: (j["posted"], j["id"]), reverse=True)
    common.write_json("gov_jobs.json", {
        "success": True,
        "lastUpdated": common.now_iso(),
        "source": "careers.gov.je",
        "sourceUrl": BASE,
        "totalCount": len(out),
        "jobs": out,
    }, min_items=5, key="jobs")


if __name__ == "__main__":
    main()
