---
name: funnel-decomposition
description: Explain why sign-ups or sales changed between two periods by splitting the change into traffic and each conversion step, by segment. Use when a top-line number moves and the team is debating whether it is acquisition or conversion.
---

# Funnel decomposition

Answers "is it traffic or is it the product?" with numbers that add up to the whole change.

## Inputs
A CSV with `period`, `segment`, then the funnel steps in order from first to last, as counts.

## Steps
1. Check that both periods are the same length and season, and that tracking did not change between them.
2. Run:
   ```bash
   pip install -r scripts/requirements.txt
   python scripts/decompose.py examples/funnel.csv --before 2025 --after 2026
   ```
3. Read the totals first: which step explains most of the change?
4. Then find the segment where that step moved most.
5. Turn the finding into one hypothesis and the cheapest way to test it.

## Output
How much of the change each step and segment explains. See [examples/output.md](examples/output.md).

## Method
The final count equals the first step multiplied by each conversion rate. The script splits the change using logarithmic mean weights (the LMDI method), so the parts sum exactly to the total. Segments with a zero cannot be split this way and are listed separately.

## Limits
- This shows where the change happened, not why.
- Two effects can cancel out. Look at the segments even when the total is flat.
- Rates from small segments swing by chance. Treat them with care.
