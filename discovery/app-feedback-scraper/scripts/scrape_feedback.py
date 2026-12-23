"""Collect public app feedback from Reddit, Google Play and the App Store."""
import argparse
import os
import re
from collections import Counter

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font

FIELDS = ["source", "date", "rating", "category", "text", "url"]
BUG = re.compile(
    r"\b(bugs?|crash\w*|broken|errors?|freez\w*|glitch\w*|not working|"
    r"(?:doesn'?t|won'?t) (?:work|load|open))\b", re.I)
FEATURE = re.compile(
    r"\b(wish|missing|please add|should have|would be (?:nice|great)|"
    r"feature request|needs? an? option)\b", re.I)


def categorise(text):
    text = text.replace("\u2019", "'")
    bug, feature = bool(BUG.search(text)), bool(FEATURE.search(text))
    if bug and feature:
        return "Bug + Feature"
    return "Bug" if bug else "Feature" if feature else "General"


def record(source, date, rating, text, url):
    text = (text or "").strip()
    return dict(source=source, date=str(date)[:10], rating=rating,
                category=categorise(text), text=text, url=url)


def from_reddit(name, limit):
    from datetime import datetime, timezone
    import praw
    reddit = praw.Reddit(client_id=os.environ["REDDIT_CLIENT_ID"],
                         client_secret=os.environ["REDDIT_CLIENT_SECRET"],
                         user_agent="app-feedback-scraper/1.0")
    return [record("Reddit", datetime.fromtimestamp(p.created_utc, timezone.utc),
                   None, f"{p.title}\n{p.selftext}",
                   f"https://reddit.com{p.permalink}")
            for p in reddit.subreddit("all").search(f'"{name}"', limit=limit)]


def from_play(app_id, country, limit):
    from google_play_scraper import Sort, reviews
    rows, _ = reviews(app_id, country=country, sort=Sort.NEWEST, count=limit)
    url = f"https://play.google.com/store/apps/details?id={app_id}"
    return [record("Google Play", r["at"], r["score"], r["content"], url)
            for r in rows]


def from_apple(app_id, country, limit):
    import requests
    out = []
    for page in range(1, 11):  # Apple's feed stops at 10 pages
        resp = requests.get(
            f"https://itunes.apple.com/{country}/rss/customerreviews/"
            f"page={page}/id={app_id}/sortby=mostrecent/json", timeout=20)
        resp.raise_for_status()
        entries = resp.json().get("feed", {}).get("entry", [])
        entries = [entries] if isinstance(entries, dict) else entries
        found = [e for e in entries if "im:rating" in e]
        if not found:
            break
        out += [record("App Store", e.get("updated", {}).get("label", ""),
                       int(e["im:rating"]["label"]),
                       f"{e['title']['label']}\n{e['content']['label']}",
                       f"https://apps.apple.com/{country}/app/id{app_id}")
                for e in found]
        if len(out) >= limit:
            break
    return out[:limit]


def dedupe(rows):
    seen, out = set(), []
    for r in rows:
        key = (r["source"], r["date"], r["text"].lower())
        if r["text"] and key not in seen:
            seen.add(key)
            out.append(r)
    return out


def safe(value):
    """Store scraped text as text, never as a spreadsheet formula."""
    if isinstance(value, str):
        value = ILLEGAL_CHARACTERS_RE.sub("", value)[:32000]
        if value[:1] in "=+-@":
            value = "'" + value
    return value


def write_workbook(rows, failures, path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["Total records", len(rows)])
    for label, key in (("Source", "source"), ("Category", "category")):
        for name, count in Counter(r[key] for r in rows).most_common():
            ws.append([f"{label}: {name}", count])
    for failure in failures:
        ws.append(["Source failed", safe(failure)])
    ws.column_dimensions["A"].width = 30
    sheets = {"All Feedback": rows,
              "Bugs": [r for r in rows if "Bug" in r["category"]],
              "Feature Requests": [r for r in rows if "Feature" in r["category"]]}
    for title, subset in sheets.items():
        ws = wb.create_sheet(title)
        ws.append(FIELDS)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for r in subset:
            ws.append([safe(r[f]) for f in FIELDS])
        ws.column_dimensions["E"].width = 90
        ws.freeze_panes = "A2"
    wb.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--name", help="product name to search on Reddit")
    ap.add_argument("--play-id")
    ap.add_argument("--apple-id")
    ap.add_argument("--country", default="gb")
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--out", default="feedback.xlsx")
    a = ap.parse_args()

    jobs = []
    if a.name:
        jobs.append(("Reddit", lambda: from_reddit(a.name, a.limit)))
    if a.play_id:
        jobs.append(("Google Play", lambda: from_play(a.play_id, a.country, a.limit)))
    if a.apple_id:
        jobs.append(("App Store", lambda: from_apple(a.apple_id, a.country, a.limit)))
    if not jobs:
        ap.error("give at least one of --name, --play-id or --apple-id")

    rows, failures = [], []
    for source, job in jobs:
        try:
            found = job()
            rows += found
            print(f"{source}: {len(found)} records")
        except Exception as exc:  # one failed source should not lose the others
            failures.append(f"{source}: {type(exc).__name__}: {exc}")
            print(f"{source} failed: {type(exc).__name__}: {exc}")
    if len(failures) == len(jobs):
        raise SystemExit("Every source failed, so no workbook was written.")
    rows = dedupe(rows)
    write_workbook(rows, failures, a.out)
    print(f"Saved {len(rows)} records to {a.out}")


if __name__ == "__main__":
    main()
