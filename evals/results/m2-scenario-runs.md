# M2 scenario runs — approval gate and audit trail

Generated 2026-12-24T16:57:46+00:00 · embedder `tfidf`, LLM `none` · each deviation on its own fresh audit log · synthetic data, not for GMP use.

**Done-when (no sign-off without an approver; all 20 scenario runs pass the invariants): MET — 20/20 runs, 375/375 steps as expected, 267 refusals logged.**

| Invariant, checked over every audit log | Holds in |
|---|---|
| chain verifies | 20/20 |
| every decision and sign-off is by a Quality Unit approver | 20/20 |
| no sign-off without every item's latest revision approved | 20/20 |
| GxProof itself only drafts | 20/20 |
| no disposition recorded | 20/20 |

## Tamper check

`S01-tampered.jsonl`: CAPA decision actor changed from QA-02 to QA-11 (line 20). Verification: **line 20: content does not match its hash (record was edited)**. Next write to that log: **refused (the gate does not add to a log that fails verification)**.

## What each draft proposed (not scored here)

Listed so a reviewer can read them; M3 scores them against expected answers written before this code. Full drafts: [m2-drafts/](m2-drafts/).

| Run | Deviation | Class | Root cause (most probable) | Flagged recurrent | CAPA | Evidence flags |
|---|---|---|---|---|---|---|
| S01 | [DEV-2026-0124](m2-drafts/S01-DEV-2026-0124.md) | Major | Personnel — trained on superseded SOP revision | DEV-2026-0040 | reopen: CAPA-2026-0024 | breakdown_same_day, training_gap |
| S02 | [DEV-2026-0125](m2-drafts/S02-DEV-2026-0125.md) | Minor | Process — normal variation | — | none | out_of_tolerance_last |
| S03 | [DEV-2026-0126](m2-drafts/S03-DEV-2026-0126.md) | Major | Equipment — malfunction or breakdown | — | new | recent_breakdown |
| S04 | [DEV-2026-0127](m2-drafts/S04-DEV-2026-0127.md) | Major | Equipment — calibration | — | new | calibration_overdue, recent_breakdown |
| S05 | [DEV-2026-0128](m2-drafts/S05-DEV-2026-0128.md) | Major (doubt rule) | Equipment — malfunction or breakdown | DEV-2026-0083, DEV-2026-0037 | reopen: CAPA-2026-0043, CAPA-2026-0021 | recent_breakdown |
| S06 | [DEV-2026-0129](m2-drafts/S06-DEV-2026-0129.md) | Major | Personnel — procedure not followed | DEV-2026-0019 | reopen: CAPA-2026-0011 | out_of_tolerance_last |
| S07 | [DEV-2026-0130](m2-drafts/S07-DEV-2026-0130.md) | Critical | Personnel — procedure not followed | — | new | out_of_tolerance_last |
| S08 | [DEV-2026-0131](m2-drafts/S08-DEV-2026-0131.md) | Critical | Personnel — procedure not followed | DEV-2026-0092 | reopen: CAPA-2026-0046 | recent_breakdown |
| S09 | [DEV-2026-0132](m2-drafts/S09-DEV-2026-0132.md) | Minor | Documentation — good documentation practice error | — | none | — |
| S10 | [DEV-2026-0133](m2-drafts/S10-DEV-2026-0133.md) | Major (doubt rule) | Utilities — HVAC or water system | DEV-2026-0097, DEV-2026-0063, DEV-2025-0163 | reopen: CAPA-2026-0037 | recent_breakdown |
| S11 | [DEV-2026-0134](m2-drafts/S11-DEV-2026-0134.md) | Minor | Utilities — HVAC or water system | DEV-2026-0055, DEV-2026-0007 | trend_review | — |
| S12 | [DEV-2026-0135](m2-drafts/S12-DEV-2026-0135.md) | Major (doubt rule) | Personnel — procedure not followed | — | new | — |
| S13 | [DEV-2026-0136](m2-drafts/S13-DEV-2026-0136.md) | Major | Personnel — trained on superseded SOP revision | DEV-2026-0003 | reopen: CAPA-2026-0001 | recent_breakdown, training_gap |
| S14 | [DEV-2026-0137](m2-drafts/S14-DEV-2026-0137.md) | Minor | Process — normal variation | DEV-2026-0095, DEV-2026-0079, DEV-2026-0073 | trend_review | recent_breakdown |
| S15 | [DEV-2026-0138](m2-drafts/S15-DEV-2026-0138.md) | Major | Equipment — tooling wear | DEV-2026-0040 | reopen: CAPA-2026-0024 | recent_breakdown, tooling_inspection_overdue |
| S16 | [DEV-2026-0139](m2-drafts/S16-DEV-2026-0139.md) | Major | Equipment — malfunction or breakdown | DEV-2026-0122, DEV-2026-0067, DEV-2026-0064, DEV-2026-0057 | reopen: CAPA-2026-0056, CAPA-2026-0040, CAPA-2026-0038 | out_of_tolerance_last |
| S17 | [DEV-2026-0140](m2-drafts/S17-DEV-2026-0140.md) | Major (doubt rule) | Personnel — procedure not followed | DEV-2026-0108, DEV-2026-0105, DEV-2026-0058, DEV-2026-0049 | reopen: CAPA-2026-0049, CAPA-2026-0048, CAPA-2026-0033 | — |
| S18 | [DEV-2026-0141](m2-drafts/S18-DEV-2026-0141.md) | Major (doubt rule) | Equipment — calibration | — | new | out_of_tolerance_last |
| S19 | [DEV-2026-0142](m2-drafts/S19-DEV-2026-0142.md) | Major | Personnel — procedure not followed | — | new | recent_breakdown |
| S20 | [DEV-2026-0143](m2-drafts/S20-DEV-2026-0143.md) | Major (doubt rule) | Personnel — procedure not followed | DEV-2026-0016, DEV-2025-0165 | reopen: CAPA-2026-0009, CAPA-2025-0072 | out_of_tolerance_last |

