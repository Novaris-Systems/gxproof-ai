# GxProof AI — Product Requirements Baseline

**Status:** baseline for the public prototype, 2026-12-12. Not a validated system and not for GMP use.

## 1. Problem

In tablet manufacturing, every departure from procedure or expected result becomes a deviation that Quality Assurance must investigate before affected batches can be released. Investigations draw on many records — the batch manufacturing record, equipment and calibration logs, training records, environmental data, and past deviations — and are often drafted and revised several times before approval. Open investigations hold batches.

## 2. What GxProof AI is

A governed drafting copilot for deviation investigations and CAPA. It gathers the evidence, drafts the classification, investigation, impact assessment and CAPA with every statement cited to a source record, and waits for an authorised Quality Unit approver to approve, edit or reject the draft.

## 3. Requirements

| ID | Requirement | Milestone |
|---|---|---|
| BR-01 | Retrieve SOP clauses, batch-record passages and past deviations relevant to a question or a deviation, each traceable to its file and section or record number. | M1 |
| BR-02 | Answer questions only from retrieved passages, citing each fact; say when the sources do not cover the question. | M1 |
| BR-03 | Run with no API keys and no network by default; external models are optional. | M1 |
| BR-04 | For a logged deviation, propose a classification (minor, major or critical) with reasons drawn from SF-QA-001. | M2 |
| BR-05 | Pull the batch's record extract, equipment log entries, training status of the people involved, and similar past deviations. | M2 |
| BR-06 | Draft the investigation: timeline, fishbone and five-whys, most probable root cause with cited evidence, product impact, and batch disposition **options**. | M2 |
| BR-07 | Draft the CAPA with owner, due date and effectiveness check. | M2 |
| BR-08 | Nothing is approved without an authorised Quality Unit approver; the approver can edit, approve or reject; who, when and why is recorded in an append-only audit trail. | M2 |
| BR-09 | The system never decides batch disposition. | M2 |
| BR-10 | Flag recurring root causes and CAPAs judged not effective across deviations. | M2 |
| BR-11 | Evaluate on scripted deviations with expected classification, root cause and acceptable CAPA; publish failures as well as passes. | M3 |
| BR-12 | A public walkthrough page labelled "public prototype". | M4 |

## 4. Guardrails

- Drafts only. Every sentence in a draft must trace to a source record.
- Banner on every output: "public prototype, not validated, not for GMP use".
- Synthetic data only; fictional company; no real SOP, batch record or company text.
- API keys belong to the repository owner and are never committed.

## 5. Why the Quality Unit gate is the centre of the design

- On 2 April 2026 the US FDA issued a warning letter to a drug manufacturer (Purolea Cosmetics Lab) that included, for the first time, a section on inappropriate use of AI in pharmaceutical manufacturing. The letter tied the finding to 21 CFR 211.22(c): output from AI tools must be reviewed and approved by an authorised human representative of the firm's Quality Unit.
- The European Commission and PIC/S consulted in 2025 on a draft Annex 22 (Artificial Intelligence) to the EU GMP Guide. As a consultation draft it may still change. It describes human review ("human-in-the-loop") with documented, monitored oversight, and in its draft form it keeps generative AI out of critical GMP applications. GxProof's default path is deterministic (TF-IDF retrieval, verbatim passages); a language model is optional and only drafts.
- India's revised Schedule M requires a pharmaceutical quality system with deviation handling, CAPA and change control, and applies to micro, small and medium manufacturers as well as large ones.

These describe the regulatory direction that shaped the design. This repository makes no compliance claim.

## 6. Out of scope for the prototype

Validation (computerised system validation, Annex 11 / 21 CFR Part 11 controls), electronic signatures, integration with a real QMS or MES, real plant data, and any production use.
