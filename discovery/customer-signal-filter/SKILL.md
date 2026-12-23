---
name: customer-signal-filter
description: Filter a week of customer feedback records from Airtable (or a CSV) into a short list of signals worth investigating. Use for weekly feedback reviews or before writing a product brief.
---

# Customer signal filter

A narrow first pass, suited to a small, fast model. It selects and groups. It does not propose solutions.

## Inputs
- The Airtable base and table, or a CSV export
- Date range (default: last 7 days)
- Optional: current product goals, used for ranking

## Steps
1. Fetch only the records in the date range. Read only.
2. Drop duplicates, internal tests and records with no usable content.
3. Group records that describe the same underlying problem, even when the wording differs.
4. For each group, note how many separate customers raised it, who they are by segment, and one representative quote.
5. Rank by number of customers, severity and fit with current goals.

## Output
Up to 7 signals:

| Signal | Customers | Segment | Severity | Quote | Record links |
|---|---|---|---|---|---|

Finish with the number of records read, dropped and left ungrouped.

## Limits
- Count customers, not messages. One loud customer is one customer.
- Keep a single severe report, such as data loss or blocked access, whatever its count.
- Remove personal names and contact details from quotes.
- Never edit or delete source records.
