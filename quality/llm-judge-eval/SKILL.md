---
name: llm-judge-eval
description: Evaluate an AI assistant against a golden dataset built from real conversations. Scores accuracy and hallucination with Claude as an LLM judge through LangChain, blocks a release that misses the guardrail thresholds, sends scores to Datadog LLM Observability, and turns failures and downvotes into new golden cases. Use when the user asks to build or grow a golden set, evaluate or compare assistant versions, check for hallucinations, set guardrails or a release gate, or wire eval scores into Datadog.
---

# LLM-judge eval

A loop that keeps an assistant accurate after launch:

```mermaid
flowchart LR
  A[Real conversations] --> B[build_golden.py<br/>redact PII, dedupe]
  B --> C[Golden set]
  B --> Q[Labelling queue]
  Q -->|reviewer writes reference| B
  C --> D[judge_eval.py<br/>Claude judge via LangChain]
  D --> E{Release gate}
  D --> F[Datadog LLM Observability<br/>accuracy + hallucination per span]
  D --> G[Feedback queue<br/>failures + downvotes]
  G -->|reviewed| B
  F -->|downvoted production traces| A
```

## Steps

1. **Collect conversations** as JSONL, one per line: `id`, `intent`, `user`, `context` (what retrieval returned), `answer`, and where you have them `reference` (a reviewer's correct answer) and `feedback` (`up`, `down` or null). Copy the shape of `examples/conversations.jsonl`.
2. **Build the golden set:**
   `python3 -I scripts/build_golden.py conversations.jsonl --out golden.jsonl`
   Emails, phone numbers, card numbers and IBANs are redacted. Rows without a reference go to `to_label.jsonl`, downvoted first. When a reviewer has written references, add them with `--merge labelled.jsonl --out golden.jsonl`.
3. **Set the guardrails** in a copy of `examples/guardrails.json`: the release gate (minimum mean accuracy, maximum hallucination rate, minimum cases, the largest drop allowed in any intent), what counts as a passed case, and the runtime rules the assistant's prompt must follow.
4. **Run the judge:**
   `python3 -I scripts/judge_eval.py golden.jsonl --guardrails guardrails.json [--answers new.jsonl] [--baseline last/summary.json] [--datadog]`
   `--answers` scores a new prompt or model on the same questions. `--baseline` fails the gate if any intent drops more than allowed. The exit code is 1 when the gate fails, so CI can block the release.
5. **Close the loop.** Review `feedback_queue.jsonl`. Fix the cause (retrieval, prompt or guardrail rule), write the correct reference, merge it into the golden set and rerun. Every hallucination found in production becomes a test that stops it coming back.
6. **Report:** the gate result, accuracy and hallucination rate overall and by intent, each failed case with the claim the context does not support, and what to change.

## Judge

- **`--judge langchain`** (default) calls Claude (`JUDGE_MODEL`, default `claude-opus-5-5`) through `langchain-anthropic`. It judges only against the retrieved context and the reference, so a true fact that is not in the context still counts as a hallucination. It needs Anthropic credentials (`ant auth login`, or `ANTHROPIC_API_KEY`) and costs money for every case, so say how many cases will run first.
- **`--judge offline`** uses word overlap and makes no API calls. It is for testing the pipeline only. On the example it catches the two invented features (c02, c04) but misses the unsupported certification claim in c07 and the missing digest in c10. Those cases are there to show why the LLM judge is needed.
- **Check the judge before trusting it.** Hand-grade 20 to 30 cases and compare them with the judge's verdicts. If they disagree on more than about 1 in 10, fix the judge prompt before using its scores.

## Datadog

`--datadog` sends one LLM Observability span per case, tagged with intent, golden ID and run, plus two evaluations: `accuracy` (score 0 to 1) and `hallucination` (yes or no). It needs `pip install ddtrace` and `DD_API_KEY` (and `DD_SITE` outside US1). In Datadog, chart accuracy by `eval_run` and alert when the hallucination rate rises. Run the same judge on a sample of production traces so offline and live scores can be compared.

## Rules

- **Never put real conversations in a public repo.** Redaction catches common patterns, not names or every identifier. Keep golden sets where the source data is allowed to live.
- **The reference is written by a person.** Never let the judge write the reference it then grades against.
- **Small intents are noise.** Below 3 cases an intent's score can't be trusted; below about 30 cases overall, a few points of change is not a real difference.
- **Hallucination beats accuracy.** A fluent answer with one invented fact fails, whatever its accuracy score.
- **Keep the gate honest.** Don't lower a threshold to ship. If a threshold is wrong, change it in its own commit with the reason.
