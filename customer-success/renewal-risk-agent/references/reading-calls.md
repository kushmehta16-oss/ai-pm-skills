# Reading customer calls

How to turn a call transcript into rows for `calls.csv`. One row per signal, per call.

## Signals

| Signal | Use when the customer | Do not use when |
|---|---|---|
| `pricing` | Objects to the price or asks for a cut | They ask how billing works |
| `competitor` | Is looking at or comparing another supplier | They mention one in passing |
| `low_value` | Can't show results or questions the point | They are still setting up |
| `missing_feature` | Is blocked, or relies on a manual workaround | It is a nice-to-have |
| `poor_support` | Is unhappy with response or resolution | They report a new, minor issue |
| `champion_change` | Says the main contact or sponsor is leaving | A junior user changes |
| `budget_cut` | Mentions a freeze, cuts or new approval steps | It is normal procurement |
| `positive` | Plans to expand, refer or renew | They are only being polite |

## Severity

- **1:** mentioned once, no consequence
- **2:** repeated, or affecting their work
- **3:** linked to the renewal, a deadline or a decision-maker

## Rules

- Record what the **customer** said. A CSM or AM saying "I think they're happy" is an opinion, not evidence.
- Write the evidence as a short paraphrase with no names.
- Always give the call reference so a person can check it.
- Write `product_need` as the outcome needed, not the feature requested. Use the same words for the same need across accounts.
- Sarcasm, silence and politeness are easy to misread. If unsure, choose the lower severity and flag it for a person.
- No signal is a valid result. Do not stretch for one.
