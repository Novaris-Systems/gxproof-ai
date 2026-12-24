# M2 run 1 — kept as the baseline

The first M2 run with a correct invariant checker (an earlier run reported 0/20 because the checker counted GxProof's *refused* attempts as actions; only the checker was changed). The gate result was the same as now, 20/20.

Two evidence bugs found by reading these drafts were fixed afterwards; see [the design note](../../../docs/architecture/m2-workflow.md#first-run-and-what-changed-after-it):

1. Calibration "overdue" was stated even when the due date fell after the end of the log extract, so the records could not show it. This made S09 a Major; it is now Minor.
2. An out-of-tolerance finding from months earlier made the impact section put later results in doubt.

The classification, recurrence and root-cause rules were not changed.
