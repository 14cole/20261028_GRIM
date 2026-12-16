# Independent review: GHOST 2-D QR, correction and recovery patch, and the weighting / automatic-selection research

Reviewed evidence: branch `benchmarks/ghost-2d-qr-review-34a31872`, commit `97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12`.
Patch under review: `01-qr-correction-recovery.patch` (SHA-256 `adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c`),
applied to a clean detached copy of main `9031e3af37857db4cd78c330b57722d0f03885a4`.
Follows my review at `34a31872`.

Everything below was measured by me with my own scripts unless it is marked "kit". The kit's scripts were read, not executed.
Product code was not modified; all fault injection and all research variants are in-memory changes inside my own harness.
Main, product branches, the evidence branch and open PRs were not touched. No PR was opened and no CI was triggered.

Host: Linux x86-64 cloud container, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, one BLAS thread.
**Windows and macOS: not tested** (no such machine available to me).

Terms used below:
- "audited error" = equilibrated backward error of the delivered solution measured against the dense matrix of the same mesh; the limit is 1e-12 (unchanged).
- "miss" = a delivered column whose audited error (equilibrated or physical) exceeds 1e-12.
- "field" = largest difference of the far-field amplitude from a dense LU solve of the same mesh, relative to the peak.
- S = standard fit (the product default). W = the existing weighted fit (`GHOST_HMATRIX_EXPERIMENT=weighted`).
  R = W with the extra row multiplier squared. M = that multiplier to the power 1.5. U = W with paired-density sampling off.
  C = rows and columns both squared (my own addition, not in the kit).

## 1. Recommendations

### 1.1 Solver patch (`01-qr-correction-recovery.patch`): accept. No blocking finding.

| Area | Result |
|---|---|
| Kit integrity | all SHA-256 sums match; patch applies cleanly; 204 unit tests pass in the patched tree (153 s) |
| Five matched checks | all reproduced to the printed digit: 1,010 misses before, 0 after (3,610 columns) |
| Controls, hierarchical | 32 base/patched pairs, 22,384 columns: misses 6,357 → 5,177; no run got worse in residual, field or miss count |
| Controls, forced tiles | 10 pairs: 38 misses → 0 in the 8 delivered; the other 2 are now refused (both were real misses before) |
| Angular QR | every scenario I raised at `34a31872` now behaves correctly (section 3) |
| Recovery under Automatic | correct in all six scenarios, including dense admitted, dense denied, dense failing and replay failing (section 4) |
| Tiled sample check | refuses 4 of 4 real misses; 2 false refusals on borderline systems; blind to defects outside its chosen rows (section 5) |
| Cost | hierarchical: within run-to-run noise; tiled: about +6% time, +2 to +5% retained storage and coefficient requests (section 7) |

Non-blocking findings, in order of importance:

1. **The default (standard) hierarchical fit still delivers misses that the product does not report.** In my 29-case set, 22 standard runs
   deliver audited errors above 1e-12 (up to 1.1e-9) while the product's own `max_backward_error` reads 2e-14 to 4e-13. The patch does not
   change this and does not claim to. The misses are visible to a dense audit, not to a user. This is the main remaining limitation and is the
   subject of the selection research (section 6).
2. **The tiled sample check gives false refusals on borderline systems.** Nested core εr 160 and 180: refused at 1.01e-12 and 1.23e-12 although
   the audited error is 6.6e-13 and 8.3e-13 (0 misses); the unpatched tree delivers both correctly. Under explicit tiled compression these are
   now hard errors. The check read between 0.75× and 1.5× of the audited error near the limit, so it is neither an upper nor a lower bound.
3. **The tiled validation rows are chosen deterministically** (highest recorded row error first). A defect in a tile none of whose rows are chosen
   is not seen: an injected relative error of 1e-6 in one unsampled tile was delivered with field error 7.7e-7 and no warning. The unpatched
   tree has no check at all, so this is a limit of the new check, not a regression. Giving part of the sample to one random row per tile group
   would close it at no extra cost (64 random rows hit a 394-row tile of 3,148 with probability above 99.9%).
