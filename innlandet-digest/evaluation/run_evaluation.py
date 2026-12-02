#!/usr/bin/env python3
"""
Evaluation harness for Innlandet Digest.
Runs the summarisation stage against a fixed test set and reports quantitative results.
"""
import json
import sys
from pathlib import Path

# Allow import of llm_summarizer
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
from llm_summarizer import llm_summarize

TEST_FILE = Path(__file__).parent / "test_cases.json"
RESULTS_FILE = Path(__file__).parent / "evaluation_results.json"

def is_relevant_keyword(item: dict) -> bool:
    keywords = ["høring", "plan", "regulering", "vei", "veg", "miljø", "natur",
                "skole", "bolig", "helse", "innlandet", "kommune", "fylke"]
    text = (item.get("title","") + " " + item.get("description","")).lower()
    return any(k in text for k in keywords)

def evaluate():
    cases = json.loads(TEST_FILE.read_text(encoding="utf-8"))
    results = []
    passed = 0

    for case in cases:
        item = case["input"]
        expected = case["expected"]
        summary = llm_summarize(item)
        keyword_relevant = is_relevant_keyword(item)

        actual = "relevant" if summary and len(summary) >= case.get("min_summary_length", 15) else "reject"
        # Simple check: if expected relevant, we should have a summary; if reject, summary should be empty or short
        ok = False
        reason = ""
        if expected == "relevant":
            ok = len(summary) >= 15
            reason = "summary length ok" if ok else "summary too short or empty"
        else:
            ok = len(summary) < 15 or not summary
            reason = "correctly rejected" if ok else "produced summary for rejection case"

        results.append({
            "id": case["id"],
            "expected": expected,
            "actual": actual,
            "summary_length": len(summary),
            "summary_preview": summary[:80],
            "pass": ok,
            "reason": reason
        })
        if ok:
            passed += 1

    total = len(cases)
    score = passed / total if total else 0
    report = {
        "total_cases": total,
        "passed": passed,
        "score": round(score, 3),
        "results": results
    }
    RESULTS_FILE.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Evaluation complete: {passed}/{total} passed ({score:.1%})")
    print(f"Results written to {RESULTS_FILE}")
    return report

if __name__ == "__main__":
    evaluate()
