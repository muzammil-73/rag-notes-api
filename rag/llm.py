import os
import time
import random
from dotenv import load_dotenv
from google import genai

load_dotenv()

DEFAULT_MODEL = "gemini-3.5-flash-lite"

def call_llm(question: str, chunks: list) -> str:
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)

    context = "\n\n".join([chunk.page_content for chunk in chunks])

    prompt = f"""You are a helpful assistant. Answer the question based only on the context provided below.

Context:
{context}

Question: {question}

Answer:"""

    for attempt in range(5):
        try:
            response = client.models.generate_content(model=model, contents=prompt)
            return response.text
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                wait = (2 ** attempt) + random.uniform(0, 0.5)
                print(f"Rate limited, retrying in {wait:.1f}s...")
                time.sleep(wait)
            else:
                raise

    return "Sorry, the service is currently busy. Please try again in a moment."
