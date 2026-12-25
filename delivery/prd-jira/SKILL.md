---
name: prd-jira
description: Turn a section of a Notion PRD into Jira stories under an existing epic, matching the structure of the stories already in that epic. Use when the user points at a PRD (or a table or section within one) and an epic, and wants stories created, typically one per row, data point, trigger or metric.
---

# PRD → Jira stories

## Purpose
Take a section of a Notion PRD and create Jira stories under a nominated epic. The stories must look like they were written by the same person who wrote the rest of the epic: copy the structure from the existing children, don't invent it.

## Intake
Confirm these before creating anything. Infer what you can from the request; ask only what you genuinely can't:
- **PRD URL** and **which section**. "Section 3" is ambiguous: a PRD often has both top-level `## 3 · …` sections and `### Section 3 — …` subsections. List the headings you found and confirm which one is meant if context doesn't settle it.
- **Epic URL or key.**
- **Granularity**: usually "one story per row / data point / trigger". Confirm the unit.
- **Exclusions**: users often say "ignore the orange highlighted ones". Colour-coded rows are a real signal; find them programmatically, don't eyeball.

## Workflow

### 1. Read the PRD
Fetch the PRD with the Notion tool. Long PRDs often exceed the tool's output limit and are saved to a file instead. When that happens:

```bash
# List headings to find the right section
python3 -c '
c=open("<saved file>").read()
import re
for m in re.finditer(r"#{2,3} [^\\\\]*", c): print(m.start(), m.group()[:100])
'
# Then slice the range you need
python3 -c 'print(open("<file>").read()[START:END].replace("\\n","\n"))'
```

The file is often one long line with escaped `\n`, so line offsets don't help. Slice by character range.

### 2. Identify the rows and the exclusions
Notion renders highlighted table rows as `<tr color="orange_bg">`. Search for `color=` to find every highlighted row and map it to its content. Build an explicit include/exclude list and state it back to the user before creating anything.

### 3. Learn the house style from the existing stories
This step matters most. Never invent a format.

```
searchJiraIssuesUsingJql
  jql: "parent = <EPIC-KEY> ORDER BY created ASC"
```

If the result is too long and saved to a file, use jq:

```bash
jq -r '.issues.nodes[] | "\(.key) | \(.fields.issuetype.name) | \(.fields.summary)"' <file>
jq -r '.issues.nodes[] | select(.key=="<KEY>") | .fields.description' <file>
```

Read **two or three** full descriptions, then extract:
- **Summary naming convention.** Sibling stories tend to share a prefix (`Key Metric : …`, `Alert Triggers : …`). Coin a parallel prefix for the new group.
- **Description skeleton**: header block, section order, heading style.
- **Which fields are actually used**: labels, components, priority. If siblings leave them empty, leave yours empty.
- **The "first story" convention.** The first story of a group often carries the section-level acceptance criteria (title, subtitle, ordering, empty state) and later ones don't. Follow the same split.

An example skeleton:

```markdown
**Who**: <user role>

**What**: <one line>

**Why**: <one line>

**Acceptance Criteria:**

* <data or calculation AC>
* Show the following for the <X> trigger in the UI: heading, subheading, priority, tag and CTA

| **Trigger threshold** | **Priority** | **Click-through destination** | ... |
| --- | --- | --- | --- |
| ... one row per threshold band ... |

* <edge-case ACs: empty state, permission boundary, insufficient history>

Designs: <link>

**NFRs:**

* Analytics event

| **Event name** | **Attributes** | **Triggered on** |
| --- | --- | --- |
| ... |

* Unit testing
* Accessibility
* Same feature flag as the other stories in the epic
```

Carry across every column the PRD row actually has. If the PRD table has columns the sibling stories' tables lack, include them. Fidelity to the source beats symmetry with siblings.

### 4. Create one story per unit
```
createJiraIssue
  cloudId: <from getAccessibleAtlassianResources>
  projectKey: <project>
  issueTypeName: Story
  parent: <EPIC-KEY>
  contentFormat: markdown
```

Create the first one, show the user the link, and **stop for review** unless they've said to do the lot. Once approved, do the rest.

### 5. Report
Give a table of key → product area → trigger, note any deliberate departures from the sibling format, and list open questions as a numbered set the user can act on.

## Handling gaps and contradictions in the PRD

PRDs are drafts. Threshold bands overlap, cells are blank, rows get copied between products without the copy being updated. **Never silently fix and never silently skip.**

- Write the corrected or assumed version into the ticket so it's buildable.
- Add an `**Open question:**` line at the end of the description stating what the PRD said, what you assumed, and that it needs confirming.
- For rows that are genuinely unbuildable (all cells TBC), still create the story with `TBC` in the table and a `**Blocked on PRD definition.**` line. A placeholder ticket is more useful than a missing one.
- Surface every one of these in the final summary. This is often the most valuable output of the task.

## Gotchas

- **Jira markdown eats a leading `>` in table cells.** A cell starting `>48hrs to ≤72hrs` renders as `48hrs to ≤72hrs`. Rewrite ranges to avoid a leading `>`: `48hrs < avg ≤ 72hrs`. A leading `<` is fine. Check the description returned by the create call for stripped characters.
- **Wrong Atlassian site.** If a call says the cloud ID isn't granted, the OAuth consent was given for a different site. Ask the user to re-authenticate and tick the right site in the picker.
- **Create responses echo the full description.** Don't re-read created issues to verify; the response already confirms it.
- **Fixing a bad create:** edit the issue's description rather than deleting and recreating it, because the key has already been reported.
