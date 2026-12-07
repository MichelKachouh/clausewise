"""HTTP API. Run with:  uvicorn app.main:app --reload

Step 1 is the simplest possible baseline: send the WHOLE document plus the
question to the model. It's slow and expensive on long contracts - on purpose.
This is "version 1" that every later optimisation gets measured against.
"""
import logging
from functools import lru_cache
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.config import settings
from app.llm import LLMClient

logger = logging.getLogger("clausewise")
app = FastAPI(title="Clausewise", version="0.1.0")


class AskRequest(BaseModel):
    document: str = Field(..., min_length=1, description="Full contract text")
    question: str = Field(..., min_length=1, max_length=1000)


class AskResponse(BaseModel):
    answer: str
    model: str
    latency_ms: int
    input_tokens: int
    output_tokens: int


@lru_cache
def get_llm() -> LLMClient:
    try:
        return LLMClient(api_key=settings.gemini_api_key, model=settings.gemini_model)
    except ValueError as exc:  # e.g. GEMINI_API_KEY missing: show it in the UI
        raise HTTPException(status_code=500, detail=str(exc))


STATIC_DIR = Path(__file__).parent / "static"


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest, llm: LLMClient = Depends(get_llm)):
    if len(req.document) > settings.max_document_chars:
        raise HTTPException(
            status_code=413,
            detail=f"Document too long ({len(req.document)} chars, "
            f"limit {settings.max_document_chars}).",
        )
    try:
        result = llm.answer(req.document, req.question)
    except Exception as exc:
        # Without this, any provider error becomes a plain-text "Internal Server
        # Error" that the page can't parse. Log the cause, send it back as JSON.
        logger.exception("LLM call failed")
        raise HTTPException(status_code=502, detail=f"Model call failed: {exc}")
    return AskResponse(**result.__dict__)
