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
- `Dockerfile` – how the app is packaged

## Run locally

```bash
cp .env.example .env          # put your Gemini API key in .env
docker build -t clausewise .
docker run -d --name clausewise --env-file .env -p 8000:8000 --restart unless-stopped clausewise
```

Open http://localhost:8000

Without Docker: `pip install -r requirements.txt` then `uvicorn app.main:app --reload`.
Tests (no key needed): `pytest`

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
