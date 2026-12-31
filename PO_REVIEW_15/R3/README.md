# R3 · Fin rankings after removing the aft taper

**Removing the aft taper reverses the lower-return fin choice at 68 of 124 oblique samples passing the same checks on all three hulls, while changing the nose reverses none.**

[Hull profiles](profile.png) · [A total](A.png) · [B total](B.png) · [B minus A](change.png) · [Bare hull](bare.png) · [A increment](A_increment.png) · [B increment](B_increment.png)

Run `bash PO_REVIEW_15/R3/run.sh` in the review checkout. To verify the archived results use `python -B PO_REVIEW_15/R3/check.py`. Codex built both the whole-surface reference and the compact dense checks outside GRIM. These are numerical comparisons with no measured data or absolute error bound.

## A different root

The [original 96 × 8 inch conductor](../../PO_REVIEW_13/R5) has a 24-inch tangent ogive and a 10-inch tail that tapers from 4 inches in radius to 2⅔ inches. Here the 8-inch diameter cylinder runs from station 0 to station 72 inches. A wider disk closes the aft end. The ogive remains unchanged. [Round 14](../../PO_REVIEW_14/R3) left the taper and fins fixed and changed the ogive to a cone. The three hulls let us compare the two changes at exactly the same looks.

![Fore and aft profiles and radial projections of one fin from each drawing](profile.png)

Four fins repeat every 90°. Both drawings retain their original fin specifications. Roots run from station 50.8 to 203.2 mm and occupy 3.75°. Span is the distance in the fin's radial plane from the root at its midpoint to the tip. The [generator](hull.py) holds all axial stations and signed edge connections fixed. Fitting each fin to the cylinder increases the root radius by 27.093 mm at the rear and 6.773 mm at the front. The tip shifts 16.924 mm outward. The root also widens tangentially. The test therefore measures the combined effects of changing the tail, disk and attached fins. It cannot attribute the result to the junction alone.

|Drawing|First root center|Span mm|Tip stations mm|Tip offset mm|Tip thickness mm|
|---|---:|---:|---:|---:|---:|
|A|12°|76.200|16.933–93.133|0|5|
|B|19°|93.133|12.700–114.300|5.292|4|

All runs use 10 GHz and perfect conductors. The nose points along +z. Azimuth runs from +x toward +y from 0° through 355° by 5°. Elevation from the waterline is −60°, 0° or +60°. VV and HH give 432 samples per drawing. Only 108 are distinct because of fourfold symmetry. Broadside means 0° elevation and oblique includes both other cuts.

## Controls

The [whole-surface solver](../../PO_REVIEW_12/R1) solves the coupled electric field integral equation over shell and fins including the 264 shared root edges. Both meshes have 871 meridian intervals, 96 angular cells, 32 fin chord intervals and one cell through the fin thickness. F871 has 16 span intervals, 87,840 physical quadrilaterals and 175,584 currents. S24 uses 24 span intervals, 89,952 panels and 179,808 currents. The largest meridian step is 7.257 mm on the aft disk. Integration orders are 2, 4 and 6 for far, near and singular interactions. Excitation and observation use order 4. All 96 angular modes participate.

The [mesh audit](check.py) checks opposite signs on shared edges, Euler characteristic two, physical root locations, and common geometry outside the changed area. The [two direct checks](compact.csv) truncate the hull to a cylinder 254 mm long with both ends closed and use two chord and two span intervals. A direct solver numbers the 1,152 currents by physical edge on 624 panels with 24 shared root edges. It solves all 432 incident states. It shares the panel integrals with the streamed solver.

Across both compact solves, the largest relative differences were 6.67 × 10⁻¹⁴ in the complete field, 1.17 × 10⁻¹⁴ in the bare field and 1.59 × 10⁻¹³ in the root vector. In the four full-size runs the maximum linear solve residual was 2.65 × 10⁻¹³. The largest coupling compression probe residual was 4.76 × 10⁻¹⁰. The largest shell condition estimate was 1.26 million at order 1.

These checks test the algebra and span sensitivity. Both span grids use the same bare field, wall mesh, root connections and quadrature. Common errors from these choices remain possible. [Round 13](../../PO_REVIEW_13/R9) found sensitivity to integration order near 10 GHz on the original tapered ogive. This test provides no independent integration or wall refinement on the cylinder.

## Level changes

[All levels and phases](levels.csv.gz) · [Counts](summary.csv) · [Each cut](cuts.csv) · [By depth](depth.csv)

Levels use 10 log₁₀(4π |F|²) dBsm with F in meters. Depth is below the cylinder F871 peak for the given field, elevation and polarization. Geometry differences subtract the cylinder level at matching resolution. Span differences subtract F871 from S24 on one hull. All counts use unrounded absolute differences strictly greater than the threshold. Changes between designs measure sensitivity to geometry.

On F871 removing the taper changes 164 of 288 oblique A totals and 172 of 288 oblique B totals by over 3 dB. No broadside total moves by over 3 dB. The largest shifts are 12.301 dB on A and 25.001 dB on B.

