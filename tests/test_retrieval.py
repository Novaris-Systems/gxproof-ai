"""End-to-end retrieval tests over the real synthetic corpus.

No network, no API keys (tfidf embedder, extractive LLM). The sample-question
assertions encode the M1 result as published in evals/results/: all ten pass
when searched within their source type; nine pass when all sources are
searched together, Q10 being the known failure. If retrieval changes, these
tests say so — and the published results must be regenerated.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from gxproof.config import REPO_ROOT, Settings
from gxproof.ingest import ingest
from gxproof.llm import NOT_COVERED
from gxproof.rag import ask, save_trace
from gxproof.retrieve import Retriever
from gxproof.sample_check import run_check

HOLDOUT = REPO_ROOT / "evals" / "m1_holdout_questions.json"


@pytest.fixture(scope="module")
def settings(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    db = tmp_path_factory.mktemp("index") / "index.sqlite"
    s = Settings(data_dir=REPO_ROOT / "data", db_path=db, embedder="tfidf", llm="none", top_k=5, min_score=0.0,
                 heading_weight=2, id_boost=0.1, record_embed="full")
    report = ingest(s)
    assert report.documents == 17  # 12 SOPs + about, 3 BMR extracts, 1 deviation register
    assert report.by_kind["deviation"] == 200
    assert report.by_kind["batch_record"] > 20 and report.by_kind["sop"] > 100
    return s


def test_sample_questions_m1_gate(settings: Settings) -> None:
    rep = run_check(settings)
    assert len(rep.cases) == 10
    assert rep.passed_typed == 10, [(c.id, c.rank_typed) for c in rep.cases]
    assert rep.passed == 9, [(c.id, c.rank) for c in rep.cases]
    assert [c.id for c in rep.cases if not c.passed] == ["Q10"]


def test_holdout_questions(settings: Settings) -> None:
    rep = run_check(settings, HOLDOUT)
    assert rep.passed_typed == 12
    assert sorted(c.id for c in rep.cases if not c.passed) == ["H03", "H10"]


def test_kind_filter_returns_only_that_kind(settings: Settings) -> None:
    r = Retriever(settings)
    try:
        hits = r.search("hardness below limit after turret speed change", kinds=["deviation"])
        assert hits and {h.chunk.kind for h in hits} == {"deviation"}
        assert all(h.chunk.chunk_id.startswith("past-deviations#DEV-") for h in hits)
        with pytest.raises(ValueError, match="Unknown source kind"):
            r.search("x", kinds=["equipment_log"])
    finally:
        r.close()


def test_batch_number_in_query_prefers_that_batch(settings: Settings) -> None:
    r = Retriever(settings)
    try:
        hits = r.search("What turret speed was batch SF-24093 run at?", top_k=3)
    finally:
        r.close()
    assert hits[0].chunk.doc_id == "bmr-sf-24093-paracetamol-500" and hits[0].boosted


def test_ask_trace_cites_every_extractive_passage(settings: Settings, tmp_path: Path) -> None:
    trace = ask("Who decides batch disposition?", settings, top_k=3)
    assert trace.model == "extractive"
    assert len(trace.retrieved) == 3
    assert trace.citations_used == ["S1", "S2", "S3"]
    assert trace.uncited_labels == [] and trace.invalid_citations == []
    assert "not for GMP use" in trace.banner
    assert trace.retrieved[0].chunk_id == "sf-qa-005-batch-record-review-and-release#003"
    path = save_trace(trace, tmp_path)
    assert path.exists() and path.suffix == ".json"


def test_no_hits_returns_not_covered(settings: Settings) -> None:
    trace = ask("quantum chromodynamics lattice spacing", replace(settings, min_score=0.99))
    assert trace.answer == NOT_COVERED
    assert trace.retrieved == []


def test_embedder_mismatch_is_detected(settings: Settings) -> None:
    with pytest.raises(RuntimeError, match="built with embedder"):
        Retriever(replace(settings, embedder="voyage"))
