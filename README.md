# RAG Notes API
 
A retrieval-augmented generation (RAG) API that answers questions grounded in your own documents. Load notes or technical documents (PDF, Markdown or plain text), and ask questions via a FastAPI backend - the system retrieves the most relevant passages and uses an LLM to generate a cited, grounded answer.
 
---
 
## What It Does
 
Instead of asking an LLM to answer from general knowledge, this system:
 
1. Ingests documents and splits them into chunks
2. Converts chunks into vectors using Gemini embeddings and stores them in a Chroma vector database
3. When a question comes in, embeds the question and finds the 3 most semantically similar chunks
4. Passes those chunks + the question to Gemini to generate a grounded answer
5. Returns the answer alongside the source snippets it used
This is the same pattern behind domain-specific AI assistants - the LLM only answers based on your documents, not from general training data.
 
---
 
## Repo Structure
 
```
rag-notes-api/
├── app/
│   ├── main.py        # FastAPI entry point, /health and /echo endpoints
│   ├── api.py         # /ask endpoint - orchestrates retrieval and LLM call
│   ├── schemas.py     # Pydantic models for request/response structure
│   └── deps.py        # Loads retriever once into memory via lru_cache
├── rag/
│   ├── ingest.py      # Loads documents, chunks them, builds and persists Chroma index
│   ├── retrieval.py   # Loads saved Chroma index and returns a retriever
│   ├── llm.py         # Builds prompt and calls Gemini, with exponential backoff
│   └── config.py      # Configuration placeholder
├── eval/
│   ├── questions.json # Curated questions with expected keywords
│   └── evaluate.py   # Scores retrieval hit rate and answer keyword accuracy
├── data/
│   ├── raw/           # Source documents (PDF, .md, .txt)
│   └── vectorstore/   # Persisted Chroma vector index
├── tests/             # API and evaluation tests (no API key needed)
├── .env.example
├── requirements.txt
└── README.md
```
 
---
 
## Tech Stack
 
- Python 3.11
- FastAPI + Uvicorn
- LangChain + Chroma (vector store)
- Google Gemini (embeddings + LLM)
- Pydantic
- python-dotenv
---
 
## How to Run
 
