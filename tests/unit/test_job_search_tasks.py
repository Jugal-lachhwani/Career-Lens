"""Tests for the queued job search. No Redis, database or LLM is needed."""

import os
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import src.api as api
import src.graph
import src.tasks as tasks

PDF = {"resume": ("cv.pdf", b"%PDF-1.4 test", "application/pdf")}
EMPTY_RESULT = {
    "job_summaries": [],
    "job_feedbacks": [],
    "resume_fields": {
        "skills": [], "profile": "", "Projects": [],
        "Certifications": [], "Experience": [], "Education": [],
    },
}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api.limiter, "enabled", False)
    return TestClient(api.app)


def test_search_is_queued(client, monkeypatch):
    queued = []

    def fake_delay(*args):
        queued.append(args)
        return SimpleNamespace(id="abc")

    monkeypatch.setattr(api.run_job_search_task, "delay", fake_delay)

    response = client.post("/process-job-search", data={"user_input": "ml jobs"}, files=PDF)

    assert response.status_code == 202
    assert response.json() == {"task_id": "abc", "poll_url": "/tasks/abc"}
    user_input, path, name = queued[0]
    assert (user_input, name) == ("ml jobs", "cv.pdf")
    assert os.path.exists(path), "the worker still needs the resume"
    os.unlink(path)


def test_non_pdf_is_rejected(client):
    response = client.post(
        "/process-job-search",
        data={"user_input": "ml jobs"},
        files={"resume": ("cv.txt", b"text", "text/plain")},
    )
    assert response.status_code == 400


def test_queue_outage_returns_503_and_removes_resume(client, monkeypatch):
    paths = []

    def broken_delay(_input, path, _name):
        paths.append(path)
        raise ConnectionError("redis down")

    monkeypatch.setattr(api.run_job_search_task, "delay", broken_delay)

    response = client.post("/process-job-search", data={"user_input": "ml jobs"}, files=PDF)

    assert response.status_code == 503
    assert not os.path.exists(paths[0])


@pytest.mark.parametrize(
    "state,expected",
    [("PENDING", "pending"), ("STARTED", "running"), ("RETRY", "running"),
     ("FAILURE", "failed"), ("SUCCESS", "complete")],
)
def test_task_status(client, monkeypatch, state, expected):
    result = {"status": "complete", "data": EMPTY_RESULT}
    monkeypatch.setattr(
        api.celery_app, "AsyncResult",
        lambda _id: SimpleNamespace(state=state, result=result),
    )

    body = client.get("/tasks/abc").json()

    assert body["status"] == expected
    assert (body["result"] is not None) == (state == "SUCCESS")


def _fake_workflow(invoke):
    return lambda: SimpleNamespace(app=SimpleNamespace(invoke=invoke))


def test_task_saves_results_and_removes_resume(monkeypatch, tmp_path):
    resume = tmp_path / "cv.pdf"
    resume.write_bytes(b"pdf")
    saved = []
    monkeypatch.setattr(src.graph, "Workflow", _fake_workflow(lambda _state: {}))
    monkeypatch.setattr(tasks, "_save_results", lambda *args: saved.append(args))

    outcome = tasks.run_job_search_task.apply(args=("q", str(resume), "cv.pdf")).get()

    assert outcome["status"] == "complete"
    assert saved == [("q", "cv.pdf", {})]
    assert not resume.exists()


def test_task_retries_with_resume_then_cleans_up(monkeypatch, tmp_path):
    resume = tmp_path / "cv.pdf"
    resume.write_bytes(b"pdf")
    resume_present = []

    def failing(_state):
        resume_present.append(resume.exists())
        raise RuntimeError("scraper down")

    monkeypatch.setattr(src.graph, "Workflow", _fake_workflow(failing))

    outcome = tasks.run_job_search_task.apply(args=("q", str(resume), "cv.pdf"))

    assert outcome.failed()
    assert resume_present == [True, True, True]
    assert not resume.exists()
