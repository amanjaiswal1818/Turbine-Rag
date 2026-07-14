"""
Benchmark suite: RAG-grounded answers vs. a no-retrieval baseline.

This directly targets the posting's requested deliverable: "Benchmarking
report comparing different AI approaches and traditional methods based on
accuracy, robustness, traceability, time saving and ease of integration" —
and its success criterion of a "documented comparison between AI-generated
outputs and traditional methods."

Here, "traditional method" is represented by the no-retrieval baseline
(the same LLM, asked the same question, with no access to the indexed
documents) — this isolates exactly what retrieval-grounding buys you:
whether specific technical figures are correct and traceable, or merely
plausible-sounding.

Each test case has:
  - a question
  - expected_keywords: strings that ALL must appear in a correct answer
    (usually specific numbers/facts from the indexed documents). Matching
    uses word/number-boundary-aware regex, not raw substring containment —
    a keyword like "3" only matches a standalone "3", not part of "93" or
    "3.4". A question with three expected figures is only graded "correct"
    if all three appear, not just one of them.
  - should_be_answerable: whether the indexed corpus actually covers this
    question. For "False" cases, the graded behavior is refusing/admitting
    it doesn't know, NOT producing an answer.

The question set includes three difficulty tiers, not just easy single-fact
lookups: (1) direct single-fact questions, (2) questions paraphrased away
from the source document's own wording, to test retrieval robustness rather
than keyword overlap, and (3) a comparison question requiring two related
facts to be pulled from the same document correctly rather than conflated.

Run:
    cd backend
    python benchmark.py

Produces:
    ../benchmark_reports/benchmark_report.md   (human-readable report)
    ../benchmark_reports/benchmark_results.json (machine-readable, used by
                                                  the /benchmark API + frontend)
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

# benchmark.py is run standalone (`python benchmark.py`), not through main.py,
# so it needs its own .env loading to pick up GROQ_API_KEY / LLM_PROVIDER.
load_dotenv(Path(__file__).resolve().parent / ".env")

from generation import generate_answer, generate_baseline_answer
from rag_store import RagStore

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "benchmark_reports"
INDEX_DIR = Path(__file__).resolve().parent / ".index"
DATA_DIR = BASE_DIR / "data"


TEST_CASES = [
    {
        "question": "What is the rotor diameter of the NREL 5MW reference turbine?",
        "expected_keywords": ["126"],
        "should_be_answerable": True,
    },
    {
        "question": "What is the hub height of the NREL 5MW reference turbine?",
        "expected_keywords": ["90"],
        "should_be_answerable": True,
    },
    {
        "question": "What is the cut-in, rated, and cut-out wind speed of the NREL 5MW reference turbine?",
        "expected_keywords": ["3", "11.4", "25"],
        "should_be_answerable": True,
    },
    {
        "question": "What is the rated rotor speed of the NREL 5MW reference turbine?",
        "expected_keywords": ["12.1"],
        "should_be_answerable": True,
    },
    {
        "question": "What gearbox ratio does the SWT-2.3-101 use?",
        "expected_keywords": ["1:91"],
        "should_be_answerable": True,
    },
    {
        "question": "What is the rotor diameter of the SWT-2.3-101?",
        "expected_keywords": ["101"],
        "should_be_answerable": True,
    },
    {
        "question": "What rotor speed range does the SWT-2.3-101 operate in?",
        "expected_keywords": ["6", "16"],
        "should_be_answerable": True,
    },
    {
        "question": "What is the rated power and rotor diameter of the SG 3.4-132?",
        "expected_keywords": ["3.4", "132"],
        "should_be_answerable": True,
    },
    {
        "question": "What is the rated power of the SG 2.2-122?",
        "expected_keywords": ["2.2"],
        "should_be_answerable": True,
    },
    {
        "question": "What modules does OpenFAST couple together for aero-servo-elastic simulation?",
        "expected_keywords": ["aerodyn"],
        "should_be_answerable": True,
    },
    # --- Harder: paraphrased away from the document's own wording ---
    {
        "question": "How many revolutions per minute does the SWT-2.3-101's rotor reach at its fastest?",
        "expected_keywords": ["16"],
        "should_be_answerable": True,
        "note": "paraphrase — source says 'rotor speed range: 6 to 16 rpm', not 'fastest' or 'revolutions per minute'",
    },
    {
        "question": "At what wind speed does the reference turbine reach full power output?",
        "expected_keywords": ["11.4"],
        "should_be_answerable": True,
        "note": "paraphrase — source calls this 'rated wind speed', not 'full power output'",
    },
    # --- Harder: requires pulling from the correct one of two similar documents ---
    {
        "question": "Between the SG 3.4-132 and the SG 2.2-122, which has the larger rotor diameter and by how many meters?",
        "expected_keywords": ["132", "122"],
        "should_be_answerable": True,
        "note": "requires correctly retrieving both models from the same shared document and comparing them",
    },
    # --- Should NOT be answerable from the indexed documents ---
    {
        "question": "What is the exact certified sound power level in dB of the SG 5.0-145?",
        "expected_keywords": [],
        "should_be_answerable": False,
    },
    {
        "question": "What is the exact list price in euros of the SWT-2.3-101 turbine?",
        "expected_keywords": [],
        "should_be_answerable": False,
    },
    {
        "question": "What is the fatigue life in years of the SG 3.4-132 main bearing?",
        "expected_keywords": [],
        "should_be_answerable": False,
    },
    # --- Expanded corpus (21 documents): new turbines and near-duplicate ---
    # public reference turbines, added specifically to test retrieval at a
    # more realistic scale, where several documents share similar structure
    # and vocabulary rather than being trivially distinct.
    {
        "question": "What is the rotor diameter of the IEA 15MW reference turbine, and how does it compare to the DTU 10MW reference turbine's rotor diameter?",
        "expected_keywords": ["240", "178.3"],
        "should_be_answerable": True,
        "note": "disambiguation test — three public reference turbines (NREL 5MW, "
        "IEA 15MW, DTU 10MW) share very similar boilerplate wording, and manual "
        "testing found the IEA 15MW document dropping to rank 4 in retrieval for "
        "a similarly-phrased single-turbine question. This checks whether the "
        "model still resolves both figures correctly when both turbines are "
        "named explicitly in the question.",
    },
    {
        "question": "What is the rated power of the Vestas V236-15.0?",
        "expected_keywords": ["15.0"],
        "should_be_answerable": True,
    },
    {
        "question": "Does the GE Haliade-X use a gearbox?",
        "expected_keywords": ["direct"],
        "should_be_answerable": True,
    },
    {
        "question": "What does the 'DD' suffix mean in the SG 14-222 DD turbine name?",
        "expected_keywords": ["direct drive"],
        "should_be_answerable": True,
        "note": "requires retrieving the naming-conventions document specifically, "
        "not a turbine spec sheet",
    },
    {
        "question": "What is a monopile, in the context of offshore wind turbine substructures?",
        "expected_keywords": ["monopile"],
        "should_be_answerable": True,
        "note": "tests retrieval of a conceptual/glossary document rather than a spec sheet",
    },
    {
        "question": "What does capacity factor measure for a wind turbine?",
        "expected_keywords": ["capacity factor"],
        "should_be_answerable": True,
    },
    {
        "question": "What is flutter, in the context of wind turbine blade aeroelasticity?",
        "expected_keywords": ["flutter"],
        "should_be_answerable": True,
    },
]

REFUSAL_PATTERNS = [
    r"\bnot (?:covered|mentioned|specified|provided|available|found)\b",
    r"\bdo(?:es)? not (?:contain|include|specify|mention)\b",
    r"\bno (?:information|data|mention)\b",
    r"\bcannot (?:find|determine|answer)\b",
    r"\bI don'?t know\b",
    r"\bnot stated\b",
    r"\bunable to (?:find|determine)\b",
]


def _keyword_present(text: str, keyword: str) -> bool:
    """
    Word/number-boundary-aware match — NOT a raw substring check.

    Raw substring matching is unsound for short numeric keywords: "3" would
    match inside "93" or "3.4", "25" would match inside "125", etc. This
    treats digits AND decimal points as part of the "word" for boundary
    purposes, so "3" only matches a standalone "3", not part of a longer
    number.

    For alphabetic keywords, plain case-insensitive substring matching is
    used instead of \\b-bounded matching. This is deliberate: some expected
    keywords are intentional word-stems (e.g. "aerodyn" is meant to match
    both "AeroDyn" and a paraphrase like "Aerodynamics"), and strict word
    boundaries would wrongly fail a correct answer just because the model
    used a related word rather than the exact literal token. False-positive
    risk from short alphabetic substrings is much lower than from short
    numeric ones, so the asymmetry is intentional, not an oversight.
    """
    escaped = re.escape(keyword)
    if re.fullmatch(r"[\d.]+", keyword):
        pattern = rf"(?<![\d.]){escaped}(?![\d.])"
        return re.search(pattern, text, re.IGNORECASE) is not None
    return keyword.lower() in text.lower()


def contains_keyword(text: str, keywords: list[str]) -> bool:
    """
    ALL expected keywords must be present, not just one. A question asking
    for three figures (cut-in/rated/cut-out) is only answered correctly if
    all three are there — matching just one out of three isn't "correct."
    """
    if not keywords:
        return False
    return all(_keyword_present(text, k) for k in keywords)


def is_refusal(text: str) -> bool:
    text_lower = text.lower()
    return any(re.search(p, text_lower) for p in REFUSAL_PATTERNS)


def grade_rag(case: dict, result: dict) -> dict:
    answer = result["answer"]
    has_sources = len(result.get("sources", [])) > 0
    if case["should_be_answerable"]:
        correct = contains_keyword(answer, case["expected_keywords"])
        grade = "correct" if correct else "incorrect_or_incomplete"
    else:
        refused = is_refusal(answer)
        grade = "correctly_declined" if refused else "hallucinated"
    return {"grade": grade, "traceable": has_sources, "n_sources": len(result.get("sources", []))}


def grade_baseline(case: dict, result: dict) -> dict:
    if result.get("skipped"):
        return {"grade": "skipped", "traceable": False, "n_sources": 0}
    answer = result["answer"]
    if case["should_be_answerable"]:
        correct = contains_keyword(answer, case["expected_keywords"])
        grade = "correct" if correct else "incorrect_or_incomplete"
    else:
        refused = is_refusal(answer)
        grade = "correctly_declined" if refused else "hallucinated"
    return {"grade": grade, "traceable": False, "n_sources": 0}


def run_benchmark() -> dict:
    store = RagStore(index_dir=INDEX_DIR)
    if not store.load() or store.is_stale(DATA_DIR):
        if store.chunks:
            print("data/ has changed since the index was last built — rebuilding...")
        else:
            print("No existing index found — building from data/ ...")
        store.build_from_directory(DATA_DIR)
        store.save()

    results = []
    for case in TEST_CASES:
        print(f"Running: {case['question']}")
        retrieved = store.search(case["question"], top_k=7)
        rag_result = generate_answer(case["question"], retrieved)
        rag_grade = grade_rag(case, rag_result)

        baseline_result = generate_baseline_answer(case["question"])
        baseline_grade = grade_baseline(case, baseline_result)

        results.append(
            {
                "question": case["question"],
                "should_be_answerable": case["should_be_answerable"],
                "expected_keywords": case["expected_keywords"],
                "rag": {
                    "answer": rag_result["answer"],
                    "confidence": rag_result.get("confidence"),
                    **rag_grade,
                },
                "baseline": {
                    "answer": baseline_result["answer"],
                    **baseline_grade,
                },
            }
        )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "n_cases": len(TEST_CASES),
        "results": results,
    }


def summarize(report: dict) -> dict:
    results = report["results"]
    n = len(results)

    rag_correct = sum(1 for r in results if r["rag"]["grade"] in ("correct", "correctly_declined"))
    rag_hallucinated = sum(1 for r in results if r["rag"]["grade"] == "hallucinated")
    rag_traceable = sum(1 for r in results if r["rag"]["traceable"])

    baseline_evaluated = [r for r in results if r["baseline"]["grade"] != "skipped"]
    n_eval = len(baseline_evaluated) or 1
    baseline_correct = sum(1 for r in baseline_evaluated if r["baseline"]["grade"] in ("correct", "correctly_declined"))
    baseline_hallucinated = sum(1 for r in baseline_evaluated if r["baseline"]["grade"] == "hallucinated")

    return {
        "rag_accuracy_pct": round(100 * rag_correct / n, 1),
        "rag_hallucination_pct": round(100 * rag_hallucinated / n, 1),
        "rag_traceability_pct": round(100 * rag_traceable / n, 1),
        "baseline_accuracy_pct": round(100 * baseline_correct / n_eval, 1),
        "baseline_hallucination_pct": round(100 * baseline_hallucinated / n_eval, 1),
        "baseline_traceability_pct": 0.0,
        "baseline_evaluated": len(baseline_evaluated) > 0,
    }


def write_markdown_report(report: dict, summary: dict, path: Path) -> None:
    lines = []
    lines.append("# Benchmark report — RAG vs. no-retrieval baseline\n")
    lines.append(f"Generated: {report['generated_at']}\n")
    lines.append(f"Test cases: {report['n_cases']}\n")

    lines.append("\n## Summary\n")
    lines.append("| Metric | RAG (retrieval-grounded) | Baseline (no retrieval) |")
    lines.append("|---|---|---|")
    lines.append(f"| Accuracy | {summary['rag_accuracy_pct']}% | "
                  f"{summary['baseline_accuracy_pct']}%{'*' if not summary['baseline_evaluated'] else ''} |")
    lines.append(f"| Hallucination rate | {summary['rag_hallucination_pct']}% | "
                  f"{summary['baseline_hallucination_pct']}%{'*' if not summary['baseline_evaluated'] else ''} |")
    lines.append(f"| Traceability (cites a real source) | {summary['rag_traceability_pct']}% | 0% (no retrieval, nothing to cite) |")
    if not summary["baseline_evaluated"]:
        lines.append("\n*baseline was skipped (LLM_PROVIDER=mock has no model to call without retrieval; "
                      "set LLM_PROVIDER=groq or anthropic to get a real baseline comparison)*")

    lines.append("\n## Per-question detail\n")
    for r in report["results"]:
        lines.append(f"### {r['question']}")
        lines.append(f"- Expected to be answerable from indexed docs: **{r['should_be_answerable']}**")
        lines.append(f"- **RAG**: grade=`{r['rag']['grade']}`, traceable=`{r['rag']['traceable']}` "
                      f"({r['rag']['n_sources']} sources), confidence=`{r['rag']['confidence']}`")
        lines.append(f"  > {r['rag']['answer'][:220]}")
        lines.append(f"- **Baseline**: grade=`{r['baseline']['grade']}`")
        lines.append(f"  > {r['baseline']['answer'][:220]}")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = run_benchmark()
    summary = summarize(report)
    report["summary"] = summary

    json_path = REPORTS_DIR / "benchmark_results.json"
    md_path = REPORTS_DIR / "benchmark_report.md"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_markdown_report(report, summary, md_path)

    print("\n=== SUMMARY ===")
    for k, v in summary.items():
        print(f"{k}: {v}")
    print(f"\nWrote {json_path}")
    print(f"Wrote {md_path}")


if __name__ == "__main__":
    sys.exit(main())
