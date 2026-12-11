# M1 retrieval check — sample questions

> GxProof AI — public prototype, not validated, not for GMP use. Synthetic data only.

Generated 2026-12-11T20:46:38+00:00 · embedder `tfidf` · heading weight 2, record embedding `full`, ID boost 0.1 · offline, no API keys · pass = an acceptable source at rank 1–3 (top 5 retrieved).

**All sources searched together: 10/12 passed.** **Searched within the question's source type (`--kind`): 12/12 passed.**

| # | Question | Source type | Expected (any) | Rank, all sources | Rank, own source type | Top hit, all sources |
|---|---|---|---|---|---|---|
| H01 | How long can dirty equipment wait before it has to be cleaned? | sop | `sf-en-001-equipment-cleaning#005` | 1 | 1 | `sf-en-001-equipment-cleaning#005` (0.187) |
| H02 | Is human error accepted as a root cause? | sop | `sf-qa-002-investigation-and-root-cause-analysis#008` | 1 | 1 | `sf-qa-002-investigation-and-root-cause-analysis#008` (0.460) |
| H03 | What must be done if line clearance finds tablets from the previous product? | sop | `sf-pr-001-line-clearance#007` | **not in top 5 — FAIL** | 1 | `past-deviations#DEV-2026-0035` (0.292) |
| H04 | What happens if the LOD is below the alert range but still within the limit? | sop | `sf-pr-002-wet-granulation-and-drying#005` | 2 | 2 | `sf-pr-002-wet-granulation-and-drying#008` (0.346) |
| H05 | How long can a coating suspension be used after it is prepared? | sop | `sf-pr-004-film-coating#003` | 2 | 1 | `past-deviations#DEV-2024-0024` (0.199) |
| H06 | What happens to tablets made since the last passing IPC check when a result fails? | sop | `sf-pr-003-tablet-compression-and-in-process-controls#007`<br>`sf-qa-001-deviation-handling#009` | 2 | 2 | `sf-qa-002-investigation-and-root-cause-analysis#005` (0.280) |
| H07 | Which punch set was used to compress SF-24117 and what was its compression count? | batch_record | `bmr-sf-24117-paracetamol-500#005` | 3 | 1 | `sf-pr-003-tablet-compression-and-in-process-controls#009` (0.485) |
| H08 | What turret speed was batch SF-24093 run at? | batch_record | `bmr-sf-24093-paracetamol-500#005` | 1 | 1 | `bmr-sf-24093-paracetamol-500#005` (0.329) |
| H09 | Was there a spray rate problem during coating of SF-24109? | batch_record | `bmr-sf-24109-metformin-500-fc#006` | 1 | 1 | `bmr-sf-24109-metformin-500-fc#006` (0.293) |
| H10 | Previous deviations caused by worn punch tips | deviation | `past-deviations#DEV-2024-0037`<br>`past-deviations#DEV-2025-0084`<br>`past-deviations#DEV-2025-0091` | **4 — FAIL** | 1 | `sf-en-002-calibration-maintenance-and-tooling#008` (0.084) |
| H11 | Has the fluid bed dryer temperature probe drifted before? | deviation | `past-deviations#DEV-2025-0087`<br>`past-deviations#DEV-2025-0088`<br>`past-deviations#DEV-2025-0135`<br>`past-deviations#DEV-2026-0028`<br>`past-deviations#DEV-2026-0087` | 2 | 1 | `sf-pr-002-wet-granulation-and-drying#001` (0.380) |
| H12 | Data integrity deviations where IPC results were written before the test was done | deviation | `past-deviations#DEV-2025-0064`<br>`past-deviations#DEV-2026-0092` | 1 | 1 | `past-deviations#DEV-2026-0092` (0.230) |

## Failures

- **H03** (all sources) — returned: `past-deviations#DEV-2026-0035` (0.292), `past-deviations#DEV-2025-0068` (0.285), `past-deviations#DEV-2026-0019` (0.283), `past-deviations#DEV-2025-0155` (0.283), `past-deviations#DEV-2025-0160` (0.278)
- **H10** (all sources) — returned: `sf-en-002-calibration-maintenance-and-tooling#008` (0.084), `sf-qa-002-investigation-and-root-cause-analysis#012` (0.083), `sf-en-002-calibration-maintenance-and-tooling#007` (0.082), `past-deviations#DEV-2025-0084` (0.079), `past-deviations#DEV-2025-0091` (0.078)
