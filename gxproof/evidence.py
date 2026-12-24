"""Evidence gathering for a deviation draft (SF-QA-002 §4).

New in GxProof (M2). Each fact carries the record it came from, so a QA
reviewer can open the source and check it (BR-05). Two kinds of lookup:

- **Structured lookups** that a similarity search must not answer:
  training status against the SOP version in force on the event date,
  calibration and tooling status from the equipment log, and recurrence in
  the deviation register (SF-QA-001 §8).
- **Retrieval** over the M1 index for the batch record, the SOPs and the
  past deviations that read most like this one.

Nothing here judges the evidence; ``workflow.py`` turns it into a draft,
and the Quality Unit decides.
"""

from __future__ import annotations

import csv
import re
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from .glossary import expand
from .retrieve import Retriever

# SF-QA-001 §8: "same failure mode on the same equipment ... in the previous 12 months".
RECURRENCE_WINDOW_DAYS = 365
# A past deviation on the same equipment inside the window is flagged recurrent when it has
# the same category, or when its text is at least this similar. Chosen on the deviation
# register alone (scripts/m2_recurrence_threshold.py: recall 1.00, precision 0.80 against
# "same recorded root cause"), before any M2 scenario was run. Missing a recurrence costs
# more than flagging one the reviewer dismisses, so the rule leans to recall.
RECURRENCE_SIMILARITY = 0.45
# SF-EN-002 §5.2: punch sets are inspected every 250,000 compressions per punch.
TOOLING_INTERVAL = 250_000
BREAKDOWN_LOOKBACK_DAYS = 120

_NEXT_DUE = re.compile(r"Next due (\d{4}-\d{2}-\d{2})")
_COMPRESSIONS = re.compile(r"(?:at\s+)?(?:about\s+)?([\d,]{7,})\s+compressions", re.IGNORECASE)
_CAPA_ID = re.compile(r"CAPA-\d{4}-\d{4}")
_BMR_TIME = re.compile(r"^- (\d{2}:\d{2}) — (.+)$")


@dataclass(frozen=True)
class Fact:
    heading: str  # fishbone heading: Personnel, Machine, Method, Material, Measurement, Environment
    text: str
    ref: str  # record a reviewer can open: EL-00361, TR-0059, SF-QA-001 §5.2, BMR SF-24117 › …
    flag: str = ""  # machine-readable signal for the draft (e.g. "training_gap"); "" = context only


@dataclass
class PastDeviation:
    deviation_id: str
    date: str
    equipment: str
    category: str
    classification: str
    root_cause_category: str
    root_cause: str
    capa: str
    capa_ids: list[str]
    effectiveness: str
    similarity: float
    recurrent: bool = False
    why: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Evidence:
    facts: list[Fact] = field(default_factory=list)
    batch_record: list[dict] = field(default_factory=list)
    bmr_timeline: list[tuple[str, str]] = field(default_factory=list)
    sop_passages: list[dict] = field(default_factory=list)
    similar: list[PastDeviation] = field(default_factory=list)
    recurrence: list[PastDeviation] = field(default_factory=list)
    related: list[PastDeviation] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)

    def flags(self) -> set[str]:
        return {f.flag for f in self.facts if f.flag}

    def to_dict(self) -> dict:
        return {
            "facts": [asdict(f) for f in self.facts],
            "batch_record": self.batch_record,
            "bmr_timeline": [list(t) for t in self.bmr_timeline],
            "sop_passages": self.sop_passages,
            "similar": [d.to_dict() for d in self.similar],
            "recurrence": [d.to_dict() for d in self.recurrence],
            "related": [d.to_dict() for d in self.related],
            "gaps": self.gaps,
        }


def _d(s: str) -> date:
    return date.fromisoformat(s[:10])


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------------------
# SOP versions
# ---------------------------------------------------------------------------
def sop_versions(data_dir: Path) -> dict[str, list[tuple[int, date]]]:
    """SOP id → [(version, effective date)], newest first, from each SOP's revision history."""
    out: dict[str, list[tuple[int, date]]] = {}
    for path in sorted((data_dir / "sops").glob("sf-*.md")):
        text = path.read_text(encoding="utf-8")
        m = re.search(r"\*\*Document ID:\*\*\s*(SF-[A-Z]{2}-\d{3})", text)
        if not m:
            continue
        hist = text.split("## Revision History", 1)[-1]
        rows = re.findall(r"^\|\s*(\d+)\s*\|\s*(\d{4}-\d{2}-\d{2})\s*\|", hist, flags=re.MULTILINE)
        out[m.group(1)] = sorted(((int(v), _d(e)) for v, e in rows), reverse=True)
    return out