4. **The weighted fit still misses on the fine cylinder meshes**: εr 400 at 768 panels (361 of 722 columns, 2.84e-12; kit reports the same) and,
   new, at 1,152 panels (95 of 722, 1.06e-12). Neither is flagged by the product.
5. A late failure replays the whole request, including frequencies already finished. Correct but costly (74 s against 13 s in my two-frequency case).
6. The error text says dense "fits the currently estimated 0.70 GiB allowance" in a case where the planner had not admitted dense at that budget.
   Wording only; pre-existing.
7. Duplicate frequencies are rejected at input, so "repeated frequencies" could only be tested as a failure in a second, different frequency.

### 1.2 Automatic selection and weighting research: do not ship the sample-based decision rule as an accept/reject gate. Squared row weighting is promising but not ready as shown.

| Question | Result |
|---|---|
| Does squared row weighting (R) remove the misses? | Yes in every case I tried: 0 misses in 29 runs (20,938 columns), against 2 runs / 456 columns for W and 22 runs / 13,532 columns for S |
| Does R improve the field? | No, not reliably: better than W in 8 cases, similar in 9, **worse in 12** (worst 7.2×). Kit: 6 better, 3 worse of 9 |
| Is R more expensive? | Barely: storage +0.7% mean (max +12%), time +2%, peak memory +0.3% |
| Is pairing needed? | Yes: with pairing off, 4 of 10 cases miss (361 columns each) |
| Does the sample-based rule detect misses? | At trigger 1e-12: 96.5% on average, but only 65% in the weakest case; it also fires on up to 33% of selections for a clean run |
| Is the cylinder result physical? | The mesh error is 5 to 6 orders of magnitude larger than any difference between fits; same-mesh agreement says nothing about it |

My recommendation for the one automatic solver:
- Do not add a sample-based switch. With 64 rows the estimate ranges from 0.09× to 3.9× of the true value, so near the limit the decision
  depends on which rows were drawn. A rule that both misses and false-alarms cannot be an acceptance gate.
- Prefer making a weighted fit unconditional wherever weighting applies, with no user choice. Against the standard fit, W improves the residual in
  29 of 29 cases and the field in 25 of 29, for +9% storage, +4% time and +2% peak memory on average.
- R is the only variant with no miss anywhere, but it trades field accuracy for residual in 12 of 29 cases. Before adopting it, explain that
  trade. My symmetric variant C (rows and columns both squared) had no misses, was never worse than R in the field and beat W in 7 of 10, which
  suggests the row/column imbalance is the cause; it costs +23% storage and +19% time, so it is evidence, not a proposal.
- The product already records a free signal, `sampled_relative_row_exceedances`. Non-zero in 26 of 28 runs with misses and in 12 of 89 clean runs.
  It is no better than the sample rule and has the same two blind cases (the fine cylinders under W).

## 2. Accuracy of the patch (task 1)

Columns above 1e-12 out of 722 per run; hierarchical backend unless stated.

| Case | Fit | Unpatched | Patched | Patched audited error | Patched field | Note |
|---|---|---|---|---|---|---|
| nested core εr 100, 1 GHz | weighted | 44 | 0 | 2.86e-14 | 5.1e-12 | kit: same |
| nested core εr 200 | weighted | 303 | 0 | 9.62e-14 | 1.7e-11 | kit: same |
| nested core εr 400 | weighted | 348 | 0 | 4.00e-13 | 4.8e-10 | condition 1.1e6, quality gate fails, field above 1e-10 |
| large coating 0.5 GHz, batch 128 | weighted | 300 | 0 | 8.82e-13 | 9.6e-12 | kit: same |
| large coating 1 GHz, forced tiles, batch 256 | n/a | 15 | 0 | 9.54e-15 | 1.0e-13 | kit: same |
| nested εr 100 / 200 / 400 | standard | 722 each | 722 each | 8.09e-11 / 1.21e-10 / 5.07e-10 | 6.7e-10 / 3.1e-9 / 1.7e-8 | misses remain; product reports about 2.5e-14 |
| large coating 0.5 GHz | standard | 722 | 722 | 5.62e-12 | 9.4e-12 | misses remain |
| nested εr 100, RHS compression off | weighted | 95 | 0 | 2.85e-14 | 5.1e-12 | 361 columns corrected |

