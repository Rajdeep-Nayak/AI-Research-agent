# AI Research Agent

An intelligent, autonomous AI research assistant built to discover, scrape, analyze, and synthesize web information into detailed, cite-backed research reports.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.25%2B-FF4B4B.svg)](https://streamlit.io/)
[![LangChain](https://img.shields.io/badge/LangChain-Enabled-000000.svg)](https://www.langchain.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## Overview

The **AI Research Agent** automates manual web research. Given any complex research topic or query, the system autonomously:

1. Deconstructs the research objective into search queries.
2. Fetches web search results across multiple search APIs.
3. Scrapes and parses webpage content, filtering irrelevant information.
4. Synthesizes data using Large Language Models (LLMs) with smart text chunking.
5. Outputs a structured, citation-backed report delivered via a Streamlit web interface or FastAPI REST endpoints.

---

## Core Features

- **Automated Web Discovery**: Integrates multi-engine search capabilities (Tavily, Serper, DuckDuckGo) for source gathering.
- **Content Scraping & Parsing**: Cleans, parses, and extracts useful content from web pages while removing noise.
- **Context-Aware Summarization**: Processes long web texts using chunking strategies to avoid token limits.
- **Dual Interface**:
  - **Interactive Streamlit Web UI**: User-friendly search interface with real-time research outputs.
  - **FastAPI Backend**: Production-ready API for programmatic integration.
- **Structured JSON & Markdown Output**: Delivers formatted research reports complete with source references.

---

## Tech Stack

- **Language**: Python 3.10+
- **Backend API**: FastAPI, Uvicorn, Pydantic
- **Frontend UI**: Streamlit
- **Agent Framework**: LangChain / LangGraph/OpenAI
- **Search & Tools**: Tavily API, Serper API, DuckDuckGo Search, BeautifulSoup4, Requests
- **Environment Management**: Python-dotenv

---

## 🏗️ Architecture & Folder Structure

```text
.
├── app/
│   ├── agents/
│   │   ├── planner.py          # Breaks user queries into sub-research goals
│   │   ├── researcher.py       # Queries RAG vectors and live web tools
│   │   ├── reporter.py         # Compiles final research reports
│   │   └── test_planner.py     # Agent unit tests
│   ├── graphs/
│   │   ├── graph.py            # LangGraph multi-agent graph compilation
│   │   └── state.py            # Shared State definitions across agent nodes
│   ├── rag/
│   │   └── ingest.py           # Document chunking & vector store embedding pipeline
│   └── tools/
│       └── retrieve.py         # Local RAG retrieval tool wrapper
├── data/
│   └── uploaded_data.csv       # Dynamic datasets uploaded at runtime
├── docs/                       # Static knowledge base documents
│   ├── 9789352139248_toc.pdf
│   ├── Deep Learning with Python.pdf
│   ├── Introduction to statistical learning.pdf
│   └── sales.csv
├── frontend/
│   └── test_ui.py              # UI test components
├── tools/
│   ├── retrieve.py             # Vector database retriever
│   ├── search.py               # Document & database search utilities
│   └── web_search.py          # Live Internet web search integration
├── utils/
│   └── pdf_generator.py        # Markdown to PDF report builder
├── voice/
│   ├── listener.py             # Speech-to-Text (STT) input processing
│   ├── speaker.py              # Text-to-Speech (TTS) voice synthesis
│   └── __init__.py
├── .gitignore
├── __init__.py
├── main.py                     # Core execution CLI entrypoint
├── packages.txt                # System-level dependencies
├── README.md                   # Project documentation
├── requirements.txt            # Python dependencies
└── streamlit_app.py            # Streamlit Dashboard UI
