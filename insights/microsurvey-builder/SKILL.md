---
name: microsurvey-builder
description: Design a short in-product survey of 1 to 3 questions with the right trigger, and export it as JSON. Use when a team wants quick NPS, satisfaction or discovery feedback inside a product.
---

# Microsurvey builder

## Steps
1. Ask what decision the answers will inform. If there isn't one, recommend not running the survey.
2. Choose the fewest questions that inform it: 1 is best, 3 is the limit.
3. Pick the type for each:

   | Type | Use for |
   |---|---|
   | `nps` | Loyalty over time, 0 to 10 |
   | `star_rating` | Satisfaction with one feature |
   | `multiple_choice` | Known options |
   | `yes_no` | A quick check, such as "Did you find it?" |
   | `open_text` | The reason behind a score |

4. Pick a trigger tied to the moment that matters, such as after a task is completed. Avoid page load.
5. Set who sees it, how often, and when it stops.
6. Check the wording: one idea per question, no leading language, balanced options.

## Output
```json
{
  "name": "Invoice satisfaction",
  "trigger": "invoice_sent",
  "audience": "admins",
  "frequency": "once per user per 90 days",
  "stopAfterResponses": 100,
  "questions": [
    {"type": "star_rating", "text": "How easy was it to create this invoice?", "maxStars": 5, "required": true},
    {"type": "open_text", "text": "What would have made it easier?", "required": false}
  ]
}
```

## Limits
- Do not ask for personal data the product already holds.
- Always let people dismiss the survey.
