"""M1 acceptance check: do the sample questions return the right source at rank 1–3?

This is the milestone's "done when" test, not the M3 evaluation harness.
It reads ``evals/m1_sample_questions.json``, runs each question through the
same retriever the CLI uses, and reports the rank at which the first
acceptable source appeared (or that it did not appear). Results are
written as markdown and JSON so they can be committed and reviewed; a
question that misses is shown as a failure, never dropped.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .config import BANNER, REPO_ROOT, Settings, get_settings
from .retrieve import Retriever

QUESTIONS_PATH = REPO_ROOT / "evals" / "m1_sample_questions.json"
RESULTS_DIR = REPO_ROOT / "evals" / "results"
PASS_RANK = 3


@dataclass(frozen=True)
class CaseResult:
    id: str
    question: str
    source_kind: str
    expected: list[str]
    rank: int | None  # 1-based rank of the first acceptable chunk, searching all sources; None if not in top-k
    top: list[tuple[str, float]]  # (chunk_id, score) for the top-k actually returned, all sources
    rank_typed: int | None  # same, searching only the question's own source type (as --kind does)

    @property
    def passed(self) -> bool:
        return self.rank is not None and self.rank <= PASS_RANK

    @property
    def passed_typed(self) -> bool:
        return self.rank_typed is not None and self.rank_typed <= PASS_RANK


@dataclass(frozen=True)
class CheckReport:
    generated_at: str
    embedder: str
    top_k: int
    pass_rank: int
    settings_line: str
    cases: list[CaseResult]

    @property
    def passed(self) -> int:
        return sum(c.passed for c in self.cases)

    @property
    def passed_typed(self) -> int:
        return sum(c.passed_typed for c in self.cases)


def _rank(hits, expected: list[str]) -> int | None:
    return next((i for i, h in enumerate(hits, start=1) if h.chunk.chunk_id in expected), None)


def load_questions(path: Path = QUESTIONS_PATH) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def run_check(settings: Settings | None = None, path: Path = QUESTIONS_PATH, top_k: int = 5) -> CheckReport:
    settings = settings or get_settings()
    r = Retriever(settings)
    results: list[CaseResult] = []
    try:
        for case in load_questions(path):
            hits = r.search(case["question"], top_k=top_k, min_score=0.0)
            typed = r.search(case["question"], top_k=top_k, min_score=0.0, kinds=[case["source_kind"]])
            results.append(
                CaseResult(
                    id=case["id"],
                    question=case["question"],
                    source_kind=case["source_kind"],
                    expected=list(case["expected"]),
                    rank=_rank(hits, case["expected"]),
                    top=[(h.chunk.chunk_id, round(h.score, 4)) for h in hits],
                    rank_typed=_rank(typed, case["expected"]),
                )
            )
    finally:
        r.close()
    return CheckReport(
        generated_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        embedder=settings.embedder,
        top_k=top_k,
        pass_rank=PASS_RANK,
        settings_line=(f"heading weight {settings.heading_weight}, record embedding `{settings.record_embed}`, "
                       f"ID boost {settings.id_boost}"),
        cases=results,
    )


def render_markdown(rep: CheckReport) -> str:
    settings_line = rep.settings_line
    lines = [
        "# M1 retrieval check — sample questions",
        "",
        f"> {BANNER}",
        "",
        f"Generated {rep.generated_at} · embedder `{rep.embedder}` · {settings_line} · offline, no API keys · "
        f"pass = an acceptable source at rank 1–{rep.pass_rank} (top {rep.top_k} retrieved).",
        "",
        f"**All sources searched together: {rep.passed}/{len(rep.cases)} passed.** "
        f"**Searched within the question's source type (`--kind`): {rep.passed_typed}/{len(rep.cases)} passed.**",
        "",
        "| # | Question | Source type | Expected (any) | Rank, all sources | Rank, own source type | Top hit, all sources |",
        "|---|---|---|---|---|---|---|",
    ]

    def cell(rank: int | None, ok: bool) -> str:
        shown = str(rank) if rank is not None else f"not in top {rep.top_k}"
        return shown if ok else f"**{shown} — FAIL**"

    for c in rep.cases:
        top1 = f"`{c.top[0][0]}` ({c.top[0][1]:.3f})" if c.top else "—"
        exp = "<br>".join(f"`{e}`" for e in c.expected)
        lines.append(
            f"| {c.id} | {c.question} | {c.source_kind} | {exp} | {cell(c.rank, c.passed)} | "
            f"{cell(c.rank_typed, c.passed_typed)} | {top1} |"
        )
    failures = [c for c in rep.cases if not (c.passed and c.passed_typed)]
    lines += ["", "## Failures", ""]
    if not failures:
        lines.append("None in this run.")
    for c in failures:
        lines.append(f"- **{c.id}** (all sources) — returned: " + ", ".join(f"`{cid}` ({s:.3f})" for cid, s in c.top))
    lines.append("")
    return "\n".join(lines)


def write_results(rep: CheckReport, out_dir: Path = RESULTS_DIR, name: str = "m1-retrieval-check") -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / f"{name}.md"
    js = out_dir / f"{name}.json"
    md.write_text(render_markdown(rep), encoding="utf-8")
    payload = {**asdict(rep), "passed": rep.passed, "passed_typed": rep.passed_typed, "total": len(rep.cases)}
    js.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return md, js
