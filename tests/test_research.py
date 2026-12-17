"""Research queue tests: a fake extension drives the job through its states."""
from fastapi.testclient import TestClient

from app import research
from app.main import app

client = TestClient(app)
AUTH = {"X-Pairing-Token": research.PAIRING_TOKEN}


def setup_function():
    research.jobs.clear()


def test_full_cycle():
    job = client.post("/research", json={"query": "Lebanese law on lease termination"}).json()
    assert job["status"] == "queued"

    taken = client.get("/research/next", headers=AUTH).json()
    assert taken["id"] == job["id"] and taken["status"] == "researching"
    assert client.get("/research/next", headers=AUTH).status_code == 204

    finding = {"claim": "Notice is 6 months", "url": "https://example.org/law", "excerpt": "..."}
    client.post(f"/research/{job['id']}/result", headers=AUTH, json={"findings": [finding]})
    done = client.get(f"/research/{job['id']}").json()
    assert done["status"] == "done" and done["findings"][0]["url"] == finding["url"]


def test_extension_routes_need_token():
    assert client.get("/research/next").status_code == 401
    assert client.get("/research/next", headers={"X-Pairing-Token": "nope"}).status_code == 401
    assert client.post("/research/x/result", json={}).status_code == 401


def test_error_or_empty_result_fails_the_job():
    job = client.post("/research", json={"query": "some question"}).json()
    client.post(f"/research/{job['id']}/result", headers=AUTH, json={"findings": []})
    assert client.get(f"/research/{job['id']}").json()["status"] == "failed"


def test_stale_job_times_out():
    job = client.post("/research", json={"query": "some question"}).json()
    research.jobs[job["id"]]["created"] -= research.JOB_TIMEOUT_S + 1
    assert client.get(f"/research/{job['id']}").json()["status"] == "failed"


def test_status_reflects_polling():
    client.get("/research/next", headers=AUTH)
    assert client.get("/research/status").json() == {"connected": True}


def test_long_poll_waits_then_returns_nothing():
    import time
    start = time.time()
    assert client.get("/research/next?wait=1", headers=AUTH).status_code == 204
    assert time.time() - start >= 1
    assert client.get("/research/status").json() == {"connected": True}


def test_connected_while_a_job_is_being_researched():
    research.last_poll = 0
    client.post("/research", json={"query": "some question"})
    client.get("/research/next", headers=AUTH)  # extension takes the job
    research.last_poll = 0  # ...and is now too busy to poll
    assert client.get("/research/status").json() == {"connected": True}


def test_progress_steps_are_kept_in_order():
    job = client.post("/research", json={"query": "some question"}).json()
    for text in ("Searching Google", "Reading example.org"):
        assert client.post(f"/research/{job['id']}/progress", headers=AUTH, json={"text": text}).status_code == 200
    assert client.get(f"/research/{job['id']}").json()["steps"] == ["Searching Google", "Reading example.org"]
    assert client.post(f"/research/{job['id']}/progress", json={"text": "x"}).status_code == 401


def test_show_flag_reaches_the_extension():
    client.post("/research", json={"query": "some question", "show": True})
    assert client.get("/research/next", headers=AUTH).json()["show"] is True
