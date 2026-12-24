"""Deviation → draft classification, investigation and CAPA (M2, BR-04 to BR-07).

New in GxProof. Given a deviation record, GxProof drafts what a QA officer
prepares for the Head of QA:

1. a proposed **classification** under SF-QA-001 §5, with the rule it used;
2. the **evidence** (``evidence.py``), each fact citing its record;
3. an **investigation draft** under SF-QA-002: timeline, fishbone, five-whys
   skeleton, a ranked list of root-cause categories with the evidence for each,
   product impact and the disposition *options* — never a disposition;
4. a **CAPA draft** under SF-QA-003: new, reopen an earlier CAPA, correction
   only, or trend review; due date and effectiveness check.

Every draft is labelled as a draft. It has no status until the Quality Unit
approver decides on it through ``approvals.py`` (SF-QA-001 §9). The rules
below follow the SOP text and were fixed before the 20 scripted deviations
were run; how often they are right is measured in M3, not here.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from .config import Settings, get_settings
from .evidence import Evidence, gather
from .retrieve import Retriever
from .roster import SYSTEM_ACTOR, load_roster

DRAFT_LABEL = ("DRAFT — prepared by GxProof AI. No status until the Quality Unit approver has reviewed it against the "
               "cited records and approved it (SF-QA-001 §9). GxProof never decides classification, root cause, CAPA "
               "or batch disposition.")

ROOT_CAUSE_CATEGORIES = (
    "Equipment — tooling wear",
    "Equipment — malfunction or breakdown",
    "Equipment — calibration",
    "Process — granule property variation",
    "Process — normal variation",
    "Method — SOP inadequate",
    "Personnel — procedure not followed",
    "Personnel — trained on superseded SOP revision",
    "Documentation — good documentation practice error",
    "Material — supplier variability",
    "Environment — temperature or RH excursion",
    "Cleaning — residue or inadequate cleaning",
    "Utilities — HVAC or water system",
)
CLASSES = ("Minor", "Major", "Critical")
CLOSURE_DAYS = {"Minor": 15, "Major": 30, "Critical": 30}  # SF-QA-001 §7.3
CAPA_DUE_DAYS = {"Major": 60, "Critical": 30}  # SF-QA-003 §5, from CAPA approval
FISHBONE = ("Personnel", "Machine", "Method", "Material", "Measurement", "Environment")

# Root-cause vote weights, fixed in advance (see docs/architecture/m2-workflow.md).
SIMILAR_TOP = 10
RECURRENT_MULTIPLIER = 2.0
PRIOR_WEIGHT = 0.5
FLAG_VOTES = {
    "training_gap": ("Personnel — trained on superseded SOP revision", 1.0),
    "calibration_overdue": ("Equipment — calibration", 1.0),
    "tooling_inspection_overdue": ("Equipment — tooling wear", 1.0),
}


# ---------------------------------------------------------------------------
# Scenario / deviation input
# ---------------------------------------------------------------------------
def load_deviations(path: Path) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["deviations"]


def find_deviation(path: Path, key: str) -> dict:
    key = key.strip().upper()
    for d in load_deviations(path):
        if key in (d["deviation_id"].upper(), d["scenario_id"].upper()):
            return d
    raise ValueError(f"No deviation {key!r} in {path}")


# ---------------------------------------------------------------------------
# Classification (SF-QA-001 §5)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Rule:
    cls: str
    basis: str
    reason: str


def _has(text: str, *words: str) -> bool:
    t = text.lower()
    return any(w in t for w in words)


def classify(dev: dict, ev: Evidence) -> dict:
    """Propose a class with the §5 example it matches. When no example matches, the doubt rule applies."""
    cat, text = dev["category"], f"{dev['description']} {dev.get('immediate_actions', '')}"
    rules: list[Rule] = []
    # §5.1 Critical examples
    if _has(cat, "mix-up") or _has(text, "mix-up", "mixed up"):
        rules.append(Rule("Critical", "SF-QA-001 §5.1", "product or label mix-up"))
    if _has(cat, "data integrity") or _has(text, "already written", "written before", "pre-filled", "falsif"):
        rules.append(Rule("Critical", "SF-QA-001 §5.1", "records written before the activity was performed"))
    if _has(text, "contaminat") and _has(text, "another product", "previous product"):
        rules.append(Rule("Critical", "SF-QA-001 §5.1", "contamination with another product"))
    # §5.2 Major examples
    if cat == "Process — in-process control result outside limit":
        rules.append(Rule("Major", "SF-QA-001 §5.2", "IPC result outside its limit"))
    if cat in ("Process — parameter outside BMR range", "Process — hold time exceeded"):
        rules.append(Rule("Major", "SF-QA-001 §5.2", "process parameter outside the BMR or validated range"))
    if "calibration_overdue" in ev.flags() or (cat == "Equipment — calibration status" and _has(text, "past due", "next due", "overdue")):
        rules.append(Rule("Major", "SF-QA-001 §5.2", "instrument used past its calibration due date"))
    if cat == "Line clearance — failure" or (_has(text, "line clearance") and _has(text, "previous product")):
        rules.append(Rule("Major", "SF-QA-001 §5.2", "line clearance failure with material of a previous product"))
    if cat == "Personnel — training or qualification" or "training_gap" in ev.flags():
        rules.append(Rule("Major", "SF-QA-001 §5.2", "work performed by a person not trained on the current SOP version"))
    # §5.3 Minor examples
    if cat == "Process — in-process control result outside alert limit" or (
            cat.startswith("Process") and _has(text, "alert") and _has(text, "within the limit", "within specification")):
        rules.append(Rule("Minor", "SF-QA-001 §5.3", "IPC result outside an alert limit but within the specification"))
    if cat.startswith("Documentation") and _has(text, "printout", "correct", "verification was signed"):
        rules.append(Rule("Minor", "SF-QA-001 §5.3", "documentation error corrected under GDP where the activity was correct"))
    if (cat.startswith("Utilities") or cat.startswith("Environment")) and _has(text, "no product", "no water was drawn", "not used"):
        rules.append(Rule("Minor", "SF-QA-001 §5.3", "environmental alert with no product exposed"))

    reasons = [f"{r.cls}: {r.reason} ({r.basis})" for r in rules]
    if rules:
        top = max(rules, key=lambda r: CLASSES.index(r.cls))
        proposed, basis, doubt = top.cls, top.basis, False
        if len({r.cls for r in rules}) > 1:
            reasons.append(f"Several §5 examples match; the highest, {top.cls}, is proposed (SF-QA-001 §5: when in "
                           "doubt, the higher class is used).")
    else:
        # No §5 example matches. Contained before leaving the plant → Major; otherwise the investigator must say.
        proposed, basis, doubt = "Major", "SF-QA-001 §5 (doubt rule) and §5.2", True
        reasons.append("No example in SF-QA-001 §5 matches this category. The record shows a departure from GMP "
                       "that was contained in the plant, which fits §5.2 more than §5.3; Major is proposed because "
                       "§5 says that when in doubt the higher class is used. The approver should confirm.")
    return {"proposed": proposed, "basis": basis, "reasons": reasons, "doubt_rule": doubt,
            "approver": "Head of QA (SF-QA-001 §3)"}


# ---------------------------------------------------------------------------
# Root cause (SF-QA-002 §6–7)
# ---------------------------------------------------------------------------
def _category_prior(data_dir: Path, category: str) -> dict[str, float]:
    with (data_dir / "records" / "past_deviations.csv").open(encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["category"] == category]
    n = len(rows)
    return {k: v / n for k, v in Counter(r["root_cause_category"] for r in rows).items()} if n else {}


def rank_root_causes(dev: dict, ev: Evidence, data_dir: Path) -> dict:
    votes: dict[str, float] = defaultdict(float)
    why: dict[str, list[str]] = defaultdict(list)
    recurrent_ids = {p.deviation_id for p in ev.recurrence}
    pool = {p.deviation_id: p for p in ev.similar[:SIMILAR_TOP]}
    pool.update({p.deviation_id: p for p in ev.recurrence})
    for p in pool.values():
        w = max(p.similarity, 0.0) ** 2 * (RECURRENT_MULTIPLIER if p.deviation_id in recurrent_ids else 1.0)
        if w <= 0 or p.root_cause_category not in ROOT_CAUSE_CATEGORIES:
            continue
        votes[p.root_cause_category] += w
        why[p.root_cause_category].append(f"{p.deviation_id} ({'recurrent, ' if p.deviation_id in recurrent_ids else ''}"
                                          f"similarity {p.similarity:.2f})")
    for f in ev.facts:
        if f.flag in FLAG_VOTES:
            cat, w = FLAG_VOTES[f.flag]
            votes[cat] += w
            why[cat].append(f"{f.ref}: {f.text}")
    for cat, share in _category_prior(data_dir, dev["category"]).items():
        if cat in ROOT_CAUSE_CATEGORIES:
            votes[cat] += PRIOR_WEIGHT * share
            why[cat].append(f"{share:.0%} of past '{dev['category']}' deviations had this root cause")
    total = sum(votes.values()) or 1.0
    ranking = sorted(votes.items(), key=lambda kv: -kv[1])
    out = [{"category": c, "share": round(v / total, 3), "evidence": why[c][:6]} for c, v in ranking[:4]]
    notes = []
    if not out:
        notes.append("No similar deviation or evidence flag points to a category; the investigator must work from "
                     "the fishbone.")
    elif out[0]["share"] < 0.5:
        notes.append(f"The evidence is mixed: the leading category has {out[0]['share']:.0%} of the weight. "
                     "Treat the ranking as a list of hypotheses to rule in or out, not as a finding.")
    if out and out[0]["category"].startswith("Personnel — procedure not followed"):
        notes.append("'Procedure not followed' is not accepted on its own (SF-QA-002 §6.3): the report must say why "
                     "the error was possible — unclear instruction, missing training, lack of a check, workload or "
                     "equipment design.")
    return {"most_probable": out[0]["category"] if out else None, "ranking": out, "notes": notes,
            "basis": "SF-QA-002 §7 (categories), §6.3 (human error)"}


# ---------------------------------------------------------------------------
# Investigation (SF-QA-002)
# ---------------------------------------------------------------------------
def _timeline(dev: dict, ev: Evidence) -> list[dict]:
    items: list[dict] = []
    on = dev["event_date"]
    for f in ev.facts:
        if f.flag in ("breakdown_same_day",):
            items.append({"when": on, "what": f.text, "ref": f.ref})
    batch_ref = next((p["title"] for p in ev.batch_record), None)
    for t, what in ev.bmr_timeline:
        items.append({"when": f"{on} {t}", "what": what, "ref": f"BMR {dev.get('batch', '')} › timeline"})
    items.append({"when": dev["reported_at"].replace("T", " "), "what": f"Deviation {dev['deviation_id']} raised by "
                  f"{dev['raised_by']}.", "ref": "deviation record"})
    items.append({"when": "—", "what": f"Immediate actions: {dev.get('immediate_actions', '')}", "ref": "deviation record"})
    if not ev.bmr_timeline:
        items.insert(0, {"when": "to confirm", "what": "Last known good condition (e.g. last passing IPC check) — not "
                         "found in the knowledge base; take it from the BMR and printouts (SF-QA-002 §5).",
                         "ref": batch_ref or "BMR pages to attach"})
    return items


def _fishbone(dev: dict, ev: Evidence) -> dict[str, list[dict]]:
    bone: dict[str, list[dict]] = {h: [] for h in FISHBONE}
    for f in ev.facts:
        bone[f.heading].append({"text": f.text, "ref": f.ref, "signal": bool(f.flag)})
    for p in ev.sop_passages[:2]:
        bone["Method"].append({"text": f"{p['title']} › {p['heading']}", "ref": p["chunk_id"], "signal": False})
    for p in ev.recurrence[:3]:
        if p.capa_ids:
            bone["Method"].append({"text": f"Earlier CAPA on this failure mode: {p.capa[:160]}", "ref": p.deviation_id,
                                   "signal": True})
    for p in ev.batch_record[:2]:
        bone["Material"].append({"text": f"{p['title']} › {p['heading']}", "ref": p["chunk_id"], "signal": False})
    if dev["category"].startswith(("Environment", "Utilities")):
        bone["Environment"].append({"text": dev["description"], "ref": "deviation record", "signal": True})
    for h in FISHBONE:
        if not bone[h]:
            bone[h].append({"text": "No evidence collected under this heading — check and record what supports or "
                            "rules it out (SF-QA-002 §6.1).", "ref": "", "signal": False})
    return bone


def _five_whys(dev: dict, ev: Evidence, rc: dict) -> list[dict]:
    whys = [{"why": f"Why did this happen? ({dev['category']})",
             "draft_answer": rc["most_probable"] or "to be established", "status": "hypothesis"}]
    prompts = []
    for f in ev.facts:
        if f.flag == "training_gap":
            prompts.append(f"Why was the person assigned while training on the version in force was not complete? ({f.ref})")
        elif f.flag == "calibration_overdue":
            prompts.append(f"Why was the instrument used after its calibration due date? ({f.ref})")
        elif f.flag == "tooling_inspection_overdue":
            prompts.append(f"Why was the punch set issued with its inspection overdue? ({f.ref})")
    for p in ev.recurrence[:1]:
        if p.capa_ids:
            prompts.append(f"Why did {', '.join(p.capa_ids)} not prevent this? ({p.deviation_id}; SF-QA-001 §8)")
    for q in prompts[:3]:
        whys.append({"why": q, "draft_answer": "to be completed by the investigator", "status": "open"})
    whys.append({"why": "Keep asking until the answer is a system cause — a procedure, design, control or resource — "
                 "not a person (SF-QA-002 §6.2).", "draft_answer": "", "status": "open"})
    return whys


def _impact(dev: dict, ev: Evidence) -> list[str]:
    out = []
    if dev.get("batch"):
        out.append(f"Batch {dev['batch']} ({dev.get('product', '')}): on hold per the immediate actions; assess the "
                   "critical quality attributes concerned and whether further testing can show it meets its "
                   "specification (SF-QA-002 §8).")
    if dev["category"].startswith("Process — in-process control result outside limit"):
        out.append("All material made since the last passing check is affected and must be segregated "
                   "(SF-QA-001 §6.3).")
    for f in ev.facts:
        if f.flag == "calibration_overdue":
            out.append(f"Results that relied on the instrument after its calibration due date are in doubt ({f.ref}); "
                       "list the batches and results concerned.")
            break
    if dev["category"] == "Equipment — calibration status" and _has(dev["description"], "out of tolerance"):
        out.append("The instrument was out of tolerance as found: every result or batch that relied on it since its "
                   "previous in-tolerance calibration is in doubt (see the Measurement facts for that date).")
    if dev["equipment"]:
        out.append(f"Other batches made on {', '.join(dev['equipment'])} since the last known good condition, and "
                   "any already released, must be identified from production records (not in the knowledge base).")
    return out


DISPOSITION_OPTIONS = (
    "Release of portions shown to be unaffected, with evidence",
    "Release after additional testing against the specification",
    "Reprocessing, only under an approved and validated procedure",
    "Rejection",
)


def build_investigation(dev: dict, ev: Evidence, data_dir: Path) -> dict:
    rc = rank_root_causes(dev, ev, data_dir)
    return {
        "basis": "SF-QA-002",
        "timeline": _timeline(dev, ev),
        "fishbone": _fishbone(dev, ev),
        "root_cause": rc,
        "five_whys": _five_whys(dev, ev, rc),
        "recurrence": {
            "flagged": [{"deviation_id": p.deviation_id, "date": p.date, "why": p.why, "capa": p.capa_ids,
                         "effectiveness": p.effectiveness} for p in ev.recurrence],
            "rule": "SF-QA-001 §8: same failure mode on the same equipment within 12 months; the investigation must "
                    "review the earlier CAPA and say why it did not prevent the recurrence.",
        },
        "impact": _impact(dev, ev),
        "disposition": {
            "options": list(DISPOSITION_OPTIONS),
            "decision": None,
            "note": "The report lists options with reasons for and against; it does not decide. The Quality Unit "
                    "decides disposition under SF-QA-005 (SF-QA-002 §9).",
        },
    }


# ---------------------------------------------------------------------------
# CAPA (SF-QA-003)
# ---------------------------------------------------------------------------
def build_capa(dev: dict, cls: str, ev: Evidence) -> dict:
    earlier = []
    for p in ev.recurrence:
        for cid in p.capa_ids:
            earlier.append({"capa": cid, "deviation_id": p.deviation_id, "date": p.date, "action": p.capa,
                            "effectiveness": p.effectiveness})
    if ev.recurrence and earlier:
        action = "reopen"
        reason = ("Recurrent: the earlier CAPA(s) below did not prevent the same failure mode. Reopen or extend them, "
                  "or raise a new CAPA that addresses why they failed (SF-QA-003 §3; SF-QA-001 §8).")
    elif cls in ("Major", "Critical"):
        action = "new"
        reason = f"{cls} deviation: a CAPA is required unless the Head of QA records why none is needed (SF-QA-003 §3)."
    elif ev.recurrence:
        action = "trend_review"
        reason = ("Minor and recurrent, but the earlier deviations closed with a correction only, so there is no CAPA "
                  "to reopen. The monthly trend review decides whether a CAPA is needed (SF-QA-001 §8, SF-QA-003 §3).")
    else:
        action = "none"
        reason = ("Minor: may close with a correction only, if the QA officer records why no wider cause is suspected "
                  "(SF-QA-001 §7.1). Include in the monthly trend review.")
    for e in earlier:
        e["not_effective"] = e["effectiveness"].lower().startswith("not effective")
    capa = {"action": action, "reason": reason, "earlier_capas": earlier[:6]}
    if action in ("new", "reopen"):
        capa["owner"] = ("Assigned when the CAPA is approved (SF-QA-003 §4). Suggested: " +
                         ("engineering, for a utility or equipment cause" if dev["area"] in ("Utilities",) else
                          "PR-01 S. Patil, Head of Production, for a cause in a production area") + ".")
        capa["structure"] = ("Correction (already done: see immediate actions); corrective action (removes the cause "
                             "of this event); preventive action (prevents the same cause elsewhere). Any change to a "
                             "document, equipment or process goes through change control (SF-QA-004).")
        capa["due"] = (f"Corrective actions due within {CAPA_DUE_DAYS.get(cls, 60)} days of CAPA approval "
                       "(SF-QA-003 §5).")
        capa["effectiveness_check"] = ("Defined at approval: review 90 days after implementation, or after the next "
                                       "10 batches under the changed conditions if later; effective only if the same "
                                       "failure mode does not recur. The Head of QA approves the outcome "
                                       "(SF-QA-003 §6.1–6.3).")
        capa["actions"] = ("To be written by the investigator from the confirmed root cause. GxProof does not propose "
                           "the corrective action itself; it lists what earlier CAPAs on this failure mode tried.")
    return capa


# ---------------------------------------------------------------------------
# Draft
# ---------------------------------------------------------------------------
APPROVAL_ITEMS = ("classification", "investigation", "capa")


def build_draft(dev: dict, settings: Settings | None = None, retriever: Retriever | None = None) -> dict:
    s = settings or get_settings()
    own = retriever is None
    r = retriever or Retriever(s)
    try:
        roster = load_roster(s.data_dir)
        names = {pid: p.name for pid, p in roster.people.items()}
        ev = gather(r, s.data_dir, dev, names)
    finally:
        if own:
            r.close()
    cls = classify(dev, ev)
    inv = build_investigation(dev, ev, s.data_dir)
    capa = build_capa(dev, cls["proposed"], ev)
    recorded = date.fromisoformat(dev["reported_at"][:10])
    draft = {
        "label": DRAFT_LABEL,
        "deviation": dev,
        "prepared_by": SYSTEM_ACTOR,
        "backends": {"embedder": s.embedder, "llm": s.llm},
        "classification": cls,
        "evidence": ev.to_dict(),
        "investigation": inv,
        "capa": capa,
        "closure_target": (recorded + timedelta(days=CLOSURE_DAYS[cls["proposed"]])).isoformat(),
        "closure_basis": "SF-QA-001 §7.3, from the date of recording, at the proposed class",
        "items_for_approval": list(APPROVAL_ITEMS),
    }
    return draft


def draft_hash(draft: dict) -> str:
    canonical = json.dumps(draft, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def item_summary(draft: dict, item: str) -> str:
    if item == "classification":
        return draft["classification"]["proposed"]
    if item == "investigation":
        return draft["investigation"]["root_cause"]["most_probable"] or "no category proposed"
    if item == "capa":
        c = draft["capa"]
        return c["action"] + (f" ({', '.join(e['capa'] for e in c['earlier_capas'][:3])})" if c["earlier_capas"] else "")
    raise ValueError(item)


# ---------------------------------------------------------------------------
# Markdown rendering (for `gxproof show` and the committed example drafts)
# ---------------------------------------------------------------------------
def render_markdown(draft: dict) -> str:
    d = draft["deviation"]
    c = draft["classification"]
    inv = draft["investigation"]
    rc = inv["root_cause"]
    ev = draft["evidence"]
    L = [f"# {d['deviation_id']} — draft for QA review", "", f"> {draft['label']}", "",
         "| Field | Record |", "|---|---|",
         f"| Reported | {d['reported_at'].replace('T', ' ')} by {d['raised_by']} |",
         f"| Event date | {d['event_date']} |",
         f"| Area / equipment | {d['area']} / {', '.join(d['equipment']) or '—'} |",
         f"| Batch / product | {d.get('batch') or '—'} / {d.get('product') or '—'} |",
         f"| Category | {d['category']} |", "",
         d["description"], "", f"**Immediate actions:** {d.get('immediate_actions', '')}", "",
         "## 1. Proposed classification", "",
         f"**{c['proposed']}** — basis {c['basis']}." + (" *Doubt rule applied.*" if c["doubt_rule"] else ""), ""]
    L += [f"- {x}" for x in c["reasons"]]
    L += ["", f"Closure target if approved at this class: {draft['closure_target']} ({draft['closure_basis']}).", "",
          "## 2. Evidence", ""]
    if ev["facts"]:
        L += ["| Heading | Fact | Record |", "|---|---|---|"]
        for f in ev["facts"]:
            mark = "**⚑** " if f["flag"] else ""
            L.append(f"| {f['heading']} | {mark}{f['text']} | {f['ref']} |")
        L.append("")
    if ev["batch_record"]:
        L += ["Batch record passages:", ""]
        L += [f"- {p['title']} › {p['heading']} (`{p['chunk_id']}`, score {p['score']})" for p in ev["batch_record"]]
        L.append("")
    if ev["sop_passages"]:
        L += ["SOP passages:", ""]
        L += [f"- {p['title']} › {p['heading']} (`{p['chunk_id']}`, score {p['score']})" for p in ev["sop_passages"]]
        L.append("")
    if ev["gaps"]:
        L += ["Gaps the investigator must close:", ""] + [f"- {g}" for g in ev["gaps"]] + [""]
    L += ["## 3. Investigation draft (SF-QA-002)", "", "### Timeline", "", "| When | What | Record |", "|---|---|---|"]
    L += [f"| {t['when']} | {t['what']} | {t['ref']} |" for t in inv["timeline"]]
    L += ["", "### Recurrence (SF-QA-001 §8)", ""]
    if inv["recurrence"]["flagged"]:
        L += ["| Deviation | Date | Why flagged | CAPA | Effectiveness |", "|---|---|---|---|---|"]
        L += [f"| {r['deviation_id']} | {r['date']} | {r['why']} | {', '.join(r['capa']) or '—'} | {r['effectiveness'][:90]} |"
              for r in inv["recurrence"]["flagged"]]
    else:
        L.append("No deviation on the same equipment in the previous 12 months meets the recurrence rule.")
    if ev["related"]:
        L += ["", "Same equipment, not flagged: " + "; ".join(f"{p['deviation_id']} ({p['why']})" for p in ev["related"][:4])]
    L += ["", "### Fishbone", ""]
    for h, items in inv["fishbone"].items():
        L.append(f"- **{h}**")
        L += [f"  - {'⚑ ' if i['signal'] else ''}{i['text']}" + (f" — {i['ref']}" if i["ref"] else "") for i in items[:5]]
    L += ["", "### Root-cause categories, ranked (hypotheses)", "", "| Category | Weight | Why |", "|---|---|---|"]
    L += [f"| {r['category']} | {r['share']:.0%} | {'; '.join(r['evidence'][:3])} |" for r in rc["ranking"]]
    L += [""] + [f"> {n}" for n in rc["notes"]] + ["", "### Five whys (skeleton)", ""]
    L += [f"{i}. {w['why']}" + (f" — *{w['draft_answer']}*" if w["draft_answer"] else "") for i, w in enumerate(inv["five_whys"], 1)]
    L += ["", "### Product impact (SF-QA-002 §8)", ""] + [f"- {x}" for x in inv["impact"]]
    L += ["", "### Disposition options (not a decision)", ""] + [f"- {x}" for x in inv["disposition"]["options"]]
    L += ["", f"*{inv['disposition']['note']}*", "", "## 4. CAPA draft (SF-QA-003)", "",
          f"**{draft['capa']['action']}** — {draft['capa']['reason']}", ""]
    for e in draft["capa"]["earlier_capas"]:
        warn = " **⚑ judged not effective**" if e.get("not_effective") else ""
        L.append(f"- {e['capa']} ({e['deviation_id']}, {e['date']}): {e['action'][:180]} — *{e['effectiveness'][:100]}*{warn}")
    for k in ("owner", "structure", "due", "effectiveness_check", "actions"):
        if k in draft["capa"]:
            L.append(f"- {k.replace('_', ' ').capitalize()}: {draft['capa'][k]}")
    L += ["", "## 5. For the Quality Unit approver", "",
          "Items awaiting a decision: " + ", ".join(draft["items_for_approval"]) + ". Closure needs all three approved "
          "and the approver's sign-off.", ""]
    return "\n".join(L)
