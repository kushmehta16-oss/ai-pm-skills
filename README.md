# AI PM Skills

Agent skills for product managers, covering the path from customer signal to shipped docs.

Each folder holds one skill: a `SKILL.md` that tells the agent its job, its tools, its limits and what good output looks like. They are written for Claude Code and work with any agent that reads `SKILL.md` files.

## How they fit together

```mermaid
flowchart LR
  A[app-feedback-scraper] --> B[customer-signal-filter]
  B --> C[signal-vs-noise]
  J[competitor-analysis] --> C
  K[peer-benchmarking] --> C
  L[funnel-decomposition] --> C
  N[data-analyst] --> C
  C --> R[rice-model]
  R --> D[product-brief]
  S[engineering-scenario] --> R
  D --> Q[new-evidence]
  M[renewal-risk-agent] --> D
  D --> E[work-breakdown]
  D --> P[prd-jira]
  E --> F[Build]
  F --> G[help-centre-article]
  F --> H[conversation-summary]
  F --> I[microsurvey-builder]
  H --> B
  I --> B
  F --> T[llm-judge-eval]
  T --> B
```

## Skills

### 🔎 Discovery
| Skill | What it does | Needs |
|---|---|---|
| [app-feedback-scraper](discovery/app-feedback-scraper) | Collects Reddit, Play Store and App Store feedback into Excel. Includes a Python script | Python, Reddit API key |
| [customer-signal-filter](discovery/customer-signal-filter) | Filters weekly feedback records down to the ones worth acting on | Airtable |
| [signal-vs-noise](discovery/signal-vs-noise) | Grades evidence and turns it into bets with kill criteria | None |

### 📈 Analysis
Each has a runnable script and an example built on invented data.

| Skill | What it does | Needs |
|---|---|---|
| [peer-benchmarking](analysis/peer-benchmarking) | Ranks an account against its peers and shows the gap to the median | Python |
| [competitor-analysis](analysis/competitor-analysis) | Builds a capability matrix where every cell has a source and a date | Python, web search |
| [funnel-decomposition](analysis/funnel-decomposition) | Splits a change in sign-ups into traffic and conversion effects | Python |
| [data-analyst](analysis/data-analyst) | Profiles an export, separates signal from noise and reports what the evidence supports | Python |
| [kaggle-dataset-explorer](analysis/kaggle-dataset-explorer) | Downloads a Kaggle dataset, profiles it and suggests product questions | Python, Kaggle token |

### 🧮 Planning
Runnable models with invented example data.

| Skill | What it does | Needs |
|---|---|---|
| [rice-model](analysis/rice-model) | Scores initiatives with RICE twice, by money and by strength of evidence, and tests whether the ranking survives estimate error | Python |
| [engineering-scenario](planning/engineering-scenario) | What-if model for engineering capacity: change estimates or team size and see which proposal still holds | Node.js |
| [new-evidence](planning/new-evidence) | Checks whether new information changes a decision already made, and says what to tell people | None |

### 🧩 Delivery
| Skill | What it does | Needs |
|---|---|---|
| [product-brief](delivery/product-brief) | Researches a problem and drafts a six-section brief | Web search, Notion |
| [work-breakdown](delivery/work-breakdown) | Turns a brief into epics, stories and sub-tasks | Notion, Jira |
| [prd-jira](delivery/prd-jira) | Turns a PRD section into Jira stories that match the epic's existing format | Notion, Jira |
| [help-centre-article](delivery/help-centre-article) | Writes user docs limited to what actually shipped | Notion |

### ✅ Quality
| Skill | What it does | Needs |
|---|---|---|
| [llm-judge-eval](quality/llm-judge-eval) | Builds a golden set from real conversations, scores accuracy and hallucination with Claude as a judge through LangChain, gates releases on guardrails and sends scores to Datadog | Python, LangChain, Anthropic API, Datadog (optional) |

### 📊 Insights
| Skill | What it does | Needs |
|---|---|---|
| [conversation-summary](insights/conversation-summary) | Turns conversation data into a short summary of themes and questions | CSV |
| [microsurvey-builder](insights/microsurvey-builder) | Designs short in-product surveys and exports them as JSON | None |

### 🤝 Customer success
| Skill | What it does | Needs |
|---|---|---|
| [renewal-risk-agent](customer-success/renewal-risk-agent) | Finds churn risk before renewal from CRM, call and usage signals, then turns the blockers into product requirements | Python, Salesforce, Jiminny, usage data (or CSV exports) |

## Install

```bash
git clone https://github.com/kushmehta16-oss/ai-pm-skills.git
mkdir -p ~/.claude/skills
cp -r ai-pm-skills/delivery/work-breakdown ~/.claude/skills/
```

Try one without an agent:

```bash
cd ai-pm-skills/analysis/peer-benchmarking
pip install -r scripts/requirements.txt
python scripts/benchmark.py examples/accounts.csv --target "Northfield" --segment Large --lower-is-better response_hours
```

Copy whichever folders you want, then ask for the task in plain words or type `/work-breakdown`.

## Status

All example data in this repo is invented. No real customers or companies are included.

These are working experiments, not finished products. Skills that write to Notion or Jira show you a draft first. Issues and ideas are welcome.
