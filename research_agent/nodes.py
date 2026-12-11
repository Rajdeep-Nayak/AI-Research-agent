"""Graph nodes. Each factory closes over its dependencies so the graph can be built with fakes in tests."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date

from langgraph.types import Send, interrupt
from pydantic import BaseModel, Field

from research_agent import prompts
from research_agent.citations import (
    evidence_block,
    finalize_citations,
    references_section,
)
from research_agent.config import settings
from research_agent.llm import LLM
from research_agent.sources import Finding, Source, number_sources
from research_agent.state import ResearchState, SubQuestionState
from research_agent.tools import Searcher


class Clarification(BaseModel):
    needed: bool = Field(description="True only if the request is too ambiguous to research well")
    questions: list[str] = Field(default_factory=list, description="At most 3 short questions")


class Plan(BaseModel):
    sub_questions: list[str]


class Notes(BaseModel):
    notes: str = Field(description="Factual notes citing sources as [S1], [S2], ...")


class Review(BaseModel):
    sufficient: bool
    follow_ups: list[str] = Field(default_factory=list)


def _context(state: ResearchState) -> str:
    text = f"Request: {state['question']}"
    if state.get("clarifications"):
        text += f"\nClarifications from the user: {state['clarifications']}"
    return text


def make_clarify(llm: LLM):
    def clarify(state: ResearchState) -> dict:
        if not settings.ask_clarifying_questions:
            return {"clarifying_questions": []}
        result = llm.structured(prompts.CLARIFY, state["question"], Clarification)
        return {"clarifying_questions": result.questions[:3] if result.needed else []}

    return clarify


def await_clarifications(state: ResearchState) -> dict:
    """Pause for the user's answers. Kept apart from `clarify` because a resumed node re-runs from the top."""
    questions = state.get("clarifying_questions") or []
    if not questions:
        return {}
    answers = interrupt({"type": "clarify", "questions": questions})
    return {"clarifications": str(answers).strip()}


def make_plan(llm: LLM):
    def plan(state: ResearchState) -> dict:
        system = prompts.PLAN.format(max_n=settings.max_sub_questions, today=date.today().isoformat())
        result = llm.structured(system, _context(state), Plan)
        return {"plan": result.sub_questions[: settings.max_sub_questions]}

    return plan


def await_plan_approval(state: ResearchState) -> dict:
    """Human-in-the-loop checkpoint: the user approves the plan as is, or sends back an edited list."""
    decision = interrupt({"type": "approve_plan", "plan": state["plan"]})
    if isinstance(decision, dict) and decision.get("plan"):
        edited = [q.strip() for q in decision["plan"] if q and q.strip()]
        return {"plan": edited[: settings.max_sub_questions]}
    return {}


def fan_out(questions: list[str], state: ResearchState) -> list[Send]:
    return [Send("research", {"question": _context(state), "sub_question": q}) for q in questions]


def route_plan(state: ResearchState) -> list[Send]:
    return fan_out(state["plan"], state)


def make_research(llm: LLM, web: Searcher, local: Searcher):
    def research(state: SubQuestionState) -> dict:
        query = state["sub_question"]
        # Hybrid retrieval: your documents and the live web, searched at the same time.
        with ThreadPoolExecutor(max_workers=2) as pool:
            local_hits, web_hits = pool.map(lambda search: search(query), (local, web))
        sources = _dedupe([*local_hits, *web_hits])
        if not sources:
            return {"findings": [Finding(sub_question=query, notes="No sources found.", sources=[])]}
        listing = "\n\n".join(
            f"[S{i}] {s.title} ({s.location})\n{s.content[:1500]}" for i, s in enumerate(sources, start=1)
        )
        user = f"{state['question']}\n\nSub-question: {query}\n\nSources:\n{listing}"
        notes = llm.structured(prompts.RESEARCH, user, Notes).notes
        return {"findings": [Finding(sub_question=query, notes=notes, sources=sources)]}

    return research


def _dedupe(sources: list[Source]) -> list[Source]:
    seen, unique = set(), []
    for s in sources:
        if s.key not in seen:
            seen.add(s.key)
            unique.append(s)
    return unique


def make_review(llm: LLM):
    def review(state: ResearchState) -> dict:
        done = state.get("review_round", 0)
        if done >= settings.max_review_rounds:
            return {"follow_ups": [], "review_round": done}
        researched = [f.sub_question for f in state["findings"]]
        notes = "\n\n".join(f"### {f.sub_question}\n{f.notes}" for f in state["findings"])
        user = f"{_context(state)}\n\nResearched sub-questions:\n- " + "\n- ".join(researched)
        user += f"\n\nNotes:\n{notes}"
        result = llm.structured(prompts.REVIEW.format(max_n=3), user, Review)
        follow_ups = [] if result.sufficient else [q for q in result.follow_ups if q not in researched][:3]
        return {"follow_ups": follow_ups, "review_round": done + 1}

    return review


def route_review(state: ResearchState):
    follow_ups = state.get("follow_ups") or []
    return fan_out(follow_ups, state) if follow_ups else "write"


def make_write(llm: LLM):
    def write(state: ResearchState) -> dict:
        numbered = number_sources(state["findings"])
        user = f"{_context(state)}\n\nEvidence:\n{evidence_block(state['findings'], numbered)}"
        draft = llm.text(prompts.WRITE, user)
        report, cited = finalize_citations(draft, numbered)
        return {
            "report": report + references_section(cited),
            "references": [s.model_dump(exclude={"content"}) for s in cited],
        }

    return write
