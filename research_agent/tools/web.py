import logging

from research_agent.config import settings
from research_agent.sources import Source

log = logging.getLogger(__name__)


def web_search(query: str) -> list[Source]:
    """Live web search through DuckDuckGo (no API key needed). Failures return no sources."""
    from ddgs import DDGS

    try:
        hits = DDGS().text(query, max_results=settings.web_results_per_query)
    except Exception as exc:  # network errors, rate limits
        log.warning("web search failed for %r: %s", query, exc)
        return []
    return [
        Source(kind="web", title=h.get("title", ""), location=h["href"], content=h.get("body", ""))
        for h in hits
        if h.get("href")
    ]
