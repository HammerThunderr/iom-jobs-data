"""New Isle of Man court judgments for Manx One's Court News.

Reads the category lists on judgments.im (the Courts of Justice's own
judgments site), and for each judgment we haven't seen, saves its details
and the text of its PDF to courts/pending/J####.json. A daily Claude
scheduled task then writes a plain-English story for each pending judgment
into docs/courts.json and moves it to courts/done/.

Kept out of docs/ on purpose: docs/ is copied onto the public website, and
the full judgment texts only need to be read by the story writer.

Categories left out: family cases, immigration appeals (Summary Courts),
inquests, and advocate licence decisions - private or sensitive matters
about individuals, or not news.
"""
import io
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from html import unescape
from urllib.parse import quote

import requests
from pypdf import PdfReader

BASE = "https://www.judgments.im/content/"
UA = "ManxOneBot/1.0 (+https://manxone.hammerlabs.app; hammerpunch786@gmail.com)"
CATEGORIES = {
    44: "Appeal Division",
    47: "High Court (Ordinary)",
    48: "High Court (Chancery)",
    46: "High Court (Summary)",
    45: "Small Claims",
    54: "Employment Tribunal",
    51: "Land Commissioner",
    52: "Licensing Court",
    69: "Rent & Rates",
}
DIR = "courts"
SEEN = f"{DIR}/seen.json"
STATUS = f"{DIR}/status.json"
FIRST_RUN_DAYS = 45   # on the first run, only judgments from the last 45 days
MAX_NEW = 12          # at most this many new judgments per run
MAX_TEXT = 80_000     # characters of judgment text kept for the writer

s = requests.Session()
s.headers["User-Agent"] = UA


def get(url, **kw):
    for i in range(3):
        try:
            r = s.get(url, timeout=40, **kw)
            if r.headers.get("content-type", "").startswith("text") and "Request Rejected" in r.text[:3000]:
                raise PermissionError("judgments.im turned the request away (Request Rejected)")
            r.raise_for_status()
            return r
        except PermissionError:
            raise
        except Exception:
            if i == 2:
                raise
            time.sleep(5 * (i + 1))


def text_of(html):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html))).strip()


def parse_date(s):
    try:
        return datetime.strptime(s.strip(), "%d %B %Y").date()
    except Exception:
        return None


def list_category(cat):
    html = get(f"{BASE}@{cat}.htm").text
    out = []
    for jid, label in re.findall(r'<a[^>]+href="(J\d+)\.htm"[^>]*>(.*?)</a>', html, re.S):
        label = text_of(label)
        if " / " not in label:
            continue
        parts = [p.strip() for p in label.split(" / ")]
        out.append({"id": jid, "title": parts[0], "date": parts[1] if len(parts) > 1 else ""})
    return out


def details(jid):
    html = get(f"{BASE}{jid}.htm").text
    fields = {}
    for th, td in re.findall(r'<th class="elementcontainer">(.*?)</th>\s*<td class="elementcontainer">(.*?)</td>', html, re.S):
        fields[text_of(th)] = (td, text_of(td))
    pdf = None
    if "Judgment" in fields:
        m = re.search(r'href="([^"]+\.pdf)"', fields["Judgment"][0], re.I)
        if m:
            pdf = BASE + quote(unescape(m.group(1)))
    f = {k: v[1] for k, v in fields.items()}
    parties = [f[k] for k in sorted(f) if re.fullmatch(r"Party \w+", k)]
    advocates = [f[k] for k in sorted(f) if k.startswith("Advocate Party")]
    code, year, num = (f.get(f"Case Reference - {k}", "") for k in ("Division Code", "Year", "Number"))
    ref = f"{code} {year}/{num}" if code and year and num else ""
    judge = next((v for k, v in f.items() if k.lower().startswith("the judgment of")), "")
    judge = judge or next((k for k in f if k.lower().startswith("the judgment of")), "")
    return {
        "title": f.get("Title", ""),
        "court": f.get("Court", ""),
        "division": f.get("Division", ""),
        "judgmentDate": f.get("Judgment Date", ""),
        "caseRef": ref,
        "judge": judge or f.get("Other Authorities", ""),
        "parties": parties,
        "advocates": advocates,
        "page": f"{BASE}{jid}.htm",
        "pdf": pdf,
    }


def pdf_text(url):
    r = get(url)
    reader = PdfReader(io.BytesIO(r.content))
    pages = [(p.extract_text() or "") for p in reader.pages]
    t = "\n".join(pages)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return t, len(reader.pages)


def main():
    os.makedirs(f"{DIR}/pending", exist_ok=True)
    os.makedirs(f"{DIR}/done", exist_ok=True)
    seen = json.load(open(SEEN)) if os.path.exists(SEEN) else {}
    first_run = not seen
    cutoff = datetime.now(timezone.utc).date() - timedelta(days=FIRST_RUN_DAYS)
    status = {"checked": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ok": True, "new": 0, "errors": []}

    found = {}
    try:
        for cat, name in CATEGORIES.items():
            try:
                for j in list_category(cat):
                    found.setdefault(j["id"], {**j, "category": name})
            except PermissionError:
                raise
            except Exception as e:
                status["errors"].append(f"{name}: {e}")
            time.sleep(1)
    except PermissionError as e:
        status.update(ok=False, errors=[str(e)])
        json.dump(status, open(STATUS, "w"), indent=1)
        print(e)
        return

    new = [j for j in found.values() if j["id"] not in seen]
    if first_run:
        # Remember the back catalogue without writing stories about it.
        for j in new:
            d = parse_date(j["date"])
            if not d or d < cutoff:
                seen[j["id"]] = "old"
        new = [j for j in new if j["id"] not in seen]
    new.sort(key=lambda j: int(j["id"][1:]), reverse=True)

    for j in new[:MAX_NEW]:
        try:
            d = details(j["id"])
            if not d["pdf"]:
                print(f"  {j['id']}: no PDF yet, will try again")
                continue
            text, pages = pdf_text(d["pdf"])
            if len(text) < 500:
                print(f"  {j['id']}: PDF has no readable text, skipped")
                seen[j["id"]] = "no-text"
                continue
            item = {"id": j["id"], "category": j["category"], **d, "pages": pages,
                    "text": text[:MAX_TEXT], "truncated": len(text) > MAX_TEXT,
                    "found": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            json.dump(item, open(f"{DIR}/pending/{j['id']}.json", "w"), indent=1, ensure_ascii=False)
            seen[j["id"]] = "pending"
            status["new"] += 1
            print(f"  {j['id']}: {d['title']} ({pages} pages)")
        except Exception as e:
            status["errors"].append(f"{j['id']}: {e}")
        time.sleep(2)

    json.dump(dict(sorted(seen.items())), open(SEEN, "w"), indent=1)
    json.dump(status, open(STATUS, "w"), indent=1)
    print(f"{len(found)} judgments listed, {status['new']} new saved, {len(status['errors'])} errors")


if __name__ == "__main__":
    sys.exit(main())
