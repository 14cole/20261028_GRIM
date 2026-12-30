# R9 · Does the 28 kHz shift survive in the complete bare return?

**The 28 kHz increase changes three of six complete polygonal responses by over 3 dB, and orders ±6 account for all but 0.069% of the oblique complex change in RMS.**

[Complete response](total.png) · [±6 pair](pair.png) · [All other orders](remaining.png) · [Difference by order](orders.png)

Run `bash PO_REVIEW_13/R9/run.sh` in the review checkout to recompute the offset controls. Check the saved results with `python -B PO_REVIEW_13/R9/check.py`. Neither command changes GRIM.

## Matched calculations

At 10.000000 and 10.000028 GHz use drawing A's 96 × 8 inch PEC hull with no fins, the attachment sites closed by the original taper. The nose points along +z and the aft plane sets the phase origin. Azimuth goes from +x toward +y from 0° through 355° by 5°. Elevation is −60°, 0° or +60° from the waterline, VV and HH. Each frequency has 432 samples. The smooth calculation has only six distinct channels. The 96-sided calculation repeats with rotation by 3.75° and has very small variation on this sampled grid. The [check](check.py) verifies the exact 15° repeat on the sampled complex field within numerical precision. [R7](../R7) selected the 28 kHz offset from a scan of the estimated condition of order 6. This deliberately tests a sensitive point.

- **Q346** uses the [871-interval wall](../../PO_REVIEW_12/R9) with 96 angular cells, 83,616 panels and 167,136 currents. Codex built this whole-surface quadrilateral electric-field calculation outside GRIM. The [offset calculation](wall.py) uses the same geometry, signed indices, 3/4/6 far, near and singular orders, and fourth-order drive as the 10 GHz run. It assembles the wall by slabs and factors every angular block at the requested frequency. Reciprocity combines the signed orders 1 to 47. Count 0 and 48 once. There is no frequency interpolation in either complete calculation.
- **C12 and E12** are the combined and electric equations on the same smooth generating curve with 1,019 meridian intervals. Use the [Round 11 complete fields](../../PO_REVIEW_11/R2) at 10 GHz. At the offset, Codex's [external driver](smooth_run.py) uses the same stored nodes and [GHOST's pinned operators](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e/tools/GHOST). It shares electric and magnetic assembly, applies the pole masks, solves the two systems separately and shifts the fields from the midpoint to the aft plane. The 10 GHz sums go to ±33 and the offset sums to ±34. These controls share the discretization and operator code.
- **M16** is Codex's independent smooth magnetic calculation on 1,480 nodes with 16 corner halvings. Use the ±6 term from [R2](../R2) at the center and [R7](../R7) at the offset. Only the pair comparison includes this third smooth control.

For each method, let F be the coherent sum of all its retained terms, P the complex sum for ±6 and R = F − P. Compute levels of F, P and R separately as 10 log₁₀(4π |field|²) in dBsm with complex amplitudes in meters. Signed differences subtract C12 at the same frequency. Phase is the argument of the complex ratio. Depth is below the largest C12 level over the three elevations of the same polarization, frequency and component, since smooth azimuth cuts are constant. Step tables subtract the center from the offset within the same method and use the center depth. Count absolute differences over 3 dB before rounding. Numerical spread cannot bound common bias and no measurements are available here.

[All levels](levels.csv.gz) · [Zero-degree cuts](cuts.csv) · [By depth](depth.csv) · [Counts](summary.csv) · [Frequency steps](steps.csv) · [All changes](changes.csv.gz) · [Conditions and replays](audit.csv) · [Resources](timing.csv)

## What moved with frequency

|Elevation, pol at 0° azimuth|Q346 center dBsm|Q346 offset dBsm|Change dB|Phase shift|Whole change mm|±6 mm|Other orders together mm|
|---|---:|---:|---:|---:|---:|---:|---:|
|−60° VV|−26.974|−22.518|+4.456|+26.932°|11.385|11.385|0.02020|
|−60° HH|−25.369|−25.238|+0.130|−10.239°|2.743|2.744|0.00384|
|0° VV|+17.64464|+17.64463|−0.00001|+0.007°|0.280|0.081|0.22546|
|0° HH|+17.69716|+17.69756|+0.00040|+0.012°|0.476|0.275|0.20107|
|+60° VV|−33.520|−18.850|+14.670|−22.421°|26.800|26.800|0.00135|
|+60° HH|−42.220|−32.999|+9.221|−104.374°|7.178|7.180|0.00266|

The three large changes repeat over 216 of 432 samples. No broadside sample moves by over 0.001 dB. Across 288 obliques the Q346 complex jump has RMS magnitude 15.057651 mm. Its ±6 part gives 15.057641 mm and the remaining orders together give 0.010389 mm. The latter is 0.069% of the total RMS. The same ratio reaches 54.69% at broadside. The large oblique step is therefore concentrated in ±6, while the small broadside change has a different composition.

[Complex contrasts](projection.csv.gz) · [At azimuth 0°](attribution.csv) · [RMS by region](pooled.csv) · [Complex amplitudes by order](orders.csv) · [Steps by order](angular_steps.csv)

