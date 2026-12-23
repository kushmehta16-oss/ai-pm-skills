---
name: help-centre-article
description: Draft a step-by-step help centre article from a product brief, covering only what is in the release. Use when a feature is about to ship and needs user documentation.
---

# Help centre article

## Inputs
- The product brief
- What actually shipped (release notes, completed Jira stories or a person's confirmation)
- Audience: admin or end user

## Steps
1. Compare the brief with what shipped. Drop anything out of scope, delayed or behind a flag.
2. Pick the one task the reader wants to finish. Write one article per task.
3. Draft it:
   - **Title:** the task in the reader's words, such as "Send an invoice"
   - **Intro:** one or two sentences on what it does and who can use it
   - **Before you start:** permissions, plan or setup needed
   - **Steps:** numbered, one action each, with button names exactly as shown in the product
   - **What happens next:** the result the reader should see
   - **Troubleshooting:** the two or three likeliest problems
4. Mark where screenshots belong: `[Screenshot: invoice form]`.
5. Show the draft. Save it to Notion as a draft after approval.

## Limits
- Never document a feature you cannot confirm has shipped.
- Mark unverified button names or paths `[check in product]`.
- No internal project names, roadmap hints or marketing claims.
