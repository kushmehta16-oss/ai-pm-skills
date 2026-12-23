"""Download a Kaggle dataset (or read local CSVs) and print a quality profile."""
import argparse
import re
import subprocess
from pathlib import Path

import pandas as pd


def download(slug, out):
    if not re.fullmatch(r"[\w-]+/[\w.-]+", slug):
        raise SystemExit("Error: use the form owner/dataset-name")
    folder = Path(out) / slug.replace("/", "__")
    folder.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(["kaggle", "datasets", "download", slug,
                        "-p", str(folder), "--unzip"], check=True)
    except FileNotFoundError:
        raise SystemExit("Error: the kaggle tool is missing. Run: pip install kaggle")
    except subprocess.CalledProcessError:
        raise SystemExit("Error: download failed. Check the name and your Kaggle token.")
    return folder


def notes(col):
    out = []
    missing = col.isna().mean()
    if missing > 0.2:
        out.append("many missing")
    unique = col.nunique()
    if unique <= 1:
        out.append("constant")
    elif unique == len(col) and not pd.api.types.is_float_dtype(col):
        out.append("possible ID")
    return ", ".join(out)


def profile(path, max_rows):
    try:
        df = pd.read_csv(path, nrows=max_rows, low_memory=False)
    except UnicodeDecodeError:
        df = pd.read_csv(path, nrows=max_rows, low_memory=False, encoding="latin-1")
    limit = f" (first {max_rows:,} only)" if len(df) == max_rows else ""
    lines = [f"## {path.name}", "",
             f"{len(df):,} rows{limit}, {df.shape[1]} columns, "
             f"{df.duplicated().sum():,} duplicate rows", "",
             "| Column | Type | Missing | Unique | Range | Notes |",
             "|---|---|---:|---:|---|---|"]
    for name in df:
        c = df[name]
        numeric = pd.api.types.is_numeric_dtype(c) and not pd.api.types.is_bool_dtype(c)
        span = f"{c.min():g} to {c.max():g}" if numeric and c.notna().any() else ""
        kind = "number" if numeric else "text"
        if pd.api.types.is_bool_dtype(c):
            kind = "true/false"
        missing = c.isna().mean() if len(c) else 0
        label = str(name).replace("|", "\\|")
        lines.append(f"| {label} | {kind} | {missing:.0%} | {c.nunique():,} | "
                     f"{span} | {notes(c)} |")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("slug", nargs="?", help="owner/dataset-name")
    ap.add_argument("--local", help="folder of CSV files to profile instead")
    ap.add_argument("--out", default="data")
    ap.add_argument("--max-rows", type=int, default=200_000)
    a = ap.parse_args()
    if bool(a.slug) == bool(a.local):
        ap.error("give either owner/dataset-name or --local")
    folder = Path(a.local) if a.local else download(a.slug, a.out)
    files = sorted(folder.rglob("*.csv"))
    if not files:
        raise SystemExit(f"No CSV files found in {folder}")
    print("# Dataset profile\n")
    for f in files:
        try:
            print(profile(f, a.max_rows) + "\n")
        except (pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
            print(f"## {f.name}\n\nCould not read: {exc}\n")
