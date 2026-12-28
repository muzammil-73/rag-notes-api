"""Tests for eval/evaluate.py. They use a small fixture and a fake embedder, so no API key is needed."""
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import pytest
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
import evaluate  # noqa: E402


class BagOfWordsEmbeddings(Embeddings):
    """Deterministic stand-in for Gemini embeddings: hashed word counts, normalized."""

    dim = 256

    def _embed(self, text):
        vec = [0.0] * self.dim
        for word in re.findall(r"[a-z]+", text.lower()):
            vec[int(hashlib.md5(word.encode()).hexdigest(), 16) % self.dim] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts):
        return [self._embed(t) for t in texts]

    def embed_query(self, text):
        return self._embed(text)


FIXTURE_DOCS = [
    Document(page_content="Graphs model maps. The shortest route between two points uses graph algorithms.",
             metadata={"source": "data/raw/graphs.pdf"}),
    Document(page_content="Counting rules tell us how many valid passwords a system allows.",
             metadata={"source": "data/raw\\counting.pdf"}),  # Windows-style path, as in the committed index
    Document(page_content="Bread needs flour, water, yeast and an oven.",
             metadata={"source": "data/raw/recipes.pdf"}),
]

QUESTIONS = [
    {"id": 1, "question": "How do graphs find the shortest route on a map?",
     "expected_keywords": ["shortest route", "graph"], "expected_source": "graphs.pdf"},
    {"id": 2, "question": "How many valid passwords can a system allow?",
     "expected_keywords": ["passwords", "counting"], "expected_source": "counting.pdf"},
    # Expects a source that is not in the index, so retrieval must miss.
    {"id": 3, "question": "How do you bake bread with yeast?",
     "expected_keywords": ["yeast", "oven"], "expected_source": "baking.pdf"},
]


@pytest.fixture
def retriever(tmp_path):
    store = Chroma.from_documents(FIXTURE_DOCS, BagOfWordsEmbeddings(), persist_directory=str(tmp_path))
    return store.as_retriever(search_kwargs={"k": 1})


def test_source_name_handles_windows_and_unix_paths():
    assert evaluate.source_name("data/raw\\notes.pdf") == "notes.pdf"
    assert evaluate.source_name("data/raw/notes.pdf") == "notes.pdf"


def test_check_retrieval_needs_source_and_keywords():
    q = QUESTIONS[0]
    right = [FIXTURE_DOCS[0]]
    wrong_source = [Document(page_content=FIXTURE_DOCS[0].page_content, metadata={"source": "other.pdf"})]
    too_few_keywords = [Document(page_content="Graphs are fun.", metadata={"source": "graphs.pdf"})]

    assert evaluate.check_retrieval(q, right)["hit"]
    assert not evaluate.check_retrieval(q, wrong_source)["hit"]
    assert not evaluate.check_retrieval(q, too_few_keywords)["hit"]


def test_run_eval_retrieval_hit_rate(retriever):
    results, summary = evaluate.run_eval(QUESTIONS, retriever)

    assert [r["retrieval"]["hit"] for r in results] == [True, True, False]
    assert summary["retrieval_hit_rate"] == pytest.approx(2 / 3)
    assert summary["source_hit_rate"] == pytest.approx(2 / 3)
    assert summary["retrieval_keyword_hit_rate"] == pytest.approx(1.0)
    assert "answer_keyword_accuracy" not in summary


def test_answer_accuracy_is_reported_separately(retriever):
    # A fake LLM that only answers the first question well
    def answer_fn(question, chunks):
        return "Graph algorithms find the shortest route." if "route" in question else "I don't know."

    results, summary = evaluate.run_eval(QUESTIONS, retriever, answer_fn)

    assert [r["answer"]["hit"] for r in results] == [True, False, False]
    assert summary["answer_keyword_accuracy"] == pytest.approx(1 / 3)
    assert summary["retrieval_hit_rate"] == pytest.approx(2 / 3)


def test_curated_questions_are_answerable_from_the_pdf():
    questions = json.loads((ROOT / "eval" / "questions.json").read_text())
    assert len(questions) >= 5

    pdf_text = " ".join(p.extract_text() for p in PdfReader(ROOT / "data" / "raw" / "Intro_to_Discrete_Math.pdf").pages)
    pdf_text = " ".join(pdf_text.lower().split())
    for q in questions:
        assert (ROOT / "data" / "raw" / q["expected_source"]).exists(), q["id"]
        found = [kw for kw in q["expected_keywords"] if kw.lower() in pdf_text]
        assert len(found) >= evaluate.MIN_KEYWORDS, (q["id"], found)
