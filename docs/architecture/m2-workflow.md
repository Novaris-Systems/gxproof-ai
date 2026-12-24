# M2 — Deviation workflow, Quality Unit approval gate and audit trail

**Status:** built and tested offline (no API keys). **Done-when met: no sign-off without an approver; all 20 scripted runs pass the invariants** — 20/20 runs, every step as expected, a hand-edited log detected and refused ([results](../../evals/results/m2-scenario-runs.md)). 63 tests pass.

M2 measures the gate and the audit trail. It does **not** measure whether the drafts are right; that is M3, against [expected answers](../../evals/m3_expected_answers.json) that were written and committed (`50e816b`) before any workflow code existed. Nothing in `gxproof/` reads that file, and a test fails if it does.

## What M2 adds

```
deviation record ─► evidence (structured lookups + retrieval) ─► DRAFT
                                                                   │  classification · investigation · CAPA
QA officer opens it ───────────────────────────────────────────────┘
        │
Head of QA (QA-02): approve / edit+approve / reject each item ──► rejected? QA officer revises ──┐
        │                                                                                        │
        └──────────── all three approved ──► Head of QA signs off ──► closed            ◄────────┘

every step, and every refused attempt, ─► hash-chained audit log (verify; refuses writes if tampered)
```

| Requirement | Where |
|---|---|
| BR-04 classification with reasons from SF-QA-001 | `workflow.classify` — the §5 example matched, or the doubt rule, stated as such |
| BR-05 BMR extract, equipment log, training status, similar deviations | `evidence.py` |
| BR-06 timeline, fishbone, five whys, most probable root cause with evidence, impact, disposition **options** | `workflow.build_investigation` |
| BR-07 CAPA with owner, due date, effectiveness check | `workflow.build_capa` |
| BR-08 only an authorised approver approves; edit/approve/reject; who, when, why recorded | `approvals.Desk`, `audit.AuditLog` |
| BR-09 never decides disposition | the draft carries `decision: null`; `Desk.record_disposition` always refuses |
| BR-10 recurring root causes; CAPAs not effective | recurrence in each draft; `gxproof trend` across the register |

## Evidence (`evidence.py`)

Structured lookups answer questions a similarity search must not:

- **Training against the version in force.** Each SOP's revision table gives the version in force on the event date; each named person's training record for that version must be *Completed* on or before the date. Example: OP-117 is flagged on SF-PR-003 v5 (TR-0059, overdue) for 26 Nov, and is current on v4 for 1 Sep.
- **Calibration.** The instrument's last calibration and its "next due" date. It is flagged *overdue* only when the records prove it: the log runs past the due date with no calibration in between, or the deviation record itself states the label's due date. Otherwise the draft says the log cannot show it.
- **Tooling.** Last punch inspection plus the 250,000-compression interval (SF-EN-002 §5.2), compared with any count the report gives.
- **Breakdowns** in the previous 120 days, preventive maintenance.
- **Recurrence** (SF-QA-001 §8): a past deviation on the same equipment in the previous 365 days with the same category, or text similarity ≥ 0.45. The rule was chosen on the register alone, before any scenario ran ([analysis](../../evals/results/m2-recurrence-threshold.md), `scripts/m2_recurrence_threshold.py`): recall 1.00, precision 0.80 against "same recorded root cause". It leans to recall because a missed recurrence skips a required CAPA review.

Retrieval (the M1 index) supplies the batch's BMR passages and timeline, the closest SOP passages, and the eight most similar past deviations. What the knowledge base cannot show is listed as **gaps** in the draft: environmental records, BMRs other than the three extracts, the equipment log after 30 Nov 2026, production records for other batches.

## Drafts (`workflow.py`)

- **Classification.** Rules mirror the examples in SF-QA-001 §5.1–5.3. When several match, the highest class is proposed. When none matches, Major is proposed under "when in doubt, the higher class", and the draft says the doubt rule was used (6 of 20 scenarios).
- **Root cause.** A ranked list of SF-QA-002 §7 categories, presented as hypotheses. Weights are fixed in code:
  - similar past deviations vote with similarity², doubled for recurrent ones (top 10);
  - each evidence flag adds 1.0 to its category (training gap → trained on superseded revision; calibration overdue → calibration; tooling overdue → tooling wear);
  - the register's own category→root-cause frequencies add 0.5 × share.

  The draft adds two warnings where they apply. If the leading category has under half the weight, the evidence is mixed. If it is "procedure not followed", the draft quotes §6.3: that is not a root cause on its own.
