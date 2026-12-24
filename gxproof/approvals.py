"""Quality Unit approval gate (BR-08 to BR-10; SF-QA-001 §3, §9).

New in GxProof (M2). The pattern follows AeroProof AI's approval gate: the
state of every deviation draft is derived by replaying the hash-chained audit
log, and every refused attempt is written to the log as well.

Who may do what:

| Action | Allowed |
|---|---|
| ``open`` — have GxProof draft a deviation | QA officer or the approver |
| ``decide`` — approve, edit-and-approve or reject one item | the Quality Unit approver only |
| ``revise`` — submit a new revision of a rejected item | QA officer or the approver |
| ``signoff`` — close the deviation | the approver, and only when every item's latest revision is approved |
| ``disposition`` | nobody here: the Quality Unit decides under SF-QA-005, outside GxProof |

Refused, always: GxProof itself, a blank identity, anyone not on the roster,
a second decision on the same revision, any change after sign-off.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .audit import AuditLog
from .roster import SYSTEM_ACTOR, Roster
from .workflow import APPROVAL_ITEMS, draft_hash, item_summary

DECISIONS = ("approve", "edit", "reject")
DRAFTERS = ("qa_officer", "approver")


class GateRefused(Exception):
    """Raised (after logging) when an action is not allowed."""


@dataclass
class ItemState:
    item: str
    revision: int = 1
    proposed: str = ""
    status: str = "pending"  # pending | approved | rejected
    final: str = ""
    decided_by: str = ""
    decided_at: str = ""
    reason: str = ""


@dataclass
class DeviationState:
    deviation_id: str
    opened_by: str = ""
    draft_sha256: str = ""
    items: dict[str, ItemState] = field(default_factory=dict)
    closed: bool = False
    closed_by: str = ""
    refusals: int = 0

    @property
    def outstanding(self) -> list[str]:
        return [i for i, s in self.items.items() if s.status != "approved"]

    def to_dict(self) -> dict:
        return {
            "deviation_id": self.deviation_id, "opened_by": self.opened_by, "draft_sha256": self.draft_sha256,
            "closed": self.closed, "closed_by": self.closed_by, "refusals": self.refusals,
            "items": {k: vars(v) for k, v in self.items.items()},
        }


class Desk:
    """The Quality Unit's desk: opens drafts, records decisions, refuses everything else."""

    def __init__(self, log: AuditLog, roster: Roster) -> None:
        self.log = log
        self.roster = roster

    # ---- state ------------------------------------------------------------
    def states(self) -> dict[str, DeviationState]:
        out: dict[str, DeviationState] = {}
        for r in self.log.read():
            dev = r.get("deviation_id")
            if not dev:
                continue
            st = out.setdefault(dev, DeviationState(dev))
            ev = r["event"]
            if ev == "draft_opened":
                st.opened_by = r["actor"]
                st.draft_sha256 = r["draft_sha256"]
                st.items = {i: ItemState(i, 1, r["proposed"][i]) for i in r["items"]}
            elif ev == "decision":
                it = st.items[r["item"]]
                it.status = "rejected" if r["decision"] == "reject" else "approved"
                it.final = r.get("value", "") if it.status == "approved" else ""
                it.decided_by, it.decided_at, it.reason = r["actor"], r["ts"], r.get("reason", "")
            elif ev == "revision":
                st.items[r["item"]] = ItemState(r["item"], r["revision"], r["value"])
            elif ev == "signoff":
                st.closed, st.closed_by = True, r["actor"]
            elif ev == "refused":
                st.refusals += 1
        return out

    def get(self, deviation_id: str) -> DeviationState | None:
        return self.states().get(deviation_id)

    def pending(self) -> list[tuple[str, ItemState]]:
        return [(d, it) for d, st in self.states().items() if not st.closed
                for it in st.items.values() if it.status == "pending"]

    # ---- checks -----------------------------------------------------------
    def _refuse(self, action: str, actor: str, deviation_id: str, reason: str, **extra) -> None:
        self.log.append("refused", actor or "(blank)", deviation_id=deviation_id, action=action, reason=reason, **extra)
        raise GateRefused(f"{action} refused: {reason}")

    def _who(self, action: str, actor: str, deviation_id: str, allowed: tuple[str, ...], what: str) -> str:
        if not actor or not actor.strip():
            self._refuse(action, actor, deviation_id, "no identity given; every decision needs a named person "
                         "(SF-QA-001 §9)")
        if actor.strip().lower() == SYSTEM_ACTOR:
            self._refuse(action, actor, deviation_id, f"GxProof cannot {what}; a drafting tool never decides "
                         "(SF-QA-001 §9)")
        person = self.roster.get(actor)
        if person is None:
            self._refuse(action, actor, deviation_id, f"'{actor}' is not on the roster")
        if person.role not in allowed:
            need = "the Quality Unit approver (Head of QA, SF-QA-001 §3)" if allowed == ("approver",) else \
                "a QA officer or the Quality Unit approver"
            self._refuse(action, actor, deviation_id, f"{person.label} ({person.job_title}) cannot {what}; that needs {need}")
        return person.employee_id

    def _open_state(self, action: str, actor: str, deviation_id: str) -> DeviationState:
        st = self.get(deviation_id)
        if st is None or not st.items:
            self._refuse(action, actor, deviation_id, f"{deviation_id} has no draft; open it first")
        if st.closed:
            self._refuse(action, actor, deviation_id, f"{deviation_id} was signed off by {st.closed_by}; it is closed "
                         "and cannot change")
        return st

    # ---- actions ----------------------------------------------------------
    def open(self, draft: dict, by: str) -> DeviationState:
        dev = draft["deviation"]["deviation_id"]
        who = self._who("open", by, dev, DRAFTERS, "open a deviation draft")
        st = self.get(dev)
        if st is not None and st.items:
            self._refuse("open", who, dev, f"{dev} already has a draft (sha256 {st.draft_sha256[:12]}…)")
        self.log.append("draft_generated", SYSTEM_ACTOR, deviation_id=dev, requested_by=who,
                        draft_sha256=draft_hash(draft), backends=draft["backends"])
        self.log.append("draft_opened", who, deviation_id=dev, draft_sha256=draft_hash(draft),
                        items=list(APPROVAL_ITEMS), proposed={i: item_summary(draft, i) for i in APPROVAL_ITEMS},
                        status="awaiting Quality Unit decision")
        return self.get(dev)

    def decide(self, deviation_id: str, item: str, decision: str, by: str, reason: str = "",
               value: str = "") -> DeviationState:
        action = f"decide {item}"
        if item not in APPROVAL_ITEMS:
            self._refuse(action, by, deviation_id, f"'{item}' is not an item GxProof drafts for approval "
                         f"({', '.join(APPROVAL_ITEMS)}); batch disposition is decided by the Quality Unit under "
                         "SF-QA-005, outside GxProof")
        who = self._who(action, by, deviation_id, ("approver",), f"decide on the {item}")
        st = self._open_state(action, who, deviation_id)
        it = st.items[item]
        if decision not in DECISIONS:
            self._refuse(action, who, deviation_id, f"unknown decision '{decision}'; use {', '.join(DECISIONS)}")
        if it.status != "pending":
            self._refuse(action, who, deviation_id, f"{item} revision {it.revision} was already {it.status} by "
                         f"{it.decided_by} at {it.decided_at}; decisions are final — a QA officer must submit a new "
                         "revision to change it")
        if decision in ("reject", "edit") and not reason.strip():
            self._refuse(action, who, deviation_id, f"a {decision} needs a reason (SF-QA-001 §9)")
        if decision == "edit" and not value.strip():
            self._refuse(action, who, deviation_id, "an edit needs the edited value")
        final = value.strip() if decision == "edit" else (it.proposed if decision == "approve" else "")
        self.log.append("decision", who, deviation_id=deviation_id, item=item, revision=it.revision,
                        decision=decision, proposed=it.proposed, value=final, reason=reason.strip())
        return self.get(deviation_id)

    def revise(self, deviation_id: str, item: str, value: str, by: str, reason: str) -> DeviationState:
        action = f"revise {item}"
        who = self._who(action, by, deviation_id, DRAFTERS, f"revise the {item}")
        st = self._open_state(action, who, deviation_id)
        if item not in st.items:
            self._refuse(action, who, deviation_id, f"unknown item '{item}'")
        it = st.items[item]
        if it.status != "rejected":
            self._refuse(action, who, deviation_id, f"{item} revision {it.revision} is {it.status}; only a rejected "
                         "item is revised")
        if not value.strip() or not reason.strip():
            self._refuse(action, who, deviation_id, "a revision needs the new value and what changed")
        self.log.append("revision", who, deviation_id=deviation_id, item=item, revision=it.revision + 1,
                        value=value.strip(), reason=reason.strip())
        return self.get(deviation_id)

    def signoff(self, deviation_id: str, by: str) -> DeviationState:
        who = self._who("signoff", by, deviation_id, ("approver",), "sign off a deviation")
        st = self._open_state("signoff", who, deviation_id)
        if st.outstanding:
            detail = ", ".join(f"{i} ({st.items[i].status})" for i in st.outstanding)
            self._refuse("signoff", who, deviation_id, f"not every item is approved: {detail}")
        self.log.append("signoff", who, deviation_id=deviation_id,
                        final={i: st.items[i].final for i in st.items},
                        revisions={i: st.items[i].revision for i in st.items})
        return self.get(deviation_id)

    def record_disposition(self, deviation_id: str, by: str, disposition: str) -> None:
        """Always refused: GxProof lists options; the Quality Unit decides under SF-QA-005."""
        self._refuse("disposition", by, deviation_id, "batch disposition is decided by the Quality Unit under "
                     "SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9)",
                     attempted=disposition)