Residual, field and conditioning are separate outcomes:
- Residual: fixed in all five matched checks.
- Field: εr 400 stays at 4.8e-10 with a clean residual. That is conditioning (1.1e6), and the product's quality gate does fail there.
- Operator error under the standard fit dominates every remaining miss ("operator term" equals the audited error to three digits; the solve
  against the retained operator is at 1e-15). The correction cannot repair it because it corrects against the retained operator.

Other controls, patched against unpatched (airfoil, two bodies at two spacings, bridge, tilted and rotated coatings, nested and three-body
dielectrics, PEC, sheets, magnetic, egg shapes, ring at degree 2, resonant cylinder, bistatic null): identical or better in every pair.
Large coating at 1 GHz: weighted 47 → 0, tight-coating option 28 → 0. Raw: `raw/runs_a*.json`.

## 3. Angular QR under stress (task 2, first half)

Synthetic operator, support-aware QR off against on (`scripts/syn8.py`, `raw/syn8.json`).

| Scenario | Direct solves, off | Direct solves, on | Result |
|---|---|---|---|
| stable support, weak silent rows, 3 batches | 513 | 28 | |
| silent rows receive 1e-3 / 1e-6 / 1e-10 later | 199 to 513 | 56 | one in-place support extension, no restart |
| support alternates between two halves | 71 | 58 | the regression I reported at `34a31872` is gone |
| support grows / shrinks every batch | 731 / 735 | 107 / 161 | |
| 100 active rows, 144 or 256 columns | 326 / 535 | 21 / 22 | active rows fewer than columns |
| 3 active rows, 144 columns | 124 | 3 | |
| capacity 40 | 580 | 26 | |
| full support | identical | identical | bit-identical output |

Failure handling:
- Ledger refusal of the active-row or expansion reservation: now absorbed; the batch is solved directly, `qr_memory_refusals` is recorded, error 5e-16.
- Every reservation refused for three batches: 3 refusals, 432 direct solves, correct, no abort.
- A real `MemoryError` inside the expansion: propagates, basis unchanged, retry works.
- Cancellation at each of four checkpoints: propagates, basis unchanged, retry works.
- Rescaling newly active rows with magnitudes from 1e-200 to 1e150: equilibrated error at most 4.9e-16.
- The kit's count "30,710 → 398 direct solves" is for its own synthetic set; I did not rerun that set. My set shows reductions of the same kind.

## 4. Late correction failure under Automatic (task 2, second half)

Injected at the K-th retained correction (`scripts/rec.py`, `raw/rec/`). Four angles, batch 2.

| Case | Budget | Injected | Outcome | Samples | Field vs dense | Peak |
|---|---|---|---|---|---|---|
| nested εr 100 (n = 3,320) | 0.7 GiB (dense denied) | none | hierarchical | 8 of 8 | 9.6e-10 (standard fit) | 290 MiB |
| same | 0.7 | correction fails after one accepted batch | tile replay | 8 of 8 distinct | 1.33e-12 (kit: same) | 363 MiB |
| same | 0.7 | fails on first batch | tile replay | 8 of 8 | 1.33e-12 | 362 MiB |
| same | 0.7 | correction fails, then tiles fail | error; `__cause__` is the original correction failure | none | n/a | 362 MiB |
| same, 1.00 and 1.05 GHz | 0.7 | fails in the second frequency | whole request replayed on tiles | 16 of 16 distinct | 2.98e-12 | 363 MiB |
| egg coating 2.6 GHz (n = 13,186) | 6 GiB (dense admitted) | correction fails | dense LU | 8 of 8 | 4.8e-12 | 3.4 GiB |
| same | 6 | correction fails, then dense raises `MemoryError` | tile replay | 8 of 8 | 7.1e-12 | 3.4 GiB |

