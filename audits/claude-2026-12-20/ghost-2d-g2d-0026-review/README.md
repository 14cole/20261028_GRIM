# G2D-0026 independent review evidence

Reviewed: cloud record at board commit 64723a47; kit 28d992dc; main 9031e3af (not modified).
`$S` stands for a scratch directory; the solver tree is a plain export of tools/GHOST at the pin plus the kit correction.patch.

* scripts/aud5.py: all-row dense-reference audit with rank and memory capture (env NODENSE=1 gives a timing-only run); contrast.py: kit hook with the correction trigger exposed as env CUTOFF; one.sh, time.sh launchers; cases.py shapes.
* out/res.jsonl audits, out/time.jsonl serial timings (the fill_1130_260 timing rows were launched without their material setting and are excluded from the record), out/summary.txt.
* REVIEW-RECORD.md: copy of the posted record.
