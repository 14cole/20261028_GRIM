# R4 · Which integration orders move the bare-hull phase at 10 GHz?

**Raising the far integration order alone reproduced the full oblique field change to within 1.6% on 330 intervals and 0.25% on 527, yet the weaker HH return still disagreed with smooth GHOST by over 3 dB on both meshes.**

[330 intervals, one order at a time](split_330.png) · [527 intervals](split_527.png) · [330 intervals, far orders](level_330.png) · [527 intervals](level_527.png) · [Angular harmonics](orders.png) · [Each level and phase](levels.csv) · [Misses and gains](summary.csv) · [By depth](depth.csv) · [By cut](cuts.csv) · [Order changes](shifts.csv) · [Harmonics](modes.csv) · [Resources](timing.csv)

Run `bash PO_REVIEW_11/R4/run.sh` in the review checkout. To verify the archived comparisons alone run `python -B PO_REVIEW_11/R4/check.py`. Codex built the quadrilateral electric field integral equation solver, its controls and these tests outside GRIM. The independent [Round 9 smooth controls](../../PO_REVIEW_9/R5/README.md) use the existing GHOST combined field solver. The control range measures numerical sensitivity only. There are no measurements here.

## Fixed geometry and controls

The 96 × 8 inch PEC hull has a taper aft, a closed base and a tangent ogive. Remove the fins. Azimuth runs from 0° to 355° by 5° from +x toward +y. The nose points along +z. Elevation is −60°, 0° and +60° from the waterline, VV and HH. Smooth GHOST has six distinct responses. The 96-sided polygon repeats every 3.75°. The 432 samples per mesh retain all azimuths to test that repeatability. The four oblique cuts contain 288 samples. A 15° rotation is four cells and three azimuth increments. The check compares the complex amplitudes before and after this rotation. All sampled level ranges along a cut are below 0.000001 dB, so the lines appear horizontal.

|Meridian intervals|Panels|Flux unknowns|Largest meridian step|Rows using the graded rule|
|---|---:|---:|---:|---:|
|330|31,680|63,264|8.050 mm|44|
|527|50,592|101,088|5.032 mm|40|

All 96 angular harmonics are retained. The incident and receiving integrals use order 4 throughout. Nominal smooth GHOST uses 1,019 intervals. Against its 683-interval check the maximum changes are 0.029 dB and 0.335° rounded up. The smooth profile and polygonal approximation differ, as do their current spaces and formulations. Level is 10 log₁₀(4π |F|²) dBsm with field F in meters and a common aft origin. Signed errors subtract nominal smooth GHOST. Phase differences use the principal argument of the complex ratio. Depth is zero on each smooth azimuth cut, so depth counts use the sampled peak across elevations for each polarization. No weak levels are removed.

## Change one order at a time

I kept the [panel geometry](../../PO_REVIEW_9/R1/mesh.py), [equation](../../PO_REVIEW_9/R1/AUDIT.md) and [integration code](../../PO_REVIEW_9/R1/enhanced.cpp) fixed. Each three-number label gives the following orders in sequence.

- **Far** applies to panel pairs whose center distance exceeds 1.2 times the sum of their bounding radii. It uses a tensor Gauss rule in four coordinates. “Far” here is a numerical classification. It includes pairs closer than one wavelength.
- **Near** sets the order on other close pairs, including corner contact. On narrow and collapsed panels the graded rule uses one additional node per coordinate. Some matching narrow rows use a transformed radial difference.
- **Singular** sets the order on self and common-edge pairs, also raised by one in the graded rule. The near and singular labels follow the order parameters in the code. Some mathematically singular pairs use the near setting.

Base is 2/4/6. **All** is 3/5/8. Both are archived [330-interval](../../PO_REVIEW_9/R5) and [527-interval](../../PO_REVIEW_9/R5/axial) controls. **Far**, **near** and **singular** change one parameter to 3/4/6, 2/5/6 and 2/4/8. **Polar** changes just the far pairs involving at least one graded row to order 3. A row qualifies if an end collapses or the larger width is under 0.6 times the distance between the end midpoints. The polar experiment covers the narrow parts of both the aft disk and nose.

Oblique change uses the RMS magnitude of the complex field difference, in mm. The residual is the RMS distance to All divided by the RMS distance from Base to All. These are finite changes in the solved field. They need not add linearly.

|Change from Base|330 RMS mm|330 max phase shift|527 RMS mm|527 max phase shift|
|---|---:|---:|---:|---:|
|All|62.1619|163.562°|1.35162|86.378°|
|Far|62.9669|163.247°|1.35194|86.526°|
|Near|0.06957|0.195°|0.00402|0.175°|
|Singular|0.000082|0.000294°|0.000025|0.000599°|
|Polar|4.41240|6.786°|0.15882|1.355°|

On 330 and 527 intervals, Far leaves only 1.578% and 0.241% of the original complex discrepancy to All. Near leaves 99.996% and 99.772%, Singular about 100%, and Polar 99.090% and 98.555%. Thus limiting higher far order to narrow rows misses most of the change. This identifies the source of sensitivity to the three settings. Common errors across settings can remain.

## Individual responses and depth

At 0° azimuth, 10 GHz, 527 intervals, the signed differences in parentheses subtract smooth GHOST. The smooth range column gives the difference between the two controls.

