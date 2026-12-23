"""Combine CRM, call and product signals into a renewal risk report.

Uses only the Python standard library. The points are a transparent starting
point, not a trained model: check them against your own past renewals.
"""
import argparse
import csv
from collections import defaultdict
from datetime import date, timedelta

HIGH, MEDIUM = 6, 3
CALL_WINDOW_DAYS = 90
CALL_CAP = 5  # stops one talkative account from dominating
RISK_SIGNALS = {"pricing", "competitor", "low_value", "missing_feature",
                "poor_support", "champion_change", "budget_cut"}
SIGNALS = RISK_SIGNALS | {"positive"}
NEEDED = {
    "accounts": {"account", "arr", "renewal_date", "forecast", "last_contact",
                 "open_escalations", "champion_left"},
    "usage": {"account", "active_users_before", "active_users_now", "core_feature_used"},
    "calls": {"account", "call_date", "signal", "severity", "evidence",
              "call_ref", "product_need"},
}


def load(path, kind):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = NEEDED[kind] - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing columns {', '.join(sorted(missing))}")
        return [{k: (v or "").strip() for k, v in r.items() if k} for r in reader]


def one_per_account(rows, kind):
    out = {}
    for r in rows:
        if r["account"] in out:
            raise ValueError(f"{kind}: '{r['account']}' is listed twice")
        out[r["account"]] = r
    return out


def crm_risks(a, today):
    out = []
    if a["champion_left"].lower() == "yes":
        out.append((3, "Champion has left"))
    escalations = int(a["open_escalations"] or 0)
    if escalations:
        out.append((min(escalations, 2), f"{escalations} open escalation(s)"))
    if not a["last_contact"]:
        out.append((1, "No contact on record"))
    else:
        days = (today - date.fromisoformat(a["last_contact"])).days
        if days > 30:
            out.append((1, f"No contact for {days} days"))
    return out


def usage_risks(u):
    out = []
    before, now = float(u["active_users_before"]), float(u["active_users_now"])
    if before > 0:
        drop = (before - now) / before
        if drop >= 0.2:
            out.append((3 if drop >= 0.4 else 2, f"Active users down {drop:.0%}"))
    elif now == 0:
        out.append((3, "No active users in either period"))
    if u["core_feature_used"].lower() == "no":
        out.append((1, "Core feature not used"))
    return out


def call_risks(calls):
    worst = {}
    for c in calls:
        if c["signal"] in RISK_SIGNALS:
            old = worst.get(c["signal"])
            if not old or int(c["severity"]) > int(old["severity"]):
                worst[c["signal"]] = c
    ranked = sorted(worst.values(), key=lambda c: -int(c["severity"]))
    out, left = [], CALL_CAP
    for c in ranked:
        points = min(int(c["severity"]), left)
        left -= points
        out.append((points, f"{c['signal'].replace('_', ' ').capitalize()}: "
                            f"{c['evidence']} ({c['call_ref']})"))
    return out


def assess(accounts, usage, calls, today, window):
    accounts, usage = one_per_account(accounts, "accounts"), one_per_account(usage, "usage")
    recent = defaultdict(list)
    for c in calls:
        if c["signal"] not in SIGNALS:
            raise ValueError(f"calls: unknown signal '{c['signal']}'")
        if c["severity"] not in ("1", "2", "3"):
            raise ValueError(f"calls: severity must be 1, 2 or 3, got '{c['severity']}'")
        if c["account"] not in accounts:
            raise ValueError(f"calls: '{c['account']}' is not in accounts")
        age = (today - date.fromisoformat(c["call_date"])).days
        if 0 <= age <= CALL_WINDOW_DAYS:
            recent[c["account"]].append(c)

    results = []
    for name, a in accounts.items():
        renewal = date.fromisoformat(a["renewal_date"])
        if not today <= renewal <= today + timedelta(days=window):
            continue
        gaps, risks = [], crm_risks(a, today)
        if name in usage:
            risks += usage_risks(usage[name])
        else:
            gaps.append("no usage data")
        if recent[name]:
            risks += call_risks(recent[name])
        else:
            gaps.append(f"no calls in {CALL_WINDOW_DAYS} days")
        score = sum(p for p, _ in risks)
        level = "High" if score >= HIGH else "Medium" if score >= MEDIUM else "Low"
        if level == "Low" and gaps:
            level = "Unknown"  # missing data is not good news
        results.append({
            "account": name, "arr": float(a["arr"]), "renewal": renewal,
            "days": (renewal - today).days, "forecast": a["forecast"],
            "score": score, "level": level, "gaps": gaps,
            "risks": sorted(risks, key=lambda r: -r[0]),
            "positives": [c for c in recent[name] if c["signal"] == "positive"],
            "calls": recent[name]})
    order = {"High": 0, "Medium": 1, "Unknown": 2, "Low": 3}
    return sorted(results, key=lambda r: (order[r["level"]], -r["arr"]))


