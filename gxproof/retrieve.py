"""Query the index and return traceable hits.

Adapted from aeroproof-ai @ 4e4e560 (aeroproof/retrieve.py); see
docs/decisions/0001-engine-reuse.md. Change: optional ``kinds`` filter
(``sop``, ``batch_record``, ``deviation``).
"""

from __future__ import annotations

import re
from typing import Sequence

from .config import Settings, get_settings
from .embeddings import load_embedder
from .glossary import expand
from .ingest import embedder_path
from .store import ChunkStore, Hit

KINDS = ("sop", "batch_record", "deviation")

# Record identifiers a QA user types: batch, deviation, CAPA, change control, SOP number.
# Equipment and product codes are deliberately excluded — they occur in hundreds of
# records and would act as a blunt filter rather than pointing at one record.
_IDENTIFIER = re.compile(
    r"(?<![A-Za-z0-9-])(SF-\d{5}|DEV-\d{4}-\d{4}|CAPA-\d{4}-\d{4}|CC-\d{4}-\d{3}|SF-(?:QA|PR|EN|KB)-\d{3})(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def identifiers_in(text: str) -> list[str]:
    return list(dict.fromkeys(m.upper() for m in _IDENTIFIER.findall(text)))


class Retriever:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        if not self.settings.db_path.exists():
            raise FileNotFoundError(
                f"Index not found at {self.settings.db_path}. Run: python -m gxproof ingest"
            )
        self.store = ChunkStore(self.settings.db_path)
        indexed_with = self.store.get_meta("embedder")
        if indexed_with and indexed_with != self.settings.embedder:
            raise RuntimeError(
                f"Index was built with embedder '{indexed_with}' but GXPROOF_EMBEDDER='{self.settings.embedder}'. "
                "Re-run ingest or change the setting."
            )
        self.embedder = load_embedder(self.settings.embedder, embedder_path(self.settings))

    def search(
        self,
        query: str,
        top_k: int | None = None,
        min_score: float | None = None,
        kinds: Sequence[str] | None = None,
    ) -> list[Hit]:
        if kinds:
            unknown = set(kinds) - set(KINDS)
            if unknown:
                raise ValueError(f"Unknown source kind(s) {sorted(unknown)}; use {', '.join(KINDS)}")
        vec = self.embedder.embed([expand(query)])[0]
        return self.store.search(
            vec,
            top_k=top_k or self.settings.top_k,
            min_score=self.settings.min_score if min_score is None else min_score,
            kinds=kinds,
            boost_terms=identifiers_in(query),
            boost=self.settings.id_boost,
        )

    def close(self) -> None:
        self.store.close()
