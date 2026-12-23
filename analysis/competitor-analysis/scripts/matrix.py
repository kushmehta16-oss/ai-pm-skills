"""Turn a competitor evidence CSV into a Markdown matrix with gaps and leads."""
import argparse
import csv
from datetime import date

ICONS = {"yes": "✅ yes", "partial": "🟡 partial", "no": "❌ no", "unknown": "❔ unknown"}
SCORE = {"yes": 2, "partial": 1, "no": 0}
COLUMNS = {"competitor", "capability", "status", "source_url", "checked_on"}


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"missing columns: {', '.join(sorted(missing))}")
        rows = [{k: (v or "").strip() for k, v in r.items() if k} for r in reader]
    seen = set()
    for r in rows:
        r["status"] = r["status"].lower()
        key = (r["competitor"], r["capability"])
        if r["status"] not in ICONS:
            raise ValueError(f"{key}: status must be one of {', '.join(ICONS)}")
        if key in seen:
            raise ValueError(f"{key}: listed twice")
        seen.add(key)
    return rows


def problems(rows, as_of, max_age):
    out = []
    for r in rows:
        if r["status"] == "unknown":
            continue
        where = f"{r['competitor']} / {r['capability']}"
        if not r["source_url"]:
            out.append(f"{where}: no source")
        try:
            age = (as_of - date.fromisoformat(r["checked_on"])).days
        except ValueError:
            out.append(f"{where}: no valid date")
            continue
        if age > max_age:
            out.append(f"{where}: checked {age} days ago")
    return out


def report(rows, us, as_of, max_age=90):
    names = list(dict.fromkeys(r["competitor"] for r in rows))
    if us not in names:
        raise ValueError(f"'{us}' is not in the competitor column")
    names = [us] + [n for n in names if n != us]
    caps = list(dict.fromkeys(r["capability"] for r in rows))
    status = {(r["competitor"], r["capability"]): r["status"] for r in rows}
    get = lambda n, c: status.get((n, c), "unknown")

    lines = ["# Competitor matrix", "", f"As of {as_of}", "",
             "| Capability | " + " | ".join(names) + " |",
             "|---" * (len(names) + 1) + "|"]
    behind, lead = [], []
    for c in caps:
        lines.append(f"| {c} | " + " | ".join(ICONS[get(n, c)] for n in names) + " |")
        ours, others = SCORE.get(get(us, c)), [SCORE.get(get(n, c)) for n in names[1:]]
        known = [s for s in others if s is not None]
        if ours is None or not known:
            continue
        ahead = sum(s > ours for s in known)
        if ahead:
            behind.append((ahead, f"{c}: {ahead} of {len(known)} known competitors are ahead"))
        elif ours > max(known) and len(known) == len(others):
            lead.append(c)
    behind.sort(key=lambda b: -b[0])
    for title, items in (("Where we are behind", [b[1] for b in behind]),
                         ("Where we lead", lead),
                         ("Evidence to fix", problems(rows, as_of, max_age))):
        lines += ["", f"## {title}", ""] + ([f"- {i}" for i in items] or ["- None"])
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv")
    ap.add_argument("--us", required=True, help="your product's name in the CSV")
    ap.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    ap.add_argument("--max-age", type=int, default=90, help="days before evidence is stale")
    a = ap.parse_args()
    try:
        print(report(load(a.csv), a.us, a.as_of, a.max_age))
    except ValueError as exc:
        raise SystemExit(f"Error: {exc}")