def version_in_force(versions: dict[str, list[tuple[int, date]]], sop_id: str, on: date) -> int | None:
    for v, eff in versions.get(sop_id, []):
        if eff <= on:
            return v
    return None


# ---------------------------------------------------------------------------
# Structured lookups
# ---------------------------------------------------------------------------
def training_facts(data_dir: Path, people: list[str], sops: list[str], on: date, names: dict[str, str]) -> list[Fact]:
    """For each person and SOP in their training matrix: trained on the version in force on the day?"""
    versions = sop_versions(data_dir)
    records = _read_csv(data_dir / "records" / "training_records.csv")
    facts: list[Fact] = []
    for person in people:
        mine = [r for r in records if r["employee_id"] == person]
        for sop in sops:
            rows = [r for r in mine if r["sop_id"] == sop]
            if not rows:
                continue  # not in this person's training matrix
            v = version_in_force(versions, sop, on)
            if v is None:
                continue
            for_v = [r for r in rows if int(r["sop_version"]) == v]
            done = [r for r in for_v if r["status"].startswith("Completed") and r["trained_on"]
                    and _d(r["trained_on"]) <= on]
            who = f"{person} ({names.get(person, person)})"
            if done:
                r = done[-1]
                facts.append(Fact("Personnel", f"{who} trained on {sop} v{v} on {r['trained_on']}.", r["record_id"]))
            else:
                r = for_v[-1] if for_v else rows[-1]
                status = r["status"] if for_v else f"no record for v{v}"
                remark = f" {r['remarks']}" if for_v and r.get("remarks") else ""
                facts.append(Fact(
                    "Personnel",
                    f"{who} was NOT trained on {sop} v{v}, the version in force on {on.isoformat()} "
                    f"(status: {status}; due {r['due_by'] if for_v else '—'}).{remark}",
                    r["record_id"], "training_gap"))
    return facts


def _reported_due(description: str, eq: str) -> date | None:
    """A due date the deviation record itself states for this instrument ("… HT-01 showed 'next due 2026-12-11'")."""
    for sentence in re.split(r"(?<=[.;])\s+", description):
        if eq in sentence:
            m = re.search(r"next due (\d{4}-\d{2}-\d{2})", sentence)
            if m:
                return _d(m.group(1))
    return None


