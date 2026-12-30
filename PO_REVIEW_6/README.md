# PO Solver cross review 6 · Defects and coupled bodies

**Keep the electrically connected fin root. Its agreement with whole-body calculations carried over to a changing radius and unequal fins. At full size, the high-frequency oblique references still move too much to judge PO.**

[Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) · [Round 5](../PO_REVIEW_5) · [Submission under review](https://github.com/14cole/20261028_GRIM/tree/596312f7cd24237c1eed5d1fa55338bdf1d68f03) · [Offline verification](verify.py)

## Decisions

1. **Correct reproducible code defects first.** Check every contributing height independently at slots. For contact detection, keep the near-edge test and check permitted gaps all the way to the first entering hit. A ray alone skips some offset lips. The geometry trial reduced differences over 3 dB against an equivalent one-piece exterior from 143 to 2 in 3,168 comparisons. Against full wave, screened misses only fell from 226 to 224 of 412 and the raw count rose from 332 to 339 of 576. Use separate acceptance criteria for geometry and physical accuracy.
2. **Trace the remaining mirror discrepancy in later bounces.** On case 1057 at 5 GHz, 13° elevation, 161° versus 19° VV, the sampling trial still leaves a 7.022 dB discrepancy. The first surface and edge terms agree in complex field. Keep this case and the unresolved strict tests when evaluating another change.
3. **Refine the round sections and triangular band separately.** The two 240 × 48 mm examples passed the nominal target. Of 1,091 looks with six whole-body levels spanning at most 0.5 dB, 1,075 matched all six within 0.5 dB. Only 16 were more than 10 dB below the peak. On the 96 × 8 inch case at 10 GHz, doubling the meridian subdivision parameter alone moved a peak look by 54.476 dB. Increasing the order limit from 32 to 40 moved no look by more than 0.047 dB. Direct sector assembly could reduce the memory needed for further refinement. The 32 and 64 GB estimates are projections. One smaller job used 9.5% more memory than projected.
4. **Keep ranking and absolute accuracy separate.** The GHOST option gained 108 screened individual levels within 3 dB on four held-back tip positions but lost 89 net correct pairwise rankings. The 11 drawings belong to one family. The measured almond also shows why a small numerical spread alone cannot bound physical error.
5. **Keep the frequency split and compiled phase results in perspective.** The isolated-fin study and the smaller whole-vehicle control had different CPU savings, 29.6% and 6.6%. The Windows x64 library cross-compiled and exported the expected function. Actual runtime tests used Linux.

## Reports and reproduction

| Study | Finding | Repeat from this checkout |
|---|---|---|
| [R1 · Slotted rail](R1) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213464959) | Independent tests of contributing ray heights removed 354 of 354 list shifts in 3,312 comparisons, eight over 3 dB. | `bash PO_REVIEW_6/R1/run.sh` |
| [R2 · Thin joints](R2) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213518448) | The submitted search missed 187/212 contacts, a ray alone missed 95, and the ray plus permitted gap check missed zero. | `bash PO_REVIEW_6/R2/run.sh` |
| [R3 · New submissions](R3) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213504035) | The split correction cleared 412 shifts. The bevel improved the isolated reflection but lost three net screened looks against full wave. | `bash PO_REVIEW_6/R3/run.sh` |
| [R4 · Regression survey](R4) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213653329) | The prior 31 radius errors cleared. The strict suite passed 9/15. Rotation and mirror tests still missed 41 and 12 of 840 each. | `bash PO_REVIEW_6/R4/run.sh` |
| [R5 · Tapered roots](R5) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213689767) | Coupling matched nominal within 0.5 dB on all 1,091 screened looks. Blocking physical root current produced 340 misses over 3 dB. | `bash PO_REVIEW_6/R5/run.sh` |
| [R6 · Four sectors](R6) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213561715) | Matched CPU time fell 57% at order 24. Across 1,728 final levels the largest absolute discrepancy was under 2.50 × 10⁻¹³ dB. | `bash PO_REVIEW_6/R6/run.sh` |
| [R7 · Full size](R7) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213846449) | At 3 GHz each tab setting missed 20/52 stable oblique looks. Only broadside survived the full 5 and 10 GHz screen. | `bash PO_REVIEW_6/R7/run.sh` |
| [R8 · Design ranking](R8) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213776700) | On held-back tip positions, PO got 961/1,460 directions of change right and the option got 872. | `bash PO_REVIEW_6/R8/run.sh` |
| [R9 · Measured almond](R9) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213592720) | At 2.575 GHz on the larger Austin almond, EFIE missed 54/1,070 numerically screened samples by more than 3 dB. | `bash PO_REVIEW_6/R9/run.sh` |
| [R10 · Compiled phase sums](R10) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213643193) | CPU savings were 0.387 minute on the 432,000-sample fin study and 0.028 minute on a separate 1,440-sample vehicle control. | `bash PO_REVIEW_6/R10/run.sh` |

## Scope

The separate branch `codex/po-review-6-596312f7` starts at the [Round 5 review](https://github.com/14cole/20261028_GRIM/tree/bdb63e973a5566e033673efb0eca29e035de4634). Its Round 6 changes are confined to this directory. No application edits, merges or changes to the submission branch. The runners extract the pinned application revisions in temporary directories. The GHOST round-body sources used by the external solver match those in the submission. Codex built the numerical references, controls and trials outside GRIM. UT Austin supplied the measured data in R9 under the included license.

Azimuth increases from +x toward +y and elevation rises from the waterline. Cut plots and data retain both polarizations and the weak levels. A miss is an absolute difference greater than 3 dB. Each report names its baseline, depth definition and numerical or measurement limitations. Repeated symmetry directions, nearby samples and pairs sharing one shape are correlated.

## Verify without running the solvers

Run `python -B PO_REVIEW_6/verify.py` with Python, NumPy, pandas and Bash. It checks report links, syntax, archive integrity, geometry and regression results, signed levels rebuilt from complex fields, rankings and the source measurements. It uses stored results from this checkout.

For new solves use Linux x86-64 with Git, g++, the project's Python packages, SciPy, pandas and Matplotlib 3.7 or newer. Use a checkout containing the c7edff98 ancestor. Drivers fetch missing pinned objects when needed. Some studies reuse controls from earlier reports. Re-running replaces the associated evidence and timings in the review directory. The shared machine had four CPU cores and 16 GiB RAM. The numerical jobs used one worker per process and timings include variable contention.
