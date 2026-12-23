"""Split a change in funnel output into traffic and conversion effects."""
import argparse
from math import isclose, log

import pandas as pd


def log_mean(a, b):
    return a if isclose(a, b) else (a - b) / (log(a) - log(b))


def decompose(df, before, after):
    steps = [c for c in df.columns if c not in ("period", "segment")]
    if not {"period", "segment"} <= set(df.columns) or len(steps) < 2:
        raise ValueError("need period, segment and at least two step columns")
    if df[steps].isna().any().any() or not all(
            pd.api.types.is_numeric_dtype(df[s]) for s in steps):
        raise ValueError("every step needs a number in every row")
    df = df.assign(period=df["period"].astype(str))
    for p in (before, after):
        if p not in set(df["period"]):
            raise ValueError(f"no rows for period '{p}'")
    data = df.groupby(["period", "segment"])[steps].sum()
    old, new = (data.loc[p] for p in (before, after))
    segments = old.index.union(new.index)
    old, new = (d.reindex(segments, fill_value=0) for d in (old, new))

    effects = [f"Traffic ({steps[0]})"] + [
        f"{a} → {b}" for a, b in zip(steps, steps[1:])]
    rows, unsplit = {}, {}
    for seg in segments:
        o, n = old.loc[seg].tolist(), new.loc[seg].tolist()
        if min(o + n) <= 0:
            unsplit[seg] = n[-1] - o[-1]
            continue
        weight = log_mean(n[-1], o[-1])
        ratios = [log(n[0] / o[0])] + [
            log((n[i] / n[i - 1]) / (o[i] / o[i - 1])) for i in range(1, len(steps))]
        rows[seg] = dict(zip(effects, (weight * r for r in ratios)))
    table = pd.DataFrame.from_dict(rows, orient="index", columns=effects)
    return table, unsplit, old[steps[-1]].sum(), new[steps[-1]].sum(), steps[-1]


def to_markdown(table, unsplit, old, new, outcome):
    total = new - old
    change = f" ({total / old:+.1%})" if old else ""
    lines = [f"# Why {outcome} changed", "",
             f"{old:,.0f} → {new:,.0f}, a change of {total:+,.0f}{change}", "",
             "| Segment | " + " | ".join(table.columns) + " | Total |",
             "|---" + "|---:" * (len(table.columns) + 1) + "|"]
    for seg, row in table.iterrows():
        lines.append(f"| {seg} | " + " | ".join(f"{v:+,.0f}" for v in row)
                     + f" | {row.sum():+,.0f} |")
    sums = table.sum()
    lines.append("| **All** | " + " | ".join(f"**{v:+,.0f}**" for v in sums)
                 + f" | **{sums.sum():+,.0f}** |")
    lines += ["", f"Each cell is the number of {outcome} gained or lost because of "
              "that step. Rounded figures may not add up exactly."]
    if unsplit:
        lines += ["", "Not split, because a step was zero:"]
        lines += [f"- {s}: {v:+,.0f}" for s, v in unsplit.items()]
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv")
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    a = ap.parse_args()
    try:
        print(to_markdown(*decompose(pd.read_csv(a.csv), a.before, a.after)))
    except ValueError as exc:
        raise SystemExit(f"Error: {exc}")
