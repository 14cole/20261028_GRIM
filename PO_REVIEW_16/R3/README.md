# R3 · A half-slope tail at 10 GHz

**Even where both endpoint hulls favor the same fin, the new half-slope hull reverses that order in 5 of 15 distinct eligible oblique comparisons, and all five reversals survive the body fit.**

[Matched profiles and orders](transfer.png) · [Drawing A](A_amp.png) · [Drawing B](B_amp.png) · [B minus A](change.png) · [Bare hull](A_bare.png) · [A increment](A_increment.png) · [B increment](B_increment.png)

Use `bash PO_REVIEW_16/R3/run.sh` from the review checkout to build and run the experiment. Verify the archived solves and tables with `python -B PO_REVIEW_16/R3/check.py`. Codex built the external whole-surface references, compact controls and analysis outside GRIM. The test uses no PO, GHOST or measured data. The spreads below describe sensitivity to the stated numerical choices. Absolute error remains unknown.

## A physical midpoint

Take the original 96 × 8 inch perfect conductor with a 24 inch tangent ogive and four swept fins. Halve the slope of its 10 inch aft taper. With station z measured forward from the disk in millimeters, the new radius is 84⅔ + z/15 up to z = 254 mm. The radius reaches 101.6 mm there. The [generator](half.py) multiplies the original disk radii by 1.25, keeps the disk ring count and leaves the forebody unchanged. The original taper starts at 67.733 mm. The [cylinder](../../PO_REVIEW_15/R3) starts at 101.6 mm.

Each root occupies 3.75° from z = 50.8 through 203.2 mm. Its endpoint radii are 88.053 and 98.213 mm. Span starts at the root chord midpoint in the radial plane at z = 127 mm. The tip moves out by 8.462 mm from the original taper. The [geometry checks](controls.py) confirm that every wall and fin vertex is the arithmetic midpoint of the corresponding vertices on the earlier hulls. Connectivity and all axial coordinates stay fixed. This changes the disk, the skin and the attached fins together. It cannot isolate a root effect.

|Drawing|First root center|Span mm|Tip stations mm|Tip offset mm|Tip thickness mm|
|---|---:|---:|---:|---:|---:|
|A|12°|76.200|16.933–93.133|0|5|
|B|19°|93.133|12.700–114.300|5.292|4|

The nose points along +z. Azimuth runs from +x toward +y at 0°, 5°, …, 355°. The elevations from the waterline are −60°, 0° and +60°. The two polarizations VV and HH give 432 samples per drawing. Fourfold symmetry leaves 108 distinct incident states. Broadside refers to 0° elevation. The two ±60° cuts are oblique.

## Reference and controls

The [connected electric-field solver](../../PO_REVIEW_15/R2/method.md) solves the shell, both faces and the edges of each fin with all mutual interactions. The wall has 871 meridian intervals, a largest step of 6.048 mm and 96 angular cells. All 96 Fourier orders participate. Four 32-cell openings share 264 signed edge fluxes with the fins. Each fin has 32 chord cells and one cell across its thickness. F871 has 16 span cells, 87,840 physical quadrilaterals and 175,584 fluxes. S24 has 24 span cells, 89,952 panels and 179,808 fluxes. Integration orders are 2, 4 and 6 for far, near and singular pairs. Plane-wave drive and observation use order 4.

The ordinary solution enforces the physical surface equations. The second solution keeps the same topology and imposes 192 additional electric-field zeros in the body through a weighted least squares fit. Its weight of 1, locations and scaling follow [Round 15](../../PO_REVIEW_15/R5) without adjustment on the new shape. Both solutions use 124 other body sites and 24 sites inside fins to test the field against zero. The metric is RMS per electric component for unit incident field. Averages weight each sampled look equally. The fit relaxes the surface equations. The 24 fin sites do not enter any fit scored here.

[Compact direct checks](compact.csv) · [Full geometry](geometry.csv) · [Solver checks and cost](timing.csv) · [Residuals](residuals.csv) · [All trial levels and checks](tests.csv.gz)

