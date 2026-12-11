from fastapi.testclient import TestClient

import api.main as api
from research_agent.graph import build_graph
from research_agent.session import ResearchSession
from tests.fakes import FakeLLM, fake_local, fake_web


def client():
    api._session = ResearchSession(build_graph(llm=FakeLLM(), web=fake_web, local=fake_local))
    return TestClient(api.app)


def test_start_approve_and_fetch_report():
    c = client()
    r = c.post("/research", json={"question": "Compare A and B"}).json()
    assert r["status"] == "waiting_for_user" and r["pending"]["type"] == "approve_plan"
    done = c.post(f"/research/{r['thread_id']}/resume", json={"answer": {"approved": True}}).json()
    assert done["status"] == "done" and "## References" in done["report"]
    assert c.get(f"/research/{r['thread_id']}").json()["status"] == "done"


def test_resume_when_not_waiting_is_rejected():
    c = client()
    r = c.post("/research", json={"question": "Compare A and B"}).json()
    c.post(f"/research/{r['thread_id']}/resume", json={"answer": {"approved": True}})
    assert c.post(f"/research/{r['thread_id']}/resume", json={"answer": "x"}).status_code == 409


def test_unknown_run_is_404_and_empty_question_422():
    c = client()
    assert c.get("/research/nope").status_code == 404
    assert c.post("/research", json={"question": "  "}).status_code == 422
