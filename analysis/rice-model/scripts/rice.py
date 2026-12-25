#!/usr/bin/env python3
"""RICE with linear impact (value) and log impact (1/10/100 by evidence), plus a rank range from effort uncertainty. Standard library only."""
import argparse, csv, math, random, sys

NEEDED = ["initiative", "reach", "value", "confidence", "engineers", "weeks", "effort_source", "depends_on", "impact_tier", "impact_evidence"]


def number(row, col, line):
    raw = (row.get(col) or "").strip().replace(",", "").replace("£", "")
    pct = raw.endswith("%")
    try:
        n = float(raw.rstrip("%"))
    except ValueError:
        sys.exit(f"ERROR line {line}: {col} is '{row.get(col)}', not a number")
    if not math.isfinite(n) or n <= 0:
        sys.exit(f"ERROR line {line}: {col} must be above 0")
    return n / 100 if pct else n


def load(path, baseline):
    with open(path, encoding="utf-8-sig", newline="") as h:
        reader = csv.DictReader(h)
        missing = [c for c in NEEDED if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit("ERROR missing columns: " + ", ".join(missing))
        items = []
        for line, row in enumerate(reader, 2):
            name = (row["initiative"] or "").strip()
            if not name:
                sys.exit(f"ERROR line {line}: initiative is blank")
            it = {c: number(row, c, line) for c in ("reach", "value", "confidence", "engineers", "weeks")}
            if it["confidence"] > 1:
                sys.exit(f"ERROR line {line}: confidence must be 0-1 or a percentage, e.g. 0.5 or 50%")
            source = (row["effort_source"] or "").strip().lower()
            if source not in ("engineering", "assumed"):
                sys.exit(f"ERROR line {line}: effort_source must be 'engineering' or 'assumed'")
            it.update(name=name, source=source, depends=(row["depends_on"] or "").strip())
            it["effort"] = it["engineers"] * it["weeks"]
            it["lin"] = it["value"] / it["reach"] / baseline
            it["log"] = number(row, "impact_tier", line)
            if it["log"] not in (1, 10, 100):
                sys.exit(f"ERROR line {line}: impact_tier must be 1, 10 or 100")
            if not (row["impact_evidence"] or "").strip():
                sys.exit(f"ERROR line {line}: impact_evidence is blank; say what supports the tier")
            for m in ("lin", "log"):
                it["rice_" + m] = it["reach"] * it[m] * it["confidence"] / it["effort"]
            items.append(it)
    if not items:
        sys.exit("ERROR no initiatives found")
    names = [i["name"] for i in items]
    if len(set(names)) != len(names):
        sys.exit("ERROR two rows share an initiative name")
    for i in items:
        if i["depends"] and i["depends"] not in names:
            sys.exit(f"ERROR '{i['name']}' depends on '{i['depends']}', which isn't a row")
    return items


def rank(items, score):
    return {i["name"]: p for p, i in enumerate(sorted(items, key=lambda i: -score(i)), 1)}


def rank_ranges(items, method, spread, runs=5000):
    """Middle 90% of ranks when every effort varies independently within +/- spread."""
    rng, seen = random.Random(7), {i["name"]: [] for i in items}
    for _ in range(runs):
        drawn = {i["name"]: i["rice_" + method] / rng.uniform(1 - spread, 1 + spread) for i in items}
        for name, p in rank(items, lambda i: drawn[i["name"]]).items():
            seen[name].append(p)
    out = {}
    for name, ps in seen.items():
        ps.sort()
        lo, hi = ps[int(0.05 * runs)], ps[int(0.95 * runs) - 1]
        out[name] = str(lo) if lo == hi else f"{lo}-{hi}"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs")
    ap.add_argument("--baseline", type=float, required=True, help="average value per account; scores 1.0")
    ap.add_argument("--capacity", type=float, help="engineer-weeks available")
    ap.add_argument("--uncertainty", type=float, default=0.5, help="effort error, 0.5 = +/-50%% (default)")
    ap.add_argument("--out", help="also write scores to this CSV")
    a = ap.parse_args()
    if a.baseline <= 0 or not 0 <= a.uncertainty < 1:
        sys.exit("ERROR baseline must be above 0, and uncertainty from 0 to below 1")
    try:
        items = load(a.inputs, a.baseline)
    except OSError as e:
        sys.exit(f"ERROR {e}")
    ranks = {m: rank(items, lambda i, m=m: i["rice_" + m]) for m in ("lin", "log")}
    ranges = {m: rank_ranges(items, m, a.uncertainty) for m in ("lin", "log")}
    items.sort(key=lambda i: -i["rice_lin"])

    print("| Initiative | Reach | Linear impact | Log impact (1/10/100) | Confidence | Effort (eng-weeks) | Linear RICE | Rank (range) | Log RICE | Rank (range) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for i in items:
        n, star = i["name"], "*" if i["source"] == "assumed" else ""
        print(f"| {n} | {i['reach']:g} | {i['lin']:.2f} | {i['log']:g} | {i['confidence']:.0%} | {i['effort']:g}{star} "
              f"| {i['rice_lin']:.2f} | {ranks['lin'][n]} ({ranges['lin'][n]}) | {i['rice_log']:.2f} | {ranks['log'][n]} ({ranges['log'][n]}) |")
    print(f"\nRange = likely ranks (90%) if each effort is off by up to {a.uncertainty:.0%}. * = assumed effort.")

    for i in items:
        l, g = ranks["lin"][i["name"]], ranks["log"][i["name"]]
        if l != g:
            print(f"NOTE {i['name']}: rank {l} linear, {g} log.")
        if i["depends"] and any(ranks[m][i["name"]] < ranks[m][i["depends"]] for m in ranks):
            print(f"NOTE {i['name']} ranks above '{i['depends']}', which it depends on.")
    print("\nIf one tier were different (log rank):")
    for i in items:
        moves = []
        for t in (1, 10, 100):
            if t != i["log"]:
                alt = rank(items, lambda x: x["rice_log"] * (t / x["log"] if x is i else 1))[i["name"]]
                moves.append(f"tier {t} -> {alt}")
        print(f"- {i['name']}: now tier {i['log']:g}, rank {ranks['log'][i['name']]}; " + ", ".join(moves))
    if a.capacity:
        total = sum(i["effort"] for i in items)
        print(f"CAPACITY all items need {total:g} engineer-weeks ({total * (1 + a.uncertainty):g} worst case), {a.capacity:g} available.")
        for i in items:
            if i["effort"] * (1 + a.uncertainty) > a.capacity:
                print(f"NOTE {i['name']} alone needs {i['effort']:g}, up to {i['effort'] * (1 + a.uncertainty):g} worst case: may not fit.")
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8") as h:
            w = csv.writer(h)
            w.writerow(["initiative", "reach", "linear_impact", "impact_tier", "confidence", "effort", "effort_source",
                        "linear_rice", "linear_rank", "linear_rank_range", "log_rice", "log_rank", "log_rank_range"])
            for i in items:
                n = i["name"]
                w.writerow([n, i["reach"], round(i["lin"], 4), round(i["log"], 4), i["confidence"], i["effort"], i["source"],
                            round(i["rice_lin"], 4), ranks["lin"][n], ranges["lin"][n] + " ", round(i["rice_log"], 4), ranks["log"][n], ranges["log"][n] + " "])


if __name__ == "__main__":
    main()
