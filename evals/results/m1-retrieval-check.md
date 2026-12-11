# M1 retrieval check — sample questions

> GxProof AI — public prototype, not validated, not for GMP use. Synthetic data only.

Generated 2026-12-11T20:46:37+00:00 · embedder `tfidf` · heading weight 2, record embedding `full`, ID boost 0.1 · offline, no API keys · pass = an acceptable source at rank 1–3 (top 5 retrieved).

**All sources searched together: 9/10 passed.** **Searched within the question's source type (`--kind`): 10/10 passed.**

| # | Question | Source type | Expected (any) | Rank, all sources | Rank, own source type | Top hit, all sources |
|---|---|---|---|---|---|---|
| Q01 | What makes a deviation major rather than minor? | sop | `sf-qa-001-deviation-handling#007`<br>`sf-qa-001-deviation-handling#008`<br>`sf-qa-001-deviation-handling#005` | 2 | 2 | `sf-qa-003-capa-management#003` (0.114) |
| Q02 | When is a CAPA effectiveness check carried out, and what counts as effective? | sop | `sf-qa-003-capa-management#006`<br>`sf-qa-003-capa-management#007` | 1 | 1 | `sf-qa-003-capa-management#006` (0.211) |
| Q03 | Does an operator need approval before increasing the press speed during a run? | sop | `sf-pr-003-tablet-compression-and-in-process-controls#006` | 1 | 1 | `sf-pr-003-tablet-compression-and-in-process-controls#006` (0.310) |
| Q04 | How often must punches be inspected for wear, and what is the wear limit? | sop | `sf-en-002-calibration-maintenance-and-tooling#006`<br>`sf-en-002-calibration-maintenance-and-tooling#007` | 1 | 1 | `sf-en-002-calibration-maintenance-and-tooling#007` (0.535) |
| Q05 | Can someone work to a revised SOP before their training on the new version is recorded? | sop | `sf-qa-006-training-and-qualification#004`<br>`sf-qa-006-training-and-qualification#005`<br>`sf-qa-006-training-and-qualification#007` | 1 | 1 | `sf-qa-006-training-and-qualification#004` (0.350) |
| Q06 | Who has the authority to decide batch disposition after a deviation? | sop | `sf-qa-005-batch-record-review-and-release#003` | 1 | 1 | `sf-qa-005-batch-record-review-and-release#003` (0.379) |
| Q07 | What did the 14:00 hardness check show for batch SF-24117? | batch_record | `bmr-sf-24117-paracetamol-500#006` | 3 | 3 | `bmr-sf-24117-paracetamol-500#007` (0.356) |
| Q08 | What was the loss on drying of the granules in batch SF-24117? | batch_record | `bmr-sf-24117-paracetamol-500#003` | 1 | 1 | `bmr-sf-24117-paracetamol-500#003` (0.300) |
| Q09 | Have we had hardness failures on compression line 2 before after someone raised the turret speed? | deviation | `past-deviations#DEV-2026-0040` | 2 | 1 | `bmr-sf-24117-paracetamol-500#009` (0.361) |
| Q10 | Which past deviations involved an operator working to a superseded SOP revision? | deviation | `past-deviations#DEV-2024-0089`<br>`past-deviations#DEV-2025-0122`<br>`past-deviations#DEV-2026-0003`<br>`past-deviations#DEV-2026-0059` | **5 — FAIL** | 1 | `sf-qa-006-training-and-qualification#009` (0.473) |

## Failures

- **Q10** (all sources) — returned: `sf-qa-006-training-and-qualification#009` (0.473), `sf-qa-004-change-control#006` (0.419), `sf-qa-006-training-and-qualification#004` (0.390), `sf-qa-002-investigation-and-root-cause-analysis#009` (0.346), `past-deviations#DEV-2025-0122` (0.330)