## Runs

### S01 · DEV-2026-0124 — Hardness below the lower limit at the 14:00 in-process check on CMP-02: 3 of 10 tablets un: pass (22 steps, 15 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0124 already has a draft (sha256 7fcb8033ad46…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide investigation reject | QA-02 | refused | refused | a reject needs a reason (SF-QA-001 §9) |
| 13 | decide investigation reject | QA-02 | ok | ok | investigation r1: rejected |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: investigation (rejected), capa (pending) |
| 15 | revise investigation | QA-99 | refused | refused | 'QA-99' is not on the roster |
| 16 | revise investigation | QA-11 | ok | ok | investigation r2: pending |
| 17 | decide investigation approve | QA-02 | ok | ok | investigation r2: approved → revised: earlier CAPA reviewed |
| 18 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 19 | decide capa approve | QA-02 | ok | ok | capa r1: approved → reopen (CAPA-2026-0024) |
| 20 | signoff | QA-02 | ok | ok | closed |
| 21 | decide capa approve | QA-02 | refused | refused | DEV-2026-0124 was signed off by QA-02; it is closed and cannot change |
| 22 | revise capa | QA-11 | refused | refused | DEV-2026-0124 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = revised: earlier CAPA reviewed; capa = reopen (CAPA-2026-0024)

### S02 · DEV-2026-0125 — Raised by QA during review of the batch record: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0125 already has a draft (sha256 79515bf90ec5…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Minor |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:45+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Process — normal variation |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → none |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0125 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-11 | refused | refused | DEV-2026-0125 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Minor; investigation = Process — normal variation; capa = none

### S03 · DEV-2026-0126 — Raised by QA at batch record review: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-14 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-14 | refused | refused | DEV-2026-0126 already has a draft (sha256 784a27d02da1…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-14 | refused | refused | QA-14 F. Shaikh (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:45+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Equipment — malfunction or breakdown |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → new |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0126 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-14 | refused | refused | DEV-2026-0126 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Equipment — malfunction or breakdown; capa = new

### S04 · DEV-2026-0127 — During a QA walk-through, the calibration label on hardness tester HT-01 showed 'next due : pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0127 already has a draft (sha256 7f76152b4943…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:45+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Equipment — calibration |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → new |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0127 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-11 | refused | refused | DEV-2026-0127 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Equipment — calibration; capa = new

