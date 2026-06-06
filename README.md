# RAG Notes API
 
A retrieval-augmented generation (RAG) API that answers questions grounded in your own documents. Load course notes or technical PDFs, and ask questions via a FastAPI backend - the system retrieves the most relevant passages and uses an LLM to generate a cited, grounded answer.
 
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
│   ├── ingest.py      # Loads PDFs, chunks them, builds and persists Chroma index
│   ├── retrieval.py   # Loads saved Chroma index and returns a retriever
│   ├── llm.py         # Builds prompt and calls Gemini, with exponential backoff
│   └── config.py      # Configuration placeholder
├── eval/
│   ├── questions.json # Curated questions with expected keywords
│   └── evaluate.py   # Runs questions through /ask and measures keyword coverage
├── data/
│   ├── raw/           # Source documents (PDFs)
│   └── vectorstore/   # Persisted Chroma vector index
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
 
```bash
# Clone the repo
git clone https://github.com/muzammil-73/rag-notes-api
cd rag-notes-api
 
# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate       # Windows
source .venv/bin/activate    # Mac/Linux
 
# Install dependencies
pip install -r requirements.txt
 
# Set up environment variables
cp .env.example .env
# Add your Gemini API key to .env
```
 
**Ingest your documents:**
 
Add PDF files to `data/raw/`, then run:
 
```bash
python -c "from rag.ingest import load_docs, chunk_docs, build_index; build_index(chunk_docs(load_docs()))"
```
 
**Start the server:**
 
```bash
uvicorn app.main:app --reload
```
 
**Try it at:** `http://localhost:8000/docs`
 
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
  "question": "What is discrete mathematics?"
}
```
 
**Example response:**
```json
{
  "answer": "Discrete mathematics studies objects that are distinct and separate rather than continuous...",
  "sources": [
    {
      "snippet": "Introduction to Discrete Mathematics. Discrete mathematics studies objects that are distinct...",
      "source": "data/raw/Intro_to_Discrete_Math.pdf",
      "score": 0.0
    }
  ]
}
```
 
---
 
## Evaluation Harness
 
A simple evaluation script runs curated questions through the `/ask` endpoint and checks whether the answers contain expected keywords:
 
```bash
python eval/evaluate.py
```
 
Each question is marked PASS if at least 2 expected keywords appear in the answer. This measures whether retrieval is surfacing the right chunks and whether the LLM is staying grounded in the source material.
 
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
- Support multiple document types (`.md`, `.txt`) in addition to PDFs
- Return actual similarity scores from Chroma instead of placeholder 0.0
- Expand the evaluation harness with more questions and formal retrieval metrics (Recall@K)
- Add Docker support for easy deployment
