"""Trend view over the deviation register (BR-10; SF-QA-001 §8, SF-QA-003 §6.2).

New in GxProof (M2). Two lists the monthly trend review needs and that a
single-deviation draft cannot show:

1. **Recurring root causes:** the same root-cause category on the same
   equipment two or more times in the 12 months before the review date.
2. **CAPAs judged not effective,** and CAPAs whose effectiveness check is
   overdue at the review date.

Counts come straight from the register; nothing is inferred.
"""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

_DUE = re.compile(r"due (\d{4}-\d{2}-\d{2})")
_CAPA = re.compile(r"CAPA-\d{4}-\d{4}")


def trend(data_dir: Path, as_of: date, window_days: int = 365) -> dict:
    with (Path(data_dir) / "records" / "past_deviations.csv").open(encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh)
                if 0 <= (as_of - date.fromisoformat(r["date_reported"])).days <= window_days]
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        if r["equipment"].strip() not in ("", "—", "-"):  # no equipment named: not "the same equipment"
            groups[(r["equipment"], r["root_cause_category"])].append(r)
    recurring = sorted(
        ({"equipment": eq, "root_cause_category": rc, "count": len(rs),
          "deviations": [r["deviation_id"] for r in rs],
          "capas": [c for r in rs for c in _CAPA.findall(r["capa"])]}
         for (eq, rc), rs in groups.items() if len(rs) >= 2),
        key=lambda g: (-g["count"], g["equipment"]))
    not_effective, overdue = [], []
    for r in rows:
        capas = _CAPA.findall(r["capa"])
        if not capas:
            continue
        eff = r["effectiveness_result"]
        item = {"capa": capas[0], "deviation_id": r["deviation_id"], "equipment": r["equipment"],
                "effectiveness": eff}
        if eff.lower().startswith("not effective"):
            not_effective.append(item)
        elif eff.lower().startswith("pending"):
            m = _DUE.search(eff)
            if m and date.fromisoformat(m.group(1)) < as_of:
                overdue.append({**item, "check_due": m.group(1)})
    return {"as_of": as_of.isoformat(), "window_days": window_days, "deviations": len(rows),
            "recurring": recurring, "not_effective": not_effective, "checks_overdue": overdue}


def render(t: dict) -> str:
    L = [f"Trend review as of {t['as_of']} — {t['deviations']} deviations in the previous {t['window_days']} days",
         "", "Recurring root causes (same equipment and root-cause category, 2 or more):"]
    for g in t["recurring"]:
        L.append(f"  {g['count']}×  {g['equipment']:<7} {g['root_cause_category']:<48} {', '.join(g['deviations'])}")
    L += ["", "CAPAs judged not effective:"]
    L += [f"  {c['capa']}  {c['deviation_id']}  {c['equipment']:<7} {c['effectiveness'][:90]}" for c in t["not_effective"]] or ["  none"]
    L += ["", "Effectiveness checks past their due date:"]
    L += [f"  {c['capa']}  {c['deviation_id']}  due {c['check_due']}" for c in t["checks_overdue"]] or ["  none"]
    return "\n".join(L)
