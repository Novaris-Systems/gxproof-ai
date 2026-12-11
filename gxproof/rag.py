"""Retrieval-augmented answer with a full trace record.

Adapted from aeroproof-ai @ 4e4e560 (aeroproof/rag.py); see
docs/decisions/0001-engine-reuse.md. Changes: source kind and record id on
every reference, optional ``kinds`` filter, citations to labels that were
never retrieved are reported (``invalid_citations``), banner in the trace.

Every call produces an ``AnswerTrace`` — the question, the exact chunks
retrieved (ids, scores, sources), the model used and the answer. Traces are
what the M3 evaluation harness will score and what the M2 approval gate
will attach to a draft, so they are first-class from M1.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from .config import BANNER, Settings, get_settings
from .llm import build_llm
from .retrieve import Retriever

_CITATION = re.compile(r"\[S(\d+)\]")


@dataclass(frozen=True)
class RetrievedRef:
    label: str
    chunk_id: str
    kind: str
    source: str
    title: str
    heading: str
    score: float


@dataclass
class AnswerTrace:
    question: str
    answer: str
    model: str
    embedder: str
    retrieved: list[RetrievedRef]
    citations_used: list[str]
    uncited_labels: list[str]
    invalid_citations: list[str]
    banner: str = BANNER
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False)


def ask(
    question: str,
    settings: Settings | None = None,
    top_k: int | None = None,
    kinds: Sequence[str] | None = None,
) -> AnswerTrace:
    settings = settings or get_settings()
    retriever = Retriever(settings)
    try:
        hits = retriever.search(question, top_k=top_k, kinds=kinds)
    finally:
        retriever.close()

    llm = build_llm(settings.llm, settings.anthropic_model, settings.max_tokens)
    response = llm.answer(question, hits)

    refs = [
        RetrievedRef(
            label=f"S{i}",
            chunk_id=h.chunk.chunk_id,
            kind=h.chunk.kind,
            source=h.chunk.source,
            title=h.chunk.title,
            heading=h.chunk.heading,
            score=round(h.score, 4),
        )
        for i, h in enumerate(hits, start=1)
    ]
    valid = {r.label for r in refs}
    cited = sorted({f"S{m}" for m in _CITATION.findall(response.text)}, key=lambda s: int(s[1:]))
    return AnswerTrace(
        question=question,
        answer=response.text,
        model=response.model,
        embedder=settings.embedder,
        retrieved=refs,
        citations_used=[c for c in cited if c in valid],
        uncited_labels=[r.label for r in refs if r.label not in cited],
        invalid_citations=[c for c in cited if c not in valid],
    )


def save_trace(trace: AnswerTrace, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    stamp = trace.timestamp.replace(":", "").replace("+00:00", "Z")
    path = directory / f"trace-{stamp}.json"
    path.write_text(trace.to_json(), encoding="utf-8")
    return path
