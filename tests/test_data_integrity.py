"""The synthetic data must agree with itself.

The demo and the later evaluation rely on SOPs, the deviation register,
equipment log, training records and batch-record extracts telling one
consistent story. These tests catch drift between them.
"""

from __future__ import annotations

import csv
import importlib.util
import re
from datetime import date
from pathlib import Path

import pytest

from gxproof.config import REPO_ROOT

DATA = REPO_ROOT / "data"
REC = DATA / "records"


def _gen():
    spec = importlib.util.spec_from_file_location("gen", REPO_ROOT / "scripts" / "generate_synthetic_data.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GEN = _gen()


def _rows(name: str) -> list[dict[str, str]]:
    with (REC / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


DEVS = _rows("past_deviations.csv")
EQUIP = {r["equipment_id"] for r in _rows("equipment.csv")}
LOG = _rows("equipment_log.csv")
TRAIN = _rows("training_records.csv")
SOPS = sorted((DATA / "sops").glob("sf-*.md"))
BMRS = sorted((DATA / "batch_records").glob("*.md"))


def test_committed_records_match_generator() -> None:
    for name, text in GEN.generate().items():
        assert (REC / name).read_text(encoding="utf-8") == text, f"{name} differs from the generator output"


def test_twelve_sops_with_headers_matching_version_history() -> None:
    assert len(SOPS) == 12
    for p in SOPS:
        text = p.read_text(encoding="utf-8")
        doc_id = re.search(r"\*\*Document ID:\*\* (\S+)", text).group(1)
        version = int(re.search(r"\*\*Version:\*\* (\d+)", text).group(1))
        effective = re.search(r"\*\*Effective date:\*\* (\d{4}-\d{2}-\d{2})", text).group(1)
        latest_v, latest_d = GEN.SOP_VERSIONS[doc_id][-1]
        assert (version, effective) == (latest_v, latest_d.isoformat()), p.name
        assert p.name.startswith(doc_id.lower()), p.name
        assert "Synthetic" in text and "Not for GMP use" in text


def test_every_source_file_is_labelled_synthetic() -> None:
    for p in [*SOPS, *BMRS, DATA / "sops" / "00-about-this-knowledge-base.md"]:
        assert "Synthetic" in p.read_text(encoding="utf-8"), p.name


def test_register_fields_are_consistent() -> None:
    sop_text = (DATA / "sops" / "sf-qa-002-investigation-and-root-cause-analysis.md").read_text(encoding="utf-8")
    section = sop_text.split("## 7. Root Cause Categories", 1)[1].split("##", 1)[0]
    allowed = {m.strip() for m in re.findall(r"^- (.+)$", section, flags=re.M)}
    ids = [r["deviation_id"] for r in DEVS]
    assert len(ids) == len(set(ids)) == 200
    last: dict[str, tuple[str, int]] = {}
    for r in DEVS:
        assert r["root_cause_category"] in allowed, r["deviation_id"]
        assert r["classification"] in {"Critical", "Major", "Minor"}
        assert r["equipment"] == "—" or r["equipment"] in EQUIP, r["equipment"]
        y, n = r["deviation_id"][4:8], int(r["deviation_id"][9:])
        assert r["date_reported"].startswith(y)
        if y in last:
            assert (r["date_reported"], n) > last[y]  # numbers rise with date within a year
        last[y] = (r["date_reported"], n)
        no_capa = r["capa"].startswith("None")
        assert no_capa == r["effectiveness_result"].startswith("Not applicable"), r["deviation_id"]
        if not no_capa:
            assert re.match(r"CAPA-\d{4}-\d{4}: ", r["capa"]), r["deviation_id"]
        if r["classification"] in ("Major", "Critical"):
            assert not no_capa, f"{r['deviation_id']}: SF-QA-003 requires a CAPA for major/critical"


def test_effective_verdicts_are_not_contradicted_by_recurrence() -> None:
    """SF-QA-003 6.2: 'Effective' means the failure mode did not recur in the review period."""
    for r in DEVS:
        if r["effectiveness_result"].startswith("Not effective — recurrence"):
            ref = re.search(r"\((DEV-\d{4}-\d{4})\)", r["effectiveness_result"]).group(1)
            later = next(d for d in DEVS if d["deviation_id"] == ref)
            assert later["equipment"] == r["equipment"] and later["date_reported"] > r["date_reported"]


def test_equipment_log_references_resolve() -> None:
    dev_ids = {r["deviation_id"] for r in DEVS}
    for r in LOG:
        assert r["equipment_id"] in EQUIP, r["log_id"]
        if r["reference"].startswith("DEV-"):
            assert r["reference"] in dev_ids, r["log_id"]


def test_no_instrument_used_past_calibration_due_in_log() -> None:
    by_eq: dict[str, list[dict[str, str]]] = {}
    for r in LOG:
        if r["event_type"] == "Calibration":
            by_eq.setdefault(r["equipment_id"], []).append(r)
    for eq, rs in by_eq.items():
        for prev, cur in zip(rs, rs[1:]):
            due = re.search(r"Next due (\d{4}-\d{2}-\d{2})", prev["details"]).group(1)
            assert cur["date"] <= due, f"{eq}: calibrated {cur['date']} after due {due}"


def test_training_records_reference_real_sop_versions() -> None:
    for r in TRAIN:
        versions = {v for v, _ in GEN.SOP_VERSIONS[r["sop_id"]]}
        assert int(r["sop_version"]) in versions, r["record_id"]
        assert (r["status"] == "Overdue") == (r["trained_on"] == ""), r["record_id"]


# ---- the SF-24117 demo story ---------------------------------------------------

BMR_117 = (DATA / "batch_records" / "bmr-sf-24117-paracetamol-500.md").read_text(encoding="utf-8")


def test_sf24117_new_deviation_is_not_in_the_register() -> None:
    assert "DEV-2026-0124" in BMR_117
    ids_2026 = [r["deviation_id"] for r in DEVS if r["deviation_id"].startswith("DEV-2026-")]
    assert "DEV-2026-0124" not in ids_2026 and max(ids_2026) < "DEV-2026-0124"


def test_sf24117_operator_training_gap_matches_records() -> None:
    rec = [r for r in TRAIN if r["employee_id"] == "OP-117" and r["sop_id"] == "SF-PR-003" and r["sop_version"] == "5"]
    assert len(rec) == 1 and rec[0]["status"] == "Overdue"
    assert "OP-117" in BMR_117 and "30 rpm to 38 rpm" in BMR_117


def test_sf24117_instrument_and_tooling_status_match_log() -> None:
    compression_day = "2026-11-26"
    cal = [r for r in LOG if r["equipment_id"] == "HT-02" and r["event_type"] == "Calibration" and r["date"] < compression_day][-1]
    due = re.search(r"Next due (\d{4}-\d{2}-\d{2})", cal["details"]).group(1)
    assert f"HT-02, calibration due {due}" in BMR_117 and due > compression_day
    insp = [r for r in LOG if r["equipment_id"] == "PS-07" and r["event_type"] == "Tooling inspection" and r["date"] < compression_day][-1]
    done, nxt = [int(x.replace(",", "")) for x in re.findall(r"([\d,]{7,})", insp["details"])[:2]]
    start = int(re.search(r"cumulative compressions per punch at start: ([\d,]+)", BMR_117).group(1).replace(",", ""))
    assert done < start < nxt
    jam = [r for r in LOG if r["equipment_id"] == "CMP-02" and r["date"] == compression_day]
    assert jam and "12:25–13:05" in jam[0]["details"] and "12:25" in BMR_117


def test_speed_change_capa_is_pending_and_sop_v5_matches() -> None:
    dev = next(r for r in DEVS if "32 to 40 rpm" in r["description"])
    assert dev["equipment"] == "CMP-02" and dev["effectiveness_result"].startswith("Pending")
    assert "CC-2026-044" in dev["capa"]
    sop = (DATA / "sops" / "sf-pr-003-tablet-compression-and-in-process-controls.md").read_text(encoding="utf-8")
    assert "CC-2026-044" in sop and "more than 10% from the BMR set speed" in sop
    assert date.fromisoformat(dev["date_reported"]) < date(2026, 9, 15)


@pytest.mark.parametrize("bmr", BMRS, ids=lambda p: p.stem)
def test_bmr_equipment_exists(bmr: Path) -> None:
    for eq in re.findall(r"\b([A-Z]{2,3}-\d{2})\b", bmr.read_text(encoding="utf-8")):
        if eq.startswith(("OP-", "QA-", "EN-", "IPC", "SUP", "PR-", "IBC", "MFR")):
            continue
        assert eq in EQUIP, f"{bmr.name}: unknown equipment {eq}"
