# M1 retrieval ablation

> GxProof AI — public prototype, not validated, not for GMP use. Synthetic data only.

Generated 2026-12-11T20:46:55+00:00 by `scripts/m1_ablation.py`. TF-IDF embedder, offline. Pass = an expected source at rank 1–3.

| Heading weight | Record embedding | ID boost | Sample (gate) | Held-out | Sample misses | Held-out misses |
|---|---|---|---|---|---|---|
| 1 | full | 0.0 | 7/10 | 6/12 | Q01, Q08, Q10 | H03, H05, H07, H08, H09, H10 |
| 1 | full | 0.1 | 8/10 | 9/12 | Q01, Q10 | H03, H05, H10 |
| 1 | full | 0.2 | 8/10 | 9/12 | Q01, Q10 | H03, H05, H10 |
| 1 | values | 0.0 | 7/10 | 5/12 | Q01, Q08, Q10 | H03, H04, H05, H07, H08, H09, H10 |
| 1 | values | 0.1 | 8/10 | 8/12 | Q01, Q10 | H03, H04, H05, H10 |
| 1 | values | 0.2 | 8/10 | 8/12 | Q01, Q10 | H03, H04, H05, H10 |
| 2 | full | 0.0 | 8/10 | 8/12 | Q08, Q10 | H03, H07, H08, H10 |
| 2 | full | 0.1 | 9/10 | 10/12 | Q10 | H03, H10 |
| 2 | full | 0.2 | 9/10 | 10/12 | Q10 | H03, H10 |
| 2 | values | 0.0 | 7/10 | 8/12 | Q01, Q08, Q10 | H03, H05, H07, H08 |
| 2 | values | 0.1 | 8/10 | 10/12 | Q01, Q10 | H03, H05 |
| 2 | values | 0.2 | 8/10 | 10/12 | Q01, Q10 | H03, H05 |
| 3 | full | 0.0 | 8/10 | 8/12 | Q08, Q10 | H03, H07, H08, H10 |
| 3 | full | 0.1 | 9/10 | 10/12 | Q10 | H03, H10 |
| 3 | full | 0.2 | 9/10 | 10/12 | Q10 | H03, H10 |
| 3 | values | 0.0 | 8/10 | 9/12 | Q08, Q10 | H03, H07, H08 |
| 3 | values | 0.1 | 9/10 | 11/12 | Q10 | H03 |
| 3 | values | 0.2 | 9/10 | 11/12 | Q10 | H03 |