- No duplicated or missing samples in any recovered run; nothing partial is delivered when recovery fails.
- Peak memory stayed inside the budget in every run.
- Planner: for the 3,320-unknown case dense is chosen from 0.8 GiB up, compressed from 0.78 down to 0.4, refusal at 0.3.

## 5. The new tiled sample check (task 3)

Forced tiles, original thresholds. "Check" is the value the product computed; "audited" is the truth from the dense audit, obtained by
running once more with the check logged but not enforced (`nosample=1`).

| Case | Check | Audited error | Misses | Verdict |
|---|---|---|---|---|
| nested εr 100 | 4.9e-13 | 2.74e-13 | 0 | accepted, correct |
| nested εr 140 | 4.8e-13 | 3.40e-13 | 0 | accepted, correct |
| nested εr 160 | 1.01e-12 | 6.57e-13 | 0 | **false refusal** |
| nested εr 180 | 1.23e-12 | 8.33e-13 | 0 | **false refusal** |
| nested εr 200 | 1.89e-12 | 1.40e-12 | 337 | refused, correct |
| nested εr 400 | 2.79e-12 | 2.63e-12 | 361 | refused, correct |
| cylinder εr 400, 768 panels | 1.48e-12 | 1.98e-12 | 361 | refused, correct, but the check under-reads by 25% |
| cylinder εr 400, 384 panels, degree 2 | 4.17e-12 | 3.14e-12 | 361 | refused, correct |
| large coating 0.5 GHz | 1.4e-15 | 1.7e-14 | 0 | accepted, correct |

Accepted with zero misses, 33 further forced-tile runs (36 accepted in total, none with a miss): coatings, airfoil, three bodies, nested, PEC, sheets, magnetic, lossy, eggs, resonant
cylinder, ring at degree 2, nested at degree 2 (projected operators), and three runs with 4 assembly workers (results equal to one worker).
Two-polarisation tiled runs spool the second operator to disk, so these runs exercise spooled operators as well.

Fault injection into the first tiled operator (three dielectric bodies, n = 3,148):

| Injection | Outcome |
|---|---|
| one validation value changed after sealing | `OperatorIntegrityError` before factorisation |
| same, with the seal recomputed | refused by the check (3.3e-4) |
| tile with 43 of its rows in the sample, relative error 1e-9 | refused (1.85e-12) |
| same, 1e-11 | accepted; audited 7e-15, harmless |
| tile with none of its rows in the sample, 1e-9 | **delivered**: 361 misses, field error 7.7e-10, product reports 3.9e-15 |
| same, 1e-6 | **delivered**: audited 9.6e-10, field error 7.7e-7, product reports 3.9e-15 |
| large coating, unsampled tile, 1e-9 | **delivered**: 361 misses, field 9.0e-11 |

- Retained bytes, coefficient requests and runtime: section 7.
- "Off-diagonal rank exceeds 256" refusals (two bodies, bridge, three bodies at degree 2) are the existing rank limit, not the new check;
  confirmed identical in the unpatched tree for the two-body case.

## 6. Weighting and automatic selection (task 4)

29 cases × S, W, R with a dense audit each; M, C, U on 10 of them (117 runs, `raw/runs_v*.json`, `scripts/agg.py`).
Cases: concentric cylinders (εr 100, 400, lossy 400−20j; 384, 768, 1,152 panels; 0.7, 1.0, 1.3 GHz; degree 2), nested rectangles (εr 100, 200, 400;
0.8, 1.0, 1.2 GHz; degree 2; lossy εr 25), large coating at 0.5 and 1 GHz, asymmetric (rotated, tilted, unequal pair, two bodies, three bodies),
lossy, magnetic (three shapes), ring at degree 2, 16-sided resonator at resonance.

| Fit | Runs | Runs with misses | Missed columns | Runs with field above 1e-10 |
|---|---|---|---|---|
| S | 29 | 22 | 13,532 of 20,938 | 18 |
| W | 29 | 2 | 456 | 5 |
| R | 29 | 0 | 0 | 4 |
| M | 10 | 0 | 0 | 1 |
| C (mine) | 10 | 0 | 0 | 0 |
| U | 10 | 4 | 1,444 of 7,220 | 2 |