def equipment_facts(data_dir: Path, equipment: list[str], on: date, description: str) -> tuple[list[Fact], list[str]]:
    log = _read_csv(data_dir / "records" / "equipment_log.csv")
    last_logged = max(_d(r["date"]) for r in log)
    facts: list[Fact] = []
    gaps: list[str] = []
    if on > last_logged:
        gaps.append(f"The equipment log extract ends {last_logged.isoformat()}; anything logged between then and "
                    f"{on.isoformat()} is not in the record and must be checked on the equipment itself.")
    counts = [int(c.replace(",", "")) for c in _COMPRESSIONS.findall(description)]
    for eq in equipment:
        rows = [r for r in log if r["equipment_id"] == eq and _d(r["date"]) <= on]
        if not rows:
            continue
        cals = [r for r in rows if r["event_type"].startswith("Calibration")]
        if cals:
            last = cals[-1]
            m = _NEXT_DUE.search(last["details"])
            if m:
                due = _d(m.group(1))
                reported = _reported_due(description, eq)
                if due < on and due <= last_logged:
                    # The log runs past the due date and shows no calibration in between.
                    facts.append(Fact("Measurement", f"{eq} last calibrated {last['date']}; next due {due.isoformat()}. "
                                      f"No calibration is logged between then and the event date {on.isoformat()}.",
                                      last["log_id"], "calibration_overdue"))
                elif due < on and reported == due:
                    facts.append(Fact("Measurement", f"{eq} last calibrated {last['date']}; next due {due.isoformat()}, "
                                      f"before the event date {on.isoformat()}. The log extract ends "
                                      f"{last_logged.isoformat()}; the deviation record confirms the label showed this "
                                      "due date.", last["log_id"], "calibration_overdue"))
                elif due < on:
                    facts.append(Fact("Measurement", f"{eq} last logged calibration {last['date']} gave next due "
                                      f"{due.isoformat()}, which falls after the end of the log extract "
                                      f"({last_logged.isoformat()}). The log cannot show whether it was calibrated "
                                      f"again before {on.isoformat()}: check the label and the calibration record.",
                                      last["log_id"]))
                else:
                    facts.append(Fact("Measurement", f"{eq} calibrated {last['date']}; next due {due.isoformat()}.",
                                      last["log_id"]))
            if last["event_type"] == "Calibration — out of tolerance as found":
                facts.append(Fact("Measurement", f"{eq} was found out of tolerance at its last calibration on "
                                  f"{last['date']}: {last['details']}", last["log_id"], "out_of_tolerance_last"))
        for r in cals[:-1]:
            if r["event_type"] == "Calibration — out of tolerance as found" and (on - _d(r["date"])).days <= RECURRENCE_WINDOW_DAYS:
                facts.append(Fact("Measurement", f"{eq} found out of tolerance at calibration on {r['date']}: "
                                  f"{r['details']}", r["log_id"]))
        for r in rows:
            if r["event_type"] == "Breakdown" and (on - _d(r["date"])).days <= BREAKDOWN_LOOKBACK_DAYS:
                flag = "breakdown_same_day" if _d(r["date"]) == on else "recent_breakdown"
                facts.append(Fact("Machine", f"{eq} breakdown on {r['date']}: {r['details']}", r["log_id"], flag))
        insp = [r for r in rows if r["event_type"].startswith("Tooling inspection")]
        if insp:
            last = insp[-1]
            m = _COMPRESSIONS.search(last["details"])
            if m:
                at = int(m.group(1).replace(",", ""))
                due_at = at + TOOLING_INTERVAL
                text = (f"{eq} last inspected {last['date']} at {at:,} compressions per punch; next inspection due at "
                        f"{due_at:,} (SF-EN-002 §5.2: every {TOOLING_INTERVAL:,}).")
                over = [c for c in counts if c > due_at]
                if over:
                    facts.append(Fact("Machine", text + f" The report gives {max(over):,}: inspection overdue.",
                                      last["log_id"], "tooling_inspection_overdue"))
                else:
                    facts.append(Fact("Machine", text + f" Details: {last['details']}", last["log_id"]))
        pms = [r for r in rows if r["event_type"] == "Preventive maintenance"]
        if pms:
            facts.append(Fact("Machine", f"{eq} last preventive maintenance {pms[-1]['date']}: {pms[-1]['details']}",
                              pms[-1]["log_id"]))
    return facts, gaps


# ---------------------------------------------------------------------------
# Retrieval-based evidence
# ---------------------------------------------------------------------------
def _query(dev: dict) -> str:
    return f"{dev['category']}. {dev['description']}"


def deviation_similarities(retriever: Retriever, dev: dict) -> dict[str, float]:
    """Cosine similarity of this deviation's text to every row of the register (no identifier boost)."""
    vec = np.asarray(retriever.embedder.embed([expand(_query(dev))])[0])
    hits = retriever.store.search(vec, top_k=100_000, min_score=-1.0, kinds=["deviation"])
    return {h.chunk.chunk_id.split("#", 1)[-1]: float(h.score) for h in hits}