- **Investigation.** It contains:
  - the timeline: BMR timeline lines, same-day breakdowns, the record;
  - a fishbone under the six SF-QA-002 §6.1 headings, which says when a heading has no evidence;
  - a five-whys skeleton whose prompts come from the evidence ("why did CAPA-2026-0024 not prevent this?");
  - impact;
  - the four disposition options from §9, with `decision: null`.
- **CAPA.** One of four actions:
  - *reopen*: recurrent, with earlier CAPAs; those judged not effective are marked;
  - *new*: major or critical;
  - *trend_review*: minor and recurrent, with no earlier CAPA;
  - *none*: minor, correction only.

  Each CAPA also gets:
  - a suggested owner;
  - the correction / corrective / preventive structure (§4);
  - a due date (30 or 60 days, §5);
  - the effectiveness check (§6.1).

  GxProof does not write the corrective action itself. It lists what earlier CAPAs on the same failure mode tried.

## The gate (`approvals.py`) and audit log (`audit.py`)

State is never stored; it is replayed from the audit log on every call, as in AeroProof.

| Action | Who | Refused when |
|---|---|---|
| open | QA officer or approver | anyone else; a second draft for the same deviation |
| decide (approve / edit / reject) | QA-02 only | GxProof, blank, not on roster, any other role; second decision on the same revision; reject or edit without a reason; edit without a value; after sign-off |
| revise | QA officer or approver | item not rejected; no value or reason; after sign-off |
| sign-off | QA-02 only | any item's latest revision not approved |
| disposition | nobody | always (SF-QA-005 is outside GxProof) |

Every refusal is itself written to the log with the reason.

The audit log is copied from AeroProof's M6 hash chain (`5be389c`), with two changes:

- every line must carry a hash;
- `append` refuses to write to a log that fails verification.

`check_invariants` re-reads a log and confirms five things: the chain verifies; every decision and sign-off is by an approver; no sign-off happens without every item's latest revision approved; GxProof itself only drafts; no disposition is recorded. A test shows it catches a sign-off written around the gate.

## How the done-when was measured

`python -m gxproof runall` runs each of the 20 deviations on a fresh log. Each run goes through 18–22 steps:

- opening;
- refused attempts by the QA officer, GxProof, blank and unknown identities, a supervisor, and a disposition attempt;
- the Head of QA's decisions, with variations:
  - investigation rejected and revised in S01, S08 and S16;
  - classification edited in S12;
  - classification rejected and revised in S13;
  - CAPA edited in S09 and S20;
- refused early sign-offs;
- sign-off;
- refused changes after closure.

It then copies the S01 log, changes who approved the CAPA, and confirms that verification finds the edited line and the gate refuses to write.

### First run, and what changed after it

- **Run 0 (not kept):** 0/20, because the invariant checker counted GxProof's *refused* attempts as actions by GxProof. The checker was fixed to ignore refusals; the gate was not changed.
- **Run 1** ([kept](../../evals/results/m2-first-run/m2-scenario-runs.md)): 20/20. Reading the drafts showed two evidence bugs, fixed before the current run:
  1. Calibration was flagged *overdue* whenever the last logged due date was before the event, even when the due date fell after the end of the log extract. That stated a fact the records do not show, so S09 was wrongly drafted as Major.
  2. An out-of-tolerance finding from up to a year earlier, already dealt with, made the impact section say that results since then were in doubt.

  Also added: CAPA owner and structure (BR-07), "not effective" marks, the trend view (BR-10).

The classification rules, recurrence rule and root-cause weights were **not** changed after seeing the drafts. Several drafts visibly disagree with the expected answers, and those disagreements are left for M3 to count:

- S03's four earlier nozzle blockages are not flagged recurrent, because they were recorded under another category and their text similarity is below 0.45;
- S18's earlier probe failures are not flagged;
- S15 reopens a turret-speed CAPA for a tooling-wear failure.

## Known limitations

- Identity is an employee number checked against `data/roster.csv`, not a sign-in. A real deployment puts authentication in front; the role checks stay as they are.
- The audit log is tamper-evident, not tamper-proof: someone who can rewrite the whole file can rebuild the chain. Anchoring the latest hash in a write-once store is the production step.
- Each scenario runs against the past register only, not against the other scenarios (S15 does not see S01's DEV-2026-0124).
- Classification is keyword rules over the SOP's examples; it has no notion of severity beyond them. The LLM path (`GXPROOF_LLM=anthropic`) is not used by the workflow in M2.
- One approver (QA-02) on the roster. Separation of duties beyond SF-QA-001 (for example, a second approver for critical deviations) is not modelled.

## Next — M3

Score the 20 drafts against `evals/m3_expected_answers.json`:

- classification, with a lower class counted as the unsafe error;
- root-cause category in the top 2;
- recurrence recall on the *must* lists;
- CAPA action;
- citation of the key evidence.

Publish the failures.
