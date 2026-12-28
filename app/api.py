import os
from fastapi import APIRouter, Depends, HTTPException
from app.schemas import AskRequest, AskResponse, Source
from app.deps import get_retriever_cached
from rag.llm import call_llm

router = APIRouter()

@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, retriever=Depends(get_retriever_cached)):
    if not os.getenv("GEMINI_API_KEY"):
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not set. Copy .env.example to .env and add your key.",
        )
    chunks = retriever.invoke(request.question)
    answer = call_llm(request.question, chunks)
    sources = [
        Source(
            snippet=chunk.page_content[:200],
            source=chunk.metadata.get("source", "unknown"),
            score=0.0
        )
        for chunk in chunks
    ]
    return AskResponse(answer=answer, sources=sources)
