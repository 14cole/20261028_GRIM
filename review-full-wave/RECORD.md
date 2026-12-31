# Full wave review record for issue 81

**Keep the submitted Full wave solver and its material loss. Prioritize the selected method when estimating run time.** The main unresolved accuracy problem in these tests is a moving null on the sharp coated disk. Changing the order of the timing trials addresses a separate delay before a run.

## Which code reached main

[Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) records both updates as merged. I compared the entire Git tree for each [corrected submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8249771202) with its corresponding merge. Each pair matches exactly.

|Update|Submission|Merge on main|Shared Git tree|
|---|---|---|---|
|UPD-274, bare metal|[449e1aa68](https://github.com/14cole/20261028_GRIM/commit/449e1aa68cbc3885ab0ea7529c929de105dffce2)|[6dc9b0ef](https://github.com/14cole/20261028_GRIM/commit/6dc9b0ef01bca2ac923be2e28d2228c29050eba9)|`9db7ae3536edc9f3866e1c6b9630ab581f1ebd3f`|
|UPD-275, coatings|[9f3ea0a01](https://github.com/14cole/20261028_GRIM/commit/9f3ea0a0147df0587cea2e44eb8eae80a0510d09)|[27fbd6c3](https://github.com/14cole/20261028_GRIM/commit/27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29)|`3497022e3bbaa045f1875b01116bb5e89d1f1469`|

The D1 and D3 tests used the original bare-metal build `bc94ff54840a872f344c4b451b380e0f2401df7d` and the combined corrected build `9f3ea0a0147df0587cea2e44eb8eae80a0510d09`. The latter has the same files as the UPD-275 merge. I did not separately exercise the corrected metal-only intermediate build.

## What the evidence supports

|Question|Observed result|Limit or next action|
|---|---|---|
|[Coated bodies, B2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8253345842)|With `dielectric_100mil.csv`, the sphere had 0 misses out of 14,842 against Mie. The disk had 55 out of 14,842 against GHOST, all more than 34 dB below peak.|Keep the auxiliary interior damping. Preserve the physical impedance. Test deep nulls separately.|
|[Single precision, B6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8253356264)|Changing only the LU and solve to double on five disk cuts moved the result by at most 0.002333 dB.|This isolates the solve on an already assembled matrix. It cannot detect errors made during assembly.|
|[Mesh agreement, C3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8253758463)|Three plans agreed within 2 dB on 7,594 disk looks. All three exceeded the 3 dB limit on 66 of those.|Agreement alone cannot certify a look. A finer mesh passed the 1.450 GHz cut but still missed two looks at 1.445 GHz.|
|[Window, D1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8254230160)|All eight timed solves finished. Both cancellations released the waiting job within 0.16 s. Plotting and Assembly opened the queued result.|[Linux Qt offscreen tests](D1.md) covered the actual application window. Near-capacity refusal and native Windows behavior remain unverified in this review.|
|[Portability, D3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8254139801)|Both shipped DLLs and both Linux libraries rebuilt byte for byte. All 18 probes passed, including 12 without AVX2.|[Linux, Wine and QEMU evidence](D3.md) covers C library calls. A native Windows run on a physical older PC remains open.|

The [band data, levels and difference plots](B2-dielectric.md) use 1–2 GHz in 25 MHz steps, azimuth 0° (+x) through 90° (+y) to 180°, elevation 0°, HH and VV. All looks count, including weak levels. A miss exceeds 3 dB in absolute value. Codex wrote the Mie reference outside GRIM and ran GRIM’s separate GHOST solver at `ababc8cf5` for the disk.

The largest disk miss was at 1.450 GHz, 113° HH. Full wave gave −69.729 dBsm and GHOST gave −54.033 dBsm, a signed error of −15.697 dB from unrounded levels, 51.629 dB below peak. GHOST changed 0.062 dB from 40 to 60 elements per wavelength and another 0.028 dB at 90. The changes measure sensitivity to refinement. They do not bound the error. [Frequency-list controls and azimuth plots](B2-regression.md)

## Time to a Full wave estimate

The [merged survey](https://github.com/14cole/20261028_GRIM/blob/27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29/GRIM_Backend/po/workspace.py#L108-L163) runs four PO timing trials before the Full wave trial. I used an external subclass to defer those four trials until a later PO request. Both paths used the common mesh checks and the submitted Full wave planner, remesher and speed measurement. No product files changed.

**Finding.** Full wave estimates arrived 5.50–6.70 s sooner across the six paired comparisons on finned and winged bodies. Each cell shows seconds to the estimate in the shipped survey → the external trial. Pair 1 ran the shipped path first. Pair 2 reversed the order.

|Bare-metal body|GHz|Pair 1 (s)|Pair 2 (s)|Later PO request, pairs 1 / 2 (s)|
|---|---:|---:|---:|---:|
|Sphere|1.50|4.15 → 3.40|4.69 → 3.70|0.07 / 0.10|
|Four nose and four tail fins|0.70|7.62 → 1.48|8.13 → 1.43|6.92 / 7.32|
|Straight wing|0.60|7.99 → 1.32|7.52 → 1.37|6.16 / 5.94|
|Four tail fins|1.00|8.02 → 2.52|9.27 → 2.57|6.26 / 6.80|

All eight pairs agreed on the number of remeshed triangles and estimated bytes. Timing the four PO settings afterward worked in all eight trials. Reopening the same Full wave estimate used its cached result. Predicted seconds varied between trials. The sphere's PO trials took only 0.07–0.10 s, so the larger difference in sphere wait times cannot be confidently attributed to scheduling.

**Recommendation.** If Full wave is selected, give its estimate priority after the common checks. A user switching to PO later pays for those trials then. The prototype retains the mesh shape until that request. Before integrating, check peak memory for large imports, switching while a trial is active, and clearing the saved shape on mesh replacement. No solver defect was identified in this experiment.

**Limits.** This was a survey timing experiment outside the window on the [D1 Linux setup](D1.md), with two pairs per body after a warm-up. I used the same closed inch STLs and 181 looks. Time spans survey creation through the estimate. This experiment did not run the numerical solve, measure new RCS values or time user clicks. The [raw results](data/window/priority.csv) distinguish elapsed time from the predicted solve time.

## Follow-up on implementation risks

[The D1.2 tests](D1-switching.md) reproduced a stale estimate when an STL was overwritten during remeshing. Solve used the current mesh. An external prototype refreshed both replacements, handled method changes and released the deferred PO shape. The peak during import remained essentially unchanged.

## Repeat from the review branch

- `python review-full-wave/verify_record.py` checks the two merge trees and recounts the stored accuracy, workflow, portability and timing results. Git fetches missing revisions from origin.
- `sh review-full-wave/priority_run.sh` repeats the [timing experiment](D1_priority.py) on the pinned UPD-275 merge with the [D1 dependencies](D1.md#reproduction). It rewrites the timing CSV on the review branch.
- [All review reports and reproduction commands](README.md#issue-81-reports) include the earlier independent vehicle and coating studies. Those trials used different implementations and meshes.