Requires Python 3.11 and a free [Gemini API key](https://aistudio.google.com/apikey).
 
**Sample document:** `data/raw/sample_http_caching.md` is a short sample document on HTTP caching, written as demo content for this repo. It is not course material or personal notes. Replace it with your own documents to search them instead.
 
```bash
# Clone the repo
git clone https://github.com/muzammil-73/rag-notes-api
cd rag-notes-api
 
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate    # Mac/Linux
# .venv\Scripts\activate     # Windows (use "python" instead of "python3")
 
# Install dependencies
pip install -r requirements.txt
 
# Set up environment variables
cp .env.example .env
# Add your Gemini API key to .env
```
 
**Start the server:**
 
```bash
uvicorn app.main:app --reload
```
 
**Try it at:** `http://localhost:8000/docs`, or from another terminal:
 
```bash
curl -X POST http://localhost:8000/ask -H "Content-Type: application/json" \
  -d '{"question": "What does a cache do on the web?"}'
```
 
**Ingest your own documents (optional):**
 
The repo ships with an index already built from a sample document, so you can skip this step. To use your own documents, put PDF, Markdown (`.md`) or text (`.txt`) files in `data/raw/` and run:
 
```bash
python -c "from rag.ingest import load_docs, chunk_docs, build_index; build_index(chunk_docs(load_docs()))"
```
 
This rebuilds `data/vectorstore/` from scratch. Restart the server afterwards so it loads the new index.
 
The chat model defaults to `gemini-3.5-flash-lite`. To use a different one, set `GEMINI_MODEL` in `.env`.
 
**Run the tests** (no API key needed):
 
```bash
python -m pytest tests -q
```
 
---
 
## API Endpoints
 
| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Check if server is running |
| `/echo` | POST | Echo back a message (dev utility) |
| `/ask` | POST | Ask a question, get a grounded answer |
 
**Example `/ask` request:**
```json
{
  "question": "What does a cache do on the web?"
}
```
 
**Example response** (real output, trimmed to the first of the 3 sources):
```json
{
  "answer": "Based on the provided context, a cache keeps a copy of a response so the same request can be answered again without doing all the work twice.",
  "sources": [
    {
      "snippet": "## What a cache does\n\nA cache keeps a copy of a response so the same request can be answered again without doing all the work twice. On the web, caches live in several places: inside the browser, in a",
      "source": "data/raw/sample_http_caching.md",
      "score": 0.0
    }
  ]
}
```
 
The API returns the top 3 chunks as `sources`. `score` is currently a placeholder and is always `0.0`.
 
---
 
## Evaluation Harness
 
A small evaluation script that checks answers for expected keywords over curated questions. It also checks retrieval on its own, and reports the two numbers separately.
 
`eval/questions.json` has 9 curated questions about the sample document. Each one lists the file it should be answered from (`expected_source`) and a few keywords from that part of the document (`expected_keywords`).
 
- **Retrieval hit rate:** a question is a hit when the top 3 retrieved chunks come from the expected file *and* together contain at least 2 of the expected keywords.
- **Answer keyword accuracy:** a question passes when the generated answer contains at least 2 of the expected keywords.
 
Run from the repo root (needs your Gemini key in `.env`; no server needed):
 
```bash
python eval/evaluate.py                    # retrieval and answers
python eval/evaluate.py --retrieval-only   # retrieval only, no LLM calls
```
 
**Latest run** (`gemini-embedding-001` index, `gemini-3.5-flash-lite` answers):
 
| Metric | Result |
|---|---|
| Retrieval hit rate (top 3) | 9 / 9 (100%) |
| Answer keyword accuracy | 8 / 9 (89%) |
 
Read these numbers with care. The index holds only 12 chunks from one short document, so the top 3 chunks already cover a quarter of it, and the expected-file check always passes when there is only one file. These are keyword checks, not a judgement of answer quality. The chunk size (500), overlap (50) and top-k (3) were chosen up front and have not been tuned against this evaluation.
 
The scoring logic is covered by `tests/test_eval.py`, which uses a small fixture and a fake embedder so it runs without an API key.

---
 
## Key Technical Decisions
 
**Chunk size 500, overlap 50** - 500 characters is roughly one focused idea (a paragraph). Too large and chunks contain mixed topics that confuse retrieval. Too small and ideas get cut off losing context. The 50 character overlap prevents sentences from being lost at chunk boundaries.
 
**k=3 retrieval** - returning 3 chunks balances giving the LLM enough context to answer well without overloading the prompt with irrelevant material.
 
**`lru_cache` in deps.py** - the Chroma index is loaded once into memory when the first request comes in and reused for all subsequent requests, avoiding expensive disk reads on every call.
 
**Exponential backoff** - Gemini's free tier enforces rate limits. `llm.py` retries up to 5 times with increasing wait times (2^attempt seconds) before returning a graceful fallback message.
 
---
 
## Problems Solved
 
**Server startup hang** - API initialization code (`genai.configure()`, embedding model instantiation) was running at the module level, triggering network calls on every import before the server was ready. Moving these calls inside functions fixed the hang.
 
**Gemini quota errors** - the free tier returns 429 errors under repeated requests. Added exponential backoff retry logic in `llm.py` so the system handles rate limits gracefully without crashing.
 
---
 
## Next Steps
 
- Add a frontend UI - a simple HTML/JS interface for non-technical users to ask questions without using the Swagger docs
- Return actual similarity scores from Chroma instead of placeholder 0.0
- Expand the evaluation set and add more documents, so the source check means something
- Add Docker support for easy deployment

---

## License

The code is released under the [MIT License](LICENSE).
