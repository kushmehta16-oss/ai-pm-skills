---
name: conversation-summary
description: Turn conversation or message data into a short summary of metrics, themes and common questions for one account and date range. Use for support reviews or account reviews.
---

# Conversation summary

## Inputs
- Data as a CSV, with account, date, message text and segment
- Account name, start date and end date

## Steps
1. Filter to the account and dates. Report the row count. Stop if there is no data.
2. Calculate the metrics in code, never by estimate: conversations, messages, active users and change on the previous period.
3. Group messages into 3 to 5 themes. For each, give:
   - A plain title
   - The number of messages
   - A two-sentence summary
   - Two or three common questions, paraphrased
4. Compare segments, such as new and existing customers, only where the difference is meaningful.
5. Suggest one action per theme that the customer can take this month.

## Output
One screen: headline finding, metrics row, themes, segment comparison, actions.

## If you build this into an app
- Keep keys on the server. Anything in front-end code is public.
- Never publish customer data at an open link.
- Generation takes time, so show progress and handle a timeout.

## Limits
- Never include names, contact details or verbatim private messages.
- Do not report a segment with fewer than 10 people.
- Never show one account's data to another.
