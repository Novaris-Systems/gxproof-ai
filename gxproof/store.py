"""SQLite-backed chunk store.

Adapted from aeroproof-ai @ 4e4e560 (aeroproof/store.py); see
docs/decisions/0001-engine-reuse.md. Changes from the original:

* ``documents.kind`` records what a source is (``sop``, ``batch_record``,
  ``deviation``) so callers can restrict a search — M2 needs "similar past
  deviations only" and "this batch's record only".
* ``add_document`` accepts optional ``chunk_keys``. Markdown chunks keep
  the ordinal id (``sf-qa-001-deviation-handling#004``); a CSV record is
  keyed by its own identifier (``past-deviations#DEV-2025-0142``), so a
  citation names the record a QA reviewer would look up, and stays stable
  if rows are reordered.

Every chunk is stored with its source document, heading and a float32
embedding blob, so a retrieved passage can always be traced back to the
exact file and section or record it came from.

Similarity search is cosine over L2-normalised vectors. At this corpus size
a NumPy dot product over all rows is instant; ``search`` is the single seam
where an ANN index can be swapped in later without touching callers.
"""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id      TEXT PRIMARY KEY,
    kind        TEXT NOT NULL,
    source      TEXT NOT NULL,
    title       TEXT NOT NULL,
    sha256      TEXT NOT NULL,
    n_chunks    INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id    TEXT PRIMARY KEY,
    doc_id      TEXT NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
    ordinal     INTEGER NOT NULL,
    heading     TEXT NOT NULL,
    text        TEXT NOT NULL,
    embedding   BLOB NOT NULL,
    dim         INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
"""


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    kind: str
    source: str
    title: str
    ordinal: int
    heading: str
    text: str


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float
    boosted: bool = False  # True if an identifier boost was added to the cosine score


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


_SELECT = """SELECT c.chunk_id, c.doc_id, d.kind, d.source, d.title, c.ordinal, c.heading, c.text"""


class ChunkStore:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self._conn = sqlite3.connect(str(db_path))
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)

    # ---- lifecycle -------------------------------------------------------
    def close(self) -> None:
        self._conn.close()

    def reset(self) -> None:
        self._conn.executescript("DELETE FROM chunks; DELETE FROM documents; DELETE FROM meta;")
        self._conn.commit()

    # ---- metadata --------------------------------------------------------
    def set_meta(self, key: str, value: str) -> None:
        self._conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", (key, value))
        self._conn.commit()

    def get_meta(self, key: str) -> str | None:
        row = self._conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    # ---- writes ----------------------------------------------------------
    def add_document(
        self,
        doc_id: str,
        kind: str,
        source: str,
        title: str,
        content_sha: str,
        chunks: Iterable[tuple[int, str, str]],
        embeddings: np.ndarray,
        chunk_keys: Sequence[str] | None = None,
    ) -> int:
        """Insert a document and its chunks. ``chunks`` yields (ordinal, heading, text).

        ``chunk_keys``, if given, replaces the zero-padded ordinal in each chunk id.
        """
        chunk_list = list(chunks)
        if len(chunk_list) != embeddings.shape[0]:
            raise ValueError("chunk/embedding count mismatch")
        if chunk_keys is not None:
            if len(chunk_keys) != len(chunk_list):
                raise ValueError("chunk/key count mismatch")
            if len(set(chunk_keys)) != len(chunk_keys):
                raise ValueError(f"duplicate chunk keys in {doc_id}")
        dim = int(embeddings.shape[1])
        self._conn.execute(
            "INSERT OR REPLACE INTO documents(doc_id, kind, source, title, sha256, n_chunks) VALUES (?,?,?,?,?,?)",
            (doc_id, kind, source, title, content_sha, len(chunk_list)),
        )
        self._conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
        rows = [
            (
                f"{doc_id}#{chunk_keys[i] if chunk_keys is not None else f'{ordinal:03d}'}",
                doc_id,
                ordinal,
                heading,
                text,
                embeddings[i].astype(np.float32).tobytes(),
                dim,
            )
            for i, (ordinal, heading, text) in enumerate(chunk_list)
        ]
        self._conn.executemany(
            "INSERT INTO chunks(chunk_id, doc_id, ordinal, heading, text, embedding, dim) VALUES (?,?,?,?,?,?,?)",
            rows,
        )
        self._conn.commit()
        return len(rows)

    # ---- reads -----------------------------------------------------------
    def count(self) -> tuple[int, int]:
        docs = self._conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        chunks = self._conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        return int(docs), int(chunks)

    def list_documents(self) -> list[tuple[str, str, str, str, int]]:
        """(doc_id, kind, source, title, n_chunks) for every indexed document."""
        return [
            (r[0], r[1], r[2], r[3], int(r[4]))
            for r in self._conn.execute(
                "SELECT doc_id, kind, source, title, n_chunks FROM documents ORDER BY kind, doc_id"
            ).fetchall()
        ]

    def get_chunk(self, chunk_id: str) -> Chunk | None:
        row = self._conn.execute(
            f"{_SELECT} FROM chunks c JOIN documents d ON d.doc_id = c.doc_id WHERE c.chunk_id = ?",
            (chunk_id,),
        ).fetchone()
        return Chunk(*row) if row else None

    def _all_vectors(self, kinds: Sequence[str] | None = None) -> tuple[list[Chunk], np.ndarray]:
        sql = f"{_SELECT}, c.embedding, c.dim FROM chunks c JOIN documents d ON d.doc_id = c.doc_id"
        params: tuple = ()
        if kinds:
            sql += f" WHERE d.kind IN ({','.join('?' for _ in kinds)})"
            params = tuple(kinds)
        sql += " ORDER BY c.doc_id, c.ordinal"
        rows = self._conn.execute(sql, params).fetchall()
        if not rows:
            return [], np.zeros((0, 0), dtype=np.float32)
        chunks = [Chunk(*r[:8]) for r in rows]
        dim = int(rows[0][9])
        matrix = np.vstack([np.frombuffer(r[8], dtype=np.float32).reshape(1, dim) for r in rows])
        return chunks, matrix

    def search(
        self,
        query_vec: np.ndarray,
        top_k: int = 5,
        min_score: float = 0.0,
        kinds: Sequence[str] | None = None,
        boost_terms: Sequence[str] = (),
        boost: float = 0.0,
    ) -> list[Hit]:
        """Cosine similarity search. Vectors are stored normalised, so dot == cosine.

        If ``boost_terms`` and ``boost`` are given, ``boost`` is added to the score
        of every chunk whose title, heading or text contains one of the terms
        (case-insensitive). Hits record whether they were boosted.
        """
        chunks, matrix = self._all_vectors(kinds)
        if not chunks:
            return []
        q = query_vec.astype(np.float32).reshape(-1)
        if q.shape[0] != matrix.shape[1]:
            raise ValueError(
                f"query dim {q.shape[0]} != index dim {matrix.shape[1]}; re-run ingest with the same embedder"
            )
        scores = matrix @ q
        boosted = np.zeros(len(chunks), dtype=bool)
        if boost and boost_terms:
            terms = [t.lower() for t in boost_terms]
            boosted = np.array(
                [any(t in f"{c.title}\n{c.heading}\n{c.text}".lower() for t in terms) for c in chunks], dtype=bool
            )
            scores = scores + boost * boosted
        # stable sort so equal scores keep index order (deterministic output)
        order = np.argsort(-scores, kind="stable")[:top_k]
        return [Hit(chunks[i], float(scores[i]), bool(boosted[i])) for i in order if float(scores[i]) >= min_score]
