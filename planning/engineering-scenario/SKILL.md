---
name: engineering-scenario
description: What-if model for engineering capacity. Compares proposals on revenue covered, spare weeks, adoption and RICE as engineer-weeks, team size, or overrun change, and shows what gets cut. Use when the user asks "what if SSO takes 16 weeks", "what if we lose two engineers", "what if estimates are 50% out", wants to change estimates and see the result, or wants the engineering calculator page rebuilt. For scoring a backlog with log impact or confidence ranges, use rice-model.
---

# Engineering scenario model

Change the engineering estimates and see which proposal still holds up.

## Run it

`node scripts/model.js <inputs.json> [options]`

An invented example is in `examples/q3-plan.json`. Copy it to a working folder to change it for good; use options for a one-off question.

| Question | Option |
|---|---|
| "What if SSO takes 16 weeks?" | `--set sso=16` (repeat for more items) |
| "What if everything takes 50% longer?" | `--overrun 50` |
| "What if we lose two engineers?" | `--engineers 2` |
| "What if we start two weeks late?" | `--weeks 8.5` |
| "Give me the page" | `--html <file>`, then publish it |

Never work results out by hand.

## How it works

- **Capacity** = engineers x weeks left in the quarter.
- **Building order:** each proposal's `items` are in priority order. The model adds each one that still fits, and cuts the rest.
- **`plus`:** an item that builds on another, so its effort is added on top (any-provider SSO = single-provider SSO + 8).
- **`covers`:** an item that replaces others (a generic CSV export replaces two integrations), so revenue isn't counted twice.
- **`conditional`:** a proposal that depends on something unconfirmed. It's shown, but never picked as best.
- **Deadline:** an item is also cut if `maxEng` engineers (the most who can share it) couldn't finish it before the quarter ends.
- **Revenue covered** = the value of what gets built. It's revenue the work addresses, not revenue guaranteed.
- **Adoption** = (active users now + blocked users unblocked x `eligible`) / total users.
- **Can overrun by** = how far every estimate can slip before revenue is lost.
- **Best** = most revenue, then the biggest overrun it can absorb.

## Rules

- **Say whose estimate it is.** `source` is `Engineering`, `Assumed` or `No build`. If an assumed number decides the answer, say so.
- **Use engineer-weeks**, so 3 engineers for 6 weeks is 18.
- **Don't count the same revenue twice.** Items with the same `group` are versions of one thing.
- **Report** the answer first, then the table, then what was cut and why.
