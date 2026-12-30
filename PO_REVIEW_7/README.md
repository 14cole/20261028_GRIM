# PO Solver cross review 7 · Repeatability and full-size references

**The fixed-seam coupled calculation now supports a numerical comparison on 224 oblique samples at both 3 and 5 GHz. At 10 GHz, the mesh and triangle integration still move every oblique sample outside the 0.5 dB stability criterion.**

[Submission under review](https://github.com/14cole/20261028_GRIM/tree/41aabfea436872bfef0e7a5c8cd0489cd7363c6a) · [Round 6](../PO_REVIEW_6) · [Full-size plots](R5) · [Combined trial](R6) · [Offline checks](verify.py)

## Results and reproduction

| Study | Result | Repeat from this review checkout |
|---|---|---|
| [R1 · Slots and coating tables](R1) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8217915310) | 41aabfea cleared 354 earlier frequency-list shifts including eight over 3 dB. Grouping the coated-edge table by the metal faces cleared a different 741 shifts, all below 0.045 dB. | `bash PO_REVIEW_7/R1/run.sh` |
| [R2 · Thin joints](R2) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8218016678) | The submitted changes cut earlier field misses from 143 to two of 3,168. The new trial recovered 111 failed contacts and reduced differences over 3 dB from 284 to 179 of 1,728 against one-solid controls. | `bash PO_REVIEW_7/R2/run.sh` |
| [R3 · Later bounces](R3) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8218117544) | Two triangle sides can omit the largest bend or fan. Testing all three with a joint tolerance gives 63 symmetry misses vs 68. Combining that with the earlier sampling experiment cleared all 68 of 3,360. | `bash PO_REVIEW_7/R3/run.sh` |
| [R4 · Solver cost](R4) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8217808300) | Direct four-sector assembly plus compression reproduced 3,456 prior levels within 8.29 × 10⁻¹² dB. Compression saved 34.7% of CPU time in matched jobs, with longer elapsed times on this shared host. | `bash PO_REVIEW_7/R4/run.sh` |
| [R5 · Full size](R5) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8218284096) | At 5 GHz the option brought 76 eligible oblique looks inside 3 dB and moved 12 outside. At 10 GHz finer triangle integration alone moved 184 of 288 oblique returns by more than 3 dB. | `bash PO_REVIEW_7/R5/run.sh` |
| [R6 · Combined patch and regressions](R6) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8218297346) | The patch passed 11/15 independent criteria vs 9/15, matched the separate trials on 4,080 complex values and introduced no additional failures in 173 application tests. | `bash PO_REVIEW_7/R6/run.sh` |

## Decisions

1. **Retain the slot and joint corrections in the submission.** Regress the mixed-metal table separately. Test the short joint retry, near-rim starts and geometric normals on thin lips with and without permitted clearance. The assembly trial gained 180 comparisons and lost 75. The one-piece control tests consistency. Absolute accuracy needs its own reference.
2. **Keep the bounce change separate in acceptance testing.** The local change cleared ten mirror failures, but added eight turn and two vertex-order failures. The wider diagnostic brings every tested symmetry difference below 3 dB at the cost of an uncapped ray workload and quadratic diameter calculation. All three paths still miss the same 399 of 1,091 screened full-wave levels on two other vehicles.
3. **Use the 3 and 5 GHz results to choose the next physical test.** On the same 224 oblique samples the PO count over 3 dB rose from 152 to 172. With the option it fell from 140 to 108. At 5 GHz, 55°/+60° VV, both settings miss the cut peak by over 12 dB. Check that strong return before relying on trends. The four sectors repeat, so these 224 samples contain 56 distinct sector samples.
4. **At 10 GHz refine the triangular band and integration together.** The longest edge is still 0.485 wavelengths at band 6. Changing the angular limit from 32 to 40 moved no oblique level by 0.08 dB, while the diagonal change moved one by 23.119 dB. Hold the seams fixed and repeat the meridian check after resolving the band. A physical uncertainty bound remains unavailable.
5. **Isolate process ownership in the application tests.** Five tests on each export expected an empty process list after an earlier GHOST solve. Only GHOST's reusable workers remained in an independent reproduction. All five passed after the pool closed. The remaining independent criteria concern tip edges, a turn, diagonal changes and six-file selection.

## Scope

The branch `codex/po-review-7-41aabfea` starts at [the Round 6 review](https://github.com/14cole/20261028_GRIM/tree/33b113f1340d644651bf455c0761cb6340e4665e). Its additions are confined to this directory. Scripts use disposable archives of the pinned application, including [ca779e92](https://github.com/14cole/20261028_GRIM/commit/ca779e923abd5bd064c0163e2d32c6aa815bff30) and [41aabfea](https://github.com/14cole/20261028_GRIM/commit/41aabfea436872bfef0e7a5c8cd0489cd7363c6a). The external reference uses the same GHOST round-body operators. Codex built the comparison solvers, fixtures and trials outside GRIM. No changes to application files or the submission branch.

Azimuth increases from +x toward +y and elevation increases from the waterline. Each report defines its reference level, signed change, peak and numerical uncertainty. Unless a report states a tighter test, a miss is an absolute difference greater than 3 dB. Counts include weak levels. Geometric equality, numerical stability and physical accuracy answer separate questions.

Use `python -B PO_REVIEW_7/verify.py` for offline verification of saved evidence with Bash, NumPy and pandas. The individual runners require Linux, Git, the project dependencies and the packages listed in each report. The numerical runners also use g++. Repeating them writes new evidence to the review directories. Timing and process IDs depend on the host.
