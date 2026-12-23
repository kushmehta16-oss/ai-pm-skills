"""Generate invented past renewals for trying out backtest.py.

No real customers are involved. Each account gets a hidden health value that
drives both its signals and its outcome, with noise, so some healthy-looking
accounts churn and some worrying ones renew. The generator knows nothing about
the points used in renewal_risk.py.
"""
import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

NEEDS = ["Offline mode", "Bulk editing", "Role-based access"]
CALLS = {
    "missing_feature": "Relies on a manual workaround",
    "low_value": "Struggles to show results internally",
    "pricing": "Asked for a lower price",
    "competitor": "Is comparing another supplier",
    "poor_support": "Unhappy with time to resolve an issue",
    "budget_cut": "New approval step for all spending",
}


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def generate(count, seed):
    rng = random.Random(seed)
    accounts, usage, calls, outcomes = [], [], [], []
    for i in range(1, count + 1):
        name = f"Mock account {i:02d}"
        trouble = rng.random()  # hidden: 0 is healthy, 1 is in trouble
        chance = lambda low, high: rng.random() < low + (high - low) * trouble
        renewal = date(2026, 1, 1) + timedelta(days=rng.randrange(330))
        seen = renewal - timedelta(days=90)  # what was known 90 days before

        accounts.append({
            "account": name, "arr": rng.randrange(15, 121) * 1000,
            "renewal_date": renewal,
            "forecast": rng.choices(["Commit", "Best Case", "Pipeline"],
                                    [6 - 3 * trouble, 3, 1 + 3 * trouble])[0],
            "last_contact": seen - timedelta(days=rng.randrange(3, 30 + int(50 * trouble))),
            "open_escalations": sum(chance(0.05, 0.5) for _ in range(2)),
            "champion_left": "yes" if chance(0.05, 0.35) else "no"})

        if rng.random() > 0.1:  # some accounts have no tracking
            before = rng.randrange(30, 200)
            change = rng.gauss(0.1 - 0.5 * trouble, 0.15)
            usage.append({"account": name, "active_users_before": before,
                          "active_users_now": max(0, round(before * (1 + change))),
                          "core_feature_used": "no" if chance(0.05, 0.5) else "yes"})

        for n in range(rng.randrange(0, 4)):
            bad = chance(0.15, 0.85)
            signal = rng.choice(list(CALLS)) if bad else "positive"
            calls.append({
                "account": name, "call_date": seen - timedelta(days=rng.randrange(1, 85)),
                "signal": signal, "severity": rng.choice([1, 2, 2, 3]) if bad else 1,
                "evidence": CALLS.get(signal, "Happy with progress"),
                "call_ref": f"mock-{i:02d}-{n + 1}",
                "product_need": rng.choice(NEEDS) if signal == "missing_feature" else ""})

        outcomes.append({"account": name,
                         "outcome": "churned" if chance(0.0, 0.6) else "renewed"})
    return {"accounts": accounts, "usage": usage, "calls": calls, "outcomes": outcomes}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--count", type=int, default=40)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default="examples/backtest")
    a = ap.parse_args()
    folder = Path(a.out)
    folder.mkdir(parents=True, exist_ok=True)
    for kind, rows in generate(a.count, a.seed).items():
        write(folder / f"{kind}.csv", rows)
    print(f"Wrote {a.count} invented renewals to {folder}")
