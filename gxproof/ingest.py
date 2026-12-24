"""Ingest the controlled knowledge base into the SQLite index.

Adapted from aeroproof-ai @ 4e4e560 (aeroproof/ingest.py); see
docs/decisions/0001-engine-reuse.md. Changes: several source kinds instead
of one policy folder — markdown SOPs, markdown batch-record extracts, and
CSV record sets indexed one row per chunk (``records.py``).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .chunking import chunk_markdown
from .config import Settings, get_settings
from .embeddings import build_embedder
from .glossary import expand
from .records import RECORD_SETS, load_rows, record_chunks, values_text
from .store import ChunkStore, sha256_text

# (subdirectory of data_dir, kind) for markdown sources
MARKDOWN_SOURCES: tuple[tuple[str, str], ...] = (
    ("sops", "sop"),
    ("batch_records", "batch_record"),
)


@dataclass(frozen=True)
class IngestReport:
    documents: int
    chunks: int
    by_kind: dict[str, int]
    embedder: str
    db_path: Path


@dataclass(frozen=True)
class _Doc:
    doc_id: str
    kind: str
    source: str
    title: str
    sha: str
    triples: list[tuple[int, str, str]]
    keys: list[str] | None
    embed_bodies: list[str] | None = None  # if set, embedded instead of the stored chunk text


def _title_of(markdown: str, fallback: str) -> str:
    for line in markdown.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def _doc_id(path: Path) -> str:
    return re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")


def embedder_path(settings: Settings) -> Path:
    return settings.db_path.with_suffix(f".{settings.embedder}.embedder")


def embed_text(title: str, heading: str, body: str, heading_weight: int = 1) -> str:
    # Prepend title + heading so section context ("Compression › In-process
    # checks") contributes to the vector even when the body is terse, then add
    # glossary expansions. ``heading_weight`` repeats the heading — a simple form
    # of field weighting. Stored/cited text is untouched.
    head = " ".join([f"{heading}."] * max(1, heading_weight))
    return expand(f"{title}. {head}\n{body}")


def collect_documents(settings: Settings) -> list[_Doc]:
    data_dir = settings.data_dir
    docs: list[_Doc] = []
    for subdir, kind in MARKDOWN_SOURCES:
        for path in sorted(p for p in (data_dir / subdir).rglob("*.md") if p.is_file()):
            text = path.read_text(encoding="utf-8")
            triples = chunk_markdown(text, settings.chunk_chars, settings.chunk_overlap)
            if triples:
                docs.append(
                    _Doc(_doc_id(path), kind, path.relative_to(data_dir).as_posix(), _title_of(text, path.stem),
                         sha256_text(text), triples, None)
                )
    for rs in RECORD_SETS:
        path = data_dir / rs.relpath
        if not path.exists():
            continue
        rows = load_rows(path, rs.fields)
        triples, keys = record_chunks(rs, rows)
        bodies = [values_text(rs, r) for r in rows] if settings.record_embed == "values" else None
        if triples:
            docs.append(
                _Doc(rs.doc_id, rs.kind, rs.relpath, rs.title, sha256_text(path.read_text(encoding="utf-8")),
                     triples, keys, bodies)
            )
    if not docs:
        raise FileNotFoundError(f"No sources found under {data_dir}")
    return docs


def ingest(settings: Settings | None = None, reset: bool = True) -> IngestReport:
    settings = settings or get_settings()
    docs = collect_documents(settings)

    if settings.record_embed not in ("full", "values"):
        raise ValueError("GXPROOF_RECORD_EMBED must be 'full' or 'values'")

    def texts(d: _Doc) -> list[str]:
        bodies = d.embed_bodies or [t for _, _, t in d.triples]
        return [embed_text(d.title, h, b, settings.heading_weight) for (_, h, _), b in zip(d.triples, bodies)]

    embedder = build_embedder(settings.embedder, settings.voyage_model)
    embedder.fit([t for d in docs for t in texts(d)])

    store = ChunkStore(settings.db_path)
    if reset:
        store.reset()
    by_kind: dict[str, int] = {}
    for d in docs:
        vectors = embedder.embed(texts(d))
        n = store.add_document(
            doc_id=d.doc_id,
            kind=d.kind,
            source=d.source,
            title=d.title,
            content_sha=d.sha,
            chunks=d.triples,
            embeddings=vectors,
            chunk_keys=d.keys,
        )
        by_kind[d.kind] = by_kind.get(d.kind, 0) + n
    embedder.save(embedder_path(settings))
    store.set_meta("embedder", settings.embedder)
    store.set_meta("chunking", json.dumps({"chars": settings.chunk_chars, "overlap": settings.chunk_overlap}))
    store.set_meta("indexing", json.dumps({"heading_weight": settings.heading_weight, "record_embed": settings.record_embed}))
    n_docs, n_chunks = store.count()
    store.close()
    return IngestReport(n_docs, n_chunks, by_kind, settings.embedder, settings.db_path)