def register_matches(data_dir: Path, dev: dict, sims: dict[str, float]) -> tuple[list[PastDeviation], list[PastDeviation], list[PastDeviation]]:
    """(recurrent, related, most similar) — recurrence as SF-QA-001 §8 defines it."""
    on = _d(dev["event_date"])
    eq = set(dev["equipment"])
    rows = _read_csv(data_dir / "records" / "past_deviations.csv")
    past: list[PastDeviation] = []
    for r in rows:
        past.append(PastDeviation(
            r["deviation_id"], r["date_reported"], r["equipment"], r["category"], r["classification"],
            r["root_cause_category"], r["root_cause"], r["capa"], _CAPA_ID.findall(r["capa"]),
            r["effectiveness_result"], round(sims.get(r["deviation_id"], 0.0), 3)))
    recurrent, related = [], []
    for p in past:
        age = (on - _d(p.date)).days
        if not (0 <= age <= RECURRENCE_WINDOW_DAYS) or p.equipment not in eq or p.deviation_id == dev["deviation_id"]:
            continue
        same_cat = p.category == dev["category"]
        if same_cat or p.similarity >= RECURRENCE_SIMILARITY:
            p.recurrent = True
            p.why = ("same equipment and category" if same_cat else
                     f"same equipment, text similarity {p.similarity:.2f} ≥ {RECURRENCE_SIMILARITY}")
            p.why += f", {age} days before"
            recurrent.append(p)
        else:
            p.why = f"same equipment, different category, similarity {p.similarity:.2f}, {age} days before"
            related.append(p)
    recurrent.sort(key=lambda p: p.date, reverse=True)
    related.sort(key=lambda p: p.similarity, reverse=True)
    similar = sorted((p for p in past if p.deviation_id != dev["deviation_id"]), key=lambda p: -p.similarity)[:8]
    return recurrent, related[:6], similar


def bmr_doc_id(retriever: Retriever, batch: str) -> str | None:
    if not batch:
        return None
    key = batch.lower()
    for doc_id, kind, *_ in retriever.store.list_documents():
        if kind == "batch_record" and key in doc_id.lower():
            return doc_id
    return None


def batch_record_passages(retriever: Retriever, dev: dict, k: int = 4) -> tuple[list[dict], str | None]:
    doc = bmr_doc_id(retriever, dev.get("batch", ""))
    if not doc:
        return [], None
    vec = np.asarray(retriever.embedder.embed([expand(_query(dev))])[0])
    hits = [h for h in retriever.store.search(vec, top_k=200, min_score=-1.0, kinds=["batch_record"])
            if h.chunk.doc_id == doc][:k]
    return [_passage(h) for h in hits], doc


def bmr_timeline(data_dir: Path, doc_id: str | None) -> list[tuple[str, str]]:
    if not doc_id:
        return []
    path = data_dir / "batch_records" / f"{doc_id}.md"
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = _BMR_TIME.match(line.strip())
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def sop_passages(retriever: Retriever, dev: dict, k: int = 5) -> list[dict]:
    hits = retriever.search(_query(dev), top_k=k, min_score=0.0, kinds=["sop"])
    return [_passage(h) for h in hits]


def _passage(h) -> dict:
    c = h.chunk
    text = c.text.strip()
    return {"chunk_id": c.chunk_id, "title": c.title, "heading": c.heading, "source": c.source,
            "score": round(float(h.score), 3), "text": text[:600] + ("…" if len(text) > 600 else "")}


# ---------------------------------------------------------------------------
def gather(retriever: Retriever, data_dir: Path, dev: dict, names: dict[str, str]) -> Evidence:
    on = _d(dev["event_date"])
    ev = Evidence()
    people = [p for p in dev.get("people", []) if not p.startswith("QA-")]
    sops = list(dict.fromkeys(dev.get("sops", [])))
    ev.facts += training_facts(data_dir, people, sops, on, names)
    eq_facts, gaps = equipment_facts(data_dir, dev.get("equipment", []), on, dev["description"])
    ev.facts += eq_facts
    ev.gaps += gaps
    sims = deviation_similarities(retriever, dev)
    ev.recurrence, ev.related, ev.similar = register_matches(data_dir, dev, sims)
    ev.batch_record, doc = batch_record_passages(retriever, dev)
    ev.bmr_timeline = bmr_timeline(data_dir, doc)
    if dev.get("batch") and not doc:
        ev.gaps.append(f"No batch record extract for {dev['batch']} is in the knowledge base; the executed BMR pages "
                       "for the stage must be attached by the investigator (SF-QA-002 §4).")
    if not dev.get("batch"):
        ev.gaps.append("No batch is named on the record; the investigator must establish which batches, if any, "
                       "were made with the equipment or utility concerned.")
    ev.gaps.append("Environmental monitoring records (temperature, RH, differential pressure) are not in the knowledge "
                   "base; the Environment heading relies on what the deviation record states.")
    ev.sop_passages = sop_passages(retriever, dev)
    return ev
