"""Research jobs that the ChatbotAi extension picks up and answers.

The extension can't be called from here, so it polls: the lawyer creates a job,
the extension takes it, browses, and posts findings back. Jobs live in memory
(shortcut: lost on restart, fine for one lawyer on one machine; use a DB if shared).
"""
import asyncio
import os
import secrets
import time
import uuid

from fastapi import APIRouter, Header, HTTPException, Response
from pydantic import BaseModel, Field

router = APIRouter(prefix="/research", tags=["research"])

PAIRING_TOKEN = os.getenv("RESEARCH_TOKEN") or secrets.token_urlsafe(12)
JOB_TIMEOUT_S = 180
CONNECTED_WINDOW_S = 10  # the extension polls every few seconds

jobs: dict[str, dict] = {}
last_poll = 0.0


class NewJob(BaseModel):
    # The lawyer-approved query only. Never the contract text.
    query: str = Field(..., min_length=3, max_length=500)
    show: bool = False  # open a visible Chrome window so the lawyer can watch the search


class Finding(BaseModel):
    claim: str = Field(..., min_length=1)
    url: str = Field(..., min_length=1)
    excerpt: str = ""
    fetched: str = ""


class Progress(BaseModel):
    text: str = Field(..., min_length=1, max_length=200)


class Result(BaseModel):
    findings: list[Finding] = []
    error: str = ""


def _need_token(token: str | None) -> None:
    if not token or not secrets.compare_digest(token, PAIRING_TOKEN):
        raise HTTPException(status_code=401, detail="Bad or missing pairing token.")


def _expire(job: dict) -> dict:
    if job["status"] in ("queued", "researching") and time.time() - job["created"] > JOB_TIMEOUT_S:
        job.update(status="failed", error="Timed out. Is the ChatbotAi extension open?")
    return job


@router.get("/pairing")
def pairing():
    return {"token": PAIRING_TOKEN}


@router.get("/status")
def status():
    # a busy extension can't poll, so a job in progress also counts as connected
    busy = any(_expire(j)["status"] == "researching" for j in jobs.values())
    return {"connected": busy or time.time() - last_poll < CONNECTED_WINDOW_S}


@router.post("")
def create(req: NewJob):
    job = {"id": uuid.uuid4().hex, "query": req.query.strip(), "show": req.show, "status": "queued",
           "findings": [], "steps": [], "error": "", "created": time.time()}
    jobs[job["id"]] = job
    return job


@router.get("/next")
async def next_job(response: Response, wait: int = 0, x_pairing_token: str | None = Header(None)):
    """Long-poll: hold the request up to `wait` seconds (max 25) until a job is queued."""
    global last_poll
    _need_token(x_pairing_token)
    deadline = time.time() + min(max(wait, 0), 25)
    while True:
        last_poll = time.time()
        for job in jobs.values():
            if _expire(job)["status"] == "queued":
                job["status"] = "researching"
                return job
        if time.time() >= deadline:
            response.status_code = 204
            return
        await asyncio.sleep(0.5)


@router.post("/{job_id}/progress")
def progress(job_id: str, req: Progress, x_pairing_token: str | None = Header(None)):
    """The extension reports what it is doing, so the page can show the research live."""
    _need_token(x_pairing_token)
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown job.")
    job["steps"].append(req.text)
    return {"ok": True}


@router.post("/{job_id}/result")
def result(job_id: str, req: Result, x_pairing_token: str | None = Header(None)):
    _need_token(x_pairing_token)
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown job.")
    if req.error or not req.findings:
        job.update(status="failed", error=req.error or "No sources found.")
    else:
        job.update(status="done", findings=[f.model_dump() for f in req.findings])
    return job


@router.get("/{job_id}")
def get(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown job.")
    return _expire(job)
