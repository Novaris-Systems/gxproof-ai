"""Who is who at Sahyadri Formulations (fictional), for the approval gate.

New in GxProof. Identity here is an employee number checked against
``data/roster.csv``, not a sign-in: a real deployment puts authentication in
front and keeps these role checks unchanged.

``gxproof_role`` is what the gate looks at:

- ``approver`` — the Quality Unit approver (SF-QA-001 §3, §9: the Head of QA
  approves classification, investigation report, CAPA and closure);
- ``qa_officer`` — proposes, drafts and revises; never approves;
- everyone else — named in records; can neither approve nor draft.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

SYSTEM_ACTOR = "gxproof-ai"


@dataclass(frozen=True)
class Person:
    employee_id: str
    name: str
    job_title: str
    role: str

    @property
    def label(self) -> str:
        return f"{self.employee_id} {self.name}"


class Roster:
    def __init__(self, path: Path) -> None:
        with Path(path).open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.people = {
            r["employee_id"].strip(): Person(r["employee_id"].strip(), r["name"].strip(), r["job_title"].strip(),
                                             r["gxproof_role"].strip())
            for r in rows
        }

    def get(self, employee_id: str | None) -> Person | None:
        if not employee_id:
            return None
        return self.people.get(employee_id.strip().upper())

    def name(self, employee_id: str) -> str:
        p = self.get(employee_id)
        return p.name if p else employee_id

    def with_role(self, role: str) -> list[Person]:
        return [p for p in self.people.values() if p.role == role]


def load_roster(data_dir: Path) -> Roster:
    return Roster(Path(data_dir) / "roster.csv")
