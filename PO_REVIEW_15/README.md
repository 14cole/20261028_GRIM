# PO Solver cross review 15

**A change at the tail reverses 20 of 38 distinct oblique design rankings that passed the span checks on both hulls. Even two agreeing coupled meshes can pick the wrong design near the peak.**

[Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) · [Previous round](../PO_REVIEW_14) · [Application revision](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e)

Codex built the numerical references and coupled experiments outside GRIM. The tab runs use the same application revision as Round 14 to isolate geometry changes. The new results concern sensitivity to the numerical method and the vehicle geometry. Nothing in GRIM changed.

## Reports

|Report|Finding|Repeat from this branch|
|---|---|---|
|[R1](R1) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241308859)|Refining the circulation space on A cuts misses from 100 to 24 of 432. Allowing all interior fluxes increases them from 132 to 204.|`bash PO_REVIEW_15/R1/run.sh`|
|[R2](R2) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241123331)|The largest 28 kHz step on the connected vehicle falls from 0.398 to 0.0157 dB. The original already passes every step at 3 dB.|`bash PO_REVIEW_15/R2/run.sh`|
|[R3](R3) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241024351)|Removing the aft taper reverses 68 of 124 oblique comparisons accepted on all three hulls. A change to the nose reverses none.|`bash PO_REVIEW_15/R3/run.sh`|
|[R4](R4) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241137195)|The two coupled diagonals agree on 140 eligible oblique directions on the cylinder. Eight agree on the wrong sign, including four VV samples near the peaks.|`bash PO_REVIEW_15/R4/run.sh`|
|[R5](R5) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241347217)|On B the median root-current change with span refinement falls from 17.25% to 3.69%. The fitted reference retains the sign of every prior qualifying change.|`bash PO_REVIEW_15/R5/run.sh`|
|[R6](R6) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241566456)|The selected circulation space misses 36 and 76 levels on the cylinder. The original basis on the same fine grid misses 20 and 16.|`bash PO_REVIEW_15/R6/run.sh`|

## Which comparisons held up

At 10 GHz the 96 × 8 inch PEC vehicles have four identical fins 90° apart. A and B change fin span, sweep, orientation, tip position and thickness together. The three hulls are the original tapered ogive, the same tail with a conical nose, and an ogive with a cylindrical aft section and wider closure. Removing the taper shifts the roots and tips outboard and changes the root width. This test cannot separate those effects.

The nose points along +z. Azimuth runs 0° through 355° in 5° steps from +x toward +y. Elevation is −60°, 0° or +60° above the waterline. VV and HH give 432 samples. The symmetric whole-surface solutions have 108 distinct directions and polarizations. Counts include the repeated looks and all weak levels. A miss requires a difference strictly over 3 dB. Each report includes the levels, signed differences, azimuth plots, depth counts, controls and resource measurements.

The whole-vehicle electric reference solves all wall and fin currents together on quadrilaterals. F871 and S24 use 16 and 24 cells along the span. The tab's GHOST option substitutes the complex round-body solution for the bare PO term while retaining the PO fin increment. The external coupled solver allows two-way response between a triangulated band including the fin roots and GHOST's round ends. T and F are opposite choices of fin diagonals.

Qualify a comparison only when each design moves at most 0.5 dB between span grids, both paired B minus A changes exceed 0.5 dB in magnitude and the signs match. At the oblique elevations 152 samples qualify on both ogives. The preferred design reverses on 80. On the 124 oblique samples also qualifying on the cone, the aft change reverses 68 rankings while changing just the nose reverses none. At 0° elevation 16 of 48 comparisons reverse with the new aft section, even though neither design moves by over 3 dB there.

|Cylindrical aft section|PO|GHOST option|Coupled T|Coupled F|
|---|---:|---:|---:|---:|
|Right direction on 240 qualifying oblique samples|116|116|220|144|
|Magnitude of the signed change error over 3 dB|148|168|40|152|
|Both hulls right on 80 reversals|28|28|60|36|
|Right direction on 100 qualifying broadside samples|100|100|100|100|

At 25°/−60° VV the reference on the cylinder puts B 1.544 to 1.674 dB higher than A. Both coupled meshes put it lower. PO and the GHOST option make the same mistake. Even the stronger component and complex checks retain this sample. None of the numerical references has a measured absolute uncertainty bound.

![Complex change at 65° azimuth and −60° elevation in HH](R3/vectors.png)

## Decisions

1. **Solve the actual aft section before ranking fins.** Replacing only the bare field while reusing the old complex fin contribution leaves 352 of 576 oblique levels over 3 dB from the new hull, compared with 336 if the entire old field is reused. Keep 25°/−60° VV and 10°/−60° HH as ranking tests alongside the cone cases from Round 14.
2. **Keep interior equations as a separate reference check.** On the tapered B design the number of samples with a span-induced root-current change above 10% falls from 372 to zero. The 3 dB span test already passed every level. The interior check also relaxes the surface equations. Preserve both solutions and reserve the fin interior sites for validation.
3. **Keep testing the current representation.** On tapered A the circulation basis L12 cuts misses from 208 to 24 compared with the original T12 basis on the same grid. On the cylinder it loses that advantage on A and B. R6 compares five spaces after freezing the R1 choice. The charge-slope space G12 gets 236 of 240 qualifying oblique signs right, but using its result to select it also makes this a poor test of how well that selection generalizes.
4. **Next experiment.** Compare the original, circulation and charge-slope spaces at three or more current resolutions on one fixed physical surface with a separate integration check. Carry the chosen rule to a new root geometry and check complex junction currents as well as exterior levels. None of the results justifies a production change or an absolute 3 dB guarantee.

## Verification

Use `python -B PO_REVIEW_15/verify.py` from `codex/po-review-15-d55f9bd1` for the offline checks. These use the saved fields and previous review folders, with no installed copy of GRIM required. The verifier checks per-report numerics, cross-report references and selections, local links, archive integrity, plot files and script syntax. The checked-in CSVs keep full precision.

For full recomputation use a disposable checkout. The runners write their own output files. The Linux environment used Python 3.12, NumPy, SciPy, pandas, Pillow, Matplotlib, the application dependencies, Bash, Git, patch and a C++17 g++ compiler. R4 extracts the pinned GRIM revision in temporary storage. The coupled runners use the earlier review kernels at commit 74a63159. These scripts can fetch their pinned revisions if absent. The disk-backed reference needs up to 11.11 GB of temporary space per solve beyond the checkout and runtime overhead. Run the commands separately on a memory-limited host. Timings reflect a shared machine and include different file-cache conditions.
