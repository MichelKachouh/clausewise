# Clausewise

Paste a contract (Arabic or English), ask a question, and get an answer taken only from the contract.
Built with Python (FastAPI) and the Gemini API, packaged with Docker and deployed on a Linux server.

**Live demo:** _add link here_

## How it works

```
Browser ──> FastAPI app (Docker container) ──> Gemini API
   page: /         /ask: sends contract + question, returns answer + time + tokens
```

- `app/main.py` – the web API and the page
- `app/llm.py` – the only file that talks to Gemini (easy to swap models)
- `app/config.py` – settings from environment variables
- `Dockerfile` – how the app is packaged for servers
- `desktop.py`, `build_desktop.ps1` – desktop window and `.exe` build (see below)

## Run locally

```bash
cp .env.example .env          # put your Gemini API key in .env
docker build -t clausewise .
docker run -d --name clausewise --env-file .env -p 8000:8000 --restart unless-stopped clausewise
```

Open http://localhost:8000

Without Docker: `pip install -r requirements.txt` then `uvicorn app.main:app --reload`.
Tests (no key needed): `pytest`

## Desktop app (Windows)

The same app in a native window, no browser or terminal needed. `desktop.py` starts the server on a free local port and opens it in a window (pywebview, using Edge WebView2). Closing the window stops the server.

Run from source:

```bash
pip install -r requirements.txt pywebview
python desktop.py
```

Build a standalone `.exe` (uses `assets/icon.ico` as its icon):

```powershell
pip install pywebview pyinstaller
.\build_desktop.ps1        # close Clausewise.exe first; the script copies .env next to the exe
dist\Clausewise\Clausewise.exe
```

Notes:
- Keep the whole `dist\Clausewise\` folder together; the `.exe` needs the files beside it.
- The `.env` must sit next to `Clausewise.exe`. If the key is missing, the window shows "GEMINI_API_KEY is not set".
- `build/`, `dist/` and `*.spec` are git-ignored. **Do not send `dist\` to anyone: it contains your API key.** To share the app, send the source (the git repo) and let them add their own `.env`.
- If you run `uvicorn --reload` after building, use `uvicorn app.main:app --reload --reload-dir app`. Otherwise it watches `dist\` (thousands of files) and keeps restarting.

## Loading a contract from a file

Drag a PDF or `.txt` file onto the window (or press **Choose file…**) and the text fills the contract box. Then type a question.

- `POST /extract` reads the PDF on the server with `pypdf` and returns plain text. Limit: 20 MB.
- Text PDFs only. A scanned PDF (pictures of pages) has no text, and the app says so. OCR is not included.
- Arabic PDFs: PDFs store Arabic as presentation glyphs, so the text is normalised (NFKC) after reading. Facts are still answered correctly in tests, but word order inside Arabic lines can come out slightly scrambled.
- Try it with the fictional `sample-contract.pdf` in this repo.

## Deploy on a Linux server (Ubuntu)

```bash
# 1. Install Docker
curl -fsSL https://get.docker.com | sh

# 2. Get the code
git clone https://github.com/YOUR-USERNAME/clausewise.git && cd clausewise

# 3. Add the key (never commit this file)
cp .env.example .env && nano .env

# 4. Build and run
docker build -t clausewise .
docker run -d --name clausewise --env-file .env -p 80:8000 --restart unless-stopped clausewise
```

The app is now at `http://SERVER-IP`.

To update after pushing new code: `git pull && docker build -t clausewise . && docker rm -f clausewise` and run step 4 again.

## Data note

Only public sample contracts are used. The Gemini free tier may use requests to improve Google's products.
