# R1 · Direct integration of angular orders ±6 at 10 GHz

**Increasing the far Gauss order from four to five changes the ±6 level by at most 0.0083 dB but leaves the weak +60° HH contribution 7.253 dB below the smooth control.**

[Pair level, difference and phase](pair.png) · [All other orders held fixed](diagnostic.png) · [Levels](levels.csv.gz) · [0° cuts](cuts.csv) · [Counts](summary.csv) · [By depth](depth.csv) · [Steps](steps.csv) · [Resources](timing.csv) · [Matrix checks](audit.csv)

Run `bash PO_REVIEW_13/R1/run.sh` from the review checkout. For the archived fields alone use `python -B PO_REVIEW_13/R1/check.py`. Codex built the direct angular integration, quadrilateral solver and magnetic comparison outside GRIM. The smooth combined and electric calculations use GHOST. All comparisons are numerical. Absolute uncertainty is unknown.

## Scope

Remove the fins from 96 × 8 inch PEC drawing A and close the footprints. Keep the [F871 wall](../../PO_REVIEW_12/R3) with 871 meridian intervals, 96 angular cells, 83,616 physical quadrilaterals and 167,136 flux unknowns. One angular block has 1,741 unknowns. The nose points along +z with the phase origin aft. Azimuth runs from +x toward +y at 0° through 355° in 5° steps. Elevation is −60°, 0° or +60° from the waterline, VV and HH. The 432 samples retain all repetitions. There are only six distinct smooth channels. A pair level is 10 log₁₀(4π |F₆ + F₋₆|²) in dBsm. It describes one part of the complex amplitude. Its power cannot be added to other orders' powers.

Use the [Round 11 smooth controls](../../PO_REVIEW_11/R2) at 10 GHz. Nominal is the combined field on 1,019 intervals. Compare electric on the same nodes and independent magnetic on 1,320 nodes. [R2](../R2) adds a finer magnetic sweep. Depth is below the nominal peak across the three elevations for that polarization and quantity. Errors subtract nominal. A miss requires an absolute difference strictly above 3 dB before rounding.

## Independent calculation of the far interactions

The [new integrator](project.cpp) projects before accumulating the far interactions. It never assembles a complete ring of physical edge matrices or takes an FFT of those matrices. The local bilinear map has coordinates u along the angular cell and v along the meridian. Put α = 2π × 6/96. Change the circumferential flux convention by multiplying the test row by i exp(iα/2) and the source column by its conjugate. Combining the two angular sides now gives the multiplier sin(α/2)(2u − 1) + i cos(α/2) on the u tangent. The two meridian multipliers are 1 − v and v on the v tangent. Their reference divergences are 2 sin(α/2), −1 and +1 respectively.

For a source j cells away, multiply the dot product of the transformed test and conjugated source by exp(ijα). Subtract the corresponding divergence product divided by k². Reflection sends the resulting weight to its conjugate. Keep twice its real part for rotations 1 to 47 and once for 0 and 48. The outgoing Green function remains complex. In this convention the projected matrix is complex symmetric. Reuse transposed blocks and equal axial separations on the uniform cylinder. The independent far implementation shares the geometry, close integration, right-hand sides and linear solver with the previous calculation. The check isolates far integration and angular assembly.

Q246, Q346, Q446 and Q546 indicate far, near and singular orders. Keep near and singular at 4 and 6 including the existing slender-cell rules. Keep drive and reciprocal receiving order 4. A dense matrix audit checks all entries of a compact taper and a short cylindrical control at four orders. The largest relative Frobenius difference from full assembly and Fourier reduction is below 3.9 × 10⁻¹⁵. On the actual hull the paired fields replay the archived [Q246 and Q346](../../PO_REVIEW_12/R9) to within 1.0 × 10⁻¹² m.

## Results

|0° azimuth|+60° HH pair dBsm (Δ)|+60° VV pair dBsm (Δ)|VV phase error|Condition estimate|CPU seconds|
|---|---:|---:|---:|---:|---:|
|Smooth nominal|−45.144|−43.815| | | |
|Depth / smooth range dB|53.892 / 0.037|55.005 / 0.016| | | |
|Q246|−45.863 (−0.718)|−46.370 (−2.555)|+22.543°|185,937|10.69|
|Q346|−52.532 (−7.388)|−42.138 (+1.677)|+173.048°|2,445,700|32.98|
|Q446|−52.395 (−7.251)|−41.886 (+1.928)|+171.094°|2,478,182|86.23|
|Q546|−52.398 (−7.253)|−41.878 (+1.937)|+171.094°|2,479,598|213.93|

The maximum pair changes fall from 6.669 dB and 150.505° to 0.2515 dB and 2.118°, then 0.00829 dB and 0.0473°. Peak memory stays within 1 MiB of 668 MiB. The last step costs 127.70 CPU seconds, gains and loses zero passes and increases absolute pair level discrepancy on 360 samples. Q246 has zero misses. The other three each miss 72/432, all in the 50–60 dB group with 144 samples. These are 72 repetitions of the same HH response. In VV an error under 2 dB coexists with nearly reversed phase.

## What that pair does to the total

Hold all other complex contributions at the saved full Q346 value and change only ±6. This diagnostic equals the corresponding complete solve only for Q346. At 0°/+60° HH, smooth nominal is −47.018 dBsm, 64.667 dB down with 0.146 dB smooth spread. The four reconstructions give −46.679 (+0.338), −42.220 (+4.798), −42.191 (+4.827) and −42.189 (+4.829) dBsm. The first passes all 432 samples. The other three lose 72 passes, all 72 in the 60–70 dB group. No other depth group misses. The actual full Q246 hull is −47.872 dBsm, as [Round 12](../../PO_REVIEW_12/R9) reported.

The far integration step is becoming small on this mesh. Increasing its order does not remove the disagreement with the smooth controls. The wall discretization, integral formulation, close terms and incident integration are still shared. Neither the largest condition estimate nor the last integration step supplies a physical error bound.
