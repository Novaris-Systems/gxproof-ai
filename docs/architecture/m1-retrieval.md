# M1 — Retrieval with Cited Answers over SOPs, Batch Records and Past Deviations

**Status:** implemented and tested offline (no API keys). The Anthropic and Voyage code paths are wired but have not been run in CI.

**Done when (from the build brief):** 10 sample questions return the right source at rank 1–3.

**Result:** 10/10 when each question is searched within its source type (SOPs, batch records or the deviation register — how `--kind` and the M2 workflow search). 9/10 when all sources are searched together; Q10 is the failure, at rank 5. Details and the held-out check are below; the generated tables are in [`evals/results/`](../../evals/results/).

## What was built

```
data/sops/*.md                 12 SOPs + about   ─┐  split on headings → windows of 900 chars, 150 overlap
data/batch_records/*.md        3 BMR extracts    ─┤
data/records/past_deviations.csv  200 rows       ─┘  one chunk per row, id = deviation number
        │
        │  embed( title + heading ×2 + text + glossary expansion )      [TF-IDF, offline]
        ▼
SQLite  documents(kind) / chunks(embedding BLOB) / meta
        │
query ──┤  expand → embed → cosine → + 0.1 if chunk contains a record id named in the query
        │  optional filter: --kind sop | batch_record | deviation
        ▼
LLM  none (verbatim passages)  |  anthropic (answer only from [S1..Sn], cite every fact)
        ▼
AnswerTrace { question, answer, retrieved[kind, chunk_id, source, score], citations_used,
              uncited_labels, invalid_citations, banner }
```

- **Every passage resolves to something a QA reviewer can open.** SOP and BMR chunks carry the file and heading path (`sf-pr-003-tablet-compression-and-in-process-controls#006`, "6. Changes During the Run"). A deviation is cited by its own number (`past-deviations#DEV-2026-0040`), and its text is a fixed rendering of the CSV row's fields, so it can be checked against the CSV line by eye.
- **Equipment logs and training records are not indexed.** They are structured lookups for M2 ("was OP-117 trained on SF-PR-003 version 5 on 2026-11-26?"), which a similarity search should not answer.
- **The banner "public prototype, not validated, not for GMP use" is in every CLI output and every trace.**

## The synthetic plant

Sahyadri Formulations is a fictional tablet plant. Everything in `data/` was written for this repository; nothing was copied from a real company. `scripts/generate_synthetic_data.py` produces the four CSVs from a fixed seed, and CI fails if the committed files differ from its output. Some rows are written by hand because the demo depends on them:

- **Batch SF-24117** (paracetamol 500 mg, compression line 2): hardness failed at the 14:00 check after the operator raised turret speed from 30 to 38 rpm without the supervisor approval that SF-PR-003 version 5 requires. The operator's training on version 5 is overdue. Granule moisture was low but within limit, punch wear within limit, hardness tester in calibration. This is the M2 demo scenario.
- **DEV-2026-0040:** the earlier speed-change failure on the same press whose CAPA produced SF-PR-003 version 5. Its effectiveness check is still pending (due 2026-12-15), so SF-24117 is a recurrence the trend view should flag.
- **Four "superseded SOP revision" deviations** (2024–2026) whose CAPAs were judged not effective in turn — a systemic training-control gap for the trend view.

`tests/test_data_integrity.py` checks that the SOPs, register, logs, training records and BMRs agree (for example, the HT-02 calibration due date in the BMR matches the equipment log).

## How the result was reached — including what changed after the first run

The ten sample questions and their expected sources were written before the first run and were not changed afterwards.

