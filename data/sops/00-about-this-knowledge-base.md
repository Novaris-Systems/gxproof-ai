# About This Knowledge Base

**Document ID:** SF-KB-000
**Status:** Synthetic — written for the GxProof AI prototype. Not a real procedure. Not for GMP use.

## 1. Purpose

This folder holds the standard operating procedures (SOPs) of **Sahyadri Formulations Pvt. Ltd.**, a fictional manufacturer of oral solid dosage forms (tablets) created by Novaris Systems for the GxProof AI prototype. The plant is described as supplying India under the revised Schedule M and the United States under FDA current good manufacturing practice (21 CFR Parts 210 and 211).

## 2. Important Notice

Every SOP, document number, limit, time line, batch, person and equipment number in this repository is invented. None of it was copied from a real company's procedures, batch records or deviation reports, and none of it should be used to run a real plant. The procedures are deliberately simplified so that retrieval, citation and the Quality Unit approval gate can be evaluated in the open.

## 3. What Is Indexed

- `sops/` — twelve SOPs: deviation handling, investigation and root cause analysis, CAPA, change control, batch record review and release, training, line clearance, wet granulation and drying, tablet compression, film coating, equipment cleaning, and calibration, maintenance and tooling.
- `batch_records/` — three batch manufacturing record (BMR) extracts.
- `records/past_deviations.csv` — the past deviation register, indexed one deviation per passage.

Equipment logs, the equipment master and training records (`records/equipment.csv`, `records/equipment_log.csv`, `records/training_records.csv`) are structured data used by the investigation workflow; they are not indexed for free-text search.

## 4. Document Conventions

- SOP numbers: SF-QA-nnn (Quality Assurance), SF-PR-nnn (Production), SF-EN-nnn (Engineering).
- Record numbers: deviations DEV-YYYY-nnnn, CAPAs CAPA-YYYY-nnnn, change controls CC-YYYY-nnn, batches SF-nnnnn, equipment by area code (CMP-02 is the tablet press on compression line 2).
- Sections are numbered so a citation can point to a clause.
- Each SOP states its version and effective date; training records refer to those versions.
