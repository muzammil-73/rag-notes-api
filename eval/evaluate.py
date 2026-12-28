"""Evaluate retrieval and answers on the curated questions in eval/questions.json.

Two things are scored separately for each question:

- Retrieval: are the top-3 chunks from the expected source file, and do they
  contain at least 2 of the expected keywords? A question counts as a
  retrieval hit only if both are true.
- Answer: does the generated answer contain at least 2 of the expected keywords?

Run from the repo root (needs GEMINI_API_KEY in .env):

    python eval/evaluate.py                    # retrieval + answers
    python eval/evaluate.py --retrieval-only   # retrieval only, no LLM calls
"""
import argparse
import json
import os
import sys
from pathlib import Path

MIN_KEYWORDS = 2
QUESTIONS_PATH = Path(__file__).parent / "questions.json"


def source_name(path: str) -> str:
    """File name of a chunk's source, for both Windows and Unix style paths."""
    return path.replace("\\", "/").rsplit("/", 1)[-1]


def keywords_found(text: str, keywords: list) -> list:
    text = text.lower()
    return [kw for kw in keywords if kw.lower() in text]


def check_retrieval(question: dict, chunks: list) -> dict:
    sources = [source_name(chunk.metadata.get("source", "")) for chunk in chunks]
    retrieved_text = " ".join(chunk.page_content for chunk in chunks)
    found = keywords_found(retrieved_text, question["expected_keywords"])
    source_hit = question["expected_source"] in sources
    keyword_hit = len(found) >= MIN_KEYWORDS
    return {
        "sources": sources,
        "keywords_found": found,
        "source_hit": source_hit,
        "keyword_hit": keyword_hit,
        "hit": source_hit and keyword_hit,
    }


def check_answer(question: dict, answer: str) -> dict:
    found = keywords_found(answer, question["expected_keywords"])
    return {"answer": answer, "keywords_found": found, "hit": len(found) >= MIN_KEYWORDS}


def run_eval(questions: list, retriever, answer_fn=None):
    """Score every question. answer_fn(question, chunks) -> str; None skips answers."""
    results = []
    for q in questions:
        chunks = retriever.invoke(q["question"])
        result = {"id": q["id"], "question": q["question"], "retrieval": check_retrieval(q, chunks)}
        if answer_fn is not None:
            result["answer"] = check_answer(q, answer_fn(q["question"], chunks))
        results.append(result)

    n = len(results)
    summary = {
        "questions": n,
        "retrieval_hit_rate": sum(r["retrieval"]["hit"] for r in results) / n,
        "source_hit_rate": sum(r["retrieval"]["source_hit"] for r in results) / n,
        "retrieval_keyword_hit_rate": sum(r["retrieval"]["keyword_hit"] for r in results) / n,
    }
    if answer_fn is not None:
        summary["answer_keyword_accuracy"] = sum(r["answer"]["hit"] for r in results) / n
    return results, summary


def print_report(results: list, summary: dict) -> None:
    for r in results:
        ret = r["retrieval"]
        print(f"\nQ{r['id']}: {r['question']}")
        print(f"  Retrieval: {'HIT' if ret['hit'] else 'MISS'}  "
              f"(expected source in top 3: {ret['source_hit']}, keywords in chunks: {ret['keywords_found']})")
        if "answer" in r:
            ans = r["answer"]
            print(f"  Answer:    {'PASS' if ans['hit'] else 'FAIL'}  (keywords in answer: {ans['keywords_found']})")
            print(f"  Answer text: {ans['answer'][:150]}...")

    n = summary["questions"]
    print("\n--- Summary ---")
    print(f"Retrieval hit rate:       {summary['retrieval_hit_rate']:.0%} of {n} questions")
    print(f"  expected source in top 3: {summary['source_hit_rate']:.0%}")
    print(f"  >= {MIN_KEYWORDS} keywords in top 3:   {summary['retrieval_keyword_hit_rate']:.0%}")
    if "answer_keyword_accuracy" in summary:
        print(f"Answer keyword accuracy:  {summary['answer_keyword_accuracy']:.0%} of {n} questions")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--retrieval-only", action="store_true", help="score retrieval only, without LLM calls")
    args = parser.parse_args()

    # Make the project packages importable when run as `python eval/evaluate.py`
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from rag.llm import call_llm
    from rag.retrieval import get_retriever

    if not os.getenv("GEMINI_API_KEY"):
        sys.exit("GEMINI_API_KEY is not set. Copy .env.example to .env and add your key.")

    questions = json.loads(QUESTIONS_PATH.read_text())
    results, summary = run_eval(questions, get_retriever(), None if args.retrieval_only else call_llm)
    print_report(results, summary)


if __name__ == "__main__":
    main()
