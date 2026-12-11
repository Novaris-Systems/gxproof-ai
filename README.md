# GxProof AI

Governed deviation investigation and CAPA copilot — an independent initiative by Novaris Systems.

> **Status: public prototype, not a client delivery. Not validated. Not for GMP use.** All data is synthetic: "Sahyadri Formulations" is a fictional tablet manufacturer, and every SOP, batch record, deviation, person and number in this repository was written for it. Built in milestones; each milestone is a reviewed pull request.

GxProof AI drafts a deviation investigation, impact assessment and CAPA with every statement cited to a source record, and only an authorised Quality Unit approver can sign it off. It never decides batch disposition. It is the second vertical in the "Proof" series after AeroProof AI and reuses its engine ([ADR 0001](docs/decisions/0001-engine-reuse.md)).

| Component | Milestone | State |
|---|---|---|
| Retrieval with cited answers over SOPs, batch-record extracts and the past-deviation register | M1 | **Done** — offline, no keys ([design note](docs/architecture/m1-retrieval.md)) |
| Workflow, Quality Unit approval gate, append-only audit log, trend view | M2 | Next |
| Evaluation harness over 20 scripted deviations | M3 | Planned |
| Public walkthrough page | M4 | Planned |

## M1 result

Done when: 10 sample questions return the right source at rank 1–3.

| Question set | All sources searched together | Within the question's source type (`--kind`) |
|---|---|---|
| 10 sample questions (gate) | 9/10 — Q10 at rank 5 | **10/10** |
| 12 held-out questions | 10/12 — H03, H10 | 12/12 |

The first run scored 7/10; what changed and why — and why Q10 was not forced through — is in the [design note](docs/architecture/m1-retrieval.md). Tables: [final run](evals/results/m1-retrieval-check.md) · [first run](evals/results/m1-retrieval-check-first-run.md) · [held-out](evals/results/m1-holdout-check.md) · [ablation](evals/results/m1-ablation.md).

## Quick start

Requires Python 3.10+. No API keys needed.

```bash
git clone https://github.com/Novaris-Systems/gxproof-ai.git
cd gxproof-ai
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m gxproof ingest
python -m gxproof status
python -m gxproof search "punch inspection interval and wear limit" --kind sop
python -m gxproof ask "What did the 14:00 hardness check show for batch SF-24117?" --trace-dir traces/
python -m gxproof search "hardness failure after turret speed increase" --kind deviation
python -m gxproof check                               # the M1 gate; writes evals/results/
python -m pytest -q
```

`--kind` restricts a search to `sop`, `batch_record` or `deviation`. Without it, all sources are ranked together.

To answer with Claude instead of returning passages verbatim: `pip install anthropic`, copy `.env.example` to `.env`, set `GXPROOF_LLM=anthropic` and your `ANTHROPIC_API_KEY`. The system prompt restricts answers to the retrieved passages, requires an `[S<n>]` citation on every factual sentence, and forbids stating a classification, root cause, CAPA approval or disposition as a decision. The trace records which passages were cited, which were retrieved but unused, and any citation to a passage that was never retrieved. This path is wired but has not yet been run with a key.

## Repository layout

```
gxproof/                  application package
  config, chunking, glossary, embeddings, store, records, ingest, retrieve, llm, rag   (M1)
  sample_check, cli
data/sops/                   12 synthetic SOPs + about-this-knowledge-base
data/batch_records/          3 BMR extracts (SF-24117 is the M2 demo batch)
data/records/                past_deviations.csv (indexed) · equipment.csv, equipment_log.csv,
                             training_records.csv (structured data for M2, not indexed)
data/glossary.json           plant codes and abbreviations used for retrieval expansion
scripts/generate_synthetic_data.py   seeded generator for data/records; CI checks the files match it
scripts/m1_ablation.py       every retrieval option on both question sets
evals/                       M1 sample and held-out questions; results/ committed
docs/requirements/           product requirements and guardrails
docs/architecture/           one design note per milestone
docs/decisions/              architecture decision records
tests/                       pytest suite (offline)
```

## Responsible use and boundaries

- Drafting support only. The system recommends; a Quality Unit approver decides. No batch disposition is ever made by the system.
- Every output carries the banner "public prototype, not validated, not for GMP use".
- Synthetic data only. No real SOP, batch record, deviation report or company text was used. Any resemblance of a fictional name or number to a real one is coincidental.
- Not validated. No computerised-system validation, Part 11 / Annex 11 controls or electronic signatures. Validation documentation for any real deployment would be produced with a GMP validation partner.
- Credentials stay with the repository owner and are never committed.

The regulatory context for these choices is summarised in [docs/requirements](docs/requirements/README.md#5-why-the-quality-unit-gate-is-the-centre-of-the-design).

## Project ownership

Novaris Systems — independent initiative
Project Owner: Ruba Anwar, Founder & Brand Director
