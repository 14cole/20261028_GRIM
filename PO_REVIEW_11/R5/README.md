# R5 · How much of the error comes from the ninth angular order?

**Substituting only orders ±9 removed the 3 dB misses on the 527- and 657-interval bare grids, but 648 of 1,296 samples still missed on the 330-interval grid.**

[Each level and signed change](levels.csv.gz) · [By frequency](summary.csv) · [Both polarizations and all cuts](cuts.csv) · [Depth](depth.csv) · [Totals](total.csv) · [Obliques](oblique.csv) · [Resource measurements](timing.csv)

Run `bash PO_REVIEW_11/R5/run.sh`. For the saved results use `python -B PO_REVIEW_11/R5/check.py`. Codex built the magnetic and quadrilateral electric solvers and this diagnostic outside GRIM. The third calculation uses GHOST's smooth combined-field solver. These are numerical comparisons on the same 96 × 8 inch bare PEC body. Absolute physical uncertainty is unknown.

## Test

Take the [R3 baseline grids](../R3) with 96 angular cells and 330, 527 or 657 meridian intervals. Their counts are 31,680, 50,592 or 63,072 panels and 63,264, 101,088 or 126,048 currents. Keep every term of the electric-field calculation except the sum of angular orders +9 and −9. Replace that one complex amplitude with the corresponding pair from the smooth [R1 magnetic calculation](../R1). No scaling or phase fitting is applied. This tests how much of the discrepancy would remain after changing a single pair of modes. Polygonal harmonics group orders modulo 96. Their geometry and basis also differ from the smooth surface. The mixed result is a diagnostic and does not solve either original boundary value problem.

The [single-order integrator change](one.diff) applies solely to a temporary copy of the external R1 kernel. The [solve](one.py) uses the same 1,320 meridian nodes and 2,640 current unknowns at all three frequencies. It keeps the ninth block and returns the paired amplitude. This value matched a full calculation through ±36 within 3 × 10⁻¹⁵ m. The three isolated solves took 8.04–8.25 CPU seconds apiece at 374 MiB or less. They add 24.51 CPU seconds to a three-frequency test without raising the sequential process peak of any B grid. The full magnetic solves cost 59.93–62.22 CPU seconds each at up to 4,285 MiB.

[9.95 GHz](swap_9.95.png) · [10 GHz](swap_10.png) · [10.05 GHz](swap_10.05.png) · [Magnetic controls at 9.95](magnetic_9.95.png) · [10](magnetic_10.png) · [10.05](magnetic_10.05.png) · [Smooth levels](smooth_levels.csv.gz) · [Distinct channels](smooth.csv)

Use the aft phase origin, +z forward, azimuth from +x toward +y at 0° through 355° in 5° steps, elevations −60°, 0° and +60° from the waterline, VV and HH. Each frequency has six distinct smooth responses, repeated at all 72 azimuths. Signed errors subtract the finer smooth CFIE result at each frequency, 12 intervals per wavelength at 10 GHz and 10 at the two offsets. R3 uses the common 8-per-wavelength control. Depth is below the highest smooth elevation in that polarization, with zero depth within each smooth azimuth cut.

The full 1,320-node magnetic solution differs from the finer CFIE control by at most 0.172 dB and 0.542° at 9.95 GHz, 0.023 dB and 0.361° at 10 GHz, 0.043 dB and 0.767° at 10.05 GHz. The 1,160-node calculation reaches 1.244 dB at 9.95 GHz. None of those smooth comparisons misses 3 dB. The range in the examples covers both CFIE resolutions and the 1,320-node magnetic result.

## Results

|Grid|Over 3 dB before → after|Gained / lost passes|Absolute level error increased|Oblique complex RMS error before → after, mm|Max absolute dB after|
|---|---:|---:|---:|---:|---:|
|B330|720 → 648|144 / 72|720|22.561 → 12.006|10.590|
|B527|144 → 0|144 / 0|720|1.676 → 1.138|2.819|
|B657|72 → 0|72 / 0|792|0.573 → 0.449|0.816|

All 432 broadside levels on each grid became slightly worse in absolute dB. None crossed 3 dB. Including broadside, B527 and B657 RMS complex errors increased from 20.79 to 24.89 and 20.93 to 25.15 mm. The broadside amplitudes are much larger than the oblique amplitudes. Even at oblique incidence the phase error after replacement reached 17.255° on B527 and 7.464° on B657. Relative to the most distant of the three controls B527 came within 0.010 dB of failing the threshold at 9.95 GHz.

|GHz, grid, azimuth 0° / +60° HH|CFIE dBsm|Depth / range dB|Before dBsm (Δ dB, phase)|After dBsm (Δ dB, phase)|
|---|---:|---:|---:|---:|
|9.95, B527|−50.557|68.184 / 0.172|−42.875 (+7.682, −22.09°)|−47.738 (+2.819, +8.51°)|
|10, B330|−47.018|64.667 / 0.027|−21.556 (+25.462, −8.50°)|−42.118 (+4.900, +73.52°)|
|10, B527|−47.018|64.667 / 0.027|−45.127 (+1.890, −50.71°)|−46.902 (+0.115, +17.25°)|
|10.05, B657|−47.565|65.228 / 0.043|−55.398 (−7.834, −10.07°)|−48.381 (−0.816, +2.78°)|

On B330 the under-10, 40–50, 50–60 and 60–70 dB depth groups contain 432, 360, 288 and 216 samples. Their counts over 3 dB moved from 0, 288, 216 and 216 to 0, 216, 288 and 144. All B527 and B657 misses were 60–70 dB down. A replacement that looks promising on this one weak response still fails elsewhere on B330. Since R3 identified the order from these data, the substitution has no independent predictive validation. Keep it as a diagnostic on this round body. It does not test coupling to a fin.
