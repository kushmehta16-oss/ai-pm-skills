---
name: competitor-analysis
description: Research competitors and build an evidence-backed capability matrix that shows gaps, parity and where to differentiate. Use for market scans, positioning, roadmap decisions or interview case studies.
---

# Competitor analysis

Every cell in the matrix traces back to a source and a date.

## Steps
1. Write down the decision this will inform. It sets which capabilities matter.
2. Choose 3 to 5 competitors, including the status quo such as a spreadsheet or doing nothing.
3. List 5 to 10 capabilities in the customer's words, not feature names.
4. Research each one from public sources: product pages, documentation, pricing, changelogs and reviews. Record every finding as a row in an evidence CSV:

   | Column | Values |
   |---|---|
   | `competitor`, `capability` | Names, spelled the same each time |
   | `status` | `yes`, `partial`, `no` or `unknown` |
   | `source_url` | The page it came from |
   | `checked_on` | `YYYY-MM-DD` |
   | `note` | What the source shows |

5. Build the matrix:
   ```bash
   python scripts/matrix.py examples/evidence.csv --us "Us" --as-of 2026-12-23
   ```
   It uses only the Python standard library.
6. Write the reading: where you are behind, where you are level, where you lead, and the one move you recommend.

## Output
A matrix, a list of gaps and leads, and a list of evidence to fix. See [examples/output.md](examples/output.md).

## Limits
- "I couldn't find it" is `unknown`, not `no`.
- Marketing pages show what is claimed. Reviews and documentation show what works.
- Use public information only. No fake sign-ups or pretending to be a customer.
- Matching a competitor's feature is not a strategy. Say which gaps to leave open.
