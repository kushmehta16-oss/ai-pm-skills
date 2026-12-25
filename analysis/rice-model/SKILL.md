---
name: rice-model
description: Score and rank product initiatives with a RICE model that shows linear and logarithmic (1/10/100 by evidence) impact side by side, takes effort from engineering estimates, and tests whether the ranking survives estimate error. Use when the user asks to RICE, prioritise, rank or score features, bets, requests or roadmap items, or to rerun or change an earlier RICE. For analysing the evidence behind the inputs, use data-analyst first.
---

# RICE model

RICE = Reach x Impact x Confidence / Effort, scored twice: once on the money involved, once on how strongly the evidence shows it fixes the problem.

- **Linear impact** = average value per account / baseline. One 500k deal counts the same as ten 50k deals.
- **Log impact** = 1, 10 or 100, set by the evidence :

| Tier | What the evidence must show |
|---|---|
| **100** | The problem blocks the core outcome outright, shown in our own data (e.g. 0 of 31 large onboardings finished without help) |
| **10** | Real, measurable harm or an explicit customer demand, but the outcome still happens without it, or this alone wouldn't secure it |
| **1** | A preference, opinion or competitor claim, with no measured effect |

  Between two tiers, use the lower one. The tier is the **size** of the effect; confidence is how **sure** we are. Don't lower both for the same doubt.
- **Baseline** = the company's average value per customer (e.g. ARR / customers), so 1.0 means a typical customer.

If both agree, the rank is solid. If they disagree, say why: high linear and low log means big money but unproven effect; the reverse means a proven fix for smaller accounts.

## Steps

1. **List the initiatives.** Use the ones given. Don't add your own without saying so. Keep no-build actions in a separate table.
2. **Fill the inputs**, one CSV row each, in a working folder. Copy the columns from `examples/initiatives.csv`:

| Column | Rule |
|---|---|
| `initiative` | Short name |
| `reach` | Accounts (customers plus deals) affected in the period. Same unit in every row |
| `value` | Total value of those accounts, not the average |
| `confidence` | 100% proven in our data, 80% strong evidence, 50% partial or unweighted pipeline, 20% little evidence |
| `engineers`, `weeks` | From engineering's estimate. A full quarter is 13 weeks |
| `effort_source` | `engineering` or `assumed` |
| `impact_tier` | 1, 10 or 100, from the table above |
| `impact_evidence` | The fact that supports the tier. Required |
| `depends_on` | Exact name of another row, or blank |
| `reach_basis` | Where reach and value came from |

3. **Run it:**
   `python3 -I scripts/rice.py <inputs.csv> --baseline <value per account> --capacity <engineer-weeks> [--uncertainty 0.5] [--out <scores.csv>]`
   Never work out scores by hand. If the user changes an input, edit the CSV and rerun.
4. **Report**: one line on what ranks first and whether both methods agree; the script's table; where the score could mislead; then a recommendation.

## Rules

- **Effort comes from engineering.** Assume it only if no estimate exists, and mark it `assumed`. If the user asks for engineering estimates only, drop the assumed rows.
- **Confidence is a judgement.** Say so, with the reason for any score that decides the ranking.
- **Tiers drive the log ranking.** One step is a 10x swing, so show each tier's evidence and any tier change that would alter the top of the list.
- **Reach must be countable.** Trace it to the data. Don't mix employees in one row with accounts in another.
- **Pipeline is not revenue.** Unsigned deals get 50% at most unless the data gives a win rate.
- **Use the rank range, not just the rank.** Where ranges overlap, call the items too close to separate.
- **RICE doesn't decide.** It misses dependencies, deadlines, legal risk and future customers. If the recommendation differs from the ranking, say so and why.
- **Don't add up rows that share accounts.** To score a package, give it its own row, counting each account once.
