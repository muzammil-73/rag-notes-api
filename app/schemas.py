from pydantic import BaseModel
from typing import List

class EchoRequest(BaseModel):
    message: str

class EchoResponse(BaseModel):
    message: str

class AskRequest(BaseModel):
    question: str

class Source(BaseModel):
    snippet: str
    source: str
    score: float

class AskResponse(BaseModel):
    answer: str
    sources: List[Source]