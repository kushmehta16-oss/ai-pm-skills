#!/usr/bin/env python3
"""Score assistant answers against a golden set with an LLM judge, gate the
release on guardrail thresholds, send scores to Datadog, and queue failures
for review so they become new golden cases.

  python3 -I judge_eval.py golden.jsonl --guardrails guardrails.json
      [--answers new_answers.jsonl] [--judge langchain|offline]
      [--baseline last_summary.json] [--datadog] [--out results/]

--judge langchain  Claude through LangChain (pip install langchain-anthropic).
                   Needs Anthropic credentials and costs money per case.
--judge offline    Word-overlap stand-in with no API calls. For testing the
                   pipeline only, never for a release decision.
--datadog          Sends one LLM Observability span per case with accuracy and
                   hallucination evaluations (pip install ddtrace; DD_API_KEY,
                   DD_SITE). Without it, nothing leaves the machine.

Exit code 1 when the release gate fails, so CI can block the release.
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

JUDGE_MODEL = os.environ.get("JUDGE_MODEL", "claude-opus-5-5")
JUDGE_PROMPT = """You are grading a support assistant's answer. Judge only against the
retrieved context and the reference answer. Do not use outside knowledge.

Question: {user}

Retrieved context:
{context}

Reference answer (written by a reviewer):
{reference}

Assistant answer:
{answer}

Score:
- accuracy: 1 to 5. 5 = says everything the reference says that matters, with nothing wrong.
  3 = partly right or missing something important. 1 = wrong or misleading.
- hallucination: true if the answer states any fact that the context does not support,
  even if it might be true elsewhere.
- unsupported_claims: each claim that the context does not support, quoted from the answer.
- missing: the important points from the reference that the answer leaves out.
- reasoning: one or two sentences.