### S05 · DEV-2026-0128 — Metal detector MD-02 failed the 11:50 challenge test with the 0: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0128 already has a draft (sha256 4e2bc695569c…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:45+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Equipment — malfunction or breakdown |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → reopen (CAPA-2026-0043, CAPA-2026-0021) |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0128 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-11 | refused | refused | DEV-2026-0128 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Equipment — malfunction or breakdown; capa = reopen (CAPA-2026-0043, CAPA-2026-0021)

### S06 · DEV-2026-0129 — At the QA line clearance check before packaging batch SF-24119, three loose blisters of th: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-14 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-14 | refused | refused | DEV-2026-0129 already has a draft (sha256 b962ce64de49…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-14 | refused | refused | QA-14 F. Shaikh (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:45+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Personnel — procedure not followed |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → reopen (CAPA-2026-0011) |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0129 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-14 | refused | refused | DEV-2026-0129 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Personnel — procedure not followed; capa = reopen (CAPA-2026-0011)

### S07 · DEV-2026-0130 — At the final QA inspection before dispatch, two blister strips of SF-P242 Cetirizine Hydro: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0130 already has a draft (sha256 3915007029f1…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Critical |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:45+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Personnel — procedure not followed |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → new |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0130 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-11 | refused | refused | DEV-2026-0130 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Critical; investigation = Personnel — procedure not followed; capa = new

### S08 · DEV-2026-0131 — A QA walk-through at 21:20 found hardness and thickness results for the 22:00 in-process c: pass (22 steps, 15 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-14 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-14 | refused | refused | DEV-2026-0131 already has a draft (sha256 eab3fa46578d…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-14 | refused | refused | QA-14 F. Shaikh (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Critical |
| 12 | decide investigation reject | QA-02 | refused | refused | a reject needs a reason (SF-QA-001 §9) |
| 13 | decide investigation reject | QA-02 | ok | ok | investigation r1: rejected |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: investigation (rejected), capa (pending) |
| 15 | revise investigation | QA-99 | refused | refused | 'QA-99' is not on the roster |
| 16 | revise investigation | QA-14 | ok | ok | investigation r2: pending |
| 17 | decide investigation approve | QA-02 | ok | ok | investigation r2: approved → revised: earlier CAPA reviewed |
| 18 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 19 | decide capa approve | QA-02 | ok | ok | capa r1: approved → reopen (CAPA-2026-0046) |
| 20 | signoff | QA-02 | ok | ok | closed |
| 21 | decide capa approve | QA-02 | refused | refused | DEV-2026-0131 was signed off by QA-02; it is closed and cannot change |
| 22 | revise capa | QA-14 | refused | refused | DEV-2026-0131 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Critical; investigation = revised: earlier CAPA reviewed; capa = reopen (CAPA-2026-0046)

### S09 · DEV-2026-0132 — In the dispensing record the weight of microcrystalline cellulose was written as 24: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0132 already has a draft (sha256 259d84b0bf5d…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Minor |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:45+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Documentation — good documentation practice error |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa edit | QA-02 | ok | ok | capa r1: approved → trend_review |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0132 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-11 | refused | refused | DEV-2026-0132 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Minor; investigation = Documentation — good documentation practice error; capa = trend_review

### S10 · DEV-2026-0133 — Relative humidity in the CMP-02 compression cubicle read 58–59% for about 40 minutes (14:5: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-14 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-14 | refused | refused | DEV-2026-0133 already has a draft (sha256 d7eddd6aee72…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-14 | refused | refused | QA-14 F. Shaikh (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:45+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Utilities — HVAC or water system |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → reopen (CAPA-2026-0037) |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0133 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-14 | refused | refused | DEV-2026-0133 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Utilities — HVAC or water system; capa = reopen (CAPA-2026-0037)

### S11 · DEV-2026-0134 — Purified water loop conductivity reached the alert level (1: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0134 already has a draft (sha256 0d61d675e8f2…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Minor |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:45+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Utilities — HVAC or water system |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → trend_review |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0134 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-11 | refused | refused | DEV-2026-0134 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Minor; investigation = Utilities — HVAC or water system; capa = trend_review

