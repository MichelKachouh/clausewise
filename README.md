# Clausewise

Paste a contract (Arabic or English) or drop in a PDF, ask a question, and get an answer taken only from the contract.
Built with Python (FastAPI) and the Gemini API. It runs three ways: in a browser, as a Windows desktop app, or in Docker on a Linux server.

## How it works

```
Browser / desktop window ──> FastAPI app ──> Gemini API
   GET  /          the page
   POST /extract   PDF in, plain text out (pypdf)
   POST /ask       contract + question in, answer + time + tokens out
   GET  /health    {"status": "ok"}
```

- `app/main.py` – the web API and the page
- `app/llm.py` – the only file that talks to Gemini, and where the system prompt lives (easy to swap models)
- `app/config.py` – settings from environment variables / `.env`
- `app/static/index.html` – the one-page UI (paste text, or drag in a PDF / .txt)
- `tests/test_api.py` – tests with a fake model (no API key, no internet)
- `Dockerfile` – packages the app for servers
- `desktop.py`, `build_desktop.ps1`, `assets/` – desktop window, `.exe` build, icon
- `sample-contract.txt`, `sample-contract.pdf` – a fictional lease (English + Arabic) for testing

## Setup

You need a Gemini API key. Copy `.env.example` to `.env` and put the key in it. Never commit `.env` (it is git-ignored).

```powershell
Copy-Item .env.example .env        # Windows PowerShell  (Linux/macOS: cp .env.example .env)
```

| Setting | Default | Meaning |
|---|---|---|
| `GEMINI_API_KEY` | – | your key (required) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | model name |
| `MAX_DOCUMENT_CHARS` | `60000` | longest contract accepted by `/ask` |

## Run locally

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --reload-dir app
```

Open http://localhost:8000. Run the tests (no key needed) with `pytest`.

Or with Docker:

```bash
docker build -t clausewise .
docker run -d --name clausewise --env-file .env -p 8000:8000 --restart unless-stopped clausewise
```

## Research with the ChatbotAi extension

When a question needs outside law, the lawyer clicks **Research outside law**, reviews the search query, and Clausewise hands it to the ChatbotAi Chrome extension (`../ChatbotAi/extension`). The extension answers with Gemini + Google Search and returns findings, each with a source link and fetch date. Only the approved query is sent, never the contract.

1. Start Clausewise. Click **Research link** (top right) and copy the link.
2. In the ChatbotAi side panel: Settings → **Clausewise link** → paste → Save. Keep the panel open.
3. The status chip turns to *connected*. Research jobs wait up to 3 minutes before failing.

How it works: the extension polls `GET /research/next` with the pairing token (`X-Pairing-Token`); the page creates jobs with `POST /research` and reads `GET /research/{id}`. Set `RESEARCH_TOKEN` in `.env` to keep the same token between runs (otherwise it changes on each start). Jobs live in memory.

## Desktop app (Windows)

The same app in a native window, no browser or terminal needed. `desktop.py` starts the server on a free local port and opens it in a window (pywebview, using Edge WebView2, which comes with Windows 11). Closing the window stops the server.

Run from source:

```powershell
pip install -r requirements.txt pywebview
python desktop.py
```

Build a standalone `.exe` (uses `assets/icon.ico`):

```powershell
pip install pywebview pyinstaller
.\build_desktop.ps1        # close Clausewise.exe first; the script copies .env next to the exe
dist\Clausewise\Clausewise.exe
```

Notes:
- Keep the whole `dist\Clausewise\` folder together; the `.exe` needs the files beside it.
- `.env` must sit next to `Clausewise.exe`. If the key is missing, the window shows "GEMINI_API_KEY is not set".
- `build/`, `dist/` and `*.spec` are git-ignored. **Do not send `dist\` to anyone: it contains your API key.** To share the app, share the source and let them add their own `.env`.
- The build wipes `dist\`, so always re-run `build_desktop.ps1` instead of editing files in it.
- If Windows still shows an old icon, that is its icon cache; unpin and re-pin the shortcut.

## Loading a contract from a file

Drag a PDF or `.txt` file onto the window (or press **Choose file…**) and the text fills the contract box. Then type a question.

- `POST /extract` reads the PDF on the server with `pypdf`. Limit: 20 MB.
- Text PDFs only. A scanned PDF (pictures of pages) has no text and the app says so. OCR is not included.
- Arabic PDFs store letters as presentation glyphs, so the text is normalised (NFKC) after reading. Facts were answered correctly in tests, but word order inside Arabic lines can come out slightly scrambled.

## Troubleshooting

- **`/ask` fails with `404 NOT_FOUND ... model ... is no longer available`**: Google retires models. Set `GEMINI_MODEL` in `.env` to a current one. List the models your key can use:
  ```python
  from google import genai
  for m in genai.Client(api_key="YOUR_KEY").models.list():
      print(m.name)
  ```
- **The page shows `Error: ...`**: the message is the real cause (the server returns it as JSON with status 502, and also logs it in the terminal).
- **`uvicorn --reload` keeps restarting**: add `--reload-dir app`, otherwise it watches `dist\` (thousands of files).
- **Port 8000 already in use**: an old server is still running. Stop it, or use `--port 8001`.

## Deploy on a Linux server (Ubuntu)

```bash
# 1. Install Docker
curl -fsSL https://get.docker.com | sh

# 2. Get the code (the repo is private: use a GitHub token or deploy key)
git clone https://github.com/MichelKachouh/clausewise.git && cd clausewise

# 3. Add the key (never commit this file)
cp .env.example .env && nano .env

# 4. Build and run
docker build -t clausewise .
docker run -d --name clausewise --env-file .env -p 80:8000 --restart unless-stopped clausewise
```

The app is now at `http://SERVER-IP`.

To update after pushing new code: `git pull && docker build -t clausewise . && docker rm -f clausewise`, then run step 4's `docker run` again.

## Data note

The contract text you paste or drop in is sent to Google's Gemini API. The free tier may use requests to improve Google's products, so use only fictional or public contracts (like the samples here), never confidential documents.
