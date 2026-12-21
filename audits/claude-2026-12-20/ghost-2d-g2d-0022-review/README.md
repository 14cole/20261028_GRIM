# G2D-0022 independent review evidence

Candidate: evidence tree 876793169bad078cf49594c46871fb395aac7e2d. Baseline: main 9031e3af (not modified).
`$S` in scripts stands for a scratch directory holding plain exports of `tools/GHOST` at the pin:
`t/base` (main), `t/mix` (study mixed.patch), `t/nopad` (mixed.patch with the copy padding set to zero), `t/q` (study correction.patch).

* `scripts/sw.py` sweep driver (env SW_WORKERS forces a worker count); `qa.sh`, `qb.sh` the two timing queues.
* `scripts/aud3.py` dense-reference all-row audit with the study's weighting hook (`contrast.py`, thresholds exposed through env); `one.sh` one audit job; `cases.py` shapes (families fill, nest are new).
* `out/sweeps` per-sweep records and log; `out/audit` per-request audit rows, job lists and log.
* `fixtures` the study's three sweep geometries as used.
* `REVIEW-RECORD.md` copy of the record posted on the coordination branch.
