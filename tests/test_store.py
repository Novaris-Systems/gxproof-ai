from pathlib import Path

import numpy as np
import pytest

from gxproof.store import ChunkStore


def _unit(v):
    v = np.array(v, dtype=np.float32)
    return v / np.linalg.norm(v)


def test_store_roundtrip_and_cosine_order(tmp_path: Path) -> None:
    store = ChunkStore(tmp_path / "idx.sqlite")
    vecs = np.vstack([_unit([1, 0, 0]), _unit([0, 1, 0]), _unit([1, 1, 0])])
    n = store.add_document(
        "doc-a", "sop", "a.md", "Doc A", "sha", [(0, "h0", "t0"), (1, "h1", "t1"), (2, "h2", "t2")], vecs
    )
    assert n == 3
    assert store.count() == (1, 3)

    hits = store.search(_unit([1, 0.1, 0]), top_k=3)
    assert [h.chunk.chunk_id for h in hits] == ["doc-a#000", "doc-a#002", "doc-a#001"]
    assert hits[0].chunk.heading == "h0" and hits[0].chunk.kind == "sop"
    assert not any(h.boosted for h in hits)

    assert len(store.search(_unit([1, 0, 0]), top_k=3, min_score=0.9)) == 1
    assert store.get_chunk("doc-a#001").text == "t1"
    assert store.get_chunk("missing") is None

    store.set_meta("embedder", "tfidf")
    assert store.get_meta("embedder") == "tfidf"
    store.reset()
    assert store.count() == (0, 0)
    store.close()


def test_record_keys_become_chunk_ids(tmp_path: Path) -> None:
    store = ChunkStore(tmp_path / "idx.sqlite")
    vecs = np.vstack([_unit([1, 0]), _unit([0, 1])])
    store.add_document("past-deviations", "deviation", "records/x.csv", "Register", "sha",
                       [(0, "h", "a"), (1, "h", "b")], vecs, chunk_keys=["DEV-2025-0001", "DEV-2025-0004"])
    assert store.get_chunk("past-deviations#DEV-2025-0004").text == "b"
    with pytest.raises(ValueError, match="duplicate"):
        store.add_document("d2", "deviation", "y.csv", "R", "sha", [(0, "h", "a"), (1, "h", "b")], vecs,
                           chunk_keys=["K", "K"])
    store.close()


def test_kind_filter(tmp_path: Path) -> None:
    store = ChunkStore(tmp_path / "idx.sqlite")
    store.add_document("s", "sop", "s.md", "S", "sha", [(0, "h", "sop text")], np.vstack([_unit([1, 0])]))
    store.add_document("b", "batch_record", "b.md", "B", "sha", [(0, "h", "bmr text")], np.vstack([_unit([1, 0.2])]))
    q = _unit([1, 0])
    assert {h.chunk.kind for h in store.search(q, top_k=5)} == {"sop", "batch_record"}
    assert [h.chunk.kind for h in store.search(q, top_k=5, kinds=["batch_record"])] == ["batch_record"]
    store.close()


def test_identifier_boost_reorders_and_is_recorded(tmp_path: Path) -> None:
    store = ChunkStore(tmp_path / "idx.sqlite")
    vecs = np.vstack([_unit([1, 0]), _unit([1, 0.3])])
    store.add_document("d", "batch_record", "d.md", "BMR Extract — Batch SF-24117", "sha",
                       [(0, "h", "unrelated"), (1, "h", "also unrelated")], vecs)
    store.add_document("e", "sop", "e.md", "Other", "sha", [(0, "h", "x")], np.vstack([_unit([1, 0.01])]))
    q = _unit([1, 0])
    plain = store.search(q, top_k=3)
    boosted = store.search(q, top_k=3, boost_terms=["SF-24117"], boost=0.1)
    assert plain[1].chunk.doc_id == "e"
    assert [h.chunk.doc_id for h in boosted[:2]] == ["d", "d"]  # title match counts
    assert all(h.boosted for h in boosted[:2]) and not boosted[2].boosted
    assert boosted[0].score == pytest.approx(plain[0].score + 0.1, abs=1e-6)
    store.close()


def test_dim_mismatch_raises(tmp_path: Path) -> None:
    store = ChunkStore(tmp_path / "idx.sqlite")
    store.add_document("d", "sop", "d.md", "D", "sha", [(0, "h", "t")], np.ones((1, 4), dtype=np.float32))
    with pytest.raises(ValueError, match="query dim"):
        store.search(np.ones(3, dtype=np.float32))
    store.close()
