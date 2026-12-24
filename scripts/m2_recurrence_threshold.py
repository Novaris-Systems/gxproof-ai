"""How the recurrence rule in gxproof/evidence.py was chosen — on the register only.

SF-QA-001 §8 calls a deviation recurrent when it has the same failure mode on
the same equipment within 12 months. The register records each deviation's
root cause, so pairs of past deviations on the same equipment can be labelled
"same failure mode" (identical recorded root cause) or not. This script
scores candidate rules on those pairs. It uses no M2 scenario and no expected
answer, and was run before the scenarios were.

    python scripts/m2_recurrence_threshold.py   # → evals/results/m2-recurrence-threshold.md
"""

from __future__ import annotations

import csv
import itertools
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gxproof.config import REPO_ROOT, get_settings  # noqa: E402
from gxproof.glossary import expand  # noqa: E402
from gxproof.ingest import ingest  # noqa: E402
from gxproof.retrieve import Retriever  # noqa: E402


def main() -> int:
    s = replace(get_settings(), db_path=Path(tempfile.mkdtemp()) / "index.sqlite", embedder="tfidf")
    ingest(s)
    r = Retriever(s)
    with (REPO_ROOT / "data" / "records" / "past_deviations.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    vecs = np.asarray(r.embedder.embed([expand(f"{x['category']}. {x['description']}") for x in rows]))
    r.close()
    sim = vecs @ vecs.T
    pairs = [(i, j) for i, j in itertools.combinations(range(len(rows)), 2)
             if rows[i]["equipment"] == rows[j]["equipment"] and rows[i]["equipment"] not in ("", "—")]
    truth = np.array([rows[i]["root_cause"] == rows[j]["root_cause"] for i, j in pairs])
    same_cat = np.array([rows[i]["category"] == rows[j]["category"] for i, j in pairs])
    s_ij = np.array([sim[i, j] for i, j in pairs])
    rules = [(f"similarity ≥ {t:.2f}", s_ij >= t) for t in (0.30, 0.40, 0.45, 0.50)]
    rules += [("same category", same_cat),
              ("same category, or similarity ≥ 0.45 (chosen)", same_cat | (s_ij >= 0.45))]
    lines = ["# M2 recurrence rule — chosen on the deviation register", "",
             f"{len(pairs)} pairs of past deviations on the same equipment; {int(truth.sum())} share a recorded root "
             "cause (taken as 'same failure mode'). Embedder: TF-IDF. No scenario or expected answer was used.", "",
             "| Rule | Recall | Precision |", "|---|---|---|"]
    for name, pred in rules:
        tp, fp, fn = int((pred & truth).sum()), int((pred & ~truth).sum()), int((~pred & truth).sum())
        lines.append(f"| {name} | {tp / (tp + fn):.3f} | {tp / (tp + fp):.3f} |")
    lines += ["", "Missing a recurrence costs more than flagging one the reviewer dismisses (SF-QA-001 §8 requires the "
              "earlier CAPA to be reviewed), so the rule with full recall was chosen. On the register the similarity term adds nothing (every same-failure pair "
              "already shares a category); it is kept for new reports where the same failure mode is recorded under a "
              "different category, at a precision cost of 0.001 here. The register's descriptions are "
              "templated, so similarity separates failure modes more cleanly here than it will on new, free-text "
              "reports; M3 measures that on the 20 scenarios.", ""]
    out = REPO_ROOT / "evals" / "results" / "m2-recurrence-threshold.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
