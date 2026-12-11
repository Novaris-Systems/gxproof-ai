"""Tabular record sets that are indexed one row per chunk.

New in GxProof (AeroProof indexed markdown only). A QA reviewer cites a
past deviation by its number, not by "chunk 7 of a CSV", so each row
becomes one chunk whose id is the record's own key
(``past-deviations#DEV-2025-0142``). The text that is stored and cited is a
fixed rendering of the row's fields — nothing is summarised or reworded —
so the citation can be checked against the CSV line by eye.

Equipment logs and training records are deliberately *not* indexed: they
are structured lookups for the M2 workflow ("was operator X trained on the
current revision of SOP Y on date Z?"), which a similarity search should
not answer.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

DEVIATION_FIELDS = (
    "deviation_id",
    "date_reported",
    "area",
    "equipment",
    "batch",
    "product",
    "category",
    "classification",
    "description",
    "root_cause_category",
    "root_cause",
    "capa",
    "effectiveness_result",
)


@dataclass(frozen=True)
class RecordSet:
    doc_id: str
    kind: str
    relpath: str  # relative to Settings.data_dir
    title: str
    key_field: str
    fields: tuple[str, ...]
    heading: Callable[[dict[str, str]], str]
    render: Callable[[dict[str, str]], str]


def _deviation_heading(r: dict[str, str]) -> str:
    return f"{r['deviation_id']} · {r['area']} · {r['equipment']} · {r['classification']}"


def _deviation_text(r: dict[str, str]) -> str:
    return (
        f"Deviation {r['deviation_id']}, reported {r['date_reported']}, classified {r['classification']}.\n"
        f"Area: {r['area']}. Equipment: {r['equipment']}. Batch: {r['batch']} ({r['product']}).\n"
        f"Category: {r['category']}.\n"
        f"Description: {r['description']}\n"
        f"Root cause ({r['root_cause_category']}): {r['root_cause']}\n"
        f"CAPA: {r['capa']}\n"
        f"Effectiveness check: {r['effectiveness_result']}"
    )


DEVIATIONS = RecordSet(
    doc_id="past-deviations",
    kind="deviation",
    relpath="records/past_deviations.csv",
    title="Past Deviations Register",
    key_field="deviation_id",
    fields=DEVIATION_FIELDS,
    heading=_deviation_heading,
    render=_deviation_text,
)

RECORD_SETS: tuple[RecordSet, ...] = (DEVIATIONS,)


def load_rows(path: Path, expected_fields: tuple[str, ...] | None = None) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if expected_fields is not None and tuple(reader.fieldnames or ()) != expected_fields:
            raise ValueError(f"{path}: columns {reader.fieldnames} != expected {list(expected_fields)}")
        return [dict(row) for row in reader]


def record_chunks(rs: RecordSet, rows: list[dict[str, str]]) -> tuple[list[tuple[int, str, str]], list[str]]:
    """(ordinal, heading, text) triples and their keys, in file order."""
    triples = [(i, rs.heading(r), rs.render(r)) for i, r in enumerate(rows)]
    keys = [r[rs.key_field] for r in rows]
    return triples, keys


def values_text(rs: RecordSet, row: dict[str, str]) -> str:
    """The record's field values without their labels — an embedding-only alternative to ``render``."""
    return "\n".join(row[f] for f in rs.fields if row.get(f))
