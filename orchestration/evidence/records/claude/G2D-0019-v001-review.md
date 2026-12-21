# G2D-0019 independent review: native Windows historical performance and accuracy report

Reviewed evidence: Windows report and 42 companion files at `a1c81bef8f416a6673b287ab9e1a28630a42ffb9`. Arms A `6a1e8a5a`, B `8b7f11c2`, C `9031e3af` (main).

Supporting files: https://github.com/14cole/20261028_GRIM/tree/cfe21da531a568169cd9b89c8618e171a39804dd/audits/claude-2026-12-20/ghost-2d-g2d-0019-review

Disposition: **approved as an evidence record.** Every headline figure I checked recomputes from the published rows, and the report's cautious reading is the right one. No Windows measurement was repeated by me: I have no Windows machine. Nothing below is a Windows performance claim inferred from Linux.

Two kinds of evidence are kept apart:

- **Table inspection** (sections 1–3): recomputation from the published CSV files only.
- **Directly executed on Linux** (sections 4–5): unmodified main, 4 cores, about 15 GiB, GCC 13.3, used only for numerical questions that do not depend on the machine.

## 1. Integrity and headline numbers (table inspection)

All 42 listed files match their SHA-256 and sizes. From the per-job timing rows (`scripts/recompute.py`, `results/recompute.txt`):

| Claim | Recomputed |
|---|---|
| 329 attempts, 6 failed exits, 323 results, 233,206 field values | matches (161 + 162 rows; 323 × 722) |
| Lost process time 782.54 s | 782.54 s (one interval of 94.66 s is a log estimate, as stated) |
| 4 threads A→C: 3 pairs, 522.370 → 488.530 s, 6.48% | matches; per pair 6.49, 6.48, 5.98% |
| 4 threads B→C: 2 pairs, 511.991 → 491.874 s, 3.93% | matches; per pair 3.79, 4.07% |
| 1 thread A→C 10.32%, B→C 4.79% (3 pairs each) | matches; per pair within 0.2 points |
| Stage sums, CPU, working set and commit medians | match |
| Nine-frequency subset medians 446.579 / 433.344 / 416.738 s | match |
| Controls 15.114 / 14.787 / 14.263 s and 24.094 / 21.323 / 20.900 s | match |
| Dense for 198 jobs, hierarchical for 125, gates all pass, max condition 113,011.43 | match |
| B and C fields bitwise equal | 18 of 18 cases at both budgets; A equals C in 11 of 18 |
| Residual tables: 64,980 + 12,996 columns, maxima 7.49102e-13 / 9.93528e-13 / 1.72328e-11, zero misses | match |
| 18 whole-batch HH retries with 140 flagged columns; 18 VV proposal declines | match |

## 2. The incomplete B sweep and restart costs (table inspection)

- The B→C four-thread comparison rests on **two pairs** (rotation 1 of B never produced 8 GHz, even after a restart). Two pairs cannot support a median claim; 3.93% is a description of two observations. The one-thread B→C figure (4.79%, three pairs, spread 4.66–4.82%) is the firmer one.
- Counting failed attempts, C minus A per rotation was −33.8, −33.5, **+59.9 s** at four threads and **+89.3, +87.7**, −77.2 s at one thread. C minus B was −131.3 (B incomplete), −19.1, +70.4 s at four threads and +132.6, −42.2, −34.1 s at one thread. One failed 8 GHz attempt (91–173 s) costs more than the whole clean saving (34–77 s). The report says this; I confirm it from `attempt-cost.csv`.
- Failures: 5 of 12 first attempts at 8 GHz on B or C failed (B 2 of 6, C 3 of 6); A 0 of 6. That is far too few to estimate a rate, but it is not compatible with "rare".

## 3. Signed family effects on the small controls (table inspection)

The per-case C-versus-B figures recompute (four threads: pair +11.57%, gap +9.40%, magnet +1.92%, coat +2.50% by ratio of medians; pair and gap slower in all three rotations). My caution is about how much weight they bear:

- These jobs take 1.0–1.8 s. Each arm is first in the rotation exactly once, so position and rotation are confounded with only three rounds. Round-to-round swings on the same arm reach 10–15% (for example sheet: −12.9%, 0.0%, +0.1%; metal +2.1%, −11.4%, −11.5%).
- The sign flip "B→C +0.64% without the airfoil" comes from six families with one to two members each. It is a fair warning that the gain is not broad, but it is not evidence of a regression either. The report words this correctly as screening.

## 4. The 8 GHz operator rejection is not Windows-specific (directly executed on Linux)

My all-row census of the same airfoil input (hash `339683f5…`, 22,794 unknowns) on unmodified main, made during the G2D-0036 review, compared row by row with the Windows violation table (`scripts/census_compare.py`, `results/census_compare.txt`):

