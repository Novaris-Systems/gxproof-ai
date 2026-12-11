"""Command-line interface (M1).

Adapted from aeroproof-ai @ 4e4e560 (aeroproof/cli.py), M1 commands only;
workflow, approval and evaluation commands arrive with M2 and M3.

    python -m gxproof ingest                  # index SOPs, batch records, deviation register
    python -m gxproof status                  # what is indexed, which back-ends are active
    python -m gxproof search "<query>"        # top-k passages with scores  [--kind sop|batch_record|deviation]
    python -m gxproof ask "<question>"        # retrieve + answer with [S<n>] citations + trace
    python -m gxproof check                   # M1 acceptance: sample questions, rank 1–3
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import BANNER, get_settings


def _banner() -> None:
    print(f"[{BANNER}]\n")


def _cmd_ingest(args: argparse.Namespace) -> int:
    from .ingest import ingest

    report = ingest(get_settings())
    print(f"Indexed {report.documents} documents / {report.chunks} chunks")
    print("  " + ", ".join(f"{k}: {v}" for k, v in sorted(report.by_kind.items())))
    print(f"Embedder: {report.embedder}   DB: {report.db_path}")
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    from .store import ChunkStore

    s = get_settings()
    _banner()
    print(f"Data directory : {s.data_dir}")
    print(f"Index          : {s.db_path} ({'present' if s.db_path.exists() else 'missing — run ingest'})")
    print(f"Embedder       : {s.embedder}")
    print(f"LLM            : {s.llm}" + (f" ({s.anthropic_model})" if s.llm == "anthropic" else " (extractive, no key needed)"))
    if s.db_path.exists():
        store = ChunkStore(s.db_path)
        for doc_id, kind, _source, title, n in store.list_documents():
            print(f"  - [{kind:<12}] {doc_id:<44} {n:>4} chunks  {title}")
        store.close()
    return 0


def _kinds(args: argparse.Namespace) -> list[str] | None:
    return args.kind or None


def _cmd_search(args: argparse.Namespace) -> int:
    from .retrieve import Retriever

    r = Retriever(get_settings())
    try:
        hits = r.search(args.query, top_k=args.top_k, kinds=_kinds(args))
    finally:
        r.close()
    _banner()
    if not hits:
        print("No passages above the minimum score.")
        return 1
    for i, h in enumerate(hits, start=1):
        c = h.chunk
        print(f"[S{i}] score={h.score:.3f}  ({c.kind}) {c.title} › {c.heading}")
        print(f"      id: {c.chunk_id}   source: {c.source}")
        preview = c.text.strip().replace("\n", " ")
        print(f"      {preview[:240]}{'…' if len(preview) > 240 else ''}")
    return 0


def _cmd_ask(args: argparse.Namespace) -> int:
    from .rag import ask, save_trace

    trace = ask(args.question, get_settings(), top_k=args.top_k, kinds=_kinds(args))
    _banner()
    print(trace.answer)
    print()
    print("Sources:")
    for ref in trace.retrieved:
        flag = "" if ref.label in trace.citations_used else "  (retrieved, not cited)"
        print(f"  [{ref.label}] ({ref.kind}) {ref.title} › {ref.heading}  id={ref.chunk_id}  score={ref.score}{flag}")
    if trace.invalid_citations:
        print(f"  ⚠ answer cites labels that were not retrieved: {', '.join(trace.invalid_citations)}")
    if args.trace_dir:
        path = save_trace(trace, Path(args.trace_dir))
        print(f"\nTrace written: {path}")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    from .sample_check import RESULTS_DIR, render_markdown, run_check, write_results

    from .sample_check import QUESTIONS_PATH

    rep = run_check(get_settings(), Path(args.questions) if args.questions else QUESTIONS_PATH)
    print(render_markdown(rep))
    if not args.no_write:
        md, js = write_results(rep, Path(args.out) if args.out else RESULTS_DIR, args.name)
        print(f"Written: {md}\n         {js}")
    n = len(rep.cases)
    worst = min(rep.passed, rep.passed_typed) / n if n else 0.0
    return 0 if worst >= args.fail_under else 4


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gxproof",
        description="GxProof AI — governed deviation and CAPA copilot (public prototype, not for GMP use)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("ingest", help="build the index from data/").set_defaults(fn=_cmd_ingest)
    sub.add_parser("status", help="show index and back-end status").set_defaults(fn=_cmd_status)

    for name, fn, helptext in (
        ("search", _cmd_search, "retrieve top-k passages for a query"),
        ("ask", _cmd_ask, "retrieve, answer with citations, and emit a trace"),
    ):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("query" if name == "search" else "question")
        p.add_argument("--top-k", type=int, default=None)
        p.add_argument("--kind", action="append", choices=["sop", "batch_record", "deviation"],
                       help="restrict to a source kind (repeatable)")
        if name == "ask":
            p.add_argument("--trace-dir", default=None, help="directory to write the JSON trace into")
        p.set_defaults(fn=fn)

    p = sub.add_parser("check", help="M1 acceptance check: sample questions must hit the right source at rank 1–3")
    p.add_argument("--out", default=None, help="results directory (default evals/results)")
    p.add_argument("--no-write", action="store_true")
    p.add_argument("--questions", default=None, help="question file (default evals/m1_sample_questions.json)")
    p.add_argument("--name", default="m1-retrieval-check", help="results file stem")
    p.add_argument("--fail-under", type=float, default=0.0,
                   help="exit 4 if either pass rate (all sources / own source type) is below this (0..1)")
    p.set_defaults(fn=_cmd_check)

    args = parser.parse_args(argv)
    try:
        return int(args.fn(args))
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:  # output piped into head/less and closed early
        return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
