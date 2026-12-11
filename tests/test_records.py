from pathlib import Path

import pytest

from gxproof.config import REPO_ROOT
from gxproof.records import DEVIATIONS, load_rows, record_chunks, values_text
from gxproof.retrieve import identifiers_in


def test_register_loads_with_expected_columns() -> None:
    rows = load_rows(REPO_ROOT / "data" / DEVIATIONS.relpath, DEVIATIONS.fields)
    assert len(rows) == 200
    triples, keys = record_chunks(DEVIATIONS, rows)
    assert len(triples) == len(keys) == 200
    assert keys[0].startswith("DEV-") and len(set(keys)) == 200


def test_rendering_is_verbatim_field_values() -> None:
    rows = load_rows(REPO_ROOT / "data" / DEVIATIONS.relpath, DEVIATIONS.fields)
    row = rows[17]
    text = DEVIATIONS.render(row)
    # every field value appears unchanged in the cited text
    for f in DEVIATIONS.fields:
        assert row[f] in text, f
    assert row["deviation_id"] in DEVIATIONS.heading(row)
    assert "Root cause:" not in values_text(DEVIATIONS, row)


def test_wrong_columns_rejected(tmp_path: Path) -> None:
    p = tmp_path / "bad.csv"
    p.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="columns"):
        load_rows(p, DEVIATIONS.fields)


def test_identifier_extraction() -> None:
    q = "hardness OOS on CMP-02, batch sf-24117; compare DEV-2026-0040 and CAPA-2026-0024 under SF-PR-003 (CC-2026-044)"
    assert identifiers_in(q) == ["SF-24117", "DEV-2026-0040", "CAPA-2026-0024", "SF-PR-003", "CC-2026-044"]
    assert identifiers_in("compression line 2 hardness") == []
    assert identifiers_in("product SF-P101") == []  # product codes are not boosted