| | Windows C | Linux main | Common rows |
|---|---|---|---|
| VV rows over the 1e-11 operator limit | 28 | 26 | 25 |
| HH rows over the limit | 49 | 48 | 46 |
| Leaf | 69, positions [12287, 12465) | same | |
| Peak VV / equation | 2.290e-11 / 10009 | 2.468e-11 / 10009 | |
| Peak HH / equation | 3.842e-11 / 10046 | 4.098e-11 / 10046 | |

The rows that differ sit within 8% of the limit (for example 9.72e-12 against a limit of 1e-11). The median ratio of Linux to Windows row error is 0.99–1.00, range 0.83–1.24. So the defect is a property of the fit on this geometry, reproduced on a second platform and compiler, and the 49/178 (27.5%) per-draw detection chance is of the same size on Linux (48/178). On Linux the stock held-out draw I used passed (1.04e-12) while the defect was present, which is the same exposure the Windows report describes.

Limits: my census covered the damaged leaf and its sibling (356 rows) before repair and all rows after my own experimental repair; I did not rerun A or B on Linux.

## 5. Operator rejection versus angular retry, and coefficients versus fields

**Operator rejection and angular (right-hand-side) retry are different events.** From `recoveries.csv`: the HH whole-batch retries occur on A, B and C alike, with identical columns at 8 and 10 GHz and near-identical at 9 GHz. They are deterministic, pre-existing, recover on the same operator and are not a regression of C. The operator rejection occurs only on B and C, depends on the random draw, and is the one that loses a frequency.

**Direct LU versus streamed products.** For 8, 9 and 10 GHz the report has backward errors from full matrix products but no independent field. That is a real gap: section 5 below shows a backward error near 1e-13 does not by itself bound the field difference at 1e-10. The report states the gap; I agree it must stay open rather than be read as "0 misses at all ten frequencies".

**The A 9 GHz VV value 9.935e-13** (limit 1e-12) recomputes from the table and is the nearest miss in the record (0.65% margin). It belongs to the old baseline A, not to C (2.1e-14 at the same angle).

**Coefficient difference at 7 GHz (directly executed on Linux).** I solved the airfoil with the automatic route and with dense LU on the identical mesh at 4 and 7 GHz and compared full solution vectors (`scripts/foil.py`, `results/foil.jsonl`):

| | Windows C | Linux main |
|---|---|---|
| 4 GHz HH worst relative coefficient difference | 3.45e-7 | 8.1e-8 |
| 4 GHz HH field difference | 3.9e-12 | 1.2e-11 |
| 7 GHz HH worst relative coefficient difference | 8.71e-7 | 1.50e-7 |
| 7 GHz HH field difference | 1.47e-11 | 3.1e-12 |
| 7 GHz VV worst relative coefficient difference | not listed | 3.5e-11 |
| 7 GHz equilibrated backward error | 3.4e-13 | 1.2e-13 |

Same pattern on both platforms: HH coefficients differ by about 1e-7 while fields agree to about 1e-11. Three observations explain it:

1. The difference is exactly the residual amplified by the inverse. Solving the dense system for the residual reproduces the coefficient difference to 0.03–2% on VV and on my two larger shapes from G2D-0041 (`results/coef.jsonl`), so there is no unexplained error source.
2. In the Windows table the coefficient gap is the same on A and C to four digits (8.7123e-7 and 8.7121e-7) although their fits differ. It tracks the residual on the retained operator (3.03e-13 and 3.00e-13), not the operator-fit term (1.6e-13 and 4.2e-14). The fit change between A and C is therefore not the cause.
3. The HH solution has norm 5e4–3.6e5 for a right-hand side of norm about 1, and at 7 GHz HH the dense reference's own correction step disagrees by 11–17%. The HH coefficient vector is itself only determined to about 1e-8 by any double-precision solver. It contains large components that do not radiate.

Conclusion: the coefficient difference is expected behaviour for this ill-scaled HH system and is not a defect. Fields and backward errors are the meaningful checks; a coefficient-agreement criterion would not be. One caution from my 4 GHz run: one HH batch had equilibrated backward error 9.66e-13 against the 1e-12 limit, so this geometry runs close to that limit on Linux as well.

## Weaknesses

- No Windows execution of any kind. Timing, memory, restart and commit figures are accepted on the strength of internal consistency only; raw logs, arrays and scripts stay on the Windows machine and I did not see them.
- A consistent table can still be wrong at the source (timer scope, a mislabelled arm); recomputation cannot detect that.
- My Linux census predates this review and covers 356 of 22,794 rows before repair.
- Linux and Windows differ in the airfoil numbers by factors of 3–6 in coefficient gap; I did not find out why (BLAS, compiler or thread scheduling are all possible).
- I did not check the memory forecast ratios, the preallocation record, the admission trace or the physical-convergence tables beyond reading them.
- No independent field exists for 8–10 GHz on either platform from this review.
