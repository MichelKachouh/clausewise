"""The only file that talks to the AI provider.

Everything else in the app calls `LLMClient.answer()`. If we ever switch from
Gemini to another model (or a local one), only this file changes. It also
returns timing and token counts on every call, because the whole point of
this project is to measure and then optimise accuracy, speed and cost.
"""
import time
from dataclasses import dataclass

from google import genai
from google.genai import types

SYSTEM_PROMPT = (
    "You are a careful legal assistant. Answer ONLY from the contract text "
    "you are given. If the answer is not in the contract, say exactly: "
    "'Not found in the document.' Never invent clauses, dates or amounts. "
    "Answer in the same language as the question."
)


@dataclass
class LLMResult:
    answer: str
    model: str
    latency_ms: int
    input_tokens: int
    output_tokens: int


class LLMClient:
    def __init__(self, api_key: str, model: str):
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set. Put it in your .env file.")
        self._client = genai.Client(api_key=api_key)
        self.model = model

    def answer(self, document: str, question: str) -> LLMResult:
        prompt = f"CONTRACT:\n{document}\n\nQUESTION:\n{question}"
        start = time.perf_counter()
        response = self._client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0,  # same input -> same output, needed for fair benchmarks
            ),
        )
        latency_ms = int((time.perf_counter() - start) * 1000)
        usage = response.usage_metadata
        return LLMResult(
            answer=(response.text or "").strip(),
            model=self.model,
            latency_ms=latency_ms,
            input_tokens=getattr(usage, "prompt_token_count", 0) or 0,
            output_tokens=getattr(usage, "candidates_token_count", 0) or 0,
        )