| Comparison | Field better / similar / worse | Residual better / worse | Storage | Time | Peak memory |
|---|---|---|---|---|---|
| W against S | 25 / 3 / 1 | 29 / 0 | +9.1% (max +31%) | +4% | +2.4% (max +13%) |
| R against W | 8 / 9 / 12 | 23 / 0 | +0.7% (max +12%) | +2% | +0.3% |
| M against W | 5 / 3 / 2 | 7 / 0 | +0.5% | +1% | +0.3% |
| C against W | 7 / 2 / 1 | 8 / 0 | +23% (max +69%) | +19% | +7% |
| U against W | 0 / 6 / 4 | 0 / 7 | −5% | −1% | −2% |

- R worse than W in the field: two bodies, cylinder εr 100, cylinder 1,152 panels, magnetic circle, large coating (4.0e-12 → 2.0e-11), three bodies,
  egg coating, nested εr 100 (5.1e-12 → 2.3e-11), nested degree 2, nested εr 200, nested 0.8 GHz, rotated coating (4.6e-12 → 3.3e-11).
- R better than W: cylinders at 384 and 768 panels, 1.3 GHz, lossy cylinder, unequal pair (2.5e-11 → 2.4e-12), nested εr 400 (4.8e-10 → 2.3e-11),
  ring degree 2, magnetic rotated coating (2.3e-11 → 1.4e-12).
- All R fields are at or below 1e-10 except four ill-conditioned cases where W is above it too.
- The remaining field outliers are conditioning, not fit: resonator 3.3e-9 at condition 5.7e7, nested 1.2 GHz 3.2e-10 at 2.5e6.
- The "local pairing" variant (kit: L) was not reproduced.

### 6.1 Sample-based decision rule, new seeds

Fixed solution, exact residual, the operator's own equilibration; the estimate is the scaled residual sum over the sampled rows times n / samples.
128 selections per run with my seeds, on 62 runs (all S and W, four R); stratified by the product's tree, and plain uniform rows for comparison
(`scripts/rs.py`, `raw/resample_summary.json`).

| Trigger | Detection in the 24 runs with misses: mean / worst | Runs always detected | False triggers in the 38 clean runs: mean / worst |
|---|---|---|---|
| 1e-12 | 96.5% / 64.8% | 18 of 24 | 3.4% / 32.8% |
| 8e-13 | 98.9% / 89.8% | 20 | 8.0% / 82.0% |
| 5e-13 | 99.9% / 97.7% | 22 | 17.5% / 100% |
| 2.5e-13 | 100% / 100% | 24 | 32.7% / 100% |

- Cylinder εr 400, 768 panels, weighted: 108, 117, 125 of 128 at the three kit triggers. Kit: 110, 118, 127. Consistent.
- Weakest case, new: cylinder at 1,152 panels, weighted, 83 of 128.
- Clean runs that trigger at 1e-12: large coating 0.5 GHz weighted (42 of 128), rotated coating standard (39), cylinder 0.7 GHz weighted (29), lossy cylinder weighted (24), three bodies standard (18).
- Uniform rows give the same rates within 2 points; stratification does not help.
- Gross standard-fit misses (above about 3e-12) are detected in 128 of 128 selections. The rule fails only within a factor of about 3 of the limit, which is exactly where a decision is needed.

### 6.2 Concentric cylinder against an independent series

My own two-interface series (`scripts/cser.py`), written from the boundary conditions with outgoing Hankel functions of the second kind;
fixture as in the kit (outer radius 0.10 m, shell 3.4−0.08j, core radius 0.045 m, εr 400, 1 GHz).

| Panels per circle | Largest complex difference from the series | Kit |
|---|---|---|
| 384 | 3.323e-4 | 3.32e-4 |
| 768 | 8.290e-5 | 8.29e-5 |
| 1,152 | 3.68e-5 | not in kit |