As a control on the algebra, shorten each drawing to its 254 mm aft section and close both ends. Use 624 panels, 1,152 physical edge fluxes and 24 shared root edges on each drawing. A dense QR solve independently assembles the physical system for five settings, including weights 0.1 and 10 and a half-density body fit. It shares the integration kernels with the streamed solve. Across both drawings, aggregate relative discrepancies stay below 3.52 × 10⁻¹⁴ for the complex return and 5.30 × 10⁻¹⁴ for the full root vector. The compact mesh tests the reduction and least squares system only.

The largest midpoint vertex discrepancy is 5.56 × 10⁻¹⁷ m or less. Across the four production runs the largest linear solve residual is 2.39 × 10⁻¹³ or less and the largest wall-to-arm compression probe residual is 4.77 × 10⁻¹⁰ or less. The maximum surface condition estimate is 264,551. Both span grids share the wall, quadrature and root stations. These checks leave any common wall or integration error unresolved.

## Do the endpoints bracket the design change?

[All paired levels and differences](paired.csv.gz) · [Counts](paired_counts.csv) · [By elevation and polarization](paired_cuts.csv) · [By B depth](paired_depth.csv) · [Span effect](change_span.png) · [Fit effect](change_fit.png)

B minus A is positive when A has the lower return. The comparison retains separate results for each prescription, with these selections fixed from the earlier tests.

* `eligible` requires the A and B totals each to move by ≤0.5 dB between span grids. Both matched B minus A differences must exceed +0.5 dB or both must be below −0.5 dB.
* `robust` requires that margin on all four A and B grid combinations. It also requires the total, bare return and fin increment each to move by ≤0.5 dB in level and ≤5.594% in complex field relative to F871. Apply this test to ordinary solutions only.
* `four_eligible` requires the plain and fitted half-taper tests each to qualify with the same sign. `four_stable` adds a ≤0.5 dB range across all four levels of each drawing. Separately, `four_cross` requires `four_eligible`, `half_robust` and a margin over 0.5 dB for every one of the 16 cross-combinations.
* `three_eligible` and `three_robust` require the matching test separately on each of the three aft profiles. `three_cross` adds `four_cross` to `three_robust`. `three_wider` further requires the [earlier expanded checks](../../PO_REVIEW_13/R8) on the original taper.

In the [overview](transfer.png), one line joins the three F871 values at one distinct eligible comparison. Highlighting marks an order at the middle geometry opposite to both endpoints. Quarter turns repeat every count four times in the tables. Eligibility does not imply that the order is correct in a measurement.

![Matched profiles, projected outlines, and order of the two designs](transfer.png)

Of 288 oblique samples, 108 pass the ordinary eligibility test on every hull. At 48 of those, the two endpoint hulls already disagree. Of the remaining 60, 20 change order on the intermediate hull. The same 20 change order at 24 span cells, and all 60 keep their midpoint signs and eligibility under the interior fit.

|Region and selection|Samples|Endpoints agree|Midpoint opposite|Distinct opposite / agreement|
|---|---:|---:|---:|---:|
|Oblique, all three eligible|108|60|20|5 / 15|
|Of the 60, midpoint four-level range ≤0.5 dB on both drawings|28|28|8|2 / 7|
|Oblique, all three robust|16|8|0|0 / 2|
|Oblique, three robust plus midpoint four-cross test|12|8|0|0 / 2|
|Broadside, all three eligible|36|28|0|0 / 7|
|Broadside, all three robust|32|24|0|0 / 6|

The stricter component and phase screen drops every reversal and keeps only two distinct oblique endpoint agreements. That sample is too small to certify transfer. No oblique sample clears the wider test. The table below gives all five distinct reversals. The last column includes all 16 cross-combinations of the four half-taper controls. All entries after the look are signed B minus A in dB.

