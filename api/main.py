"""REST API for the research agent.

    uvicorn api.main:app --reload

POST /research               start a run, returns the first pause (clarifying questions or the plan)
POST /research/{id}/resume   answer the pause: text for clarifications, {"approved": true} or {"plan": [...]}
GET  /research/{id}          current status, and the report once finished
"""

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from research_agent.session import ResearchSession, Step

load_dotenv()
app = FastAPI(title="AI Research Agent")
_session: ResearchSession | None = None


def session() -> ResearchSession:
    global _session
    if _session is None:
        from research_agent.graph import build_graph

        _session = ResearchSession(build_graph())
    return _session


class StartRequest(BaseModel):
    question: str


class ResumeRequest(BaseModel):
    answer: str | dict


class StepResponse(BaseModel):
    thread_id: str
    status: str
    pending: dict | None = None
    plan: list[str] = []
    report: str | None = None
    references: list[dict] = []


def _response(step: Step) -> StepResponse:
    status = "waiting_for_user" if step.pending else ("done" if step.report else "running")
    return StepResponse(status=status, **step.__dict__)


@app.post("/research", response_model=StepResponse)
def start(req: StartRequest) -> StepResponse:
    if not req.question.strip():
        raise HTTPException(422, "question must not be empty")
    return _response(session().start(req.question))


@app.post("/research/{thread_id}/resume", response_model=StepResponse)
def resume(thread_id: str, req: ResumeRequest) -> StepResponse:
    if session().status(thread_id).pending is None:
        raise HTTPException(409, "this run is not waiting for input")
    return _response(session().resume(thread_id, req.answer))


@app.get("/research/{thread_id}", response_model=StepResponse)
def status(thread_id: str) -> StepResponse:
    step = session().status(thread_id)
    if not step.pending and not step.report and not step.plan:
        raise HTTPException(404, "unknown run")
    return _response(step)


@app.get("/health")
def health() -> dict:
    return {"ok": True}
