from research_agent.nodes import Clarification, Notes, Plan, Review
from research_agent.sources import Source


class FakeLLM:
    """Scripted model: answers by schema, and records every call for assertions."""

    def __init__(self, *, clarify=None, plan=None, reviews=None, report=None):
        self.clarify = clarify or Clarification(needed=False)
        self.plan = plan or Plan(sub_questions=["What is A?", "What is B?"])
        self.reviews = list(reviews or [Review(sufficient=True)])
        self.report = report or "# Report\n\nA is real [1]. B is real [2]. Made up [99].\n\n## Limitations\nNone."
        self.calls: list[tuple[str, str]] = []

    def structured(self, system, user, schema):
        self.calls.append((schema.__name__, user))
        if schema is Clarification:
            return self.clarify
        if schema is Plan:
            return self.plan
        if schema is Review:
            return self.reviews.pop(0) if self.reviews else Review(sufficient=True)
        if schema is Notes:
            sub = user.split("Sub-question: ")[1].split("\n")[0]
            return Notes(notes=f"Answer to {sub} [S1].")
        raise AssertionError(f"unexpected schema {schema}")

    def text(self, system, user):
        self.calls.append(("text", user))
        return self.report


def fake_web(query: str) -> list[Source]:
    return [Source(kind="web", title=f"Web on {query}", location=f"https://example.com/{abs(hash(query))}",
                   content=f"Facts about {query}.")]


def fake_local(query: str) -> list[Source]:
    return []
