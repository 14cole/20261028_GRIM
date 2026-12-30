# R3 · How much does holding the aft hull fixed hide?

**At 10 GHz the final two forward refinements agreed within 0.269 dB everywhere on the bare hull, yet two of six distinct levels still differed from the smooth reference by over 0.5 dB and one phase differed by 10.484°.**

[Fixed aft](frozen.png) · [Globally refined](uniform.png) · [Matched forward grids](aft.png) · [Fixed root strip](trace.png) · [Cylinder and ogive](sections.png) · [Angular order changes](orders.png)

Run `bash PO_REVIEW_12/R3/run.sh` from the review checkout. Use `python -B PO_REVIEW_12/R3/check.py` to verify the saved data offline. Codex built these controls, the standalone quadrilateral solver and the magnetic smooth-surface solver outside GRIM. The smooth combined and electric calculations use the existing GHOST solver at [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e). All three smooth calculations are numerical. There are no measurements or absolute uncertainty bounds.

## Independent bare calculation

Take the 96 × 8 inch PEC hull of drawing A with the fins removed and the footprints closed. The vehicle points along +z and phase uses the aft plane. Azimuth increases from +x toward +y from 0° through 355° in 5° steps. Elevation is −60°, 0° or +60° from the waterline, VV and HH. Each grid has 432 samples. The smooth body has only six distinct responses. The 96-sided polygon repeats every 3.75°. The solver evaluates the first quadrant and repeats by quarter turns. The [check](check.py) tests the additional 15° symmetry on the sampled fields. Level is 10 log₁₀(4π |F|²) dBsm for complex amplitude F in meters. Errors subtract the nominal smooth level. Phase differences are arguments of the corresponding complex ratios. Each smooth azimuth cut has zero depth, so depth here uses the maximum over the three elevations of the same polarization.

