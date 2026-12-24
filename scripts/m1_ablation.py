#!/usr/bin/env python3
"""M1 retrieval ablation: every combination of the three retrieval options, on both question sets.

Written so the choice of defaults can be checked rather than taken on trust.
For each configuration it builds a fresh index in a temporary directory and
runs the 10 sample questions (the M1 gate) and the 12 held-out questions.

    python scripts/m1_ablation.py            # prints and writes evals/results/m1-ablation.md
"""

from __future__ import annotations

import itertools
import sys
import tempfile
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gxproof.config import REPO_ROOT, Settings  # noqa: E402
from gxproof.ingest import ingest  # noqa: E402
from gxproof.sample_check import run_check  # noqa: E402

SAMPLE = REPO_ROOT / "evals" / "m1_sample_questions.json"
HOLDOUT = REPO_ROOT / "evals" / "m1_holdout_questions.json"
OUT = REPO_ROOT / "evals" / "results" / "m1-ablation.md"


def main() -> int:
    base = Settings(embedder="tfidf", llm="none")
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for hw, rec, boost in itertools.product((1, 2, 3), ("full", "values"), (0.0, 0.1, 0.2)):
            s = replace(base, db_path=Path(tmp) / f"idx-{hw}-{rec}.sqlite", heading_weight=hw, record_embed=rec, id_boost=boost)
            if boost == 0.0:  # index does not depend on the boost; build once per (hw, rec)
                ingest(s)
            a = run_check(s, SAMPLE)
            b = run_check(s, HOLDOUT)
            miss_a = [c.id for c in a.cases if not c.passed]
            miss_b = [c.id for c in b.cases if not c.passed]
            rows.append((hw, rec, boost, a.passed, len(a.cases), b.passed, len(b.cases), miss_a, miss_b))
    lines = [
        "# M1 retrieval ablation",
        "",
        "> GxProof AI — public prototype, not validated, not for GMP use. Synthetic data only.",
        "",
        f"Generated {datetime.now(timezone.utc).replace(microsecond=0).isoformat()} by `scripts/m1_ablation.py`. "
        "TF-IDF embedder, offline. Pass = an expected source at rank 1–3.",
        "",
        "| Heading weight | Record embedding | ID boost | Sample (gate) | Held-out | Sample misses | Held-out misses |",
        "|---|---|---|---|---|---|---|",
    ]
    for hw, rec, boost, pa, na, pb, nb, ma, mb in rows:
        lines.append(f"| {hw} | {rec} | {boost} | {pa}/{na} | {pb}/{nb} | {', '.join(ma) or '—'} | {', '.join(mb) or '—'} |")
    lines.append("")
    text = "\n".join(lines)
    print(text)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
