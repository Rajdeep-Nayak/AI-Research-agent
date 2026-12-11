import operator
from typing import Annotated, TypedDict

from research_agent.sources import Finding


class ResearchState(TypedDict, total=False):
    question: str
    clarifying_questions: list[str]
    clarifications: str
    plan: list[str]
    follow_ups: list[str]
    findings: Annotated[list[Finding], operator.add]
    review_round: int
    report: str
    references: list[dict]


class SubQuestionState(TypedDict):
    """What one parallel researcher receives."""

    question: str
    sub_question: str
