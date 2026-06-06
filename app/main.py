from fastapi import FastAPI
from app.schemas import EchoRequest, EchoResponse
from app.api import router

app = FastAPI()

app.include_router(router)

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/echo", response_model=EchoResponse)
def echo(request: EchoRequest):
    return EchoResponse(message=request.message)