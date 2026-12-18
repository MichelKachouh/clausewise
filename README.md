# Clausewise

**Ask a contract a question and get an answer that is taken only from that contract, with the clause it came from.**

Paste a contract or drop in a PDF, in Arabic or English, and ask in either language. Clausewise sends the contract and your question to Gemini with one rule: answer only from the text, cite the article, and say *"Not found in the document."* when the answer is not there.

![Clausewise window](assets/screenshot.png)

> **Privacy:** the contract text you submit is sent to Google's Gemini API. Use fictional or public documents only (the samples here are fictional). See [Data note](#data-note).

## Why it is built this way

- **Grounded answers.** The system prompt in `app/llm.py` forbids outside facts, asks for article citations, and checks amendments before answering.
- **Arabic first.** PDFs are read by word position so right-to-left lines keep their order; the UI supports `dir=auto` for mixed text.
- **Swappable model.** Only `app/llm.py` talks to Gemini. Model, limits and keys come from environment variables.
- **Tested without a key.** The test suite uses a fake model, so `pytest` needs no API key and no internet.

## Architecture

```
Browser or desktop window ──> FastAPI (app/main.py) ──> Gemini API (app/llm.py)
  GET  /         one-page UI
  POST /extract  PDF or text in, plain text out (PyMuPDF, position-based)
  POST /ask      contract + question in, answer + latency + token counts out
  GET  /health   {"status": "ok"}
```

| Path | What it does |
|---|---|
| `app/main.py` | HTTP API and the page |
| `app/llm.py` | The only file that calls Gemini; holds the system prompt |
| `app/pdftext.py` | PDF text extraction that keeps Arabic in reading order |
| `app/research.py` | Optional job queue for outside-law research (see below) |
| `app/config.py` | Settings from environment variables and `.env` |
| `desktop.py`, `build_desktop.ps1` | Windows desktop window and `.exe` build |
| `tests/` | API and research tests, with a fake model |

## Quick start

You need a Gemini API key.

**Docker**

```bash
cp .env.example .env          # then put your key in GEMINI_API_KEY
docker build -t clausewise .
docker run -d --name clausewise --env-file .env -p 8000:8000 clausewise
```

**Local (Python 3.12+)**

```bash
pip install -r requirements.txt
cp .env.example .env          # then put your key in GEMINI_API_KEY
uvicorn app.main:app --reload --reload-dir app
```

Open http://localhost:8000. On Windows PowerShell use `Copy-Item .env.example .env`.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `GEMINI_API_KEY` | none (required) | Your Gemini API key. Never commit it. |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Model name |
| `MAX_DOCUMENT_CHARS` | `60000` | Longest contract accepted by `/ask` |
| `RESEARCH_TOKEN` | random per start | Optional fixed pairing token for the research link |

## Tests

```bash
pip install -r requirements.txt
pytest
```

19 tests cover the API, PDF extraction (including Arabic reading order) and the research queue. No key or network is needed.

## Desktop app (Windows)

`desktop.py` starts the server on a free local port and opens it in a native window (pywebview, using Edge WebView2).

```powershell
pip install -r requirements.txt pywebview
python desktop.py
```

To build `dist\Clausewise\Clausewise.exe`: `pip install pywebview pyinstaller`, then `.\build_desktop.ps1`. The script copies `.env` next to the exe. **Do not share `dist\`: it contains your `.env` and API key.**

## Deploy on a Linux server

```bash
curl -fsSL https://get.docker.com | sh
git clone https://github.com/MichelKachouh/clausewise.git && cd clausewise
cp .env.example .env && nano .env      # add your key; never commit this file
docker build -t clausewise .
docker run -d --name clausewise --env-file .env -p 80:8000 --restart unless-stopped clausewise
```

Put HTTPS in front of it before sharing a link. The app has no login.

## Loading a contract

Drop a PDF or `.txt` file on the window, or use **Choose file**.

- Text PDFs only. A scanned PDF (pictures of pages) has no text, and the app says so. OCR is not included.
- Upload limit: 20 MB.
- Arabic PDFs can come out with slightly scrambled word order inside a line; the facts are what matter for answers, but check quotes against the original.

## Optional: outside-law research

When a question needs outside law, the user clicks **Research outside law**, reviews the search query, and Clausewise hands only that approved query to a companion Chrome extension (ChatbotAi, not included in this repo). The extension returns findings with source links and fetch dates. The contract is never sent to web search. Without the extension, the research button shows as not connected and everything else works.

## Troubleshooting

- **`404 ... model ... is no longer available`**: Google retires models. Set `GEMINI_MODEL` to a current one. List the models your key can use:
  ```python
  from google import genai
  for m in genai.Client(api_key="YOUR_KEY").models.list():
      print(m.name)
  ```
- **The page shows `Error: ...`**: the message is the real cause; it is also logged in the terminal.
- **Port 8000 in use**: stop the old server or use `--port 8001`.

## Data note

Text you paste or upload is sent to Google's Gemini API to produce each answer. Google's terms for the free tier may allow requests to be used to improve its products. Use only fictional or public documents, never confidential client material, unless you have a paid API agreement that covers it.

## License

[MIT](LICENSE)