- Convergence is second order in panel size (ratios 4.01 and 2.25 for 2× and 1.5× refinement).
- Dense LU, S, W and R on one mesh differ from each other by at most 6e-10. The mesh error is 1e-4 to 1e-5.
- Caveat on my check: the overall constant (−4j) and the polarisation order were identified by trying the 16 simple candidates, not derived
  from the solver's code. The match to five digits in both polarisations at three mesh sizes makes a coincidence implausible.
- My first version of the series summed forward scatter by mistake (differences of order 0.5); fixed to backscatter before any result above.

## 7. Cost of the patch

Fresh process per run, no audit hooks, run alone on the host, order base, patched, patched, base, base, patched (`scripts/lb.txt`, `raw/bench_summary.json`).
Median of three; range in brackets.

| Case | Unknowns | Backend | Wall s, base | Wall s, patched | Change | Peak MiB, base → patched | Retained MiB | Coefficient requests |
|---|---|---|---|---|---|---|---|---|
| nested εr 100, weighted | 3,320 | hierarchical | 14.14 [13.63–14.38] | 14.24 [14.17–14.37] | +0.7% | 402 → 402 (-0.1%) | 171.1 → 171.2 | 1.54e+07 → 1.54e+07 |
| nested εr 100, standard | 3,320 | hierarchical | 12.38 [12.33–12.57] | 12.63 [12.54–13.97] | +2.1% | 364 → 364 (-0.0%) | 133.4 → 133.5 | 1.2e+07 → 1.2e+07 |
| large coating 0.5 GHz, weighted, batch 128 | 5,840 | hierarchical | 25.87 [25.57–25.91] | 25.36 [25.30–28.93] | -1.9% | 524 → 525 (+0.3%) | 251.0 → 251.2 | 2.5e+07 → 2.5e+07 |
| large coating 1 GHz, standard | 5,832 | hierarchical | 27.57 [26.03–28.92] | 26.19 [26.17–27.27] | -5.0% | 589 → 588 (-0.0%) | 248.3 → 248.5 | 2.31e+07 → 2.31e+07 |
| airfoil | 2,166 | hierarchical | 8.25 [8.04–8.39] | 8.86 [8.47–9.08] | +7.4% | 246 → 245 (-0.3%) | 55.5 → 55.5 | 6.78e+06 → 6.78e+06 |
| egg coating, standard | 5,801 | hierarchical | 30.62 [28.38–31.58] | 28.74 [28.42–31.24] | -6.2% | 555 → 555 (+0.0%) | 198.1 → 198.3 | 2.29e+07 → 2.29e+07 |
| cylinder εr 400, 768 panels, weighted | 3,072 | hierarchical | 13.38 [12.87–13.90] | 13.32 [12.96–13.73] | -0.4% | 381 → 381 (-0.0%) | 136.6 → 136.7 | 1.17e+07 → 1.17e+07 |
| nested εr 100, tiles | 3,320 | tiled | 21.73 [21.17–25.23] | 22.97 [22.24–23.95] | +5.7% | 420 → 429 (+2.1%) | 316.8 → 333.1 | 2.2e+07 → 2.31e+07 |
| three bodies, tiles | 3,148 | tiled | 16.05 [15.99–19.72] | 18.70 [18.20–19.78] | +16.5% | 384 → 384 (+0.1%) | 295.4 → 301.6 | 1.98e+07 → 2.02e+07 |
| large coating 1 GHz, tiles | 5,832 | tiled | 59.78 [57.85–60.85] | 63.94 [62.65–64.73] | +7.0% | 846 → 871 (+2.9%) | 912.4 → 941.0 | 6.8e+07 → 6.99e+07 |
| large coating 1 GHz, tiles, 4 workers | 5,832 | tiled | 31.96 [30.23–32.75] | 34.10 [32.74–35.27] | +6.7% | 884 → 926 (+4.7%) | 912.4 → 941.0 | 6.8e+07 → 6.99e+07 |

- Hierarchical runs: differences of −6% to +7% with overlapping ranges; I cannot distinguish the patch from noise on this shared host.
  Kit: 13.02 → 12.96 s and 391.4 → 391.5 MiB on the nested εr 100 weighted case; mine 14.14 → 14.24 s and 402 → 402 MiB.
