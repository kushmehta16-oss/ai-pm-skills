#!/usr/bin/env python3
"""Build or grow a golden dataset from real assistant conversations.

Each input line is one conversation (JSONL) with: id, intent, user, context,
answer, and optionally reference (a reviewer's correct answer) and feedback
("up", "down" or null).

  build:  python3 -I build_golden.py conversations.jsonl --out golden.jsonl
  merge:  python3 -I build_golden.py --merge labelled.jsonl --out golden.jsonl

Cases with a reference go into the golden set. The rest go to a labelling
queue, downvoted first, for a person to write the reference. PII is redacted
before anything is written.
"""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

PII = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL]"),
    (re.compile(r"\+?\d[\d ()-]{7,}\d"), "[PHONE]"),
    (re.compile(r"\b(?:\d[ -]?){13,19}\b"), "[CARD]"),
    (re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"), "[IBAN]"),
]
TEXT_FIELDS = ("user", "context", "answer", "reference")
MIN_PER_INTENT = 3


def redact(text):
    if not isinstance(text, str):
        return text
    for pattern, token in PII:
        text = pattern.sub(token, text)
    return text


def norm(text):
    return re.sub(r"[^a-z0-9 ]", "", (text or "").lower()).strip()


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as e:
                    sys.exit(f"{path}:{n}: invalid JSON ({e})")
    return rows


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def to_case(conv):
    case = {k: redact(conv.get(k)) for k in TEXT_FIELDS}
    case.update(id=conv["id"], intent=conv.get("intent", "unknown"),
                feedback=conv.get("feedback"), added=str(date.today()))
    return case


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("conversations", nargs="?", help="conversations JSONL")
    ap.add_argument("--merge", help="labelled JSONL to add to an existing golden set")
    ap.add_argument("--out", required=True, help="golden set JSONL (read too, when it exists)")
    ap.add_argument("--queue", default="to_label.jsonl", help="labelling queue to write")
    a = ap.parse_args()
    if not a.conversations and not a.merge:
        ap.error("give a conversations file or --merge")

    out = Path(a.out)
    golden = read_jsonl(out) if out.exists() else []
    seen_ids = {c["id"] for c in golden}
    seen_q = {norm(c["user"]) for c in golden}

    incoming = read_jsonl(a.merge or a.conversations)
    added, dupes, queue = [], 0, []
    for conv in incoming:
        if "id" not in conv or "user" not in conv:
            sys.exit(f"every row needs id and user: {conv}")
        case = to_case(conv)
        if case["id"] in seen_ids or norm(case["user"]) in seen_q:
            dupes += 1
            continue
        if not (case.get("reference") or "").strip():
            queue.append(case)
            continue
        golden.append(case)
        added.append(case)
        seen_ids.add(case["id"])
        seen_q.add(norm(case["user"]))

    write_jsonl(out, golden)
    queue.sort(key=lambda c: (c.get("feedback") != "down", c["intent"]))
    if queue:
        write_jsonl(a.queue, queue)

    redactions = sum(json.dumps(c).count(t) for c in added for _, t in PII)
    print(f"Golden set: {len(golden)} cases ({len(added)} added, {dupes} duplicates skipped, "
          f"{redactions} PII items redacted in new cases)")
    if queue:
        print(f"Labelling queue: {len(queue)} cases without a reference -> {a.queue} (downvoted first)")
    counts = Counter(c["intent"] for c in golden)
    print("Cases per intent: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    thin = [k for k, v in counts.items() if v < MIN_PER_INTENT]
    if thin:
        print(f"Too few cases to trust a per-intent score (< {MIN_PER_INTENT}): {', '.join(sorted(thin))}")


if __name__ == "__main__":
    main()
