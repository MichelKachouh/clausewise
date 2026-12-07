"""Tests use a fake model, so they run instantly, offline and for free."""
from fastapi.testclient import TestClient

from app.llm import LLMResult
from app.main import app, get_llm


class FakeLLM:
    def answer(self, document, question):
        return LLMResult("Not found in the document.", "fake", 5, 100, 6)


app.dependency_overrides[get_llm] = lambda: FakeLLM()
client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_ask_returns_answer_and_metrics():
    r = client.post("/ask", json={"document": "Rent is $500.", "question": "Who is the tenant?"})
    assert r.status_code == 200
    body = r.json()
    assert body["answer"] == "Not found in the document."
    assert body["input_tokens"] == 100


def test_empty_question_rejected():
    r = client.post("/ask", json={"document": "x", "question": ""})
    assert r.status_code == 422


def test_document_too_long_rejected():
    r = client.post("/ask", json={"document": "a" * 70000, "question": "q"})
    assert r.status_code == 413


def test_model_failure_returns_json_error():
    class BrokenLLM:
        def answer(self, document, question):
            raise RuntimeError("404 model not found")

    app.dependency_overrides[get_llm] = lambda: BrokenLLM()
    try:
        r = client.post("/ask", json={"document": "x", "question": "q"})
    finally:
        app.dependency_overrides[get_llm] = lambda: FakeLLM()
    assert r.status_code == 502
    assert "404 model not found" in r.json()["detail"]


def test_home_page_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "Clausewise" in r.text
