"""Drive one research run across human pauses. Shared by the CLI, the API and the Streamlit app."""

import uuid
from dataclasses import dataclass, field

from langgraph.types import Command


@dataclass
class Step:
    """Where a run stands: waiting on the user (`pending`) or finished (`report`)."""

    thread_id: str
    pending: dict | None = None
    report: str | None = None
    references: list[dict] = field(default_factory=list)
    plan: list[str] = field(default_factory=list)


class ResearchSession:
    def __init__(self, graph):
        self.graph = graph

    def _config(self, thread_id: str) -> dict:
        return {"configurable": {"thread_id": thread_id}, "recursion_limit": 50}

    def start(self, question: str, thread_id: str | None = None) -> Step:
        thread_id = thread_id or uuid.uuid4().hex
        self.graph.invoke({"question": question, "findings": []}, self._config(thread_id))
        return self.status(thread_id)

    def resume(self, thread_id: str, answer) -> Step:
        self.graph.invoke(Command(resume=answer), self._config(thread_id))
        return self.status(thread_id)

    def status(self, thread_id: str) -> Step:
        snapshot = self.graph.get_state(self._config(thread_id))
        values = snapshot.values or {}
        pending = None
        for task in snapshot.tasks:
            if task.interrupts:
                pending = task.interrupts[0].value
                break
        return Step(
            thread_id=thread_id,
            pending=pending,
            report=values.get("report"),
            references=values.get("references", []),
            plan=values.get("plan", []),
        )
