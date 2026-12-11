import logging
import os
from functools import lru_cache

from research_agent.config import settings
from research_agent.sources import Source

log = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _store():
    from langchain_chroma import Chroma
    from langchain_openai import OpenAIEmbeddings

    return Chroma(
        persist_directory=settings.chroma_dir,
        embedding_function=OpenAIEmbeddings(model=settings.embedding_model),
    )


def local_search(query: str) -> list[Source]:
    """Search your own documents (ingested with `python -m research_agent.ingest`)."""
    if not os.path.isdir(settings.chroma_dir):
        return []
    docs = _store().similarity_search(query, k=settings.local_results_per_query)
    sources = []
    for doc in docs:
        name = os.path.basename(doc.metadata.get("source", "document"))
        page = doc.metadata.get("page")
        location = f"{name} p.{page + 1}" if isinstance(page, int) else name
        sources.append(Source(kind="local", title=name, location=location, content=doc.page_content))
    return sources
