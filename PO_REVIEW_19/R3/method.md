# How the 10 GHz comparison was made

Codex built both solvers outside GRIM. Reuse the [A](../../PO_REVIEW_18/R4/center.npz) and [C](../../PO_REVIEW_18/R5/center.npz) trials from Round 18 without solving again, retuning or adjusting phase. The [independent control](../R1/method.md) solves the entire connected PEC surface on quadrilaterals. It does not use the trial solutions. Both methods impose the same physical boundary condition, use symmetry and can share numerical bias. The spread measures sensitivity to the tested reference choices. It gives no absolute error bound.

## Trials and controls

Use the original 96 × 8 inch hull at 10 GHz and the four fin roots centered at 12° plus quarter turns. The [dimensions](../R1/method.md) change the span, tip chord, tip position, tangential offset and thickness together from A to C. The [two-way trial](../../PO_REVIEW_18/R4/method.md) resolves the belt including the fins with 13,104 triangles, with 168 free root fluxes and 733 meridian intervals on the round ends combined. Retain orders −40 through +40. The T12 space uses 13,056 unknowns on the belt, the G12 space 15,288 with two charge slopes. Both include the response of each end to the junction currents.

For each space compare the ordinary trial, weight one (W1) and weight ten (strong). The two fits penalize nonzero electric field at 192 interior body sites, leaving the finite round-end equations exact. The reference W1 fit acts on the entire connected surface. The two methods share the interior sites. Keep ordinary and W1 controls separate because a common interior constraint can mask a shared error.

|Reference columns|Mesh|Body cells|Fin cells|Quadrilaterals|
|---|---|---:|---:|---:|
|coarse, old_fit|F871|96 × 871|32 × 16 × 1|87,840|
|span, span_fit|S24|96 × 871|32 × 24 × 1|89,952|
|ref, fit|Q192|192 × 887|40 × 16 × 2|175,680|

The first column of each pair is ordinary, the second W1. F871 and S24 were used in Round 18. Q192 adds circumference, aft meridian, chord and thickness resolution together starting from F871. It returns to 16 span cells. No one grid refines all dimensions of both older controls. Retain the full range and every crossed comparison.

## Reading the files

For each vehicle sample 0° to 355° every 5° from +x toward +y in azimuth, elevations −60°, 0° and +60° from the waterline, VV and HH. Keep 432 entries including the 108 distinct samples and the three quarter-turn copies. All thresholds on absolute differences count strict exceedances. An error of exactly 3 dB passes.

* [Levels](levels.csv.gz) use 10 log₁₀(4π |E|²) dBsm with E in meters. Subtract the named control from the trial. The primary error uses Q192 ordinary. Depth uses the reference peak on each elevation and polarization cut, with bins including the lower endpoint. Keep both projections of the complex residual divided by the complex reference and recompute the level discrepancy from those projections.
* [Pairs](paired.csv.gz) subtract the A level from the C level. Subtract the reference change from the trial change for the signed error. Count zero or opposite sign as an incorrect order. A gain or loss changes the 3 dB classification compared with the plain trial at the same look. A sign gain or loss changes the ordering test. Fields labeled vs_W1 compare against W1 instead. The complex error of the field difference is also given in millimeters, separately from the logarithmic comparison.
* [Pair totals](pairs.csv), [depth](pair_depth.csv) and [cuts](pair_cuts.csv) count each matched reference, plus the 36 combinations in which the A and C controls may differ. Bin by the C ordinary Q192 depth. A sample with no 3 dB miss in any combination passes across all 36. Keep the 24 first-quadrant records for the [four nominated directions](disputed.csv). The full table includes their rotations.
* The original **eligible** and **old_stable** selections retain the 296 and 204 [Round 18 samples](../../PO_REVIEW_18/R2/method.md) respectively. For **refined_pair** require F871 and Q192 ordinary levels to agree within 0.5 dB on each drawing and both changes to have matching sign and magnitude above 0.5 dB. **close6** requires the six levels to span at most 0.5 dB on each drawing. **clear_sign** requires the same sign with magnitude above 0.5 dB for all 36 combinations. These subsets use reference information. They cannot tell the user when to accept a prediction without a reference.

## Time and memory

Rescoring needs only the archived amplitudes. The [A build](../../PO_REVIEW_18/R4) and [C build](../../PO_REVIEW_18/R5) used 1,066.2 and 1,100.6 CPU seconds including 44.2 and 44.7 seconds for the observation operators. Arrays for observations, drives and incident fields add 80.2 MiB. Process peaks were 4,534 and 5,396 MiB. The [plain and W1 solves](../../PO_REVIEW_18/R5/isolated.csv) and [other settings on C](../../PO_REVIEW_18/R5/isolated_settings.csv) below exclude the common assembly and reporting. The extra time and RSS are relative to plain on that basis.

|Basis|Plain, CPU s / MiB|W1 extra, CPU s / MiB|Weight ten extra, CPU s / MiB|
|---|---:|---:|---:|
|T12|10.19 / 1,145|2.45 / 58|2.50 / 60|
|G12|15.13 / 1,294|3.30 / 54|3.37 / 52|

See [R1](../R1) for the additional cost of refining the independent control.