Of those 336 changes, 332 still exceed 3 dB on S24. The cylinder totals stay within 0.5 dB between span grids on 428/432 A and 408/432 B samples. The largest moves are 0.727 and 1.467 dB. No total moves over 3 dB under span refinement alone. Requiring total, bare and increment each to pass 0.5 dB leaves 416 A and 384 B samples.

|Cylinder F871 depth|A samples|A taper over 3 dB|A span over 0.5 dB|B samples|B taper over 3 dB|B span over 0.5 dB|
|---|---:|---:|---:|---:|---:|---:|
|0 to under 10 dB|400|132|0|380|140|4|
|10 to under 20 dB|28|28|0|52|32|20|
|20 to under 30 dB|4|4|4|0|0|0|

Four B increments move over 3 dB under span refinement. They are quarter turns of the 30°/−60° HH look. The increment includes the change in hull current induced by attaching the fins. The table includes this component and the weakest total for each drawing.

|Set and field|Az / el, pol|Cylinder F871 dBsm|Depth dB|Cylinder S24 dBsm|S24 − F871 dB|Taper F871 dBsm|Taper − cylinder dB|
|---|---|---:|---:|---:|---:|---:|---:|
|A total|15° / +60°, VV|−45.541|20.601|−46.268|−0.727|−38.418|+7.123|
|B total|35° / +60°, VV|−39.014|19.394|−37.546|+1.467|−25.414|+13.600|
|B total|70° / +60°, HH|−41.588|15.962|−40.391|+1.198|−38.666|+2.922|
|B increment|30° / −60°, HH|−49.351|29.198|−53.763|−4.412|−28.567|+20.784|
|A total|65° / −60°, HH|−19.382|0.257|−19.198|+0.184|−21.851|−2.469|
|B total|65° / −60°, HH|−26.811|8.619|−27.219|−0.408|−16.908|+9.903|
|A total|30° / 0°, VV|+19.314|0.495|+19.314|−0.0003|+16.956|−2.358|
|B total|30° / 0°, VV|+18.512|1.241|+18.508|−0.0036|+18.442|−0.070|

## What happens to the ranking

[All A and B pairs](paired.csv.gz) · [Selection counts](changes.csv) · [By cut](paired_cuts.csv) · [By B depth](paired_depth.csv)

At each sample the design change is B minus A in dBsm. A positive change means A has the lower return. We retained the [Round 14](../../PO_REVIEW_14/R3) tests for each hull before comparing the two signs.

* **Eligible** requires both totals on one hull to move at most 0.5 dB under span refinement. Both matched design changes must exceed +0.5 dB or both fall below −0.5 dB.
* **Common** requires eligibility on both the original tapered ogive and the new cylindrical ogive.
* **Robust** also requires the 0.5 dB margin to hold for all four possible pairs of span resolutions on each hull. Total, bare and increment must each move no more than 0.5 dB in level and 5.594% as a complex field relative to F871.
* **Wider** adds the [original tapered ogive test](../../PO_REVIEW_13/R8/change.csv) with eight A and two B controls. The extra controls apply only to that original hull.

The `three_` selections additionally require the corresponding [cone comparison](../../PO_REVIEW_14/R3/paired.csv.gz) to pass. In the paired table, `taper` departures subtract the cylinder design change from the original design change, and `nose` departures subtract the cone design change from the same original change. Counts over 3 dB use absolute values.

|Region|Selection|Samples|Distinct|Reversed B − A|Departure over 3 dB on F871|On S24|
|---|---|---:|---:|---:|---:|---:|
|Broadside|Common|48|12|16|0|0|
|Broadside|Robust|44|11|16|0|0|
|Broadside|Wider|44|11|16|0|0|
|Oblique|Common|152|38|80|108|108|
|Oblique|Robust|40|10|24|28|28|
|Oblique|Wider|12|3|8|8|8|

Before screening, F871 reverses the ranking between the tapered and cylindrical ogives on 140/288 oblique and 52/144 broadside samples. S24 reproduces both signs on 136 and 52 of these respectively. Red points on the [paired plot](change.png) indicate those repeated reversals. Rings identify reversals in the common selection. On that selection, the oblique reversals divide into 24/44 VV and 28/48 HH at −60°, then 16/40 VV and 12/20 HH at +60°. At broadside they divide into 12/20 VV and 4/28 HH. Of 80 common oblique reversals, 76 are within 10 dB of the cylinder B cut peak. The other four are 10 to 20 dB down.

|All three hulls, oblique|Samples|Distinct|Aft reversals|Nose reversals|Aft departure over 3 dB|Nose departure over 3 dB|
|---|---:|---:|---:|---:|---:|---:|
|Common|124|31|68|0|96|4|
|Robust|28|7|20|0|24|0|
|Wider|12|3|8|0|8|0|

The last two columns use F871. At broadside all 48 common pairs pass the cone check too. The 16 reversals under the aft change compare with zero under the nose change. At 30°/0° VV, B − A changes from +1.485 dB to −0.803 dB and repeats at +1.484 and −0.806 on S24. Both individual levels on F871 are within 3 dB across the two hulls. That tolerance alone would miss the change of order.

