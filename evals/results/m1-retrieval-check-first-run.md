# M1 retrieval check — sample questions (first-run settings)

> **Note added by hand:** this run uses the settings of the very first run, before any retrieval change — `GXPROOF_HEADING_WEIGHT=1 GXPROOF_ID_BOOST=0`. The original first-run output showed the same 7/10 with the same three failures (Q01, Q08, Q10). This copy was regenerated after the product was renamed, using the current report format, which adds the within-source-type column. What changed after this run, and why, is in `docs/architecture/m1-retrieval.md`.

> GxProof AI — public prototype, not validated, not for GMP use. Synthetic data only.

Generated 2026-12-11T20:46:40+00:00 · embedder `tfidf` · heading weight 1, record embedding `full`, ID boost 0.0 · offline, no API keys · pass = an acceptable source at rank 1–3 (top 5 retrieved).

**All sources searched together: 7/10 passed.** **Searched within the question's source type (`--kind`): 9/10 passed.**

| # | Question | Source type | Expected (any) | Rank, all sources | Rank, own source type | Top hit, all sources |
|---|---|---|---|---|---|---|
| Q01 | What makes a deviation major rather than minor? | sop | `sf-qa-001-deviation-handling#007`<br>`sf-qa-001-deviation-handling#008`<br>`sf-qa-001-deviation-handling#005` | **not in top 5 — FAIL** | **5 — FAIL** | `sf-qa-003-capa-management#003` (0.118) |
| Q02 | When is a CAPA effectiveness check carried out, and what counts as effective? | sop | `sf-qa-003-capa-management#006`<br>`sf-qa-003-capa-management#007` | 1 | 1 | `sf-qa-003-capa-management#006` (0.226) |
| Q03 | Does an operator need approval before increasing the press speed during a run? | sop | `sf-pr-003-tablet-compression-and-in-process-controls#006` | 1 | 1 | `sf-pr-003-tablet-compression-and-in-process-controls#006` (0.313) |
| Q04 | How often must punches be inspected for wear, and what is the wear limit? | sop | `sf-en-002-calibration-maintenance-and-tooling#006`<br>`sf-en-002-calibration-maintenance-and-tooling#007` | 1 | 1 | `sf-en-002-calibration-maintenance-and-tooling#007` (0.548) |
| Q05 | Can someone work to a revised SOP before their training on the new version is recorded? | sop | `sf-qa-006-training-and-qualification#004`<br>`sf-qa-006-training-and-qualification#005`<br>`sf-qa-006-training-and-qualification#007` | 1 | 1 | `sf-qa-006-training-and-qualification#004` (0.323) |
| Q06 | Who has the authority to decide batch disposition after a deviation? | sop | `sf-qa-005-batch-record-review-and-release#003` | 1 | 1 | `sf-qa-005-batch-record-review-and-release#003` (0.360) |
| Q07 | What did the 14:00 hardness check show for batch SF-24117? | batch_record | `bmr-sf-24117-paracetamol-500#006` | 3 | 3 | `bmr-sf-24117-paracetamol-500#007` (0.267) |
| Q08 | What was the loss on drying of the granules in batch SF-24117? | batch_record | `bmr-sf-24117-paracetamol-500#003` | **not in top 5 — FAIL** | 1 | `past-deviations#DEV-2026-0048` (0.302) |
| Q09 | Have we had hardness failures on compression line 2 before after someone raised the turret speed? | deviation | `past-deviations#DEV-2026-0040` | 2 | 1 | `bmr-sf-24117-paracetamol-500#009` (0.367) |
| Q10 | Which past deviations involved an operator working to a superseded SOP revision? | deviation | `past-deviations#DEV-2024-0089`<br>`past-deviations#DEV-2025-0122`<br>`past-deviations#DEV-2026-0003`<br>`past-deviations#DEV-2026-0059` | **5 — FAIL** | 1 | `sf-qa-006-training-and-qualification#009` (0.480) |

## Failures

- **Q01** (all sources) — returned: `sf-qa-003-capa-management#003` (0.118), `sf-qa-001-deviation-handling#013` (0.113), `sf-qa-001-deviation-handling#000` (0.106), `sf-qa-001-deviation-handling#006` (0.105), `past-deviations#DEV-2025-0058` (0.105)
- **Q08** (all sources) — returned: `past-deviations#DEV-2026-0048` (0.302), `past-deviations#DEV-2024-0017` (0.301), `past-deviations#DEV-2024-0092` (0.300), `past-deviations#DEV-2025-0154` (0.300), `past-deviations#DEV-2025-0088` (0.288)
- **Q10** (all sources) — returned: `sf-qa-006-training-and-qualification#009` (0.480), `sf-qa-004-change-control#006` (0.431), `sf-qa-006-training-and-qualification#004` (0.408), `sf-qa-002-investigation-and-root-cause-analysis#009` (0.352), `past-deviations#DEV-2025-0122` (0.338)
