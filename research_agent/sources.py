from typing import Literal

from pydantic import BaseModel


class Source(BaseModel):
    """One piece of evidence a finding can cite."""

    kind: Literal["web", "local"]
    title: str
    location: str  # URL for web results, "file.pdf p.12" for local chunks
    content: str

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.location}"


class Finding(BaseModel):
    """What one sub-question's research turned up, tied to the sources it used."""

    sub_question: str
    notes: str
    sources: list[Source]


def number_sources(findings: list[Finding]) -> list[Source]:
    """Deduplicate sources across findings and give each a stable position (1-based in the report)."""
    seen: dict[str, Source] = {}
    for finding in findings:
        for source in finding.sources:
            seen.setdefault(source.key, source)
    return list(seen.values())
