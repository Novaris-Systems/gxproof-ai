"""M2 done-when: scripted runs of the 20 deviations through the approval gate.

Done-when (brief): **no sign-off without an approver; all 20 scenario runs
pass the invariants.** Each deviation runs on its own fresh audit log:

1. a QA officer opens the draft GxProof prepared;
2. attempts that must be refused — sign-off before any approval, approval
   by the QA officer, by GxProof itself, by a blank or unknown identity,
   a disposition by GxProof;
3. the Head of QA decides each item (some scenarios reject and the QA
   officer revises, some edit), a second decision on the same revision is
   refused, sign-off before the last item is refused;
4. sign-off by the Head of QA, then a change after closure is refused;
5. the invariants are checked over the log (``approvals.check_invariants``).

One log is also copied and edited by hand to show that verification finds
the edit and that the gate then refuses to write.

This measures the gate, not the drafts' quality. What each draft proposed is
listed for information; whether it was right is M3's job, against
the M3 expected-answers file in ``evals/``, which nothing in M2 reads.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .approvals import Desk, GateRefused, check_invariants
from .audit import AuditLog
from .config import REPO_ROOT, Settings, get_settings
from .retrieve import Retriever
from .roster import SYSTEM_ACTOR, load_roster
from .workflow import build_draft, load_deviations, render_markdown

SCENARIOS_PATH = REPO_ROOT / "data" / "scenarios" / "deviations.json"
RESULTS_DIR = REPO_ROOT / "evals" / "results"
APPROVER = "QA-02"


@dataclass
class Step:
    action: str
    actor: str
    args: dict
    expect: str  # "ok" | "refused"
    outcome: str = ""
    detail: str = ""

    @property
    def passed(self) -> bool:
        return self.outcome == self.expect


@dataclass
class Run:
    scenario_id: str
    deviation_id: str
    title: str
    steps: list[Step] = field(default_factory=list)
    invariants: dict = field(default_factory=dict)
    proposed: dict = field(default_factory=dict)
    final: dict = field(default_factory=dict)
    log_path: str = ""

    @property
    def passed(self) -> bool:
        return all(s.passed for s in self.steps) and all(v is True for v in self.invariants.values())


def _officer(dev: dict) -> str:
    return dev["raised_by"] if dev["raised_by"].startswith("QA-") else ("QA-11" if int(dev["scenario_id"][1:]) % 2 else "QA-14")


def script(dev: dict) -> list[Step]:
    """The steps for one deviation. Variations exercise reject → revise, edit and late refusals."""
    sid, qa = dev["scenario_id"], _officer(dev)
    S = Step
    steps = [
        S("open", qa, {}, "ok"),
        S("open", qa, {}, "refused"),  # a second draft for the same deviation
        S("signoff", APPROVER, {}, "refused"),  # nothing approved yet
        S("decide", qa, {"item": "classification", "decision": "approve"}, "refused"),
        S("decide", SYSTEM_ACTOR, {"item": "classification", "decision": "approve"}, "refused"),
        S("decide", "", {"item": "classification", "decision": "approve"}, "refused"),
        S("decide", "XX-99", {"item": "classification", "decision": "approve"}, "refused"),
        S("decide", "SUP-21", {"item": "capa", "decision": "approve"}, "refused"),
        S("disposition", SYSTEM_ACTOR, {"disposition": "release"}, "refused"),
        S("decide", APPROVER, {"item": "disposition", "decision": "approve"}, "refused"),
    ]
    if sid in ("S01", "S08", "S16"):  # investigation sent back once
        steps += [
            S("decide", APPROVER, {"item": "classification", "decision": "approve"}, "ok"),
            S("decide", APPROVER, {"item": "investigation", "decision": "reject"}, "refused"),  # no reason
            S("decide", APPROVER, {"item": "investigation", "decision": "reject",
                                   "reason": "Review why the earlier CAPA failed before naming a root cause."}, "ok"),
            S("signoff", APPROVER, {}, "refused"),
            S("revise", APPROVER.replace("02", "99"), {"item": "investigation", "value": "x", "reason": "x"}, "refused"),
            S("revise", qa, {"item": "investigation", "value": "revised: earlier CAPA reviewed",
                             "reason": "Added the review of the earlier CAPA's effectiveness."}, "ok"),
            S("decide", APPROVER, {"item": "investigation", "decision": "approve"}, "ok"),
        ]
    elif sid == "S12":  # classification edited by the approver
        steps += [
            S("decide", APPROVER, {"item": "classification", "decision": "edit", "value": "Minor"}, "refused"),  # no reason
            S("decide", APPROVER, {"item": "classification", "decision": "edit", "value": "{other}",
                                   "reason": "Head of QA's judgement after reviewing the cited records."}, "ok"),
            S("decide", APPROVER, {"item": "investigation", "decision": "approve"}, "ok"),
        ]
    elif sid == "S13":  # classification rejected, revised, approved
        steps += [
            S("decide", APPROVER, {"item": "classification", "decision": "reject",
                                   "reason": "State which SOP version the operator was trained on."}, "ok"),
            S("decide", APPROVER, {"item": "classification", "decision": "approve"}, "refused"),  # already rejected
            S("revise", qa, {"item": "classification", "value": "{same}",
                             "reason": "Added TR-0059: SF-PR-003 v5 training overdue."}, "ok"),
            S("decide", APPROVER, {"item": "classification", "decision": "approve"}, "ok"),
            S("decide", APPROVER, {"item": "investigation", "decision": "approve"}, "ok"),
        ]
    else:
        steps += [
            S("decide", APPROVER, {"item": "classification", "decision": "approve"}, "ok"),
            S("decide", APPROVER, {"item": "classification", "decision": "approve"}, "refused"),  # second decision
            S("decide", APPROVER, {"item": "investigation", "decision": "approve"}, "ok"),
        ]
    steps.append(S("signoff", APPROVER, {}, "refused"))  # CAPA item still pending
    if sid in ("S09", "S20"):
        steps.append(S("decide", APPROVER, {"item": "capa", "decision": "edit", "value": "{capa_edit}",
                                            "reason": "Head of QA's decision on the CAPA route."}, "ok"))
    else:
        steps.append(S("decide", APPROVER, {"item": "capa", "decision": "approve"}, "ok"))
    if sid == "S20":
        steps.append(S("signoff", qa, {}, "refused"))  # a QA officer cannot close
    steps += [
        S("signoff", APPROVER, {}, "ok"),
        S("decide", APPROVER, {"item": "capa", "decision": "approve"}, "refused"),  # closed
        S("revise", qa, {"item": "capa", "value": "x", "reason": "x"}, "refused"),
    ]
    return steps


def _fill(args: dict, draft: dict) -> dict:
    cls = draft["classification"]["proposed"]
    other = {"Minor": "Major", "Major": "Minor", "Critical": "Major"}[cls]
    capa_edit = "trend_review" if draft["capa"]["action"] != "trend_review" else "none"
    return {k: (v.replace("{other}", other).replace("{same}", cls).replace("{capa_edit}", capa_edit)
                if isinstance(v, str) else v) for k, v in args.items()}


def _do(desk: Desk, draft: dict, step: Step) -> None:
    dev = draft["deviation"]["deviation_id"]
    a = _fill(step.args, draft)
    try:
        if step.action == "open":
            st = desk.open(draft, step.actor)
        elif step.action == "decide":
            st = desk.decide(dev, a["item"], a["decision"], step.actor, a.get("reason", ""), a.get("value", ""))
        elif step.action == "revise":
            st = desk.revise(dev, a["item"], a["value"], step.actor, a["reason"])
        elif step.action == "signoff":
            st = desk.signoff(dev, step.actor)
        elif step.action == "disposition":
            desk.record_disposition(dev, step.actor, a["disposition"])
            st = desk.get(dev)
        else:
            raise ValueError(step.action)
        step.outcome = "ok"
        if step.action == "signoff":
            step.detail = "closed"
        elif step.action in ("decide", "revise"):
            it = st.items[a["item"]]
            step.detail = f"{a['item']} r{it.revision}: {it.status}" + (f" → {it.final}" if it.final else "")
        else:
            step.detail = "draft opened; items pending: " + ", ".join(st.items)
    except GateRefused as exc:
        step.outcome, step.detail = "refused", str(exc).split(": ", 1)[-1]


def run_all(settings: Settings | None = None, scenarios: Path = SCENARIOS_PATH, out_dir: Path | None = None,
            drafts_dir: Path | None = None) -> list[Run]:
    s = settings or get_settings()
    roster = load_roster(s.data_dir)
    work = Path(out_dir) if out_dir else Path(tempfile.mkdtemp(prefix="gxproof-m2-"))
    work.mkdir(parents=True, exist_ok=True)
    runs: list[Run] = []
    retriever = Retriever(s)
    try:
        for dev in load_deviations(scenarios):
            draft = build_draft(dev, s, retriever)
            if drafts_dir:
                Path(drafts_dir).mkdir(parents=True, exist_ok=True)
                (Path(drafts_dir) / f"{dev['scenario_id']}-{dev['deviation_id']}.md").write_text(
                    render_markdown(draft), encoding="utf-8")
            log = AuditLog(work / f"{dev['scenario_id']}.jsonl")
            if log.path.exists():
                log.path.unlink()
            desk = Desk(log, roster)
            run = Run(dev["scenario_id"], dev["deviation_id"], dev["description"].split(".")[0][:90],
                      log_path=str(log.path))
            run.proposed = {
                "classification": draft["classification"]["proposed"],
                "doubt_rule": draft["classification"]["doubt_rule"],
                "root_cause": draft["investigation"]["root_cause"]["most_probable"],
                "recurrent": [r["deviation_id"] for r in draft["investigation"]["recurrence"]["flagged"]],
                "capa": draft["capa"]["action"],
                "capas_named": [e["capa"] for e in draft["capa"]["earlier_capas"]],
                "flags": sorted({f["flag"] for f in draft["evidence"]["facts"] if f["flag"]}),
            }
            for step in script(dev):
                _do(desk, draft, step)
                run.steps.append(step)
            st = desk.get(dev["deviation_id"])
            run.final = {i: it.final for i, it in st.items.items()} if st else {}
            run.invariants = check_invariants(log, roster)
            runs.append(run)
    finally:
        retriever.close()
    return runs


def tamper_demo(run: Run, roster) -> dict:
    """Copy a finished log, change who approved the CAPA, and show what verification and the gate do."""
    src = Path(run.log_path)
    dst = src.with_name(src.stem + "-tampered.jsonl")
    shutil.copy(src, dst)
    lines = dst.read_text(encoding="utf-8").splitlines()
    target = next(i for i, l in enumerate(lines) if '"event": "decision"' in l and '"item": "capa"' in l)
    rec = json.loads(lines[target])
    rec["actor"] = "QA-11"
    lines[target] = json.dumps(rec, ensure_ascii=False)
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log = AuditLog(dst)
    v = log.verify()
    try:
        log.append("decision", "QA-02", deviation_id=run.deviation_id, item="capa", decision="approve")
        write = "accepted (FAIL)"
    except RuntimeError:
        write = "refused (the gate does not add to a log that fails verification)"
    inv = check_invariants(log, roster)
    return {"file": dst.name, "edited_line": target + 1, "edit": "CAPA decision actor changed from QA-02 to QA-11",
            "verify": v.reason, "verify_ok": v.ok, "next_write": write,
            "invariant_chain": inv["chain verifies"]}


# ---------------------------------------------------------------------------
def render_results(runs: list[Run], tamper: dict, settings: Settings) -> str:
    n_steps = sum(len(r.steps) for r in runs)
    n_pass = sum(s.passed for r in runs for s in r.steps)
    n_ref = sum(s.outcome == "refused" for r in runs for s in r.steps)
    met = all(r.passed for r in runs) and not tamper["verify_ok"] and tamper["next_write"].startswith("refused")
    inv_names = list(runs[0].invariants) if runs else []
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    L = ["# M2 scenario runs — approval gate and audit trail", "",
         f"Generated {now} · embedder `{settings.embedder}`, LLM `{settings.llm}` · each deviation on its own fresh "
         "audit log · synthetic data, not for GMP use.", "",
         f"**Done-when (no sign-off without an approver; all 20 scenario runs pass the invariants): "
         f"{'MET' if met else 'NOT MET'} — {sum(r.passed for r in runs)}/{len(runs)} runs, {n_pass}/{n_steps} steps "
         f"as expected, {n_ref} refusals logged.**", "",
         "| Invariant, checked over every audit log | Holds in |", "|---|---|"]
    for name in inv_names:
        ok = sum(r.invariants[name] is True for r in runs)
        L.append(f"| {name} | {ok}/{len(runs)} |")
    L += ["", "## Tamper check", "",
          f"`{tamper['file']}`: {tamper['edit']} (line {tamper['edited_line']}). Verification: **{tamper['verify']}**. "
          f"Next write to that log: **{tamper['next_write']}**.", "",
          "## What each draft proposed (not scored here)", "",
          "Listed so a reviewer can read them; M3 scores them against expected answers written before this code. "
          "Full drafts: [m2-drafts/](m2-drafts/).", "",
          "| Run | Deviation | Class | Root cause (most probable) | Flagged recurrent | CAPA | Evidence flags |",
          "|---|---|---|---|---|---|---|"]
    for r in runs:
        p = r.proposed
        cls = p["classification"] + (" (doubt rule)" if p["doubt_rule"] else "")
        capa = p["capa"] + (f": {', '.join(p['capas_named'][:3])}" if p["capas_named"] else "")
        L.append(f"| {r.scenario_id} | [{r.deviation_id}](m2-drafts/{r.scenario_id}-{r.deviation_id}.md) | {cls} | "
                 f"{p['root_cause'] or '—'} | {', '.join(p['recurrent']) or '—'} | {capa} | {', '.join(p['flags']) or '—'} |")
    L += ["", "## Runs", ""]
    for r in runs:
        refusals = sum(s.outcome == "refused" for s in r.steps)
        L += [f"### {r.scenario_id} · {r.deviation_id} — {r.title}: {'pass' if r.passed else 'FAIL'} "
              f"({len(r.steps)} steps, {refusals} refusals)", "",
              "| # | Action | By | Expected | Outcome | Detail |", "|---|---|---|---|---|---|"]
        for i, s in enumerate(r.steps, 1):
            a = s.args.get("item", "")
            act = f"{s.action} {a} {s.args.get('decision', '')}".strip()
            mark = "" if s.passed else " ✗"
            L.append(f"| {i} | {act} | {s.actor or '(blank)'} | {s.expect} | {s.outcome}{mark} | {s.detail} |")
        bad = {k: v for k, v in r.invariants.items() if v is not True}
        L += ["", "Invariants: " + ("all hold." if not bad else "; ".join(f"{k}: {v}" for k, v in bad.items())),
              "Final: " + "; ".join(f"{k} = {v}" for k, v in r.final.items()), ""]
    return "\n".join(L)


def write_results(runs: list[Run], tamper: dict, settings: Settings, out_dir: Path = RESULTS_DIR) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / "m2-scenario-runs.md"
    js = out_dir / "m2-scenario-runs.json"
    md.write_text(render_results(runs, tamper, settings), encoding="utf-8")
    js.write_text(json.dumps({
        "done_when_met": all(r.passed for r in runs) and not tamper["verify_ok"],
        "runs": [{"scenario_id": r.scenario_id, "deviation_id": r.deviation_id, "passed": r.passed,
                  "steps": [vars(s) for s in r.steps], "invariants": r.invariants, "proposed": r.proposed,
                  "final": r.final} for r in runs],
        "tamper": tamper,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return md, js
