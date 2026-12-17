"""Tests use a fake model, so they run instantly, offline and for free."""
import io
from pathlib import Path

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


def test_extract_pdf_returns_text():
    pdf = (Path(__file__).parent.parent / "sample-contract.pdf").read_bytes()
    r = client.post("/extract", content=pdf, headers={"Content-Type": "application/pdf"})
    assert r.status_code == 200
    text = r.json()["text"]
    assert "USD 650" in text
    assert "الإيجار" in text  # Arabic comes back as normal letters, not PDF glyph forms


def test_extract_rejects_non_pdf():
    r = client.post("/extract", content=b"this is not a pdf")
    assert r.status_code == 400


def test_extract_blank_pdf_says_no_text():
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    r = client.post("/extract", content=buf.getvalue())
    assert r.status_code == 422


def test_home_page_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "Clausewise" in r.text


def test_extract_keeps_arabic_in_reading_order():
    pdf = (Path(__file__).parent.parent / "sample-contract.pdf").read_bytes()
    text = client.post("/extract", content=pdf).json()["text"]
    # number and punctuation sit where a reader expects them, not shuffled to the line edges
    assert "من كل شهر" in text
    assert "يبدأ العقد في 1 كانون الثاني 2026" in text
    assert "650 دولار" in text
