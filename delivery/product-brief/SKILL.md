---
name: product-brief
description: Research a customer problem and draft a six-section product brief in Notion, with decision gates. Use when a signal or idea is ready to be written up for a go or no-go decision.
---

# Product brief

## Inputs
- The problem or signal (output from `customer-signal-filter` works well)
- Target user, and the goal it supports
- The Notion page or database to write to

## Steps
1. Restate the problem in one sentence and confirm it with the user.
2. Research how competitors handle it, how users work around it today, and what your own feedback says. Keep a link for every claim.
3. **Gate 1:** show the findings and ask whether the problem is worth a brief. Stop if not.
4. Draft the six sections below.
5. **Gate 2:** show the draft. Write to Notion only after approval.

## The six sections
1. **Problem and evidence:** who has it, how often, how we know
2. **Users and jobs:** primary persona and job to be done
3. **Goal and success metric:** baseline, target and guardrail
4. **Scope:** MVP, later, and explicitly out of scope
5. **Solution outline:** the user flow in words, not UI detail
6. **Risks and open questions:** each with an owner

## Limits
- Aim for two pages.
- Separate evidence from opinion. Mark assumptions.
- Always fill in "out of scope". `work-breakdown` and `help-centre-article` depend on it.
- Do not overwrite an existing Notion page. Create a new one or ask.
