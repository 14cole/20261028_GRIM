# PO Solver cross review 11

**At 10 GHz three smooth bare-body solutions agree within 0.146 dB and 0.443° on the six distinct responses. The earlier 50.71° discrepancy is a numerical error in the polygonal comparison.**

[Round 10](../PO_REVIEW_10) · [Combined levels and phases](channels.csv) · [Counts](aggregate.csv) · [Computation](aggregate.py) · [Offline verification](verify.py)

## What is settled?

Codex built an independent magnetic-field integral equation (MFIE) solver on a smooth surface of revolution and a separate quadrilateral electric-field integral equation (EFIE) solver on a polygonal shell. Both are outside GRIM. The other two smooth solutions use the existing GHOST combined-field (CFIE) and electric-field solvers. These two share their assembly. The magnetic solver uses independent geometry, basis, integration and radiation calculations. No measurement establishes absolute error.

The bare 96 × 8 inch PEC hull has its nose along +z. Azimuth is 0° through 355° in 5° steps from +x toward +y. Elevations are −60°, 0° and +60° from the waterline, VV and HH. All phases refer to the aft plane. Each smooth cut is constant in azimuth. The 1,296 rows represent 18 distinct smooth responses. Depth is below the highest of the three elevations at that frequency and polarization.

For the following comparison use 1,320 magnetic meridian nodes and GHOST's two finer formulations on matching contours with 847 intervals at 9.95 GHz, 1,019 at 10 GHz and [854](R2/timing.csv) at 10.05 GHz. Compare the level and phase ranges across these three solutions separately. The 0.5 dB level screen accepts all 18 responses. No phase threshold is assumed.

|GHz|Maximum smooth range, dB|Maximum smooth range, degrees|Over 3 dB vs finer CFIE, polygonal 330 / 527 / 657 / 789 intervals out of 432|
|---|---:|---:|---:|
|9.95|0.212|0.881|216 / 72 / 0 / 0|
|10|0.146|0.443|288 / 0 / 0 / 0|
|10.05|0.109|1.372|216 / 72 / 72 / 0|
|All|0.212|1.372|720 / 144 / 72 / 0|

Each polygonal grid has 96 angular cells. These counts are unchanged if a miss means exceeding 3 dB against **any** of the three smooth controls. R3 and R6 use the common eight-per-wavelength CFIE setting for their frequency changes. This index and R5 use the finer CFIE controls for absolute comparisons. The level differences between these conventions are in the reports.

The 789-interval shell missed zero of 432 samples below 10 dB depth, 360 at 40–50, 288 at 50–60 and 216 at 60–70. Its strongest remaining phase discrepancy reached 9.23° at 9.95 GHz. The last two shell meshes agree within 0.5 dB on five of six responses at each frequency. The exception is +60° HH. At 10.05 GHz it moved 1.339 dB even between 789 and 922 intervals. The last solve reached 176,928 current unknowns using 1,384 MiB of process memory and 5.22 GB of temporary disk.

## Reports

|Report|Finding|Repeat from the review checkout|
|---|---|---|
|[R1](R1) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236014769)|Independent magnetic solver. Two translated sphere checks, corner refinement, lower-frequency checks.|`bash PO_REVIEW_11/R1/run.sh`|
|[R2](R2) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236133772)|Electric versus combined fields on identical smooth grids. The shell phase discrepancy persists.|`bash PO_REVIEW_11/R2/run.sh`|
|[R3](R3) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8235995583)|Frequency, angular order and elevation. Order 9 leads the coarse-to-fine shift at ±60°.|`bash PO_REVIEW_11/R3/run.sh`|
|[R3 follow-up](R3/fine) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236145736)|Angular blocks on disk. The final step at 10.05 GHz moves the weak HH response by 1.339 dB.|`bash PO_REVIEW_11/R3/fine/run.sh`|
|[R4](R4) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236125074)|Far integration accounts for almost all of the order sensitivity. Its convergence leaves a mesh error.|`bash PO_REVIEW_11/R4/run.sh`|
|[R5](R5) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236116042)|Order 9 substitution removes many misses but worsens some levels. Diagnostic only.|`bash PO_REVIEW_11/R5/run.sh`|
|[R6](R6) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236204127)|The large 1 MHz jumps disappear on smooth controls. Magnetic corner refinement resolves a separate phase excursion.|`bash PO_REVIEW_11/R6/run.sh`|

## Decision and next test

Keep the smooth CFIE calculation as the bare reference on the tested cuts. Use the independent magnetic solver to check weak returns and phase. The coarse polygonal response is sensitive to angular order, integration and meridian spacing. Its large 1 MHz jumps disappear on both smooth solvers. The tests do not establish an interior resonance or a GRIM code defect.

The 10 GHz finned oblique comparison remains unresolved. The next test should use the disk-backed assembly on the complete finned drawing A and retain the complex bare and fin-induced terms on each grid. First change meridian spacing with the fin geometry and root interface held fixed. Confirm the bare and fin-induced fields separately before ranking the total field. This round supplies no basis for adjusting PO or substituting a single angular order on a finned body.

## Reproduction

Use `python -B PO_REVIEW_11/verify.py` to check the saved archives, signed tables, reports, links and scripts without recomputing fields. The individual runners rebuild their own inputs or reuse the archived controls named in each report. Use Linux, Bash, Python 3.12 with NumPy, SciPy, Matplotlib, pandas and the project dependencies, a C++17 compiler, Git and patch. The [archive helper](../PO_REVIEW_8/archive.sh) provides the [pinned GHOST version](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) in temporary space. Timings are individual single-worker Linux runs under shared load. Peak memory is the process high-water mark, excluding the file cache.

All additions are in `PO_REVIEW_11/` on `codex/po-review-11-15a3ff98`, based on [Round 10](https://github.com/14cole/20261028_GRIM/tree/15a3ff9857c6d6d2da035fda44913ef8864fda4a). No changes to GRIM or submission branches.
