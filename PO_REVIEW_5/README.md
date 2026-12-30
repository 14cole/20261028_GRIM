# PO Solver cross review 5 · Fin roots and solid joints

**The finite-thickness solver matched nominal whole-body EFIE within 0.5 dB on all 3,109 screened samples across four small targets. A separate visibility defect still lets an unrelated frequency change the submitted PO result by 11.538 dB at a selected weak minimum.**

[Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) · [Round 4 decisions](../PO_REVIEW_4) · [Check the stored evidence](verify.py)

## Decisions

1. **Check each relevant ray height independently.** The [slot trial](R5/slot.patch) removes 250 shifts in 1,728 comparisons, including all six correlated repeats over 3 dB. Together with the [extra contact probes](R3/probe.patch) it retains all 7,776 earlier frequency-list checks. This addresses repeatability. The separate strict suite still passes only 9 of 15 tests. Edge detection, mixed metal, transfer, diagonals, mirror and turn remain open.
2. **Keep geometric consistency separate from physical accuracy.** Extra probes recovered eight of nine missed contacts on deliberately difficult boundaries. One narrow contact fell between probes. Moving a cutoff to the correct location left ten changes over 3 dB in error per bounce setting against full wave. The absolute one-bounce miss count increased on the screened sample. I would keep both tests and require a separate field comparison before treating a cutoff change as an accuracy improvement.
3. **Keep the wall around the fin root in the coupled calculation.** Remove the buried skin, share the physical perimeter with the fin and allow a row of wall triangles on each side before joining to the GHOST end pieces. The root current was sensitive to seam placement. On the new three-fin holdout, the mixed solver used 806 MiB versus 1,259 MiB for the cyclic whole-body reference but ran slower. The mixed solver and the control that blocks root current are external experiments. Neither is a tab setting.
4. **Use the whole-surface cross-check when extending the reference.** The next test worth running is a longer finned body with a changing radius near the root and no rotational symmetry. Keep the two equations and alternate diagonals. The small-cylinder results do not bound error on full-size vehicles at 10 GHz.

## Results and reproduction

Each report links the full azimuth cuts, signed differences and depth counts. Run commands from the root of this review checkout. Issue links point to the individual publication for each result.

| Study | Main result | Repeat |
|---|---|---|
| [R1 · Whole exterior](R1) · [issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209804463) | The primary six-solution range is ≤0.5 dB on 2,380 of 2,592 looks. | `bash PO_REVIEW_5/R1/run.sh` |
| [R2 · Finite roots](R2) · [issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209940423) | Maximum screened difference from nominal is 0.361 dB. Releasing the root constraint recovers 686 screened looks within 3 dB. | `bash PO_REVIEW_5/R2/run.sh` |
| [R3 · Submitted correction](R3) · [issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209750764) | The submitted search passes all 7,776 replays but misses nine of ten known contacts in the boundary test. | `bash PO_REVIEW_5/R3/run.sh` |
| [R4 · Joint cutoff](R4) · [issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209775714) | A 1 μm step change moves one PO level by 15.182 dB at 9.725 GHz. Fine EFIE changes by less than 0.001 dB. | `bash PO_REVIEW_5/R4/run.sh` |
| [R5 · Slotted blocker](R5) · [issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209877609) | A zero-weight extra height changes a contributing ray's visibility. Independent checks restore list invariance on these cases. | `bash PO_REVIEW_5/R5/run.sh` |
| [R6 · Actual tab](R6) · [issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209826400) | The GHOST option changes screened misses from 734 to 767 across the first three bodies. | `bash PO_REVIEW_5/R6/run.sh` |
| [R7 · Fin thickness](R7) · [issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209835058) | 281 of 2,378 jointly screened looks change by over 3 dB when solid fins become sheets. | `bash PO_REVIEW_5/R7/run.sh` |
| [R8 · Three-fin holdout](R8) · [issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209994989) | Maximum screened mixed difference is 0.373 dB. The tab option reduces screened misses from 216 to 170. | `bash PO_REVIEW_5/R8/run.sh` |

## Reading the comparisons

The full-wave work uses small PEC cylinders 60 mm long, 40 or 60 mm in diameter at 3 and 5 GHz. The joint work includes separate prisms and other frequencies. Azimuth runs from +x toward +y. Elevation increases upward from the waterline. Both VV and HH are included. A sample is one shape, frequency, azimuth, elevation and polarization. Symmetry repeats are correlated and the samples do not estimate prevalence in a fleet.

For the four cylinders there are 3,456 samples. Keep the 3,109 with a range ≤0.5 dB across electric and combined field equations on three meshes. Of those, 3,054 agree within 0.5 dB with **every** primary reference when using the mixed solver. A match to the nominal fine-grid electric field integral equation alone is easier. The mixed and whole solvers share triangle geometry and some kernels. Root currents may differ considerably more than the co-polar field. No physical error bound or measured validation follows from these screens.

The actual PO runs used the submitted [47475c63](https://github.com/14cole/20261028_GRIM/tree/47475c6356cc33a910cb4a419c90cafe2df011e0) in scratch space. Its PO directory matches c44a60f4 and its GHOST tree matches the [c7edff98 baseline](https://github.com/14cole/20261028_GRIM/tree/c7edff98ee165cc1e925faa015015b7656e497e1). The new files on `codex/po-review-5-c7edff98` are confined to this directory. No application edits or merges. Codex built the numerical references, test cases, trials and analysis outside GRIM.

## Verification

Run `python -B PO_REVIEW_5/verify.py` for offline checks from this branch, including the archived Round 4 controls. This needs Python, NumPy, pandas and Bash. It checks local links, syntax, archive integrity, both regression sets, levels rebuilt from complex fields, signed changes, screening and the elimination audit. Use the scripts above for fresh solves. They need Linux, Git, g++, the project's Python dependencies, SciPy, pandas and Matplotlib 3.7 or newer. Use a checkout with the c7edff98 ancestor. The scripts fetch missing pinned solver or submission objects when needed. Some studies reuse archived reference arrays. Each report specifies its dependencies and costing scope. Fresh solves overwrite the corresponding review data and timing records.