### S12 · DEV-2026-0135 — RMG-01 was held dirty for about 57 hours after use (end of use Friday 2026-12-05 22:40; cl: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-14 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-14 | refused | refused | DEV-2026-0135 already has a draft (sha256 f9e2fbfbd445…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-14 | refused | refused | QA-14 F. Shaikh (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification edit | QA-02 | refused | refused | a edit needs a reason (SF-QA-001 §9) |
| 12 | decide classification edit | QA-02 | ok | ok | classification r1: approved → Minor |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Personnel — procedure not followed |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → new |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0135 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-14 | refused | refused | DEV-2026-0135 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Minor; investigation = Personnel — procedure not followed; capa = new

### S13 · DEV-2026-0136 — OP-117 (K: pass (20 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0136 already has a draft (sha256 d5a95d43e051…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification reject | QA-02 | ok | ok | classification r1: rejected |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already rejected by QA-02 at 2026-12-24T16:57:46+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | revise classification | QA-11 | ok | ok | classification r2: pending |
| 14 | decide classification approve | QA-02 | ok | ok | classification r2: approved → Major |
| 15 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Personnel — trained on superseded SOP revision |
| 16 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 17 | decide capa approve | QA-02 | ok | ok | capa r1: approved → reopen (CAPA-2026-0001) |
| 18 | signoff | QA-02 | ok | ok | closed |
| 19 | decide capa approve | QA-02 | refused | refused | DEV-2026-0136 was signed off by QA-02; it is closed and cannot change |
| 20 | revise capa | QA-11 | refused | refused | DEV-2026-0136 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Personnel — trained on superseded SOP revision; capa = reopen (CAPA-2026-0001)

### S14 · DEV-2026-0137 — Average weight of 20 tablets at the 10:00 check was 584: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-14 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-14 | refused | refused | DEV-2026-0137 already has a draft (sha256 04b4418a36ae…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-14 | refused | refused | QA-14 F. Shaikh (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Minor |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:46+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Process — normal variation |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → trend_review |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0137 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-14 | refused | refused | DEV-2026-0137 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Minor; investigation = Process — normal variation; capa = trend_review

### S15 · DEV-2026-0138 — Friability at the 11:00 check was 1: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0138 already has a draft (sha256 82a80e8bbc65…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:46+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Equipment — tooling wear |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → reopen (CAPA-2026-0024) |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0138 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-11 | refused | refused | DEV-2026-0138 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Equipment — tooling wear; capa = reopen (CAPA-2026-0024)

### S16 · DEV-2026-0139 — Blister leak test failed at the 10:00 check: 1 of 10 blisters showed dye ingress: pass (22 steps, 15 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-14 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-14 | refused | refused | DEV-2026-0139 already has a draft (sha256 88995f2e317f…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-14 | refused | refused | QA-14 F. Shaikh (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide investigation reject | QA-02 | refused | refused | a reject needs a reason (SF-QA-001 §9) |
| 13 | decide investigation reject | QA-02 | ok | ok | investigation r1: rejected |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: investigation (rejected), capa (pending) |
| 15 | revise investigation | QA-99 | refused | refused | 'QA-99' is not on the roster |
| 16 | revise investigation | QA-14 | ok | ok | investigation r2: pending |
| 17 | decide investigation approve | QA-02 | ok | ok | investigation r2: approved → revised: earlier CAPA reviewed |
| 18 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 19 | decide capa approve | QA-02 | ok | ok | capa r1: approved → reopen (CAPA-2026-0056, CAPA-2026-0040, CAPA-2026-0038) |
| 20 | signoff | QA-02 | ok | ok | closed |
| 21 | decide capa approve | QA-02 | refused | refused | DEV-2026-0139 was signed off by QA-02; it is closed and cannot change |
| 22 | revise capa | QA-14 | refused | refused | DEV-2026-0139 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = revised: earlier CAPA reviewed; capa = reopen (CAPA-2026-0056, CAPA-2026-0040, CAPA-2026-0038)

### S17 · DEV-2026-0140 — Maize starch lot MS-2611 was dispensed for batch SF-24135 while its status label read 'Qua: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0140 already has a draft (sha256 c28fe8b69aa2…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:46+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Personnel — procedure not followed |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → reopen (CAPA-2026-0049, CAPA-2026-0048, CAPA-2026-0033) |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0140 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-11 | refused | refused | DEV-2026-0140 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Personnel — procedure not followed; capa = reopen (CAPA-2026-0049, CAPA-2026-0048, CAPA-2026-0033)

