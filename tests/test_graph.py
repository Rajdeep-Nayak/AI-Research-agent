import pytest

from research_agent import config
from research_agent.graph import build_graph
from research_agent.nodes import Clarification, Plan, Review
from research_agent.session import ResearchSession
from tests.fakes import FakeLLM, fake_local, fake_web


@pytest.fixture
def session_for():
    def make(llm, web=fake_web, local=fake_local):
        return ResearchSession(build_graph(llm=llm, web=web, local=local))
    return make


def test_pauses_for_plan_approval_before_any_search(session_for):
    searched = []
    llm = FakeLLM()
    session = session_for(llm, web=lambda q: searched.append(q) or [])
    step = session.start("Compare A and B")
    assert step.pending == {"type": "approve_plan", "plan": ["What is A?", "What is B?"]}
    assert searched == []  # nothing runs until a human approves


def test_full_run_produces_report_with_only_valid_citations(session_for):
    session = session_for(FakeLLM())
    step = session.start("Compare A and B")
    step = session.resume(step.thread_id, {"approved": True})
    assert step.pending is None
    assert "[99]" not in step.report  # the made-up citation was dropped
    assert "## References" in step.report
    assert len(step.references) == 2


def test_user_can_edit_the_plan(session_for):
    llm = FakeLLM()
    session = session_for(llm)
    step = session.start("Compare A and B")
    step = session.resume(step.thread_id, {"plan": ["Only C?", "  "]})
    researched = [user for name, user in llm.calls if name == "Notes"]
    assert len(researched) == 1 and "Only C?" in researched[0]


def test_clarifying_questions_are_asked_and_answers_reach_the_planner(session_for):
    llm = FakeLLM(clarify=Clarification(needed=True, questions=["Which market?"]))
    session = session_for(llm)
    step = session.start("EV adoption")
    assert step.pending == {"type": "clarify", "questions": ["Which market?"]}
    step = session.resume(step.thread_id, "India, last 3 years")
    assert step.pending["type"] == "approve_plan"
    plan_input = next(user for name, user in llm.calls if name == "Plan")
    assert "India, last 3 years" in plan_input
    # the clarify step must not be re-run (and re-billed) on resume
    assert sum(1 for name, _ in llm.calls if name == "Clarification") == 1


def test_reviewer_adds_follow_up_research(session_for):
    llm = FakeLLM(reviews=[Review(sufficient=False, follow_ups=["What about C?", "What is A?"])])
    session = session_for(llm)
    step = session.start("Compare A and B")
    step = session.resume(step.thread_id, {"approved": True})
    researched = [user.split("Sub-question: ")[1].split("\n")[0] for name, user in llm.calls if name == "Notes"]
    assert sorted(researched) == ["What about C?", "What is A?", "What is B?"]  # repeat filtered out
    assert step.report


def test_review_rounds_are_capped(session_for, monkeypatch):
    monkeypatch.setattr(config.settings, "max_review_rounds", 1)
    endless = [Review(sufficient=False, follow_ups=[f"Gap {i}?"]) for i in range(10)]
    llm = FakeLLM(reviews=endless)
    session = session_for(llm)
    step = session.start("Compare A and B")
    step = session.resume(step.thread_id, {"approved": True})
    assert sum(1 for name, _ in llm.calls if name == "Review") == 1
    assert step.report


def test_no_sources_still_finishes(session_for):
    llm = FakeLLM(report="# R\n\nNothing found [1].")
    session = session_for(llm, web=lambda q: [])
    step = session.start("obscure")
    step = session.resume(step.thread_id, {"approved": True})
    assert "No sources were cited" in step.report
    assert "[1]" not in step.report.split("## References")[0]


def test_plan_is_capped(session_for, monkeypatch):
    monkeypatch.setattr(config.settings, "max_sub_questions", 2)
    llm = FakeLLM(plan=Plan(sub_questions=["a?", "b?", "c?", "d?"]))
    step = session_for(llm).start("x")
    assert step.pending["plan"] == ["a?", "b?"]


def test_hybrid_search_uses_local_docs_and_web(session_for):
    from research_agent.sources import Source

    def local(q):
        return [Source(kind="local", title="notes.pdf", location="notes.pdf p.3", content="internal")]

    llm = FakeLLM(report="# R\n\nFrom docs [1]. From web [2].")
    session = session_for(llm, local=local)
    step = session.start("Compare A and B")
    step = session.resume(step.thread_id, {"approved": True})
    kinds = {r["kind"] for r in step.references}
    assert kinds == {"local", "web"}
    assert "notes.pdf p.3" in step.report
