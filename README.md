# AI Research Agent

[![CI](https://github.com/Rajdeep-Nayak/AI-Research-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Rajdeep-Nayak/AI-Research-agent/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![LangGraph](https://img.shields.io/badge/LangGraph-1.x-1C3C3C)

A deep-research agent built with **LangGraph**. You ask a question; it asks what it needs to know,
shows you a research plan to approve or edit, researches every sub-question **in parallel** across
**your own documents and the live web**, has a **reviewer** look for gaps and send out follow-up research,
then writes a Markdown report in which **every citation is checked against a real source**.

## How it works

```mermaid
graph TD
    Q([Question]) --> C[clarify]
    C --> HC{{"⏸ answer clarifying questions"}}
    HC --> P[plan]
    P --> HP{{"⏸ approve or edit plan"}}
    HP -->|"Send × N"| R1[research: sub-question 1]
    HP --> R2[research: sub-question 2]
    HP --> R3[research: sub-question N]
    R1 & R2 & R3 --> V[review]
    V -->|"gaps: Send × follow-ups"| R4[research: follow-up]
    R4 --> V
    V -->|enough| W[write + verify citations]
    W --> E([Report with references])
```

| Stage | What happens |
|---|---|
| **Clarify** | The model decides whether the request is ambiguous (audience, time frame, region, depth) and asks at most 3 questions. Specific requests skip this. |
| **Plan** | The request becomes up to 5 non-overlapping, searchable sub-questions, with today's date in mind for anything recent. |
| **Human approval** | The run pauses with LangGraph `interrupt()`. Nothing is searched until you approve the plan or send back an edited one. |
| **Parallel hybrid research** | One researcher per sub-question, fanned out with LangGraph's `Send` API. Each searches the local Chroma index and the web at the same time, deduplicates the hits, and writes notes that cite its sources as `[S1]`, `[S2]`. |
| **Review loop** | A reviewer reads all notes against the plan and either approves them or dispatches up to 3 new follow-up sub-questions (repeats are filtered out). The number of rounds is capped. |
| **Write and verify** | Notes are renumbered into one global source list and the report is written from them. Then, in code rather than by the model, citations to sources that don't exist are removed, the rest are renumbered by first use, and only the sources actually cited go into the references. |

### Design decisions

- **Pauses are their own nodes.** A resumed LangGraph node re-runs from its first line, so each `interrupt()` lives in a node with no model call before it. Resuming never repeats (or re-bills) the step before the pause. A test checks this.
- **Citations are enforced in code.** The model is told to cite only listed sources, and `citations.py` guarantees it: a made-up `[7]` is dropped, never shown as if it were real.
- **The model sits behind a two-method interface** (`structured`, `text`). The whole graph, including pauses, parallel branches and the review loop, is tested offline with a scripted fake, so CI needs no API key.
- **State is checkpointed** (in-memory by default; swap in LangGraph's Postgres or SQLite checkpointer for persistence). That's what lets the API and UI pause across requests.

## Quick start

```bash
git clone https://github.com/Rajdeep-Nayak/AI-Research-agent && cd AI-Research-agent
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # add your OPENAI_API_KEY

# optional: index your own PDFs / Markdown / text files placed in docs/
python -m research_agent.ingest

python -m research_agent "How are Indian banks using generative AI in 2026?"   # terminal
streamlit run streamlit_app.py                                                  # web UI
uvicorn api.main:app --reload                                                   # REST API
```

### REST API

```bash
# start: returns clarifying questions or the plan to approve
curl -X POST localhost:8000/research -H 'content-type: application/json' \
     -d '{"question": "Compare vector databases for RAG in production"}'

# answer clarifying questions with text, or approve / edit the plan
curl -X POST localhost:8000/research/<thread_id>/resume -H 'content-type: application/json' \
     -d '{"answer": {"approved": true}}'
#    -d '{"answer": {"plan": ["Which ones scale past 100M vectors?", "What do they cost?"]}}'

curl localhost:8000/research/<thread_id>     # status, report and references
```

## Configuration

Set through environment variables (or `.env`) with the `RA_` prefix: `RA_CHAT_MODEL` (default `gpt-4o-mini`),
`RA_EMBEDDING_MODEL`, `RA_MAX_SUB_QUESTIONS` (5), `RA_MAX_REVIEW_ROUNDS` (2), `RA_WEB_RESULTS_PER_QUERY` (5),
`RA_LOCAL_RESULTS_PER_QUERY` (4), `RA_ASK_CLARIFYING_QUESTIONS` (true).

Web search uses DuckDuckGo through `ddgs`, so it needs no key. Any LangChain chat model with structured
output can replace OpenAI by implementing the two methods in `research_agent/llm.py`.

## Project layout

```
research_agent/
  graph.py        the LangGraph state machine
  nodes.py        clarify, plan, human pauses, research, review, write
  citations.py    citation renumbering and verification
  session.py      start / resume / status across pauses (shared by CLI, API, UI)
  tools/          web search (ddgs) and local search (Chroma)
  ingest.py       index docs/ into Chroma
api/main.py       FastAPI service
streamlit_app.py  web UI
tests/            offline tests for the graph, citations and API
```

## Tests

```bash
pytest -q      # 16 tests, no API key or network needed
ruff check .
```

They cover the plan-approval pause (nothing is searched before approval), plan editing, clarifying answers
reaching the planner without re-running the clarify step, follow-up research from the reviewer, the round
cap, hybrid local and web citations, runs where nothing is found, removal of made-up citations, and the
API flow.

## Roadmap

- An evaluation set of research questions scored for citation precision and coverage
- Fetching full pages for the top web hits instead of search snippets
- Persistent Postgres checkpointer and streaming progress events in the API

## License

MIT
