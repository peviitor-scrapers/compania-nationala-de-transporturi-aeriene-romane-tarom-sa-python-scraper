#!/usr/bin/env python3
"""Scraper pentru COMPANIA NATIONALA DE TRANSPORTURI AERIENE ROMANE TAROM SA
(CIF 477647) - peviitor.ro.

Sursa: pagina oficiala de cariere https://www.tarom.ro/despre-noi/compania-tarom/cariere
si lista de anunturi https://www.tarom.ro/anunt-de-selectie-oug109-2011 .
Fiecare anunt de recrutare are propria pagina; data se citeste din slugul
 URL (luna an), ca sa putem aplica regula celor 180 de zile.
"""

import argparse
import html
import json
import re
import urllib.request
from datetime import date, datetime, timezone

CIF = "477647"
COMPANY = "COMPANIA NATIONALA DE TRANSPORTURI AERIENE ROMANE TAROM SA"
BASE = "https://www.tarom.ro"
LIST = BASE + "/anunt-de-selectie-oug109-2011"
CAREERS = BASE + "/despre-noi/compania-tarom/cariere"
UPLOAD_URL = "https://api.peviitor.ro/v1/scraper/jobs/upload/"
USER_AGENT = "tarom-python-scraper"
MAX_AGE = 180
LOCATION = "București"
MONTHS = {
    "ianuarie": 1, "februarie": 2, "martie": 3, "aprilie": 4, "mai": 5, "iunie": 6,
    "iulie": 7, "august": 8, "septembrie": 9, "octombrie": 10, "noiembrie": 11,
    "decembrie": 12,
}
MONTH_PATTERN = "|".join(MONTHS)
ANUNT_RE = re.compile(
    r"<a\b[^>]*href=[\"']([^\"']*(?:anunt-recrutare|anunt-de-recrutare)[^\"']*)"
    r"[\"'][^>]*>(.*?)</a>",
    re.S | re.I,
)
DATE_RE = re.compile(r"-(" + MONTH_PATTERN + r")-(20\d{2})\s*$", re.I)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def clean(fragment):
    return html.unescape(" ".join(re.sub(r"<[^>]+>", " ", fragment).split())).strip()


def find_jobs():
    page = fetch(LIST)
    jobs, seen = [], set()
    for href, raw_title in ANUNT_RE.findall(page):
        title = clean(raw_title)
        url = BASE + href if href.startswith("/") else href
        if url in seen:
            continue
        seen.add(url)
        m = DATE_RE.search(href)
        if not m:
            print(f"  atentie: anunt fara luna/an in URL, sarit: {title[:70]}")
            continue
        published = date(int(m.group(2)), MONTHS[m.group(1).lower()], 1)
        if (date.today() - published).days > MAX_AGE:
            continue
        jobs.append({"title": title, "url": url, "date": published.isoformat()})
    return jobs


def build_job(job, scraped_at):
    return {
        "url": job["url"],
        "title": job["title"],
        "company": COMPANY,
        "cif": CIF,
        "location": [LOCATION],
        "workmode": "on-site",
        "date": scraped_at,
        "status": "scraped",
    }

def upload(jobs):
    body = json.dumps(jobs, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        UPLOAD_URL, data=body, method="POST",
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def emit(jobs):
    print(json.dumps(jobs, indent=2, ensure_ascii=False))
    if args_upload:
        if jobs:
            print("Uploading...")
            print(upload(jobs))
        else:
            print("No jobs found - nothing to upload.")
    else:
        print("DRY RUN - nothing was sent. Run with --upload to send the jobs.")

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--upload", action="store_true")
    global args_upload
    args_upload = parser.parse_args().upload
    scraped_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"Sursa: {CAREERS}")
    jobs = find_jobs()
    print(f"Anunturi proaspete gasite: {len(jobs)}")
    for job in jobs:
        print(f"  - {job['title'][:90]} | {job['date']} | {job['url']}")
    emit([build_job(j, scraped_at) for j in jobs])


if __name__ == "__main__":
    main()
