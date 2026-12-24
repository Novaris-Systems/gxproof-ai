"""Command-line interface.

Adapted from aeroproof-ai @ 4e4e560 (aeroproof/cli.py). M1: retrieval
commands. M2: the deviation workflow and the Quality Unit approval gate.
Evaluation commands arrive with M3.

    python -m gxproof ingest                  # index SOPs, batch records, deviation register
    python -m gxproof status                  # what is indexed, which back-ends are active
    python -m gxproof search "<query>"        # top-k passages with scores  [--kind sop|batch_record|deviation]
    python -m gxproof ask "<question>"        # retrieve + answer with [S<n>] citations + trace
    python -m gxproof check                   # M1 acceptance: sample questions, rank 1–3

    python -m gxproof draft S01 --by QA-11    # draft classification, investigation, CAPA; open it for decision
    python -m gxproof show DEV-2026-0124      # the draft, as the approver reads it
    python -m gxproof pending                 # items awaiting the Quality Unit
    python -m gxproof decide DEV-2026-0124 classification approve --by QA-02
    python -m gxproof decide DEV-2026-0124 investigation reject --by QA-02 --reason "..."
    python -m gxproof revise DEV-2026-0124 investigation --value "..." --reason "..." --by QA-11
    python -m gxproof signoff DEV-2026-0124 --by QA-02
    python -m gxproof audit                   # verify the hash chain and print the log
    python -m gxproof trend --as-of 2026-12-24  # recurring root causes, CAPAs not effective (BR-10)
    python -m gxproof runall                  # M2 done-when: 20 scripted runs → evals/results/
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


# ---------------------------------------------------------------------------
# M2: workflow and approval gate
# ---------------------------------------------------------------------------
def _desk():
    from .approvals import Desk, default_log
    from .roster import load_roster

    s = get_settings()
    return Desk(default_log(s), load_roster(s.data_dir)), s


def _drafts_dir(s) -> Path:
    return Path(s.db_path).parent / "drafts"


def _cmd_draft(args: argparse.Namespace) -> int:
    import json

    from .approvals import GateRefused
    from .m2_runs import SCENARIOS_PATH
    from .workflow import build_draft, find_deviation, item_summary

    desk, s = _desk()
    dev = find_deviation(Path(args.file) if args.file else SCENARIOS_PATH, args.deviation)
    draft = build_draft(dev, s)
    try:
        st = desk.open(draft, args.by)
    except GateRefused as exc:
        print(exc, file=sys.stderr)
        return 3
    d = _drafts_dir(s)
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{dev['deviation_id']}.json").write_text(json.dumps(draft, indent=2, ensure_ascii=False), encoding="utf-8")
    _banner()
    print(f"{dev['deviation_id']} drafted and opened by {st.opened_by}; awaiting the Quality Unit approver.")
    for item in st.items:
        print(f"  {item:<15} proposed: {item_summary(draft, item)}")
    print(f"\nRead it: python -m gxproof show {dev['deviation_id']}")
    return 0


def _cmd_show(args: argparse.Namespace) -> int:
    import json

    from .workflow import render_markdown

    _, s = _desk()
    path = _drafts_dir(s) / f"{args.deviation.upper()}.json"
    if not path.exists():
        raise FileNotFoundError(f"No draft for {args.deviation}; run: python -m gxproof draft {args.deviation} --by QA-11")
    print(render_markdown(json.loads(path.read_text(encoding="utf-8"))))
    return 0


def _cmd_pending(args: argparse.Namespace) -> int:
    desk, _ = _desk()
    _banner()
    rows = desk.pending()
    if not rows:
        print("Nothing awaiting a decision.")
        return 0
    for dev, it in rows:
        print(f"  {dev}  {it.item:<15} revision {it.revision}  proposed: {it.proposed}")
    return 0


def _gate(fn) -> int:
    from .approvals import GateRefused

    try:
        st = fn()
    except GateRefused as exc:
        print(exc, file=sys.stderr)
        return 3
    for it in st.items.values():
        print(f"  {it.item:<15} r{it.revision} {it.status}" + (f" → {it.final}" if it.final else ""))
    if st.closed:
        print(f"  closed — signed off by {st.closed_by}")
    return 0


def _cmd_decide(args: argparse.Namespace) -> int:
    desk, _ = _desk()
    return _gate(lambda: desk.decide(args.deviation.upper(), args.item, args.decision, args.by, args.reason or "",
                                     args.value or ""))


def _cmd_revise(args: argparse.Namespace) -> int:
    desk, _ = _desk()
    return _gate(lambda: desk.revise(args.deviation.upper(), args.item, args.value, args.by, args.reason))


def _cmd_signoff(args: argparse.Namespace) -> int:
    desk, _ = _desk()
    return _gate(lambda: desk.signoff(args.deviation.upper(), args.by))


def _cmd_audit(args: argparse.Namespace) -> int:
    desk, _ = _desk()
    v = desk.log.verify()
    print(f"{desk.log.path}: {v.records} records — {'OK, ' if v.ok else 'FAILED: '}{v.reason}")
    if args.show:
        for r in desk.log.read():
            extra = r.get("item") or r.get("action") or ""
            print(f"  {r['seq']:>4} {r['ts']} {r['event']:<16} {r['actor']:<11} {r.get('deviation_id', ''):<14} {extra} "
                  f"{r.get('decision', '')} {r.get('reason', '')[:70]}")
    return 0 if v.ok else 5


def _cmd_trend(args: argparse.Namespace) -> int:
    from datetime import date

    from .trend import render, trend

    s = get_settings()
    _banner()
    print(render(trend(s.data_dir, date.fromisoformat(args.as_of) if args.as_of else date.today())))
    return 0


def _cmd_runall(args: argparse.Namespace) -> int:
    from .m2_runs import RESULTS_DIR, render_results, run_all, tamper_demo, write_results
    from .roster import load_roster

    s = get_settings()
    out = Path(args.out) if args.out else RESULTS_DIR
    runs = run_all(s, out_dir=Path(args.logs) if args.logs else None,
                   drafts_dir=None if args.no_write else out / "m2-drafts")
    tamper = tamper_demo(next(r for r in runs if r.scenario_id == "S01"), load_roster(s.data_dir))
    if args.no_write:
        print(render_results(runs, tamper, s))
    else:
        md, js = write_results(runs, tamper, s, out)
        print(f"Written: {md}\n         {js}\n         {out / 'm2-drafts'}/")
    ok = all(r.passed for r in runs) and not tamper["verify_ok"]
    print(f"{sum(r.passed for r in runs)}/{len(runs)} runs pass; tamper detected: {not tamper['verify_ok']}")
    return 0 if ok else 4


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

    p = sub.add_parser("draft", help="draft a deviation (scenario id or DEV number) and open it for decision")
    p.add_argument("deviation")
    p.add_argument("--by", required=True, help="QA officer employee number, e.g. QA-11")
    p.add_argument("--file", default=None, help="deviation file (default data/scenarios/deviations.json)")
    p.set_defaults(fn=_cmd_draft)

    p = sub.add_parser("show", help="print a draft as the approver reads it")
    p.add_argument("deviation")
    p.set_defaults(fn=_cmd_show)

    sub.add_parser("pending", help="items awaiting the Quality Unit approver").set_defaults(fn=_cmd_pending)

    p = sub.add_parser("decide", help="Quality Unit decision on one item")
    p.add_argument("deviation")
    p.add_argument("item", help="classification | investigation | capa")
    p.add_argument("decision", choices=["approve", "edit", "reject"])
    p.add_argument("--by", required=True)
    p.add_argument("--reason", default="")
    p.add_argument("--value", default="", help="the edited value (edit only)")
    p.set_defaults(fn=_cmd_decide)

    p = sub.add_parser("revise", help="submit a new revision of a rejected item")
    p.add_argument("deviation")
    p.add_argument("item")
    p.add_argument("--value", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--by", required=True)
    p.set_defaults(fn=_cmd_revise)

    p = sub.add_parser("signoff", help="close a deviation (Quality Unit approver, all items approved)")
    p.add_argument("deviation")
    p.add_argument("--by", required=True)
    p.set_defaults(fn=_cmd_signoff)

    p = sub.add_parser("audit", help="verify the audit log's hash chain")
    p.add_argument("--show", action="store_true", help="also print every record")
    p.set_defaults(fn=_cmd_audit)

    p = sub.add_parser("trend", help="recurring root causes and CAPAs not effective (monthly trend review)")
    p.add_argument("--as-of", default=None, help="review date YYYY-MM-DD (default today)")
    p.set_defaults(fn=_cmd_trend)

    p = sub.add_parser("runall", help="M2 done-when: run the 20 scripted deviations through the gate")
    p.add_argument("--out", default=None, help="results directory (default evals/results)")
    p.add_argument("--logs", default=None, help="keep the per-run audit logs in this directory")
    p.add_argument("--no-write", action="store_true")
    p.set_defaults(fn=_cmd_runall)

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
