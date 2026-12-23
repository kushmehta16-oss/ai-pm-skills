# Backtest

> **Mock data.** These accounts are invented. The results show how the test works, not how accurate the agent is on real customers.

40 past renewals, 14 churned (35%). Rated on what was known 90 days before each renewal.

| Rule | Flagged | Churned accounts caught | False alarms | Flags that were right |
|---|---:|---:|---:|---:|
| High only | 17 | 10 of 14 (71%) | 7 | 59% |
| High or Medium | 28 | 12 of 14 (86%) | 16 | 43% |
| CRM forecast not Commit | 23 | 12 of 14 (86%) | 11 | 52% |

## Outcome by rating

| Rating | Accounts | Churned |
|---|---:|---:|
| High | 17 | 10 (59%) |
| Medium | 11 | 2 (18%) |
| Unknown | 4 | 2 (50%) |
| Low | 8 | 0 (0%) |

## Churned but not flagged

- Mock account 08: Unknown, 0 points (no usage data)
- Mock account 15: Unknown, 1 points (no calls in 90 days)
