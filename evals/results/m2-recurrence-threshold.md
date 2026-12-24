# M2 recurrence rule — chosen on the deviation register

1610 pairs of past deviations on the same equipment; 570 share a recorded root cause (taken as 'same failure mode'). Embedder: TF-IDF. No scenario or expected answer was used.

| Rule | Recall | Precision |
|---|---|---|
| similarity ≥ 0.30 | 0.832 | 0.801 |
| similarity ≥ 0.40 | 0.832 | 0.836 |
| similarity ≥ 0.45 | 0.828 | 0.887 |
| similarity ≥ 0.50 | 0.828 | 0.904 |
| same category | 1.000 | 0.798 |
| same category, or similarity ≥ 0.45 (chosen) | 1.000 | 0.797 |

Missing a recurrence costs more than flagging one the reviewer dismisses (SF-QA-001 §8 requires the earlier CAPA to be reviewed), so the rule with full recall was chosen. On the register the similarity term adds nothing (every same-failure pair already shares a category); it is kept for new reports where the same failure mode is recorded under a different category, at a precision cost of 0.001 here. The register's descriptions are templated, so similarity separates failure modes more cleanly here than it will on new, free-text reports; M3 measures that on the 20 scenarios.