- Tiled runs: +6 to +7% wall time on the nested and large-coating cases in both worker settings, +2 to +5% peak memory, +3 to +5% retained storage
  and coefficient requests (the validation rows). The three-body case reads +16.5%, but its base repeats alone span 23%.
- Timing variation on this host: up to 23% between repeats of the same configuration (three-body tiled base: 15.99 to 19.72 s).

## 8. Kit claims checked

| Kit claim | My result |
|---|---|
| 5 matched checks, 1,010 misses removed of 3,610 columns | reproduced exactly |
| standard fit still misses 722 columns on the nested systems and the 0.5 GHz coating | reproduced |
| 204 Linux tests pass | reproduced |
| recovery replay agrees with dense to 1.33e-12 | reproduced (1.33e-12) |
| 50 comparisons, 15,292 columns, 27 meet numerical gates, 23 also field 1e-10 | arithmetic confirmed from `comparisons.csv`; rows not individually rerun |
| R: 72 → 0 on the 768-panel cylinder, 2.84e-12 → 7.35e-14 | reproduced (361 → 0 of 722 with my angle set; 2.84e-12 → 7.35e-14) |
| series discrepancy 8.29e-5 and 3.32e-4 | reproduced with my own series |
| R improved the field in 6 of 9, worsened 3 | broader set: 8 better, 12 worse, 9 similar of 29 |
| 128-selection experiment: 110 of 128, 118 at 0.8× | 108 and 117 with new seeds |
| synthetic direct solves 30,710 → 398 | not rerun; my own synthetic set agrees in kind |

## 9. Weaknesses of this review

- One host, Linux only. Largest system 13,186 unknowns; largest tiled audit 6,640.
- Timing on a shared 4-core container; three repeats per configuration.
- A harness bug of mine dropped the reseeding data from the first variant pass; the 62 affected runs were repeated (`raw/runs_r*.json`). The first
  pass is kept for the variant tables.
- Tiled check: 9 borderline points only, all from two geometry families.
- Fault injection scales one tile uniformly; other defect shapes were not tried.
- Real out-of-memory kills by the operating system, a full spool disk and GPU paths were not exercised.
- Variant L and the kit's exact `asym`, `coatSkew` and bevelled-pair fixtures were not reproduced; I used my own asymmetric fixtures instead.
- R, M, C and U are my re-implementations from the kit's description (`scripts/rq.py`, option `variant=`); R reproduces the kit's numbers on the three cases I can compare.

## 10. Reproduce

```
git worktree add --detach W/base 9031e3af37857db4cd78c330b57722d0f03885a4
git worktree add --detach W/rev  9031e3af37857db4cd78c330b57722d0f03885a4
git -C W/rev -c core.autocrlf=false apply 01-qr-correction-recovery.patch
cd W/rev/tools/GHOST && python3 -m unittest discover -s tests
python3 scripts/gen2.py geo/cc400_768.geo 768 400 0            # cylinder fixtures
bash scripts/trun.sh scripts/l4.txt 3 out/v rq.py              # variants (edit the paths in the lists first)
python3 scripts/agg.py out/v ; python3 scripts/rs.py out/r ; python3 scripts/st.py out/t ; python3 scripts/bn.py out/bench
python3 scripts/cser.py 0.10 0.045 1 3.4 -0.08 400 0 out/v/cc400_768_R.json
python3 scripts/rec.py W/rev/tools/GHOST geo/n5_cw_m100.geo 1 meters out.json budget=0.7 fail=2
python3 scripts/syn8.py W/rev/tools/GHOST
```

Lists: `l1` controls, `l2` forced tiles, `l3`/`l5`/`l7` tile probes and injection, `l4` variants, `l6` reseeding, `lb` benchmark.
Geometries not in this folder are in the `geo` or `geometries` folders of my earlier audits under `audits/` (same file names);
the cylinder fixtures are generated by `scripts/gen2.py`.
