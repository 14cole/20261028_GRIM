# R7 · Fin refinement on a whole quadrilateral surface at 10 GHz

**The last span refinement moved only 4 of 288 oblique levels by over 3 dB, but all 288 still span more than 3 dB across the full set of whole-surface controls.**

[Signed changes from Q10](span_full_10.png) · [Last step](last_full_10.png) · [Whole D comparison](whole_full_10.png) · [Other grids](grids_full_10.png) · [Tab comparisons](tab_full_10.png) · [Triangular comparison](triangle_full_10.png) · [Fin-induced increment](increment_full_10.png)

Run `bash PO_REVIEW_10/R7/run.sh` in the review checkout. This builds the independent integration kernel and the two additional span grids, then scores the archived [Round 9 controls](../../PO_REVIEW_9/R5/README.md) and the [R2 triangular solves](../R2). For the saved results use `python -B PO_REVIEW_10/R7/check.py`. Codex built the independent whole-surface and coupled triangular solvers outside GRIM. Only the coupled solver uses GHOST's end operators. There are no measurements and no absolute uncertainty bound.

## Geometry and independence

The 96 × 8 inch PEC drawing has four swept fins with 76.2 mm span at 12° plus quarter turns, meeting the 254 mm aft taper at stations 50.8 to 203.2 mm. The +z axis points forward. Azimuth runs from +x toward +y at 0° through 355° by 5°, elevation −60°, 0° or +60° from the waterline, VV and HH. There are 108 distinct combinations among the 432 samples under ideal quarter-turn symmetry. The wavelength is 29.979 mm at 10 GHz.

Q10 is [Round 9 grid C](../../PO_REVIEW_9/R5/full_10_c.npz), with 20 intervals along each root and 10 across each span. Q15 and Q20 change only that last count. The [geometry checks](topology.py) reconstruct all panels from the [same generator](../../PO_REVIEW_9/R1/mesh.py), verify identical shell coordinates, angular connectivity, root and tip vertices, and check the linear interpolation to each tip at every span station. The unchanged bilinear maps preserve the surface between the corners. All three have 330 meridian intervals, 96 circumferential cells, 168 physical root edges, no axial interfaces and all discrete angular indices. The graded [whole-conductor electric field integral equation](../../PO_REVIEW_9/R1/AUDIT.md) uses baseline Gauss orders 2/4/6.

[Geometry](geometry.csv) · [Cost and solve checks](timing.csv) · [Every level and depth](levels.csv) · [Signed shifts](changes.csv) · [Overall shifts](summary.csv) · [Each polarization and cut](cuts.csv) · [By depth](depth.csv) · [Successive steps](steps.csv) · [Comparison with D](coverage.csv) · [Twofold span refinement](overlap.csv)

Q10, Q15 and Q20 share the same complex bare field. The check also recovers their fin-induced increments directly from the four arm contributions, including how the hull currents respond. Subtracting the bare field therefore leaves exactly the same **complex change** between grids. The level change in dB can differ substantially because the bare field and increment interfere. Neither the tab's bare substitution nor a fitted correction enters these independent fields.

|Grid|Span cells|Largest edge along span, mm|Whole panels|Unknowns|CPU seconds|Peak MiB|
|---|---:|---:|---:|---:|---:|---:|
|Q10|10|12.836|33,360|66,624|49.49|2,139|
|Q15|15|8.558|34,200|68,304|75.12|2,655|
|Q20|20|6.418|35,040|69,984|107.32|3,212|

Q20 adds 57.83 CPU seconds and 1,073 MiB to Q10. The saved bare amplitudes agree exactly, including phase. Relative residuals are below 9.6 × 10⁻¹⁴. These checks address the discrete equations. They cannot bound the field error. The common bare field alone differs from direct [smooth GHOST](../../PO_REVIEW_9/R5/README.md) by 4.279–25.462 dB on the obliques.

## How much moves?

The signed change is the second level minus the first, with levels 10 log₁₀(4π |F|²) dBsm for amplitude F in meters. Depth is below the first level's peak on each elevation and polarization cut. Count absolute changes strictly over 3 dB before rounding. T and F are the [R2 connected triangular solver](../R2/README.md) with original and reversed fin diagonals respectively, both on the same reversed wall and high integration at ±40 modes. Its 7,632 and 10,656 band triangles have 9 and 18 span intervals. The two methods use the same prescribed drawing. Their root discretizations differ, with 18 intervals along the chord and three through the thickness on the triangles versus 20 and one on the quadrilaterals.

