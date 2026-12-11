"""
    clarify → await_clarifications → plan → await_plan_approval
        → research × N (parallel) → review ─┬─ follow-ups → research × M → review …
                                           └─ enough → write → END
"""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from research_agent.llm import LLM
from research_agent.nodes import (
    await_clarifications,
    await_plan_approval,
    make_clarify,
    make_plan,
    make_research,
    make_review,
    make_write,
    route_plan,
    route_review,
)
from research_agent.state import ResearchState
from research_agent.tools import Searcher


def build_graph(
    llm: LLM | None = None,
    web: Searcher | None = None,
    local: Searcher | None = None,
    checkpointer=None,
):
    if llm is None:
        from research_agent.llm import OpenAILLM

        llm = OpenAILLM()
    if web is None:
        from research_agent.tools.web import web_search as web
    if local is None:
        from research_agent.tools.local import local_search as local

    g = StateGraph(ResearchState)
    g.add_node("clarify", make_clarify(llm))
    g.add_node("await_clarifications", await_clarifications)
    g.add_node("plan", make_plan(llm))
    g.add_node("await_plan_approval", await_plan_approval)
    g.add_node("research", make_research(llm, web, local))
    g.add_node("review", make_review(llm))
    g.add_node("write", make_write(llm))

    g.add_edge(START, "clarify")
    g.add_edge("clarify", "await_clarifications")
    g.add_edge("await_clarifications", "plan")
    g.add_edge("plan", "await_plan_approval")
    g.add_conditional_edges("await_plan_approval", route_plan, ["research"])
    g.add_edge("research", "review")
    g.add_conditional_edges("review", route_review, ["research", "write"])
    g.add_edge("write", END)

    # Checkpointing is what makes the human pauses work: state survives between requests.
    return g.compile(checkpointer=checkpointer or InMemorySaver())
