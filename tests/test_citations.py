from research_agent.citations import evidence_block, finalize_citations, references_section
from research_agent.sources import Finding, Source, number_sources


def src(n, kind="web"):
    return Source(kind=kind, title=f"T{n}", location=f"https://x.org/{n}", content="c")


def test_invalid_citations_are_removed_and_rest_renumbered():
    numbered = [src(1), src(2), src(3)]
    report, cited = finalize_citations("B [3]. A [1, 3]. Fake [7]. Both [9, 1].", numbered)
    assert report == "B [1]. A [2, 1]. Fake . Both [2]."
    assert [s.location for s in cited] == ["https://x.org/3", "https://x.org/1"]


def test_uncited_sources_are_left_out_of_references():
    _, cited = finalize_citations("Only [2].", [src(1), src(2)])
    assert references_section(cited).count("\n1. ") == 1
    assert "x.org/2" in references_section(cited)


def test_local_marks_map_to_global_numbers_and_shared_sources_dedupe():
    shared = src(1)
    findings = [
        Finding(sub_question="q1", notes="x [S1] y [S2]", sources=[shared, src(2)]),
        Finding(sub_question="q2", notes="z [S1] bad [S5]", sources=[shared]),
    ]
    numbered = number_sources(findings)
    assert len(numbered) == 2
    block = evidence_block(findings, numbered)
    assert "x [1] y [2]" in block
    assert "z [1] bad " in block


def test_no_citations_says_so():
    assert "No sources were cited" in references_section([])