|Oblique change|Over 3 dB, VV / 144|Over 3 dB, HH / 144|Median / max absolute change, dB|RMS change in complex field, mm|
|---|---:|---:|---:|---:|
|Q10 → Q15|36|32|1.447 / 11.138|5.858|
|Q15 → Q20|4|0|0.452 / 3.201|1.770|
|Q10 → Q20|48|48|2.178 / 9.265|7.325|
|T9 → T18|60|80|2.860 / 12.052|24.976|
|F9 → F18|92|96|4.107 / 21.501|23.270|

![Twofold span refinement on the same drawing in three discretizations](doubling.png)

The second quadrilateral step reduced the magnitude of the complex shift at all 288 oblique samples. Its RMS is 30.2% of the first step. The second change in panel spacing is also smaller than the first. All 68 previous over-3 dB shifts dropped below threshold and four others crossed it. The last two grids agree within 0.5 dB on 152 samples, all three on just 44. With Q10 depths of under 10 and 10 to under 20 dB, doubling the span cells moved 88/264 and 8/24 over 3 dB respectively. The Q15 → Q20 changes were 4/248 and 0/40 in the same depth bands on Q15. At broadside all 144 changes from Q10 to Q20 were within 0.019 dB.

The twofold refinements disagree even in direction. The signed level shifts from T and F have the same sign as Q on 144/288 and 124/288 obliques respectively. The magnitudes of their normalized complex inner products with the Q field change are 0.160 and 0.157. This weak alignment limits any attribution of the triangular instability to span spacing alone. In the quadrilateral solver, raising integration order with the original Q10 mesh changed 172 oblique samples by over 3 dB, with 50.337 mm RMS change. Doubling the angular cells moved 28 over 3 dB with 6.549 mm RMS change.

## Individual levels and reference uncertainty

Parentheses subtract Q10. The range is the maximum minus minimum over Q10, Q15, Q20 and the four remaining Round 9 whole-surface controls D, Order, Angle and Dense.

|Az / el, pol|Q10 dBsm|Depth / range dB|Q15 dBsm (Δ dB)|Q20 dBsm (Δ dB)|
|---|---:|---:|---:|---:|
|65° / 0° HH|+16.934|2.472 / 0.166|+16.931 (−0.003)|+16.929 (−0.005)|
|65° / −60° HH|−24.627|8.686 / 11.706|−26.667 (−2.040)|−27.123 (−2.496)|
|70° / +60° HH|−26.749|8.391 / 14.890|−37.887 (−11.138)|−36.014 (−9.265)|
|60° / +60° VV|−34.984|11.154 / 15.022|−34.717 (+0.267)|−31.516 (+3.468)|

At 60°/+60° VV the first step shifted phase by +84.03° while moving only +0.267 dB. Q15 is 8.874 dB down on its own cut. The second step then changed level by +3.201 dB, the only over-3 dB look in four equivalent sectors. At 70°/+60° HH the Q10 → Q15 increment alone rose by 5.829 dB while the complete field fell by 11.138 dB. Interference with the fixed bare field reverses the level change.

[Every level](levels.csv) and [counts by depth](coverage.csv) also retain Round 9's nominal D with 40,320 panels as the common origin for candidate comparisons. All 144 broadside and none of 288 oblique samples pass a 0.5 dB screen on all seven whole-surface grids. Oblique ranges are 4.406–27.279 dB. At 65°/0° HH, D gives +16.941 dBsm, 2.472 dB down. Q20 gives +16.929 (−0.011 dB), 14,752-triangle PO +17.538 (+0.597) and the tab GHOST option +17.920 (+0.979). Every candidate stays inside 3 dB of D on the screened samples.

For completeness, versus D on the excluded samples Q20 gained 84 passes and lost 16 relative to Q10. The absolute difference worsened on 68 samples. The counts over 3 dB are 196 for Q10, 148 for Q15, 128 for Q20, 208 for PO and 180 for the option. In the three depth bands below 10, 10 to under 20 and 20 to under 30 dB, Q20 gives 92/216, 32/68 and 4/4 respectively. These are differences against a sensitive numerical baseline. No gain in physical accuracy has been established. Keep broadside as the only qualified comparison on this drawing.
