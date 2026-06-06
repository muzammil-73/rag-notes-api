from rag.retrieval import get_retriever
from functools import lru_cache

@lru_cache(maxsize=1)
def get_retriever_cached():
    return get_retriever()