def check_invariants(log: AuditLog, roster: Roster) -> dict[str, bool | str]:
    """The M2 invariants over one audit log. Returns name → True, or a string saying what broke."""
    recs = log.read()
    out: dict[str, bool | str] = {}
    v = log.verify()
    out["chain verifies"] = True if v.ok else v.reason
    approvers = {p.employee_id for p in roster.with_role("approver")}
    bad = [r for r in recs if r["event"] in ("decision", "signoff") and r["actor"] not in approvers]
    out["every decision and sign-off is by a Quality Unit approver"] = True if not bad else \
        f"seq {bad[0]['seq']} by {bad[0]['actor']}"
    problems = []
    approved: dict[tuple[str, str], int] = {}
    latest: dict[tuple[str, str], int] = {}
    for r in recs:
        dev = r.get("deviation_id")
        if r["event"] == "draft_opened":
            for i in r["items"]:
                latest[(dev, i)] = 1
        elif r["event"] == "revision":
            latest[(dev, r["item"])] = r["revision"]
        elif r["event"] == "decision" and r["decision"] in ("approve", "edit"):
            approved[(dev, r["item"])] = r["revision"]
        elif r["event"] == "signoff":
            for (d, i), rev in latest.items():
                if d == dev and approved.get((d, i)) != rev:
                    problems.append(f"seq {r['seq']}: {dev} signed off with {i} revision {rev} not approved")
    out["no sign-off without every item's latest revision approved"] = True if not problems else problems[0]
    sys_dec = [r for r in recs if r["actor"] == SYSTEM_ACTOR and r["event"] not in ("draft_generated", "refused")]
    out["GxProof itself only drafts"] = True if not sys_dec else f"seq {sys_dec[0]['seq']}: {sys_dec[0]['event']}"
    disp = [r for r in recs if r["event"] not in ("refused",) and "disposition" in str(r.get("item", ""))]
    out["no disposition recorded"] = True if not disp else f"seq {disp[0]['seq']}"
    return out


def default_log(settings) -> AuditLog:
    return AuditLog(Path(settings.db_path).parent / "audit.jsonl")
