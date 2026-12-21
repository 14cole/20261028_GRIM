# G2D-0027 independent review evidence

Reviewed: evidence tree ab7a27b0; kit 28d992dc; main 9031e3af (not modified).
`$S` stands for a scratch directory. Trees: k = main plus correction and consistency patches; b = k plus guard.patch.

* scripts/probe.py: own driver (modes mono, bi, bidesk, monodesk, monock; causes none, rebuild, twice, guard, late2, skip, mem, cb, abort); one.sh launcher; cases.py shapes.
* out/res.jsonl: one trace per run; out/log.txt summary lines; out/jobs.txt job list (checkpoint runs were launched separately and are in the log).
* REVIEW-RECORD.md: copy of the posted record.
