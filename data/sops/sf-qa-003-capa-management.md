# CAPA Management and Effectiveness Checks

**Document ID:** SF-QA-003
**Version:** 4
**Effective date:** 2025-11-01
**Owner:** Quality Assurance (fictional)
**Status:** Synthetic — written for the GxProof AI prototype. Not a real procedure. Not for GMP use.

## 1. Purpose

To make sure that corrective and preventive actions remove the root cause of a problem, are completed on time, and are shown to work.

## 2. Scope

CAPAs arising from deviations, complaints, audits, trend reviews and annual product quality reviews in the tablet block.

## 3. When a CAPA Is Required

- Every major and critical deviation has a CAPA unless the Head of QA records why the investigation shows none is needed.
- Minor deviations need a CAPA only when the monthly trend review asks for one (SF-QA-001 section 8).
- A recurrent deviation always reopens or extends the earlier CAPA, or raises a new one that addresses why the earlier one failed.

## 4. Content of a CAPA

Each CAPA record carries a number CAPA-YYYY-nnnn and states: the linked deviation(s); the root cause it addresses; the **correction** (fix of the event); the **corrective action** (removes the cause of this event); the **preventive action** (prevents the same cause elsewhere); the owner; the due date; and the effectiveness check criteria and timing. Actions that change a document, equipment or process are carried out under change control (SF-QA-004).

## 5. Due Dates

Corrective actions for critical deviations are due within 30 days and for major deviations within 60 days of CAPA approval. An extension needs the Head of QA's approval before the due date, with an interim control in place.

## 6. Effectiveness Check

### 6.1 Defining the check

The effectiveness check is defined when the CAPA is approved, not when it is closed. It states what will be measured, over what period, and what result counts as effective. The default is a review **90 days after the action is implemented**, or after the next 10 batches made under the changed conditions if that is later.

### 6.2 Outcomes

- **Effective** — the criteria were met and the same failure mode did not recur on the equipment, product or process concerned during the review period.
- **Not effective** — the criteria were not met or the failure mode recurred. The CAPA is reopened, the original investigation is reviewed, and a revised action is approved.
- **Pending** — the review period has not ended. The due date of the check is recorded.
- **Not applicable** — for deviations closed with a correction only.

### 6.3 Who decides

The CAPA owner presents the evidence; QA verifies it; the Head of QA approves the outcome. A CAPA is closed only after its effectiveness check is approved as effective.

## 7. CAPA Review

QA reports open CAPAs, overdue actions and effectiveness outcomes to the monthly quality review. Two "not effective" outcomes for the same root-cause category within 12 months are escalated to the site quality council as a systemic issue.

## Revision History

| Version | Effective | Change |
|---|---|---|
| 4 | 2025-11-01 | Effectiveness check defined at approval; default 90 days or 10 batches; escalation of repeated "not effective" outcomes. |
| 3 | 2024-04-01 | Due dates by classification. |
