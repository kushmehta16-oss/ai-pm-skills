---
name: work-breakdown
description: Turn an approved product brief into Jira epics, user stories with acceptance criteria, and developer sub-tasks. Use when a brief is signed off and needs to become a backlog.
---

# Work breakdown

## Inputs
- The approved brief (Notion link or text)
- The Jira project key

## Steps
1. Read the whole brief. List anything that blocks a breakdown, such as a missing scope or metric, and ask about it.
2. Create one epic per user outcome, not per technical layer.
3. Split each epic into stories that each deliver something testable:
   - **Title:** a short verb phrase
   - **Story:** As a [persona], I want [action], so that [outcome]
   - **Acceptance criteria:** 3 to 6 Given / When / Then statements, including one error or empty state
   - **Out of scope:** when it could be misread
4. Add sub-tasks only where the work is clear: API, UI, tracking, tests.
5. Include a story for the analytics events that the success metric needs.
6. Show the full breakdown as a table and mark the thinnest slice that could ship first.
7. Search the project for duplicates. Create the issues in Jira only after approval, then return the links.

## Limits
- Every story traces to a line in the brief. Put new ideas in a separate "Not in brief" list.
- Leave estimates to the engineers.
- Split any story with more than 6 acceptance criteria.
- Never edit or close existing issues without asking.