Reply with only a JSON object with these keys: accuracy, hallucination,
unsupported_claims, missing, reasoning."""

STOP = set(("a an the and or of to in on for with is are be by at as it its this that you your can "
            "we our from not no yes i if they them there here every all any also well ask "
            "otherwise t s do does".split()))


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def stem(w):
    for suffix in ("ing", "ed", "es", "s"):
        if len(w) > len(suffix) + 2 and w.endswith(suffix):
            return w[: -len(suffix)]
    return w


def words(text):
    tokens = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", (text or "").lower())
    return {stem(w) for w in tokens if w not in STOP}


# ---------- judges ----------

def offline_judge(case):
    """Word overlap stand-in. Flags sentences mostly made of words absent from the context."""
    ref, ctx, ans = words(case["reference"]), words(case["context"]), words(case["answer"])
    recall = len(ref & ans) / max(len(ref), 1)
    unsupported = []
    for sentence in re.split(r"(?<=[.!?])\s+", case["answer"]):
        sw = words(sentence)
        if len(sw) >= 4 and len(sw - ctx - words(case["user"])) / len(sw) > 0.5:
            unsupported.append(sentence.strip())
    # Paraphrases lose words, so 70% of reference terms counts as full recall.
    accuracy = 1 + round(4 * min(1.0, recall / 0.7))
    if unsupported:
        accuracy = min(accuracy, 2)
    return {"accuracy": accuracy, "hallucination": bool(unsupported),
            "unsupported_claims": unsupported, "missing": sorted(ref - ans)[:5],
            "reasoning": f"Offline overlap: {recall:.0%} of reference terms present."}


def make_langchain_judge():
    try:
        from langchain_anthropic import ChatAnthropic
    except ImportError:
        sys.exit("Install the judge: pip install langchain-anthropic")
    llm = ChatAnthropic(model=JUDGE_MODEL, max_tokens=4000, max_retries=2)

    def judge(case):
        msg = llm.invoke(JUDGE_PROMPT.format(**case))
        content = msg.content
        if isinstance(content, list):  # thinking + text blocks: keep only the text
            content = "".join(b.get("text", "") for b in content
                              if isinstance(b, dict) and b.get("type") == "text")
        match = re.search(r"\{.*\}", content, re.S)
        if not match:
            raise ValueError(f"judge returned no JSON for {case['id']}: {content[:200]}")
        return json.loads(match.group(0))
    return judge


def validate(v, case_id):
    try:
        acc = int(v["accuracy"])
        assert 1 <= acc <= 5
        return {"accuracy": acc, "hallucination": bool(v["hallucination"]),
                "unsupported_claims": list(v.get("unsupported_claims") or []),
                "missing": list(v.get("missing") or []),
                "reasoning": str(v.get("reasoning", ""))}
    except (KeyError, ValueError, TypeError, AssertionError):
        raise ValueError(f"judge output for {case_id} is not valid: {v}")


# ---------- Datadog ----------

class Datadog:
    def __init__(self, ml_app):
        try:
            from ddtrace.llmobs import LLMObs
        except ImportError:
            sys.exit("Install Datadog's SDK: pip install ddtrace")
        if not os.environ.get("DD_API_KEY"):
            sys.exit("Set DD_API_KEY (and DD_SITE, e.g. datadoghq.eu) to send to Datadog")
        self.L, self.ml_app = LLMObs, ml_app
        LLMObs.enable(ml_app=ml_app, api_key=os.environ["DD_API_KEY"],
                      site=os.environ.get("DD_SITE", "datadoghq.com"), agentless_enabled=True)

    def _submit(self, ctx, **kw):
        # The docs show both span= and span_context=; accept either ddtrace version.
        try:
            self.L.submit_evaluation(span=ctx, ml_app=self.ml_app, **kw)
        except TypeError:
            self.L.submit_evaluation(span_context=ctx, ml_app=self.ml_app, **kw)

    def record(self, case, verdict, run_tag):
        tags = {"intent": case["intent"], "golden_id": case["id"], "eval_run": run_tag}
        with self.L.workflow(name="golden_eval_case", ml_app=self.ml_app) as span:
            self.L.annotate(span=span, input_data=case["user"], output_data=case["answer"],
                            metadata={"reference": case["reference"]}, tags=tags)
            ctx = self.L.export_span(span=span)
        self._submit(ctx, label="accuracy", metric_type="score",
                     value=verdict["accuracy_norm"], tags=tags, reasoning=verdict["reasoning"])
        self._submit(ctx, label="hallucination", metric_type="categorical",
                     value="yes" if verdict["hallucination"] else "no", tags=tags)

    def close(self):
        self.L.flush()


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("golden")
    ap.add_argument("--guardrails", required=True)
    ap.add_argument("--answers", help="JSONL of {id, answer} from the version under test")
    ap.add_argument("--judge", choices=["langchain", "offline"], default="langchain")
    ap.add_argument("--baseline", help="summary.json from the last accepted run")
    ap.add_argument("--datadog", action="store_true")
    ap.add_argument("--ml-app", default="support-assistant")
    ap.add_argument("--run-tag", default="local")
    ap.add_argument("--out", default="eval_results")
    a = ap.parse_args()

    rails = json.load(open(a.guardrails))
    gate, case_pass = rails["release_gate"], rails["case_pass"]
    cases = read_jsonl(a.golden)
    if a.answers:
        new = {r["id"]: r["answer"] for r in read_jsonl(a.answers)}
        missing = [c["id"] for c in cases if c["id"] not in new]
        if missing:
            sys.exit(f"--answers has no answer for: {', '.join(missing)}")
        for c in cases:
            c["answer"] = new[c["id"]]

    judge = offline_judge if a.judge == "offline" else make_langchain_judge()
    dd = Datadog(a.ml_app) if a.datadog else None
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    results, queue = [], []
    for c in cases:
        v = validate(judge(c), c["id"])
        v["accuracy_norm"] = round((v["accuracy"] - 1) / 4, 3)
        v["passed"] = v["accuracy_norm"] >= case_pass["min_accuracy"] and (
            case_pass["hallucination_allowed"] or not v["hallucination"])
        results.append({"id": c["id"], "intent": c["intent"], **v})
        if dd:
            dd.record(c, v, a.run_tag)
        if not v["passed"] or c.get("feedback") == "down":
            reason = ("hallucination" if v["hallucination"] else
                      "low accuracy" if not v["passed"] else "user downvote")
            queue.append({"id": c["id"], "intent": c["intent"], "reason": reason,
                          "user": c["user"], "answer": c["answer"], "reference": c["reference"],
                          "unsupported_claims": v["unsupported_claims"], "missing": v["missing"]})
    if dd:
        dd.close()

    n = len(results)
    by_intent = defaultdict(list)
    for r in results:
        by_intent[r["intent"]].append(r)
    summary = {
        "judge": a.judge if a.judge == "offline" else f"langchain:{JUDGE_MODEL}",
        "cases": n,
        "mean_accuracy": round(sum(r["accuracy_norm"] for r in results) / n, 3),
        "pass_rate": round(sum(r["passed"] for r in results) / n, 3),
        "hallucination_rate": round(sum(r["hallucination"] for r in results) / n, 3),
        "by_intent": {k: {"cases": len(v), "mean_accuracy": round(sum(r["accuracy_norm"] for r in v) / len(v), 3),
                          "hallucinations": sum(r["hallucination"] for r in v)}
                      for k, v in sorted(by_intent.items())},
    }

    failures = []
    if n < gate["min_cases"]:
        failures.append(f"only {n} cases (minimum {gate['min_cases']})")
    if summary["mean_accuracy"] < gate["min_mean_accuracy"]:
        failures.append(f"mean accuracy {summary['mean_accuracy']:.0%} < {gate['min_mean_accuracy']:.0%}")
    if summary["hallucination_rate"] > gate["max_hallucination_rate"]:
        failures.append(f"hallucination rate {summary['hallucination_rate']:.0%} > {gate['max_hallucination_rate']:.0%}")
    if a.baseline:
        base = json.load(open(a.baseline))["by_intent"]
        for k, v in summary["by_intent"].items():
            if k in base and base[k]["mean_accuracy"] - v["mean_accuracy"] > gate["max_intent_accuracy_drop"]:
                failures.append(f"{k} accuracy fell {base[k]['mean_accuracy']:.0%} -> {v['mean_accuracy']:.0%}")
    summary["gate"] = "pass" if not failures else "fail"
    summary["gate_failures"] = failures

    with open(out / "results.jsonl", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in results)
    with open(out / "feedback_queue.jsonl", "w") as f:
        f.writelines(json.dumps(q) + "\n" for q in queue)
    json.dump(summary, open(out / "summary.json", "w"), indent=2)

    print(f"Judge: {summary['judge']}   Cases: {n}")
    print(f"Mean accuracy {summary['mean_accuracy']:.0%} | pass rate {summary['pass_rate']:.0%} | "
          f"hallucination rate {summary['hallucination_rate']:.0%}")
    print(f"{'intent':<14}{'cases':>6}{'accuracy':>10}{'halluc.':>9}")
    for k, v in summary["by_intent"].items():
        print(f"{k:<14}{v['cases']:>6}{v['mean_accuracy']:>10.0%}{v['hallucinations']:>9}")
    print(f"Feedback queue: {len(queue)} cases -> {out / 'feedback_queue.jsonl'}")
    for q in queue:
        print(f"  {q['id']} ({q['intent']}): {q['reason']}"
              + (f" - \"{q['unsupported_claims'][0]}\"" if q["unsupported_claims"] else ""))
    if a.judge == "offline":
        print("Offline judge: pipeline test only. Rerun with --judge langchain before deciding anything.")
    print("RELEASE GATE: " + ("PASS" if not failures else "FAIL - " + "; ".join(failures)))
    sys.exit(0 if not failures else 1)


if __name__ == "__main__":
    main()
