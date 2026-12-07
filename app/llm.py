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
    "You are a careful legal assistant. Answer using only the contract text you are given.\n"
    "- You MAY combine clauses and do calculations when every number comes from the contract. "
    "Show the working in one line, e.g. 0.5 × 14 × 1,350 = USD 9,450.\n"
    "- Always check for amendments: a later amendment replaces the earlier clause it changes.\n"
    "- If the contract says which language version prevails, follow it.\n"
    "- Name the article(s) you used, e.g. (Art. 11.3, Amendment A).\n"
    "- Say exactly 'Not found in the document.' ONLY when the contract does not contain the "
    "information needed. Never give an answer and 'Not found' together.\n"
    "- Never invent facts, dates, amounts or clauses that are not in the contract.\n"
    "- Answer in the same language as the question, briefly."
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
