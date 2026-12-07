"""Settings read from environment variables (and a local .env file).

Keeping config in one place means the model name, keys and limits can be
changed without touching code - useful later when we compare models.
"""
import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    # Model name is configurable so we can benchmark different models later.
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    # Hard cap on how much document text we send, to protect the free tier.
    max_document_chars: int = int(os.getenv("MAX_DOCUMENT_CHARS", "60000"))


settings = Settings()
