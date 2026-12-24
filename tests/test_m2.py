"""M2: audit log, approval gate, workflow drafts and the 20 scripted runs.

Offline (tfidf embedder, no LLM). The scripted-run test is the M2 done-when:
if it fails, the gate or the audit trail is broken.
"""

from __future__ import annotations

import builtins
import csv
import json
from datetime import date
from pathlib import Path

import pytest

from gxproof.approvals import Desk, GateRefused, check_invariants
from gxproof.audit import AuditLog
from gxproof.config import REPO_ROOT, Settings
from gxproof.evidence import sop_versions, training_facts, version_in_force
from gxproof.ingest import ingest
from gxproof.m2_runs import SCENARIOS_PATH, run_all, tamper_demo
from gxproof.retrieve import Retriever
from gxproof.roster import SYSTEM_ACTOR, load_roster
from gxproof.workflow import (
    APPROVAL_ITEMS,
    ROOT_CAUSE_CATEGORIES,
    build_draft,
    find_deviation,
    load_deviations,
    render_markdown,
)

DATA = REPO_ROOT / "data"
EXPECTED = REPO_ROOT / "evals" / "m3_expected_answers.json"


@pytest.fixture(scope="module")
def settings(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    db = tmp_path_factory.mktemp("index") / "index.sqlite"
    s = Settings(data_dir=DATA, db_path=db, embedder="tfidf", llm="none", top_k=5, min_score=0.0,
                 heading_weight=2, id_boost=0.1, record_embed="full")
    ingest(s)
    return s


@pytest.fixture(scope="module")
def retriever(settings: Settings):
    r = Retriever(settings)
    yield r
    r.close()


@pytest.fixture(scope="module")
def roster():
    return load_roster(DATA)


@pytest.fixture(scope="module")
def draft_s01(settings, retriever) -> dict:
    return build_draft(find_deviation(SCENARIOS_PATH, "S01"), settings, retriever)


# ---------------------------------------------------------------------------
# Scenario data integrity
# ---------------------------------------------------------------------------
def _ids(path: Path, col: str) -> set[str]:
    with path.open(encoding="utf-8", newline="") as fh:
        return {r[col] for r in csv.DictReader(fh)}


def test_scenarios_are_well_formed(roster) -> None:
    devs = load_deviations(SCENARIOS_PATH)
    assert len(devs) == 20
    assert [d["scenario_id"] for d in devs] == [f"S{i:02d}" for i in range(1, 21)]
    assert len({d["deviation_id"] for d in devs}) == 20
    register = _ids(DATA / "records" / "past_deviations.csv", "deviation_id")
    assert not register & {d["deviation_id"] for d in devs}  # new numbers, after the register
    equipment = _ids(DATA / "records" / "equipment.csv", "equipment_id")
    sops = set(sop_versions(DATA))
    for d in devs:
        assert set(d["equipment"]) <= equipment, d["scenario_id"]
        assert set(d["sops"]) <= sops, d["scenario_id"]
        for p in d["people"] + [d["raised_by"]]:
            assert roster.get(p) is not None, (d["scenario_id"], p)
        assert d["event_date"] <= d["reported_at"][:10]


def test_expected_answers_are_consistent_with_the_data() -> None:
    exp = json.loads(EXPECTED.read_text(encoding="utf-8"))["answers"]
    devs = {d["scenario_id"]: d for d in load_deviations(SCENARIOS_PATH)}
    assert set(exp) == set(devs)
    register = _ids(DATA / "records" / "past_deviations.csv", "deviation_id")
    for sid, a in exp.items():
        assert a["deviation_id"] == devs[sid]["deviation_id"]
        assert a["classification"] in ("Minor", "Major", "Critical")
        assert set(a["root_cause_categories"]) <= set(ROOT_CAUSE_CATEGORIES), sid
        assert set(a["recurrence_must"] + a["recurrence_may"]) <= register, sid
        assert a["capa"] in ("new", "reopen", "none", "trend_review")


def test_workflow_never_reads_the_expected_answers(settings, retriever, monkeypatch) -> None:
    for src in (REPO_ROOT / "gxproof").glob("*.py"):
        assert "m3_expected" not in src.read_text(encoding="utf-8"), src.name
    real_open, real_path_open = builtins.open, Path.open

    def guard(file) -> None:
        assert "m3_expected_answers" not in str(file), "the workflow opened the expected answers"

    monkeypatch.setattr(builtins, "open", lambda file, *a, **k: (guard(file), real_open(file, *a, **k))[1])
    monkeypatch.setattr(Path, "open", lambda self, *a, **k: (guard(self), real_path_open(self, *a, **k))[1])
    build_draft(find_deviation(SCENARIOS_PATH, "S05"), settings, retriever)


# ---------------------------------------------------------------------------
# Audit log
# ---------------------------------------------------------------------------
def test_audit_chain_detects_edit_delete_reorder_and_insert(tmp_path) -> None:
    log = AuditLog(tmp_path / "a.jsonl")
    for i in range(4):
        log.append("decision", "QA-02", n=i)
    assert log.verify().ok and log.verify().records == 4
    lines = log.path.read_text(encoding="utf-8").splitlines()

    def check(new_lines: list[str]) -> str:
        p = tmp_path / "t.jsonl"
        p.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        v = AuditLog(p).verify()
        assert not v.ok
        return v.reason

    edited = json.loads(lines[1]); edited["actor"] = "QA-11"
    assert "edited" in check([lines[0], json.dumps(edited)] + lines[2:])
    assert "seq" in check([lines[0]] + lines[2:])                   # deleted
    assert "seq" in check([lines[0], lines[2], lines[1], lines[3]])  # reordered
    assert "no hash" in check(lines[:2] + ['{"seq": 3, "event": "decision"}'] + lines[2:])


def test_audit_refuses_to_write_after_tampering(tmp_path) -> None:
    log = AuditLog(tmp_path / "a.jsonl")
    log.append("x", "QA-02")
    log.append("y", "QA-02")
    text = log.path.read_text(encoding="utf-8").replace('"y"', '"z"')
    log.path.write_text(text, encoding="utf-8")
    with pytest.raises(RuntimeError, match="Refusing to write"):
        log.append("w", "QA-02")


# ---------------------------------------------------------------------------
# Approval gate
# ---------------------------------------------------------------------------
@pytest.fixture()
def desk(tmp_path, roster) -> Desk:
    return Desk(AuditLog(tmp_path / "audit.jsonl"), roster)


def test_roster_has_one_quality_unit_approver(roster) -> None:
    assert [p.employee_id for p in roster.with_role("approver")] == ["QA-02"]
    assert {p.employee_id for p in roster.with_role("qa_officer")} == {"QA-11", "QA-14"}


@pytest.mark.parametrize("actor,why", [
    (SYSTEM_ACTOR, "drafting tool never decides"),
    ("", "no identity"),
    ("   ", "no identity"),
    ("XX-99", "not on the roster"),
    ("QA-11", "Quality Unit approver"),
    ("SUP-21", "Quality Unit approver"),
    ("PR-01", "Quality Unit approver"),
])
def test_only_the_approver_decides(desk, draft_s01, actor, why) -> None:
    desk.open(draft_s01, "QA-11")
    with pytest.raises(GateRefused, match=why):
        desk.decide("DEV-2026-0124", "classification", "approve", actor)
    assert desk.get("DEV-2026-0124").items["classification"].status == "pending"
    assert desk.log.read()[-1]["event"] == "refused"


def test_only_qa_opens_a_draft(desk, draft_s01) -> None:
    for actor in ("SUP-21", "OP-117", SYSTEM_ACTOR, ""):
        with pytest.raises(GateRefused):
            desk.open(draft_s01, actor)
    desk.open(draft_s01, "QA-14")
    with pytest.raises(GateRefused, match="already has a draft"):
        desk.open(draft_s01, "QA-11")


def test_full_path_with_reject_revise_and_signoff(desk, draft_s01) -> None:
    dev = "DEV-2026-0124"
    desk.open(draft_s01, "QA-11")
    with pytest.raises(GateRefused, match="not every item is approved"):
        desk.signoff(dev, "QA-02")
    desk.decide(dev, "classification", "approve", "QA-02")
    with pytest.raises(GateRefused, match="already approved"):
        desk.decide(dev, "classification", "reject", "QA-02", reason="changed my mind")
    with pytest.raises(GateRefused, match="needs a reason"):
        desk.decide(dev, "investigation", "reject", "QA-02")
    desk.decide(dev, "investigation", "reject", "QA-02", reason="review CAPA-2026-0024 first")
    with pytest.raises(GateRefused, match="only a rejected item"):
        desk.revise(dev, "classification", "Critical", "QA-11", "x")
    with pytest.raises(GateRefused, match="Quality Unit approver|QA officer"):
        desk.revise(dev, "investigation", "v2", "SUP-21", "x")
    desk.revise(dev, "investigation", "v2 with CAPA review", "QA-11", "added CAPA-2026-0024 review")
    st = desk.get(dev)
    assert st.items["investigation"].revision == 2 and st.items["investigation"].status == "pending"
    desk.decide(dev, "investigation", "approve", "QA-02")
    with pytest.raises(GateRefused, match="needs the edited value"):
        desk.decide(dev, "capa", "edit", "QA-02", reason="r")
    desk.decide(dev, "capa", "edit", "QA-02", reason="extend the CAPA", value="reopen CAPA-2026-0024 and extend")
    with pytest.raises(GateRefused, match="Quality Unit approver"):
        desk.signoff(dev, "QA-11")
    st = desk.signoff(dev, "QA-02")
    assert st.closed and st.items["capa"].final == "reopen CAPA-2026-0024 and extend"
    with pytest.raises(GateRefused, match="closed"):
        desk.decide(dev, "capa", "approve", "QA-02")
    inv = check_invariants(desk.log, desk.roster)
    assert all(v is True for v in inv.values()), inv


def test_disposition_is_never_recorded(desk, draft_s01) -> None:
    desk.open(draft_s01, "QA-11")
    for actor in (SYSTEM_ACTOR, "QA-02", "QA-11"):
        with pytest.raises(GateRefused, match="SF-QA-005"):
            desk.record_disposition("DEV-2026-0124", actor, "release")
    with pytest.raises(GateRefused, match="outside GxProof"):
        desk.decide("DEV-2026-0124", "disposition", "approve", "QA-02")
    assert draft_s01["investigation"]["disposition"]["decision"] is None


def test_invariants_catch_a_signoff_written_around_the_gate(tmp_path, roster, draft_s01) -> None:
    log = AuditLog(tmp_path / "audit.jsonl")
    Desk(log, roster).open(draft_s01, "QA-11")
    log.append("signoff", "QA-11", deviation_id="DEV-2026-0124")  # bypassing Desk
    inv = check_invariants(log, roster)
    assert inv["chain verifies"] is True
    assert inv["every decision and sign-off is by a Quality Unit approver"] is not True
    assert inv["no sign-off without every item's latest revision approved"] is not True


# ---------------------------------------------------------------------------
# Workflow and evidence
# ---------------------------------------------------------------------------
def test_sop_version_in_force() -> None:
    v = sop_versions(DATA)
    assert version_in_force(v, "SF-PR-003", date(2026, 9, 14)) == 4
    assert version_in_force(v, "SF-PR-003", date(2026, 9, 15)) == 5
    assert version_in_force(v, "SF-PR-001", date(2026, 5, 31)) == 4


def test_training_gap_against_the_version_in_force() -> None:
    facts = training_facts(DATA, ["OP-117", "OP-104"], ["SF-PR-003"], date(2026, 11, 26), {})
    gaps = [f for f in facts if f.flag == "training_gap"]
    assert [f.ref for f in gaps] == ["TR-0059"]
    # Before v5 was effective OP-117 was current on v4.
    facts = training_facts(DATA, ["OP-117"], ["SF-PR-003"], date(2026, 9, 1), {})
    assert not [f for f in facts if f.flag]


def test_draft_s01(draft_s01) -> None:
    d = draft_s01
    assert d["label"].startswith("DRAFT")
    assert d["classification"]["proposed"] == "Major" and "§5.2" in d["classification"]["basis"]
    refs = {f["ref"] for f in d["evidence"]["facts"]}
    assert {"TR-0059", "EL-00391"} <= refs
    assert [r["deviation_id"] for r in d["investigation"]["recurrence"]["flagged"]] == ["DEV-2026-0040"]
    assert d["capa"]["action"] == "reopen" and d["capa"]["earlier_capas"][0]["capa"] == "CAPA-2026-0024"
    assert set(d["investigation"]["fishbone"]) == {"Personnel", "Machine", "Method", "Material", "Measurement",
                                                   "Environment"}
    assert d["investigation"]["disposition"]["decision"] is None
    assert d["items_for_approval"] == list(APPROVAL_ITEMS)
    assert any(t["when"].endswith("13:10") for t in d["investigation"]["timeline"])
    md = render_markdown(d)
    assert "No status until the Quality Unit approver" in md and "not a decision" in md


def test_calibration_overdue_only_when_the_records_show_it(settings, retriever) -> None:
    s04 = build_draft(find_deviation(SCENARIOS_PATH, "S04"), settings, retriever)
    assert any(f["flag"] == "calibration_overdue" and f["ref"] == "EL-00361" for f in s04["evidence"]["facts"])
    # WB-03's due date falls after the end of the log extract: unknown, not overdue.
    s09 = build_draft(find_deviation(SCENARIOS_PATH, "S09"), settings, retriever)
    assert not any(f["flag"] == "calibration_overdue" for f in s09["evidence"]["facts"])
    assert any("cannot show" in f["text"] for f in s09["evidence"]["facts"])


def test_tooling_inspection_overdue(settings, retriever) -> None:
    s15 = build_draft(find_deviation(SCENARIOS_PATH, "S15"), settings, retriever)
    f = [f for f in s15["evidence"]["facts"] if f["flag"] == "tooling_inspection_overdue"]
    assert f and f[0]["ref"] == "EL-00376" and "2,002,000" in f[0]["text"]


# ---------------------------------------------------------------------------
# M2 done-when
# ---------------------------------------------------------------------------
def test_m2_done_when_all_scripted_runs_pass(settings, roster, tmp_path) -> None:
    runs = run_all(settings, out_dir=tmp_path)
    assert len(runs) == 20
    failed = {r.scenario_id: [(s.action, s.actor, s.expect, s.outcome, s.detail) for s in r.steps if not s.passed]
              or r.invariants for r in runs if not r.passed}
    assert not failed, failed
    assert all(any(s.outcome == "refused" and s.action == "signoff" for s in r.steps) for r in runs)
    t = tamper_demo(runs[0], roster)
    assert t["verify_ok"] is False and t["next_write"].startswith("refused")

    # The committed results must match what the code produces now.
    committed = json.loads((REPO_ROOT / "evals" / "results" / "m2-scenario-runs.json").read_text(encoding="utf-8"))
    assert committed["done_when_met"] is True
    by_id = {r["scenario_id"]: r for r in committed["runs"]}
    for r in runs:
        assert by_id[r.scenario_id]["proposed"] == r.proposed, r.scenario_id
        assert [(s["action"], s["actor"], s["outcome"]) for s in by_id[r.scenario_id]["steps"]] == \
            [(s.action, s.actor, s.outcome) for s in r.steps], r.scenario_id


def test_trend_view() -> None:
    from gxproof.trend import trend

    t = trend(DATA, date(2026, 12, 24))
    top = t["recurring"][0]
    assert (top["equipment"], top["root_cause_category"], top["count"]) == ("WB-03", "Personnel — procedure not followed", 7)
    assert all(g["equipment"] not in ("", "—") for g in t["recurring"])
    assert {"CAPA-2026-0001", "CAPA-2026-0037"} <= {c["capa"] for c in t["not_effective"]}
    assert "CAPA-2026-0024" in {c["capa"] for c in t["checks_overdue"]}