1. **First run** (AeroProof's defaults: heading weight 1, no identifier boost): **7/10**. Failures: Q01 (deviation classification), Q08 (LOD of batch SF-24117), Q10 (past deviations about superseded SOP revisions). Reproducible with `GXPROOF_HEADING_WEIGHT=1 GXPROOF_ID_BOOST=0`; the output is in [`m1-retrieval-check-first-run.md`](../../evals/results/m1-retrieval-check-first-run.md) (same 7/10 and same failures; within source type it scores 9/10).
2. **Held-out set frozen.** Before changing anything, 12 more questions were written with expected sources taken from the documents themselves ([`m1_holdout_questions.json`](../../evals/m1_holdout_questions.json)). Baseline: 6/12. Three of the six misses (H07, H08, H09) were questions naming a batch number — the same weakness as Q08, which suggested a general fix rather than a one-question patch.
3. **Three switchable options added**, each with a general reason:
   - *Identifier boost.* QA users anchor questions on record numbers. In a long chunk a batch number is one token among hundreds, so TF-IDF dilutes it. When the query names a batch, deviation, CAPA, change control or SOP number, chunks containing it get +0.1. Equipment and product codes are excluded because they occur in hundreds of records.
   - *Heading weight.* Repeating the section heading in the embedded text weights it more — standard field weighting. Headings such as "5.2 Major" carry the topic when the clause body never repeats the word.
   - *Record embedding without field labels.* Tested because the labels repeated on 200 rows ("Root cause:", "CAPA:") could dilute those words for SOP queries.
4. **Ablation over all 18 combinations, on both sets** ([`m1-ablation.md`](../../evals/results/m1-ablation.md)). Chosen: **heading weight 2, identifier boost 0.1, labels kept** — the simplest setting that improved both sets (sample 7→9, held-out 6→10). Heading weight 3 with label-free records scored 11/12 on the held-out set but was not chosen: picking the best held-out score would turn the held-out set into a training set.
5. **Q10 fails in every combination.** Searched alone, the deviation register returns three of the four expected deviations at ranks 1–3. With all sources together, four SOP clauses about revised-SOP training outrank them. The question asks for records, but lexically the SOPs match it more closely. No change was made to force it through. The same pattern explains held-out H03 (a procedure question that returns past deviations) and H10.

**Caveat on the held-out set:** it was used to compare configurations, so it is no longer clean evidence of generalisation. M3 needs a fresh evaluation set.

## Final results (offline, TF-IDF, extractive)

| Set | All sources together | Within the question's source type |
|---|---|---|
| Sample questions — M1 gate | 9/10 (Q10 at rank 5) | **10/10** |
| Held-out questions | 10/12 (H03, H10) | 12/12 |

Two passes are narrow and worth knowing about. Q01 (deviation classification) is at rank 2 by a hair: the top hit is a CAPA clause that mentions "major" and "minor" (0.1139 against 0.1138), and the next non-expected passage is 0.008 behind. Q07 is at rank 3 behind two other SF-24117 passages that also report the 14:00 failure, so the answer is right even when the table itself is third. The tests pin these exact results, so any drift shows up as a test failure, not a silent change.

## Recommendation for review

Search by source type, not one mixed list. The M2 workflow already knows which source each step needs (BMR extract, similar past deviations, SOP clause), and an interactive UI can show three short lists — "what the SOP says", "what the record shows", "what happened before" — instead of one mixed ranking. On that basis M1 meets its gate. If the owner wants the mixed list to pass on its own, the options are a query router (risky to tune on ten questions) or a dense embedder (Voyage; seam already in place; needs the owner's key) — both better judged in M3 with a larger evaluation set.

## Known limitations

- TF-IDF is lexical; paraphrases with no shared words will miss. Voyage embeddings are the intended upgrade (`GXPROOF_EMBEDDER=voyage`).
- The identifier boost is a fixed additive constant; it does not scale with how much of the query the identifier is.
- Search is a full scan (357 chunks). `ChunkStore.search` is the single place to add an ANN index.
- The Anthropic answer path follows the vendor's documented Messages API but has not been run by the author; treat it as wired, not verified.
- Ten plus twelve questions is a smoke test, not an evaluation. M3 adds the evaluation harness over 20 scripted deviations.

## Next

- **M2** — workflow, approval gate and append-only audit log: QA logs a deviation; the agent proposes a classification with reasons, pulls the BMR extract, equipment log, training status and similar past deviations, drafts the investigation and CAPA with citations; a Quality Unit approver approves, edits or rejects. Copy `workflow`, `approvals`, `audit` from AeroProof per ADR 0001. Write the 20 scripted deviations.
- **M3** — evaluation harness over the 20 scripted deviations, with a fresh retrieval set; results committed, failures shown.