|Elevation and polarization|Smooth dBsm|Depth / range dB|Base dBsm (Δ dB)|Far dBsm (Δ dB)|
|---|---:|---:|---:|---:|
|−60° VV|−25.527|43.168 / 0.029|−26.917 (−1.389)|−26.345 (−0.818)|
|−60° HH|−25.727|43.376 / 0.001|−24.895 (+0.832)|−25.568 (+0.158)|
|0° VV|+17.641|0.000 / <0.001|+17.640 (−0.001)|+17.644 (+0.004)|
|0° HH|+17.650|0.000 / <0.001|+17.536 (−0.113)|+17.697 (+0.047)|
|+60° VV|−32.673|50.314 / 0.008|−32.479 (+0.194)|−33.031 (−0.358)|
|+60° HH|−47.018|64.667 / 0.004|−45.127 (+1.890)|−52.690 (−5.673)|

For +60° HH on 527 intervals, Far changes phase relative to smooth from −50.711° to +35.815°. All gives −52.636 dBsm (−5.619 dB), phase +35.667°. The two smooth solutions differ by under 0.001° here. On 330 intervals the same look goes from −21.556 dBsm (+25.462 dB) to −14.393 (+32.624 dB).

Count absolute level discrepancies strictly above 3 dB before rounding. All 144 broadside samples remain within 3 dB. Both Base and Far miss all 288 obliques on 330 intervals, split into 144 at 40 to under 50 dB down, 72 at 50 to under 60 and 72 at 60 to under 70. On 527 intervals Base misses none and Far loses all 72 passes in the deepest group. These repeat one distinct smooth response. The oblique RMS discrepancy to smooth grows from 24.00 to 41.01 mm on the coarse mesh. On the finer mesh it falls from 1.549 to 0.980 mm even though the weakest level gets worse. Polar gains 72 passes at −60° VV on the coarse mesh only. Its largest level discrepancy on that mesh remains over 25 dB.

## Angular harmonics and convergence

![Changes by integration setting and angular harmonic](orders.png)

Sum opposite angular indices as complex fields before taking magnitudes. The ±9 pair gives the largest RMS response to raising far order from 2 to 3 on both meshes. It contributes 63.155 and 1.521 mm. The remaining modes together contribute 20.471 and 0.576 mm, partly canceling it. Estimated 1-norm condition numbers for that pair move from 4,876 to 23,206 and from 8,434 to 7,828, respectively. Other harmonics reach about 298,000 and 43,560 at order 3. The largest condition estimate alone fails to identify the largest field change. No interior resonance is established.

Holding Near and Singular at 4 and 6, the order changes shrink as follows. The maxima cover all 288 obliques. The field column uses the same oblique RMS convention as above.

|Intervals|Far order|Max change dB|Max shift in phase|Field change mm|
|---|---|---:|---:|---:|
|330|2 → 3|8.922|163.247°|62.9669|
|330|3 → 4|0.2489|3.476°|2.23424|
|330|4 → 5|0.001114|0.007979°|0.006692|
|527|2 → 3|7.563|86.526°|1.35194|
|527|3 → 4|0.03137|0.20961°|0.002620|
|527|4 → 5|0.000115|0.000177°|0.000017|

At far order 5 the +60° HH level at 0° azimuth is −14.569 dBsm on 330 intervals and −52.722 dBsm on 527 intervals, with phase differences −169.837° and +35.605° from smooth GHOST. The corresponding level differences are +32.449 and −5.704 dB. Far order 5 and Far order 3 have the same counts over 3 dB on both meshes. The last two far orders agree much more closely than these meshes agree with each other. This tests convergence of one setting at a time, so the final step sizes cannot bound the physical error.

## Repeating higher orders economically

I implemented [reflection and transpose reuse](mirror.cpp) only for the disjoint far pairs of the complete, bare 96-sided wall. Rotation and reciprocity transpose a block when the two meridian indices are exchanged and the separation is reversed. Reflection in the first cell's bisector reverses the circumferential coordinate and swaps local flux labels 0 and 1. The basis derivative and its scalar factor change sign together. Close pairs retain the original assembly path.

The [direct matrix audit](audit.csv) tests 17 rows sampled from each mesh, at far orders 2 through 5 and the mixed polar rule. To form a separate mixed check, start with order 3 on all far pairs, subtract order 3 on the ordinary-row pairs and add order 2 on those same pairs. Maximum relative matrix difference is below 7.2 × 10⁻¹⁶. The [full field check](mirror.csv) repeats Base and Far using the new assembly on both meshes. The maximum level change is below 5.6 × 10⁻¹² dB. No 3 dB classification changes. Use the shortcut only for this symmetric bare-wall geometry. It gives no reduction in dense matrix storage.

The table gives CPU seconds and peak MiB under shared load on one Linux worker. Direct uses the Round 9 assembly. M2 through M5 use the new assembly at the indicated far order and retain near 4 and singular 6. The numeric archive label 146 denotes mixed far order 2 or 3 for Polar. The timing file marks older runs that include fin solves. Those timings are excluded from the cost comparison below.

|Meridian intervals|Direct Far|M2|M3|M4|M5|
|---|---:|---:|---:|---:|---:|
|330|28.65 / 1,325|11.70 / 1,325|19.72 / 1,325|37.62 / 1,325|80.73 / 1,325|
|527|74.62 / 3,305|29.11 / 3,304|47.57 / 3,305|98.00 / 3,305|208.01 / 3,305|

At far order 3 reuse saves 8.93 and 27.05 CPU seconds on the two meshes. Relative to M2, M3 costs 8.02 and 18.46 additional CPU seconds. M3 gains no 3 dB passes on either mesh and loses 72 at 527 intervals. Raising far order is a useful diagnostic. On this test it alone cannot certify the result. The remaining level and phase differences call for separate checks of spatial resolution, formulation and geometry.
