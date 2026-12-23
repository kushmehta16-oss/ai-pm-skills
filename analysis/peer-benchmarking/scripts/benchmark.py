"""Benchmark one account against its peers and print a Markdown table."""
import argparse

import pandas as pd

MIN_PEERS = 5


def benchmark(df, target, segment=None, lower_is_better=()):
    if segment:
        if "segment" not in df:
            raise ValueError("--segment needs a 'segment' column")
        df = df[(df["segment"] == segment) | (df["name"] == target)]
    own = df[df["name"] == target]
    if len(own) != 1:
        raise ValueError(f"expected one row for '{target}', found {len(own)}")
    peers = df[df["name"] != target]
    metrics = df.drop(columns=["name", "segment"], errors="ignore") \
                .select_dtypes("number").columns
    unknown = set(lower_is_better) - set(metrics)
    if unknown:
        raise ValueError(f"not numeric metrics: {', '.join(sorted(unknown))}")

    rows = []
    for m in metrics:
        value, group = own[m].iloc[0], peers[m].dropna()
        if pd.isna(value):
            continue
        if len(group) < MIN_PEERS:
            raise ValueError(f"{m}: only {len(group)} peers, need {MIN_PEERS}")
        sign = -1 if m in lower_is_better else 1
        beaten = (sign * group < sign * value).sum()
        tied = (group == value).sum()
        median = group.median()
        gap = (value - median) / abs(median) * 100 if median else float("nan")
        better = sign * (value - median)
        rows.append({
            "metric": m, "value": value, "peer_median": median, "gap_pct": gap,
            "percentile": 100 * (beaten + tied / 2) / len(group),
            "position": "ahead" if better > 0 else "behind" if better < 0 else "level",
            "peers": len(group)})
    if not rows:
        raise ValueError("no numeric metrics to compare")
    return pd.DataFrame(rows).sort_values("percentile", ignore_index=True)


def to_markdown(result, target):
    lines = [f"# {target} against its peers", "",
             "| Metric | Value | Peer median | Gap | Percentile | Position |",
             "|---|---:|---:|---:|---:|---|"]
    for r in result.itertuples():
        gap = "n/a" if pd.isna(r.gap_pct) else f"{r.gap_pct:+.0f}%"
        lines.append(f"| {r.metric} | {r.value:g} | {r.peer_median:g} | {gap} | "
                     f"{r.percentile:.0f} | {r.position} |")
    lines += ["", "Weakest metric first. Percentile is the share of peers this "
              "account does better than, so higher is always better."]
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv")
    ap.add_argument("--target", required=True)
    ap.add_argument("--segment")
    ap.add_argument("--lower-is-better", nargs="*", default=[])
    a = ap.parse_args()
    try:
        table = benchmark(pd.read_csv(a.csv), a.target, a.segment, a.lower_is_better)
    except ValueError as exc:
        raise SystemExit(f"Error: {exc}")
    print(to_markdown(table, a.target))