![Complex fields for a ranking reversal at 65° azimuth and −60° elevation, HH](vectors.png)

The example shows the largest oblique reversal by absolute departure on F871 among the three-hull wider comparisons. The dark arrow is the bare field and each colored arrow adds the corresponding fin increment. A dashed line connects zero to the total. The open markers retain the original increments while substituting the cylinder bare field. Both panels take the original bare phase as zero.

At 65°/−60° HH, B − A on F871 is +4.943 dB on the tapered ogive, +4.707 on the tapered cone and −7.429 on the cylindrical ogive. The taper minus cylinder departure is +12.372 dB. S24 gives +4.950 on the original ogive and −8.021 on the cylinder, a departure of +12.971 dB. Across the eight original A controls paired with the two B controls the change ranges from +4.795 to +5.155 dB. Every cylinder pairing lies between −8.021 and −7.429 dB. This is one of only three distinct oblique directions and polarizations that pass the wider comparison on all three hulls.

## Which part of the field moved

[Complex field and root changes](motion.csv.gz) · [Counts and norms](motion_summary.csv) · [Root changes by azimuth](traces.png)

Use the complex increment, the complete field minus the bare field at the same origin. It includes the induced change in hull current. In the motion table, `first` is the original ogive with taper. The signed difference is the `second` field minus the first. This reverses the subtraction used for taper departures in the level table. Depth in the motion table uses the first field’s cut peak. Columns ending in `_mm` measure the magnitude of the complex shift in millimeters. The increment moves more than the bare field when `inc_larger` is true.

On F871 the increment moves more than the bare field on 228 of 288 oblique A samples and 252 of 288 oblique B samples under the aft change. The nose change gives 56 and 68 respectively. On S24 the corresponding counts are 232 and 248 under the aft change, 8 and 44 under the nose change.

A root can move by nearly one wavelength. To separate a predictable part of that phase shift, recover the four physical arms by inverse Fourier transform and divide each signed flux by its own edge length. Let x and y denote the 264 resulting complex edge means before and after changing the hull. Measure ‖y − x‖₂ / ‖x‖₂ and then repeat after multiplying each y by exp(−ik d · Δr), using the displacement of that edge's midpoint and the unit look vector d. This removes the incident plane wave's phase shift at the midpoint. Edge orientation, the variation across each edge and the current response of the full vehicle can still differ. The comparison describes corresponding edges at different positions.

For the aft change, median oblique F871 differences in these edge means fall from 113.3% to 47.1% on A and from 113.8% to 48.8% on B after removing incident phase. The adjusted S24 medians are 45.2% and 44.8%. With the roots fixed, the nose change gives medians of 20.7% and 25.1% on F871. Span refinement alone on the cylinder changes these edge means by median values of 11.3% and 12.6%. The phase shift explains part of the difference. The remaining difference is appreciable even on the finer span grid.

## Bare field substitution

In the plots and tables, `held` means the new cylinder bare field plus the original taper increment. Each level is taken **after** adding the complex fields. The test requires the previous whole-surface solution and the new bare field. It checks the assumption that the old increment transfers across this change of geometry.

At 65°/−60° HH on F871 the bare field moves 10.259 mm in the complex plane. The A increment moves 36.598 mm and the B increment moves 55.751 mm. On B its phase relative to the bare field goes from +45.305° to −155.069°, increasing cancellation. The bare substitution gives −23.674 dBsm on A and −15.454 dBsm on B, respectively −4.292 and +11.357 dB from the complete cylinder solution. It predicts B − A of +8.220 dB, the wrong sign.

Across both drawings the substitution takes the number of F871 totals over 3 dB from 336 to 352 out of 864. It brings 76 within tolerance and loses 92 others. S24 goes from 340 to 356 with 72 gained and 88 lost. On the 152 common oblique pairs the substitution still has 80 signs opposite to the cylinder. Departures over 3 dB rise from 108 to 112 on F871. The bare change alone cannot account for the new ranking. This is an arithmetic test on archived fields. It requires no extra solve in this comparison and establishes no time or memory saving as a remedy.

## Cost and interpretation

[Timings, storage and numerical diagnostics](timing.csv)

|Cylinder|Grid|CPU s|Elapsed s|Peak MiB|Temporary GB|
|---|---|---:|---:|---:|---:|
|A|F871|210.10|231.25|1,263|8.28|
|A|S24|307.90|323.57|1,907|11.11|
|B|F871|223.09|232.73|1,261|8.28|
|B|S24|271.36|285.21|1,913|11.11|

The four field solves took 1,072.77 elapsed seconds in sequence on a shared Linux host using one worker. Timing covers the solver, excluding build, geometry audits, plotting and archived controls. Process memory excludes the filesystem cache.

For these two fin choices, solve on the actual aft geometry before using the sign of B − A. The results show sensitivity to the shape and attachment of the fins and to their interaction with the hull. They identify no GRIM defect and give no general ranking guarantee for other hulls.
