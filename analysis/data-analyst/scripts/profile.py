#!/usr/bin/env python3
"""Profile CSV exports without printing personal data: shape, fill, numeric/date range, low-cardinality values."""
import collections, csv, os, re, sys

csv.field_size_limit(10**9)
PRIVATE = re.compile(r"name|email|phone|message|text|content|note|answer|title|link|prompt|motivation|driver|(^|_)id$", re.I)
DATE = re.compile(r"\d{4}-\d\d-\d\d")


def number(s):
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return None


def describe(col, values):
    uniq = collections.Counter(values)
    if not values:
        return "EMPTY"
    if DATE.match(values[0]) and all(DATE.match(v) for v in values):
        return f"dates {min(values)[:10]} to {max(values)[:10]}"
    if PRIVATE.search(col) and not re.search(r"^num_|_msgs$", col, re.I):
        return "hidden"
    nums = [number(v) for v in values]
    if len(uniq) > 12 and None not in nums:
        nums.sort()
        return f"min {nums[0]:g}, median {nums[len(nums)//2]:g}, max {nums[-1]:g}, sum {sum(nums):g}"
    if len(uniq) <= 12:
        return ", ".join(f"{k[:30]}={n}" for k, n in uniq.most_common(8))
    return "free text / many values"


def profile(path):
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as h:
        rows = list(csv.reader(h))
    print(f"\n## {os.path.basename(path)}")
    if not rows:
        print("EMPTY FILE")
        return
    head, data = rows[0], rows[1:]
    print(f"{len(data)} rows, {len(head)} columns, {len(data) - len(set(map(tuple, data)))} duplicate rows")
    ragged = sum(len(r) != len(head) for r in data)
    if ragged:
        print(f"WARNING: {ragged} rows have the wrong column count")
    if data and head and any(not r[0].strip() for r in data if r):
        print("NOTE: first column has blanks; check for a total row")
    for i, col in enumerate(head):
        values = [r[i].strip() for r in data if i < len(r) and r[i].strip()]
        fill = 100 * len(values) / len(data) if data else 0
        print(f"- {col}: {fill:.0f}% filled, {len(set(values))} unique | {describe(col, values)}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: profile.py FILE.csv [FILE.csv ...]   (CSV only; convert XLSX first)")
    for p in sys.argv[1:]:
        try:
            profile(p)
        except OSError as e:
            print(f"\n## {p}\nERROR: {e}")
