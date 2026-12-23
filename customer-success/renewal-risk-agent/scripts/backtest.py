"""Check the risk ratings against past renewals whose outcome is known.

The folder needs accounts.csv, usage.csv, calls.csv and outcomes.csv (account,
outcome). Accounts and usage must be snapshots from before the renewal.
"""
import argparse
from datetime import date, timedelta
from pathlib import Path

import renewal_risk as rr

rr.NEEDED["outcomes"] = {"account", "outcome"}


def score_all(folder, lead):
    accounts, usage, calls, outcomes = (
        rr.load(Path(folder) / f"{k}.csv", k)
        for k in ("accounts", "usage", "calls", "outcomes"))
    result = {k: v["outcome"].lower()
              for k, v in rr.one_per_account(outcomes, "outcomes").items()}
    names = {a["account"] for a in accounts}
    if set(result) != names:
        raise ValueError("accounts.csv and outcomes.csv list different accounts")
    if set(result.values()) - {"renewed", "churned"}:
        raise ValueError("outcome must be 'renewed' or 'churned'")
    scored = []
    for a in accounts:
        name = a["account"]
        seen = date.fromisoformat(a["renewal_date"]) - timedelta(days=lead)
        if a["last_contact"] and date.fromisoformat(a["last_contact"]) > seen:
            raise ValueError(f"{name}: last_contact is later than {lead} days before "
                             "renewal, so the test would be using the future")
        row = rr.assess([a], [u for u in usage if u["account"] == name],
                        [c for c in calls if c["account"] == name], seen, lead)[0]
        scored.append({**row, "churned": result[name] == "churned"})
    return scored


def measure(rows, flagged):
    hits = [r for r in rows if flagged(r)]
    churned = sum(r["churned"] for r in rows)
    caught = sum(r["churned"] for r in hits)
    return {"flagged": len(hits), "caught": caught, "churned": churned,
            "false": len(hits) - caught}


def report(rows, lead):
    churned = [r for r in rows if r["churned"]]
    pct = lambda a, b: f"{a / b:.0%}" if b else "n/a"
    lines = ["# Backtest", "",
             f"{len(rows)} past renewals, {len(churned)} churned "
             f"({pct(len(churned), len(rows))}). Rated on what was known {lead} days before "
             "each renewal.", "",
             "| Rule | Flagged | Churned accounts caught | False alarms | Flags that were right |",
             "|---|---:|---:|---:|---:|"]
    rules = [("High only", lambda r: r["level"] == "High"),
             ("High or Medium", lambda r: r["level"] in ("High", "Medium")),
             ("CRM forecast not Commit", lambda r: r["forecast"].lower() != "commit")]
    for label, rule in rules:
        m = measure(rows, rule)
        lines.append(f"| {label} | {m['flagged']} | {m['caught']} of {m['churned']} "
                     f"({pct(m['caught'], m['churned'])}) | {m['false']} "
                     f"| {pct(m['caught'], m['flagged'])} |")
    lines += ["", "## Outcome by rating", "", "| Rating | Accounts | Churned |", "|---|---:|---:|"]
    for level in ("High", "Medium", "Unknown", "Low"):
        group = [r for r in rows if r["level"] == level]
        lost = sum(r["churned"] for r in group)
        lines.append(f"| {level} | {len(group)} | {lost} ({pct(lost, len(group))}) |")
    missed = [r for r in churned if r["level"] in ("Low", "Unknown")]
    lines += ["", "## Churned but not flagged", ""]
    lines += [f"- {r['account']}: {r['level']}, {r['score']} points"
              + (f" ({', '.join(r['gaps'])})" if r["gaps"] else "") for r in missed] or ["- None"]
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder")
    ap.add_argument("--lead", type=int, default=90, help="days before renewal to rate at")
    ap.add_argument("--mock", action="store_true", help="label the results as invented data")
    a = ap.parse_args()
    try:
        text = report(score_all(a.folder, a.lead), a.lead)
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Error: {exc}")
    if a.mock:
        text = text.replace("# Backtest\n", "# Backtest\n\n> **Mock data.** These accounts are "
                            "invented. The results show how the test works, not how accurate "
                            "the agent is on real customers.\n", 1)
    print(text)
