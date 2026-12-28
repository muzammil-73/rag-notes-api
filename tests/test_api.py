from fastapi.testclient import TestClient
from langchain_core.documents import Document

from app import api as api_module
from app.deps import get_retriever_cached
from app.main import app
from rag.ingest import chunk_docs, load_docs

client = TestClient(app)

FAKE_CHUNKS = [
    Document(page_content=f"Chunk {i} about HTTP caching.", metadata={"source": "data/raw/notes.pdf"})
    for i in range(3)
]


class FakeRetriever:
    def invoke(self, question):
        return FAKE_CHUNKS


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_echo():
    assert client.post("/echo", json={"message": "hi"}).json() == {"message": "hi"}


def test_ask_returns_answer_and_sources(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(api_module, "call_llm", lambda question, chunks: "A grounded answer.")
    app.dependency_overrides[get_retriever_cached] = lambda: FakeRetriever()
    try:
        response = client.post("/ask", json={"question": "What does a cache do?"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "A grounded answer."
    assert len(body["sources"]) == 3
    assert body["sources"][0]["source"] == "data/raw/notes.pdf"


def test_ask_without_key_gives_clear_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    app.dependency_overrides[get_retriever_cached] = lambda: FakeRetriever()
    try:
        response = client.post("/ask", json={"question": "anything"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 500
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_chunks_are_at_most_500_characters():
    chunks = chunk_docs([Document(page_content="word " * 1000)])
    assert len(chunks) > 1
    assert all(len(c.page_content) <= 500 for c in chunks)


def test_load_docs_reads_markdown_and_text(tmp_path):
    (tmp_path / "a.md").write_text("# Title\nSome notes.", encoding="utf-8")
    (tmp_path / "b.txt").write_text("Plain text notes.", encoding="utf-8")
    (tmp_path / "ignored.csv").write_text("x,y", encoding="utf-8")

    docs = load_docs(str(tmp_path))

    assert sorted(d.metadata["source"].rsplit("/", 1)[-1] for d in docs) == ["a.md", "b.txt"]