|Az / el, pol|Full taper 16|Cylinder 16|Middle 16|Middle 24|Middle fitted 16|Middle fitted 24|Middle range|
|---|---:|---:|---:|---:|---:|---:|---:|
|5° / −60°, HH|+4.437|+5.756|−2.103|−2.119|−2.437|−2.317|−2.796 to −1.730|
|10° / −60°, HH|−7.564|−1.152|+8.788|+9.045|+7.755|+7.981|+7.323 to +9.477|
|20° / −60°, HH|+13.458|+7.942|−11.525|−11.712|−9.927|−10.144|−12.244 to −9.395|
|25° / +60°, VV|−3.808|−3.972|+5.506|+5.962|+5.329|+5.717|+5.329 to +5.962|
|70° / −60°, VV|−1.063|−1.190|+1.189|+1.266|+1.368|+1.376|+1.146 to +1.425|

At 25° / +60° VV the F871 levels in dBsm are −32.901 and −36.709 on the full taper, −29.057 and −33.029 on the cylinder, and **−33.869 and −28.363** on the middle hull. The middle levels are 9.218 and 6.943 dB below the A and B cut peaks. The range across four solutions is 0.153 dB on A and 0.480 dB on B. The full-taper B complex total moves 12.97% with span refinement and the midpoint B increment moves 0.677 dB. Thus even a clear change of order here fails the stricter component check.

### A sign that depends on the surface equations

On the half taper alone, the ordinary selection admits 200/288 oblique and 96/144 broadside samples. The fit admits 248 and 96. All 292 samples eligible under both agree on direction. The four that lose eligibility are quarter turns of **55° / +60° HH**. That direction passes the ordinary component and phase tests on all three hulls. Its middle F871 depth is 5.373 dB on A and 4.514 dB on B.

|Half taper at 55° / +60° HH|A dBsm|B dBsm|B − A dB|
|---|---:|---:|---:|
|Ordinary F871|−30.705|−27.907|+2.798|
|Ordinary S24|−30.376|−27.981|+2.395|
|Fit F871|−29.286|−29.688|−0.402|
|Fit S24|−29.336|−29.478|−0.142|

The fit reverses the sign but leaves the margin below 0.5 dB. Withhold that decision. A test of span changes alone would have accepted the ordinary ranking.

## Levels and span sensitivity

[Every field and difference](levels.csv.gz) · [Counts](counts.csv) · [Each cut](cuts.csv) · [All depths](depth.csv) · [A span](A_span.png) · [B span](B_span.png) · [A fit](A_fit.png) · [B fit](B_fit.png)

For complex amplitude F in meters, the level is 10 log₁₀(4π |F|²) dBsm. `amp` denotes the total. The fin increment is total minus bare in complex amplitude, including the change in wall current when fins attach. Signed geometry and fit differences subtract the ordinary half-taper level at matching resolution. The span step subtracts 16 from 24 on a single shape and prescription. Depth is below the ordinary half-taper F871 peak of the same field, elevation and polarization. The 10 dB bins include their lower edge. All misses count absolute differences strictly over 3 dB, including at weak levels. A geometry difference represents a physical change in the model. An interpolation miss compares a prediction with the new model.

|Half-taper total|Ordinary span over 0.5 / 3 dB|Fitted span over 0.5 / 3 dB|Four-level range over 0.5 / 3 dB|Fit minus ordinary over 3 dB, 16 / 24|
|---|---:|---:|---:|---:|
|A, 432|60 / 4|24 / 0|156 / 32|24 / 12|
|B, 432|28 / 0|8 / 0|156 / 12|12 / 0|

At 3 dB, fitting both span meshes gains four passes on A and loses none. On B it gains and loses none. At 0.5 dB it gains 36 and loses none on A, gains 24 and loses four on B. The result changes if the comparator remains the ordinary 24-cell solution. Then the fitted 16-cell mesh gains four and loses 16 at 3 dB on A and gains none and loses four on B. Thus self-consistency improves while disagreement with a fixed control can grow.