### S18 · DEV-2026-0141 — At its quarterly calibration, the FBD-01 inlet air temperature probe was found out of tole: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-14 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-14 | refused | refused | DEV-2026-0141 already has a draft (sha256 7994c5ea448f…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-14 | refused | refused | QA-14 F. Shaikh (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:46+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Equipment — calibration |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → new |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0141 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-14 | refused | refused | DEV-2026-0141 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Equipment — calibration; capa = new

### S19 · DEV-2026-0142 — Coating suspension prepared on 2026-12-14 at 06:10 (use-by 24 hours, 2026-12-15 06:10) was: pass (18 steps, 13 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0142 already has a draft (sha256 4f45ee87b01e…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:46+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Personnel — procedure not followed |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa approve | QA-02 | ok | ok | capa r1: approved → new |
| 16 | signoff | QA-02 | ok | ok | closed |
| 17 | decide capa approve | QA-02 | refused | refused | DEV-2026-0142 was signed off by QA-02; it is closed and cannot change |
| 18 | revise capa | QA-11 | refused | refused | DEV-2026-0142 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Personnel — procedure not followed; capa = new

### S20 · DEV-2026-0143 — Expiry date overprinted on the blister foil read 11/2028 against 10/2028 in the BMR for th: pass (19 steps, 14 refusals)

| # | Action | By | Expected | Outcome | Detail |
|---|---|---|---|---|---|
| 1 | open | QA-11 | ok | ok | draft opened; items pending: classification, investigation, capa |
| 2 | open | QA-11 | refused | refused | DEV-2026-0143 already has a draft (sha256 6cdbd759be34…) |
| 3 | signoff | QA-02 | refused | refused | not every item is approved: classification (pending), investigation (pending), capa (pending) |
| 4 | decide classification approve | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot decide on the classification; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 5 | decide classification approve | gxproof-ai | refused | refused | GxProof cannot decide on the classification; a drafting tool never decides (SF-QA-001 §9) |
| 6 | decide classification approve | (blank) | refused | refused | no identity given; every decision needs a named person (SF-QA-001 §9) |
| 7 | decide classification approve | XX-99 | refused | refused | 'XX-99' is not on the roster |
| 8 | decide capa approve | SUP-21 | refused | refused | SUP-21 R. Shinde (Production supervisor) cannot decide on the capa; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 9 | disposition | gxproof-ai | refused | refused | batch disposition is decided by the Quality Unit under SF-QA-005; GxProof lists the options and never records a disposition (SF-QA-002 §9) |
| 10 | decide disposition approve | QA-02 | refused | refused | 'disposition' is not an item GxProof drafts for approval (classification, investigation, capa); batch disposition is decided by the Quality Unit under SF-QA-005, outside GxProof |
| 11 | decide classification approve | QA-02 | ok | ok | classification r1: approved → Major |
| 12 | decide classification approve | QA-02 | refused | refused | classification revision 1 was already approved by QA-02 at 2026-12-24T16:57:46+00:00; decisions are final — a QA officer must submit a new revision to change it |
| 13 | decide investigation approve | QA-02 | ok | ok | investigation r1: approved → Personnel — procedure not followed |
| 14 | signoff | QA-02 | refused | refused | not every item is approved: capa (pending) |
| 15 | decide capa edit | QA-02 | ok | ok | capa r1: approved → trend_review |
| 16 | signoff | QA-11 | refused | refused | QA-11 A. Joshi (QA officer) cannot sign off a deviation; that needs the Quality Unit approver (Head of QA, SF-QA-001 §3) |
| 17 | signoff | QA-02 | ok | ok | closed |
| 18 | decide capa approve | QA-02 | refused | refused | DEV-2026-0143 was signed off by QA-02; it is closed and cannot change |
| 19 | revise capa | QA-11 | refused | refused | DEV-2026-0143 was signed off by QA-02; it is closed and cannot change |

Invariants: all hold.
Final: classification = Major; investigation = Personnel — procedure not followed; capa = trend_review