For a complex discrepancy D between two fields and its ±6 part U, the remainder ratio is |D − U| / |D|. The table also reports Re(U D*) / |D|², the signed projection onto the observed change. The projection may exceed one if other terms oppose it. The RMS table pools the complex squared magnitudes before taking ratios and uses |D|² weights for projections. The share in the order-by-order step table uses the sum of magnitudes as its denominator. None of these counts is a power fraction.

## Complete return against the smooth controls

The C12 total changes by at most 0.04041 dB and 0.176° over this frequency step. E12 changes by at most 0.00731 dB and 0.092°. The following comparison uses azimuth 0° at 10.000028 GHz. Relative to the center, 144 Q346 samples lose a pass against C12 and none gain one. E12 gives identical pass and miss classifications. In particular, −60° VV misses against E12 by +3.023 dB, only just past the threshold. There is no measured uncertainty bound to settle this borderline case.

|Elevation, pol|C12 dBsm|E12 dBsm|C12 depth dB|Smooth range dB|Q346 dBsm|Q346 minus C12, dB / degrees|
|---|---:|---:|---:|---:|---:|---:|
|−60° VV|−25.558|−25.541|43.198|0.016|−22.518|+3.039 / +30.109|
|−60° HH|−25.767|−25.722|43.417|0.045|−25.238|+0.529 / −11.119|
|0° VV|+17.641|+17.641|0|<0.001|+17.645|+0.004 / −0.861|
|0° HH|+17.650|+17.650|0|<0.001|+17.698|+0.048 / −0.477|
|+60° VV|−32.707|−32.648|50.347|0.059|−18.850|+13.857 / +19.636|
|+60° HH|−47.014|−47.135|64.663|0.122|−32.999|+14.015 / −106.861|

|Depth below C12 peak|Samples per frequency|Q346 misses at 10 GHz|Q346 misses at 10 GHz + 28 kHz|
|---|---:|---:|---:|
|Under 10 dB|144|0|0|
|40 to under 50 dB|144|0|72|
|50 to under 60 dB|72|0|72|
|60 to under 70 dB|72|72|72|
|All samples|432|72|216|

At 10 GHz, +60° HH gives −42.220 dBsm vs −47.018 dBsm (+4.798 dB, 64.667 dB down, 0.123 dB smooth range). Its 72 repetitions account for every miss there. The ±6 pair alone has 72 misses at the center and 144 at the offset. Comparing R from both calculations gives zero misses at either frequency. This isolates the sensitive term. Removing that pair would change the physical quantity being compared.

The **discrepancy from the smooth control** and the **change with frequency** answer different questions. At the center the Q346 minus C12 discrepancy has oblique RMS 2.637 mm, with 0.781 mm or 29.61% left outside ±6. At the offset the discrepancy has RMS 14.683 mm, of which ±6 contributes 14.884 mm before cancellation. The other orders together contribute 0.747 mm, 5.09% of the total discrepancy. Using E12 instead leaves 5.18%. At +60° VV the offset discrepancy is 26.143 mm, the pair contributes 26.492 mm and the other orders combine to 0.596 mm. A projection above 100% here is consistent with the opposing complex changes.

## Controls and scope

The estimated condition of angular block 6 rises from 2,445,700 to 16,238,902 on Q346. The separately assembled [+28 kHz projected block](../R7/p346_10000.028.npz) reproduces the ±6 field at azimuth 0° to within 4.49 × 10⁻¹¹ m. The full paired azimuth replay differs by less than 3.74 × 10⁻¹¹ m at the offset. All Q346 block residuals stay below 2.3 × 10⁻¹³. This checks the solution of the discretized equation and agreement with the projected implementation. It supplies no absolute accuracy bound.

Q346 at the offset used 234.48 CPU seconds, 371.90 elapsed, 1,310 MiB of peak process memory and 2.38 GB of temporary disk. Against the archived center run these are increases of 42.68 CPU seconds and 3.55 MiB with unchanged disk. The independent projected order at the offset used 31.56 CPU seconds and 180 MiB for one azimuth. The full solve includes all orders and 18 distinct azimuth samples before repetition. Timings are single-worker runs under different shared loads. Peak process memory excludes filesystem cache.

The shared smooth sweep used 316.36 CPU seconds and 368.40 elapsed for both formulations, with 462 MiB peak process memory. The driver requests streaming with temporary storage available. The operator store reported zero GB spilled. The archived center runs used 152.41 and 47.67 CPU seconds separately with other solver settings. Treat the timing difference as a cost of these runs under shared load. The final smooth pair at order 34 shifts any offset level by less than 0.000000027 dB. The independently evaluated C12 and E12 order 6 terms from R7 differ from the complete sweeps by less than 1.1 × 10⁻¹⁴ m. The largest range over C12, E12 and M16 for the ±6 level is 0.02047 dB rounded up. Only C12 and E12 contribute to the full-field reference spread.

The narrow change survives complete angular summation on the polygonal wall. The smooth calculations show no comparable jump. This is a limitation of the external bare reference on this grid. The test establishes neither a physical pole nor a GRIM defect and does not justify a numerical replacement of a single angular pair on a finned vehicle.
