from fastapi import APIRouter, Depends
from app.schemas import AskRequest, AskResponse, Source
from app.deps import get_retriever_cached
from rag.llm import call_llm

router = APIRouter()

@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, retriever=Depends(get_retriever_cached)):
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