# Investigation and Root Cause Analysis

**Document ID:** SF-QA-002
**Version:** 3
**Effective date:** 2025-05-01
**Owner:** Quality Assurance (fictional)
**Status:** Synthetic — written for the GxProof AI prototype. Not a real procedure. Not for GMP use.

## 1. Purpose

To set out how major and critical deviations are investigated so that the most probable root cause is identified from evidence, the effect on product is assessed, and the CAPA addresses the cause rather than the symptom.

## 2. Scope

Investigations of major and critical deviations raised under SF-QA-001, and of minor deviations where the monthly trend review asks for one.

## 3. Investigation Team

The investigation owner is assigned by QA. For a process or equipment deviation the team includes the area supervisor, an engineering representative and the IPC chemist. The Head of QA approves the report.

## 4. Gathering Evidence

Collect and cite, for each fact in the report, the record it came from:

- the executed batch manufacturing record (BMR) pages for the stage, including IPC results and parameter entries;
- equipment logs: calibration status of instruments used, preventive maintenance, tooling inspections and breakdowns;
- training records of the people who performed the activity, against the SOP versions in force on the day;
- environmental records for the area (temperature, relative humidity, differential pressure);
- previous deviations with the same failure mode, product or equipment, and the outcome of their CAPAs.

Interviews are recorded with date, person and what was said. A statement that cannot be traced to a record or an interview is not used as evidence.

## 5. Timeline

Write a timeline of the event from the last known good condition (for example the last passing IPC check) to containment, with times taken from the BMR, equipment printouts and logs.

## 6. Root Cause Tools

### 6.1 Fishbone (Ishikawa)

List possible causes under six headings: Personnel, Machine (equipment and tooling), Method (SOP and BMR instructions), Material (granules, excipients, packaging), Measurement (instruments and sampling), and Environment (temperature, humidity, utilities). For each possible cause, record the evidence that supports or rules it out.

### 6.2 Five Whys

For the causes that remain, ask "why" until the answer is a cause the plant can act on. Stop at a system cause — a procedure, a design, a control or a resource — not at a person.

### 6.3 Human Error

"Operator error" or "human error" is not accepted as a root cause on its own. The report must say why the error was possible: unclear instruction, missing training on the current version, lack of a check, workload, or equipment design.

## 7. Root Cause Categories

Each investigation records one primary root-cause category from this list, for trending:

- Equipment — tooling wear
- Equipment — malfunction or breakdown
- Equipment — calibration
- Process — granule property variation
- Process — normal variation
- Method — SOP inadequate
- Personnel — procedure not followed
- Personnel — trained on superseded SOP revision
- Documentation — good documentation practice error
- Material — supplier variability
- Environment — temperature or RH excursion
- Cleaning — residue or inadequate cleaning
- Utilities — HVAC or water system

Contributing factors are listed separately. When the cause cannot be proven, the report states the **most probable root cause** and the evidence for it, and says what remains uncertain.

## 8. Product Impact Assessment

Assess, with evidence, the effect on: the batch concerned; other batches made on the same equipment or with the same material since the last known good condition; and product already released. Consider the critical quality attributes concerned (for example hardness and friability for a compression event) and whether further testing can show the material meets its specification.

## 9. Batch Disposition Options

The report lists the disposition options that the evidence supports — for example release of unaffected portions, release after additional testing, reprocessing only under an approved and validated procedure, or rejection — with the reasons for and against each. The report does not decide disposition. The Quality Unit decides under SF-QA-005.

## 10. Report Contents

Description; classification; timeline; evidence list with references; fishbone and five-whys analysis; primary root-cause category and contributing factors; product impact assessment; disposition options; proposed CAPA with effectiveness check (SF-QA-003); recurrence review against previous deviations.

## Revision History

| Version | Effective | Change |
|---|---|---|
| 3 | 2025-05-01 | Controlled list of root-cause categories added; human error rule in 6.3; recurrence review required in the report. |
| 2 | 2023-09-01 | Fishbone headings standardised. |