|Drawing and look|F871 dBsm|Depth dB|S24 dBsm|S24 − F871 dB|Fit F871 dBsm|Fit S24 dBsm|
|---|---:|---:|---:|---:|---:|---:|
|A, 0° / +60° HH|−40.916|15.584|−44.195|−3.278|−42.371|−43.010|
|B, 65° / −60° HH|−25.971|8.224|−27.076|−1.106|−28.767|−28.826|
|A, 35° / −60° VV|−39.627|23.357|−42.482|−2.855|−42.532|−44.817|
|B, 85° / −60° VV|−36.898|20.198|−37.278|−0.379|−37.902|−38.280|

The first two rows show the largest ordinary span changes. The last two show the deepest totals on their respective cuts across all six cuts. For A at 35° / −60° VV the four controls cover 5.190 dB. The largest ordinary increment changes on the two drawings are 2.510 and 2.982 dB.

## Interior field on the new hull

Across all four meshes the fit reduces mean held body RMS from 0.1085–0.1299 to 0.0075–0.0086 and held fin RMS from 0.0814–0.1564 to 0.0174–0.0329. No individual look worsens in either group. The scaled surface RMS rises from zero in the unperturbed equations to a mean of 0.000378–0.000425. This tradeoff explains why lower interior residual alone cannot certify the outside return. In the residual tables, `half` means the 96-site density control. In the level and ranking tables it denotes the ordinary half-taper hull.

## Complex junction fluxes

[All root vectors by look, summarized as differences](roots.csv.gz) · [Span comparison](roots.png) · [Counts](root_counts.csv) · [Regions](root_region.csv) · [Cuts](root_cuts.csv) · [Depth](root_depth.csv) · [Moving edges](motion.csv.gz) · [Motion summary](motion.csv)

On each profile separately, the 264 signed, integrated fluxes have matching endpoints and orientations across span grids. Report the norm of the complex change divided by the 16-cell norm. The remainder after projection onto that original complex vector removes the best single phase and scale adjustment. These tables use depth from each prescription's own 16-cell cut peak.

Across different hulls the edges move. Divide each flux by its edge length before averaging. To express the endpoint values at the middle geometry, also try removing the incident phase change exp(i k d·Δr) from each value, using the edge midpoint displacement from the half taper. Compare both means with the actual half-taper flux per unit length. This tests corresponding edges on different surfaces.

|Half taper, ordinary → fitted|Median change|Maximum change|Over 10%|Over 10% despite ≤0.5 dB total change|
|---|---:|---:|---:|---:|
|A|9.40% → 3.89%|15.19% → 6.53%|196 → 0|148 → 0|
|B|8.29% → 3.75%|13.77% → 7.29%|96 → 0|84 → 0|

The root change decreases at all 864 samples. Median changes after removing the common complex scale are 8.30% → 2.92% on A and 7.25% → 2.93% on B. The original taper gave 8.43% and 17.25% before projection and the cylinder 9.06% and 11.22%. The high sensitivity on the original B drawing varies strongly with the aft profile.

Removing the incident phase shift improves interpolation of the moving roots in every sample on both grids. At F871 the oblique median error falls from 41.32% to 27.34% on A and 36.02% to 20.93% on B. Broadside it falls from 93.13% to 26.08% on A and 94.11% to 23.96% on B. Every residual still exceeds 10%, including at 24 span cells. A translation phase does not explain the whole current change.

## Interpolating the returns

[Drawing A](A_mean.png) · [Drawing B](B_mean.png) · [B minus A](change_mean.png) · [A component substitutions](A_split.png) · [B component substitutions](B_split.png) · [Paired substitutions](change_split.png)

Try the mean of the two endpoint levels in dB, then the mean of their complex returns in a common laboratory frame. For the second test split each endpoint into bare return and attached-fin increment. Substitute the true midpoint bare field while averaging the endpoint increments. Conversely, keep the actual midpoint increment while averaging the endpoint bare fields. These last two checks need some of the new solution. They diagnose the component errors and their interference. They cannot predict a new design from the endpoints alone.

