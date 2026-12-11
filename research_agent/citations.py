"""Make the report's citations trustworthy: every [n] must point at a real source."""

import re

from research_agent.sources import Finding, Source

_CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
_LOCAL = re.compile(r"\[S(\d+)\]")


def evidence_block(findings: list[Finding], numbered: list[Source]) -> str:
    """Render findings for the writer, rewriting each finding's local [S#] marks to global [n]."""
    index = {source.key: i + 1 for i, source in enumerate(numbered)}
    parts = []
    for finding in findings:
        def to_global(match: re.Match, finding: Finding = finding) -> str:
            local = int(match.group(1))
            if 1 <= local <= len(finding.sources):
                return f"[{index[finding.sources[local - 1].key]}]"
            return ""

        notes = _LOCAL.sub(to_global, finding.notes)
        parts.append(f"### {finding.sub_question}\n{notes}")
    catalogue = "\n".join(f"[{i + 1}] {s.title} ({s.location})" for i, s in enumerate(numbered))
    return "\n\n".join(parts) + "\n\n### Source list\n" + catalogue


def finalize_citations(report: str, numbered: list[Source]) -> tuple[str, list[Source]]:
    """Drop citations to sources that don't exist, renumber the rest by first use,
    and return only the sources the report actually cites."""
    order: list[int] = []

    def renumber(match: re.Match) -> str:
        kept = []
        for raw in match.group(1).split(","):
            n = int(raw)
            if not 1 <= n <= len(numbered):
                continue  # a made-up citation: remove it rather than mislead
            if n not in order:
                order.append(n)
            new = order.index(n) + 1
            if new not in kept:
                kept.append(new)
        return "[" + ", ".join(map(str, kept)) + "]" if kept else ""

    cleaned = _CITATION.sub(renumber, report)
    return cleaned, [numbered[n - 1] for n in order]


def references_section(cited: list[Source]) -> str:
    if not cited:
        return "\n\n## References\n\nNo sources were cited."
    lines = []
    for i, s in enumerate(cited, start=1):
        where = f"<{s.location}>" if s.kind == "web" else s.location
        lines.append(f"{i}. {s.title or s.location}, {where}")
    return "\n\n## References\n\n" + "\n".join(lines)