Nominal is [GHOST's 1,019-interval combined-field calculation](../../PO_REVIEW_9/R5). The other smooth controls are the [electric-field solve on those nodes](../../PO_REVIEW_11/R2) and the [1,320-node independent magnetic solve](../../PO_REVIEW_11/R1). Maximum smooth spread is 0.146 dB and 0.443°. The plots shade the three-control level range and mark ±0.5 dB around the nominal level difference. All counts use unrounded magnitudes. A 3 dB miss requires an absolute difference strictly over 3 dB.

[Geometry and resources](timing.csv) · [All levels](levels.csv.gz) · [Distinct cuts](cuts.csv) · [Grid scores](summary.csv) · [By depth](depth.csv) · [Paired levels and differences](pairs.csv.gz) · [Changes](changes.csv) · [Changes by depth](change_depth.csv)

Use the [whole-wall quadrilateral electric equation](../../PO_REVIEW_9/R1/AUDIT.md), with baseline far / near / singular integration orders 2 / 4 / 6 and drive order 4. The [standalone solve](control.py) uses the same panel kernel and discretization as the finned calculation but has no fins, border constraints or compressed coupling. It provides an independent replay of the bare assembly and solve. Each grid uses 96 angular cells. The suffix denotes the number of meridian intervals. There are 96 times this many panels and twice as many currents minus 96.

Divide the wall matrix into 96-panel meridian slabs as in [Round 11](../../PO_REVIEW_11/R3/fine). Write 49 angular blocks to a temporary file. For a reciprocal monostatic response the opposite block is the transpose, and its bilinear far-field contribution is the same complex scalar. Double the contributions of orders 1 through 47, keeping 0 and 48 once. There is no truncation. On B527 and B789 the total fields matched the archived full-mode results within 1.42 × 10⁻¹⁴ m and 5.68 × 10⁻¹¹° of phase. The 49 B527 paired contributions matched the separate [reflected assembly](../../PO_REVIEW_11/R4) within 1.89 × 10⁻¹⁴ m. B789 took 60.36 CPU seconds, 1,188 MiB and 1.95 GB of temporary disk, versus 78.33 CPU seconds and 7,348 MiB in the earlier in-memory solve. Both had zero 3 dB misses. Timings are single-worker runs under shared load. Memory is peak process usage, excluding filesystem cache.

## Forward refinement

The B grids use the [Round 9 profile](../../PO_REVIEW_9/R1/mesh.py) at a single density throughout. Increasing the density from 32 to 40, 48 and 56 intervals across the 152.4 mm root length gives B527, B657, B789 and B922. B657 is the [archived 10 GHz result](../../PO_REVIEW_11/R3/shell_40_10.npz). The F grids keep all 68 B527 intervals covering the disk and aft taper through z = 254 mm and use the finer cylinder and tangent-ogive panels from the B grids. F641 therefore differs from B657 only in the aft section, and likewise for F756 versus B789 and F871 versus B922. The B527 forward maximum step is 5.032 mm. It falls to 4.026, 3.355 and 2.876 mm. The F-grid aft maximum stays at 4.838 mm at a 29.979 mm wavelength.

|Grid|CPU seconds / peak MiB|−60° VV dBsm (Δ)|+60° VV dBsm (Δ)|+60° HH dBsm (Δ)|+60° phase error VV / HH|
|---|---:|---:|---:|---:|---:|
|Nominal at 0° azimuth| |−25.527|−32.673|−47.018| |
|Depth / smooth range, dB| |43.168 / 0.021|50.314 / 0.026|64.667 / 0.146| |
|B527|26.99 / 834|−26.917 (−1.389)|−32.479 (+0.194)|−45.127 (+1.890)|+7.960° / −50.711°|
|F641|37.16 / 1,004|−26.304 (−0.777)|−32.983 (−0.310)|−48.935 (−1.917)|+6.822° / −3.572°|
|F756|50.56 / 1,140|−26.156 (−0.628)|−33.005 (−0.332)|−48.141 (−1.123)|+8.575° / +5.258°|
|F871|72.78 / 1,307|−26.081 (−0.554)|−32.879 (−0.206)|−47.872 (−0.854)|+10.484° / +4.620°|

At 0°/+60° HH the change B527 → F641 is −3.807 dB even though both levels pass against the smooth reference. That step cuts the complex discrepancy from 1.239 to 0.259 mm. F756 → F871 changes every level by less than 0.269 dB, yet combining those two meshes with all three smooth controls gives a range over 0.5 dB for 144/432 samples. The exceptions are −60° VV and +60° HH. At +60° VV the level moves closer while the complex discrepancy rises from 0.993 to 1.194 mm. This last step costs an additional 22.22 CPU seconds and 166 MiB. Absolute level error increases on 72 samples and complex error on 144. There are no gains or losses at 3 dB against nominal.

[Angular changes by order](harmonics.csv.gz) · [Largest contributors](attribution.csv) · [Section interaction](sections.csv.gz)

At azimuth 0°, order ±9 contributes the largest complex change in all four oblique channels between B527 and F871. It accounts for 31–46% of the sum of magnitudes in VV and 66–73% in HH. The share measures numerical change by order and cannot be interpreted as power. On the last F756 → F871 step, ±9 still leads both HH changes, while ±6 leads both VV changes. For +60° HH the ±9 pair shifts 0.092 mm and all other orders combined shift 0.091 mm, leaving a net shift of 0.037 mm. Agreement in the net field can mask opposing changes.

## Where the frozen region matters

Changing F to B at fixed forward density refines the aft disk and taper alone. This retains the same continuous disk and faceted frustum, since each taper edge is straight. It changes basis functions and the integrals on those panels. In a finned solve it would also change the root spacing. These tests have no fins.

|Aft refinement|+60° VV level / phase error before|After|+60° HH level / phase error before|After|
|---|---:|---:|---:|---:|
|F641 → B657|−0.310 dB / +6.822°|−0.173 dB / +3.537°|−1.917 dB / −3.572°|−1.321 dB / −9.321°|
|F756 → B789|−0.332 dB / +8.575°|−0.173 dB / +2.078°|−1.123 dB / +5.258°|−0.765 dB / −0.493°|
|F871 → B922|−0.206 dB / +10.484°|−0.135 dB / +1.172°|−0.854 dB / +4.620°|−0.551 dB / +1.355°|

At 0°/+60° VV, F871 → B922 moves the level by just +0.071 dB to −32.808 dBsm. The complex field moves 1.045 mm and the phase error falls by 9.312°. Order ±6 contributes 0.685 mm to this shift, versus 0.030 mm for ±9. Order ±6 leads three oblique changes on this step. Order ±1 leads −60° HH. All 432 absolute complex discrepancies from nominal decrease while 72 absolute level errors get worse. This costs another 30.58 CPU seconds and 74 MiB. B922 uses 88,512 panels, 176,928 currents and 2.66 GB of temporary disk. Each of the six levels is within 0.5 dB of the previous globally refined grid B789. The combined range of B789, B922 and the three smooth controls still exceeds 0.5 dB on the 72 repeats of +60° HH.

To check whether panels far from the root suffice, A905 bisects each of 34 intervals on F871 outside the root footprint and its two immediate neighbors, keeping the 32 root intervals and one interval on either side exactly unchanged. The [geometry audit](check.py) verifies that each new panel uses the original endpoints and edge midpoints.

A905 gives −32.537 dBsm at 0°/+60° VV (+0.136 dB, +4.399°) and −47.755 dBsm at +60° HH (−0.737 dB, +1.212°). It cuts absolute complex discrepancy on all 288 oblique samples, including VV at +60° from 1.194 to 0.518 mm. All levels move by less than 0.342 dB, and the −60° VV error drops from −0.554 to −0.302 dB. No samples cross the 3 dB threshold. Both broadside complex errors increase slightly and absolute level error increases on the 72 broadside VV samples.

A905 used 86,880 panels and 173,664 currents. Its measured 109.50 CPU seconds, 1,355 MiB and 2.57 GB scratch are 36.71 seconds, 49 MiB and 0.19 GB above F871. The timings are each a single observation under varying shared load. The final spread across F871, A905 and B922 at +60° VV is only 0.342 dB while the phase spread is 9.312°. Keeping the footprint and adjacent panels fixed still leaves real sensitivity to the rest of the aft discretization. B922 changes both the footprint grid and the surrounding aft panels, so the difference between A905 and B922 cannot be attributed exclusively to the root.

## Cylinder or ogive?

Keep the B527 aft region and change the cylinder alone (C775), the ogive alone (O623) or both (F871) to match B922. The cylinder keeps its exact straight profile. The ogive uses shorter straight segments approximating the same prescribed arc, so this comparison includes a small change in profile approximation. For a given section take its complex amplitude minus B527. The [interaction](sections.csv.gz) equals the combined change minus the two separate changes. It measures how much an additive prediction misses.

At 0° azimuth and +60° elevation, HH gives the clearest separation. The smooth reference is −47.018 dBsm, 64.667 dB below the HH peak, with a 0.146 dB range across smooth controls. The ±9 column gives the magnitude of the complex difference in that angular pair alone relative to nominal.

|Grid|Level, dBsm|Signed error, dB|Phase error|±9 discrepancy, mm|CPU seconds / peak MiB|
|---|---:|---:|---:|---:|---:|
|B527 baseline|−45.1274|+1.8901|−50.711°|1.610|26.99 / 834|
|C775 cylinder|−45.1300|+1.8875|+1.612°|0.073|64.87 / 1,167|
|O623 ogive|−47.9771|−0.9596|−57.927°|1.263|42.11 / 977|
|F871 both|−47.8720|−0.8544|+4.620°|0.067|72.78 / 1,307|

Changing only the cylinder spacing moves the level by −0.0026 dB while shifting the phase +52.322° and reducing the complex discrepancy from 1.239 to 0.308 mm. Changing only the ogive moves the level −2.850 dB while increasing the phase error magnitude to 57.927°. Across all samples, absolute level error increases relative to B527 on 144 looks for C775, 216 for O623 and 144 for F871.

The cylinder produces the larger complex change on three of the four oblique channels at azimuth 0°. The exception is −60° VV, with 0.737 mm from the cylinder and 1.177 mm from the ogive. At +60° VV those changes are 0.750 mm and 0.238 mm. The combined field moves only 0.418 mm and the interaction is larger at 0.496 mm. The effects of the two discretizations cannot be added independently.

## Scope

Across all ten grids, none of the 4,320 samples miss any of the three smooth levels by over 3 dB. Per grid that is 0/144 misses at depths under 10 dB, 0/144 from 40 to under 50 dB, 0/72 from 50 to under 60 dB and 0/72 from 60 to under 70 dB. No other bins are populated. None of the refinements gain or lose a look at 3 dB. The 7,344 paired changes include two grid pairs with changes over 3 dB even though each endpoint passes against all smooth controls.

These controls isolate discretization sensitivity on one bare body. Successive level agreement with a fixed root cannot certify the accuracy of the complex field combined with the fins. The test establishes neither a GRIM defect nor a production remedy. The spread among smooth solutions does not bound the error on the finned vehicle.