|F871 method|A misses / 432|B misses / 432|B − A misses / 432|B − A minimum misses across controls|
|---|---:|---:|---:|---:|
|Mean of dB levels|140|144|172|156|
|Mean of complex returns|180|164|216|188|
|Known middle bare hull|196|176|224|204|
|Known middle fin increment|192|132|212|180|

Compare the entire range of the estimate with the entire range of the reference. For A or B, use both estimator span grids and all four midpoint controls. For B minus A use all four estimator combinations and all 16 midpoint pairs. The last column counts only intervals separated by more than 3 dB. It measures separation within the computed controls. The [per-look ranges](envelope.csv.gz), [counts](envelope_counts.csv) and [depth bins](envelope_depth.csv) retain ambiguous cases.

At 25° / +60° VV, the mean in dB predicts −3.890 dB for B minus A, a −9.396 dB departure from +5.506 dB. The complex mean predicts −9.216 dB. At 20° / −60° HH, the dB mean predicts +10.700 dB against −11.525 dB, a +22.224 dB departure from the unrounded values.

The two means reverse the actual order at all five distinct oblique reversals in the table above. Substituting the known middle bare return recovers four of these five signs. Substituting the known increment recovers one. Across the full 432 samples the known bare hull increases the number of errors over 3 dB in B minus A from 216 to 224. On A totals, switching from complex mean to dB mean gains 48 passes and loses eight. On B it gains 48 and loses 28. Neither mean supports reliable transfer.

|Midpoint depth|Samples|Ordinary span over 3 dB|Fit F871 over 3 dB|dB mean over 3 dB|Complex mean over 3 dB|
|---|---:|---:|---:|---:|---:|
|A, 0 to under 10 dB|344|0|8|68|108|
|A, 10 to under 20 dB|76|4|8|60|60|
|A, 20 to under 30 dB|12|0|8|12|12|
|B, 0 to under 10 dB|372|0|8|100|128|
|B, 10 to under 20 dB|56|0|4|40|32|
|B, 20 to under 30 dB|4|0|0|4|4|

## Cost and interpretation

The [timing control](benchmark.py) on B/F871 replays the [Round 12 solver](../../PO_REVIEW_12/R1/stream.py) against the two original matrix files before the connected interior solve reuses them. Both timings count the same assembly once. The ordinary replay takes 227.95 s wall, 213.04 s CPU and 1,266 MiB peak resident memory. Running the complete control suite takes 348.42 s wall, 326.81 s CPU and 2,005 MiB. The difference is 120.47 s wall, 113.77 s CPU and 738 MiB. Both use 8.28 GB of scratch files. The extra work includes the five body settings, held evaluations, root projections and auxiliary fin-site trials inherited from Round 15. The auxiliary trials stay in the NPZ archives and do not contribute to any primary fit or decision here. This timing measures all that work together. The largest ordinary replay difference is 1.16 × 10⁻¹⁴ m in returned amplitude. The relative root discrepancy is 1.17 × 10⁻¹³.

These are single-thread Linux measurements on a shared AMD EPYC 9V74 host. Times cover assembly and solve, excluding compilation, independent checks and plotting. The rerun uses Python 3.12 with NumPy, SciPy, pandas, Matplotlib, Bash and a C++17 compiler. It processes meshes sequentially. Allow 12 GB of free temporary disk space. The offline check needs the full review checkout for earlier references and code.

|Drawing and mesh|CPU seconds|Wall seconds|Peak MiB|Disk GB|
|---|---:|---:|---:|---:|
|A F871|301.78|318.36|1,984|8.28|
|A S24|423.38|509.24|2,783|11.11|
|B F871|326.81|348.42|2,005|8.28|
|B S24|437.58|484.42|2,833|11.11|

The half-slope hull is a transfer test of the earlier reference and interior rule. The ranking reversals concern numerical geometry sensitivity. This study identifies no GRIM code defect and provides no new absolute accuracy claim. For a directional comparison, solve the actual aft geometry and retain the separate surface and interior results when judging a close ranking.