def product_needs(results):
    needs = defaultdict(dict)
    for r in results:
        for c in r["calls"]:
            if c["product_need"] and c["signal"] in RISK_SIGNALS:
                needs[c["product_need"]].setdefault(r["account"], (r, []))[1].append(c["call_ref"])
    rows = [{"need": need,
             "accounts": list(accts),
             "arr": sum(r["arr"] for r, _ in accts.values()),
             "at_risk": sum(r["arr"] for r, _ in accts.values()
                            if r["level"] in ("High", "Medium")),
             "first": min(r["renewal"] for r, _ in accts.values()),
             "refs": [ref for _, refs in accts.values() for ref in refs]}
            for need, accts in needs.items()]
    return sorted(rows, key=lambda n: (-n["at_risk"], n["first"]))


def report(results, today, window, currency="£"):
    money = lambda v: f"{currency}{v:,.0f}"
    lines = ["# Renewal risk report", "",
             f"{len(results)} renewals in the next {window} days, as of {today}. "
             f"{money(sum(r['arr'] for r in results))} ARR is due, of which "
             f"{money(sum(r['arr'] for r in results if r['level'] == 'High'))} is high risk.",
             "", "| Account | Risk | Points | ARR | Renews in | CRM forecast |",
             "|---|---|---:|---:|---:|---|"]
    for r in results:
        lines.append(f"| {r['account']} | {r['level']} | {r['score']} | {money(r['arr'])} "
                     f"| {r['days']} days | {r['forecast']} |")

    clash = [r for r in results if r["level"] == "High"
             and r["forecast"].lower() in ("commit", "best case")]
    lines += ["", "## Forecast to challenge", ""]
    lines += [f"- **{r['account']}** is forecast as {r['forecast']}, but the evidence "
              f"says high risk." for r in clash] or ["- None"]

    lines += ["", "## Evidence by account"]
    for r in results:
        lines += ["", f"### {r['account']} ({r['level']})", ""]
        lines += [f"- +{p} {text}" if p else f"- {text}, no points as calls are capped at {CALL_CAP}"
                  for p, text in r["risks"]] or ["- No risk signals found"]
        lines += [f"- In your favour: {c['evidence']} ({c['call_ref']})"
                  for c in r["positives"]]
        lines += [f"- Data gap: {g}" for g in r["gaps"]]

    lines += ["", "## Product needs behind the risk", ""]
    needs = product_needs(results)
    if needs:
        lines += ["| Need | Accounts | High or medium risk ARR | First renewal | Calls |",
                  "|---|---|---:|---|---|"]
        lines += [f"| {n['need']} | {', '.join(n['accounts'])} | {money(n['at_risk'])} "
                  f"| {n['first']} | {', '.join(n['refs'])} |" for n in needs]
        lines += ["", "ARR shows who raised the need. It does not mean that building "
                  "it would save that revenue. One account can appear in several rows, "
                  "so do not add the rows together."]
    else:
        lines.append("None raised in recent calls.")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for kind in NEEDED:
        ap.add_argument(f"--{kind}", required=True, help=f"{kind} CSV")
    ap.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    ap.add_argument("--window", type=int, default=120, help="days ahead to look")
    ap.add_argument("--currency", default="£")
    a = ap.parse_args()
    try:
        found = assess(load(a.accounts, "accounts"), load(a.usage, "usage"),
                       load(a.calls, "calls"), a.as_of, a.window)
        print(report(found, a.as_of, a.window, a.currency))
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Error: {exc}")
