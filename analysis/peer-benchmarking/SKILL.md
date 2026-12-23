---
name: peer-benchmarking
description: Compare one account, product or market with a peer group across several metrics, showing rank, percentile and gap to the median. Use for customer benchmarking reports, account reviews or finding where to improve first.
---

# Peer benchmarking

## Inputs
A CSV with one row per account: a `name` column, an optional `segment` column, and one numeric column per metric.

## Steps
1. Agree the peer group first. Peers should be similar in size and market. Choosing them after seeing the results is cherry-picking.
2. Mark metrics where lower is better, such as response time or churn.
3. Run:
   ```bash
   pip install -r scripts/requirements.txt
   python scripts/benchmark.py examples/accounts.csv --target "Northfield" \
     --segment Large --lower-is-better response_hours
   ```
4. Read the table. Pick the one or two gaps that matter most to the goal, which may not be the largest.
5. Suggest an action for each gap, and say what the leading peers might be doing differently. Mark that as a hypothesis.

## Output
A Markdown table of value, peer median, gap and percentile per metric, then a short written reading. See [examples/output.md](examples/output.md).

## Limits
- The script refuses groups with fewer than 5 peers, because small groups can reveal who the peers are.
- Never name peers in a customer-facing report without their permission.
- A gap shows a difference, not its cause.
