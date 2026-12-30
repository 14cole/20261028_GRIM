# R2 · Is the smooth sixth angular order unstable near 10 GHz?

**Across 11 frequencies near 10 GHz the three smooth ±6 calculations agree within 0.056 dB, and the largest change between samples 0.25 MHz apart is 0.026 dB.**

[Level changes](change_dB.png) · [Phase changes](change_deg.png) · [Signed differences](delta_dB.png) · [Condition and residual](condition.png) · [Each azimuth](levels.csv.gz) · [Distinct channels](cuts.csv)

From the review checkout run `bash PO_REVIEW_13/R2/run.sh`. Use `python -B PO_REVIEW_13/R2/check.py` to check the published data offline. Codex built the magnetic solver, the one-pair driver and these tests outside GRIM. The combined and electric calculations use the [pinned GHOST operators](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e/tools/GHOST). All comparisons are numerical. The spreads test sensitivity to discretization and formulation. Actual measurement error is unknown.

## What is being measured

The bare 96 × 8 inch PEC hull of drawing A has a disk, a 10 inch aft taper, a cylinder and a 24 inch tangent ogive. The nose points along +z. Azimuth runs from +x toward +y in 5° steps from 0° through 355°. Elevation from the waterline is −60°, 0° or +60°, VV and HH. All fields use the aft plane as phase origin. For a surface of revolution each co-polarized response is invariant in azimuth. The six distinct values per frequency are repeated over 72 azimuths to match the full vehicle reports. Markers on the plots are staggered so coincident curves remain visible.

Both solvers compute backscatter at azimuth 0°. Reflection in the observation plane makes the two signed angular contributions equal in these co-polarized channels. We calculate their complex sum by doubling the +6 contribution. The reported **pair level** is 10 log₁₀(4π |F₊₆ + F₋₆|²) dBsm, where F is a complex field in meters. The complete return requires a coherent sum over all angular orders. A weak or changing pair can have a larger or smaller effect on that sum depending on its phase.

All 11 frequencies use the same nodes within each method. Nine run from 9,999 through 10,001 MHz at 0.25 MHz spacing. Two additional checks at 9,995 and 10,005 MHz extend the span. The three methods are as follows.

|Name|Meridian grid|Unknowns per order|Equation|
|---|---:|---:|---|
|C12|1,019 intervals|2,036 active|GHOST combined field, equal weights|
|E12|Same coordinates as C12|2,036 active|GHOST electric field|
|M16|185 graded panels, 1,480 nodes|2,960|Independent magnetic field|

[Combined and electric driver](ghost.py) · [Magnetic driver](modes.py) · [Prior magnetic validation](../../PO_REVIEW_11/R1) · [Replays](replay.csv) · [Per-frequency resources](timing.csv)

The first two use the exact stored points of the [Round 11 center grid](../../PO_REVIEW_11/R2). The driver forms one electric and one magnetic operator per frequency. It applies the PEC pole mask, solves the reduced systems, projects the far field and shifts the centered solutions to the aft plane. The two equations share operator assembly and a right-hand-side interface. M16 uses a separate angular integration, curved panels, eight meridian Gauss nodes per panel and 16 edge halvings. Its grid is fixed at the central frequency's 0.82 wavelength parent spacing. Neither driver sums the other orders to obtain the pair.

[Summary](summary.csv) · [By depth](depth.csv) · [By frequency](frequency.csv) · [By elevation and polarization](channels.csv) · [Changes from the center](shifts.csv) · [Mesh sensitivity](refinement.csv)

Signed errors subtract C12 for the pair. A miss means an absolute error over 3 dB before rounding. Phase uses the argument of a complex ratio. A step is measured from the previous frequency only for consecutive 0.25 MHz samples. Changes from the center use the same method at 10 GHz. Each azimuth cut has zero depth. The depth bins therefore measure below the highest of the three reference elevations at fixed frequency and polarization, separately for the pair and the complete return.

## Central frequency

At azimuth 0° and 10 GHz, parentheses give signed error from C12. The last column is the phase difference of M16 minus C12.

|Elevation, polarization|C12 dBsm|Depth dB|E12 dBsm (Δ dB)|M16 dBsm (Δ dB)|Range dB|M16 phase|
|---|---:|---:|---:|---:|---:|---:|
|−60° VV|−17.99664|29.187|−17.99691 (−0.00028)|−17.99553 (+0.00111)|0.00138|+0.003°|
|−60° HH|−18.38502|27.133|−18.38455 (+0.00047)|−18.38333 (+0.00169)|0.00169|+0.014°|
|0° VV|+11.18992|0|+11.18993 (+0.00001)|+11.18996 (+0.00004)|0.00004|+0.00014°|
|0° HH|+8.74786|0|+8.74786 (−0.000001)|+8.74785 (−0.00001)|0.00001|+0.00023°|
|+60° VV|−43.81468|55.005|−43.81030 (+0.00437)|−43.79989 (+0.01479)|0.01479|−0.400°|
|+60° HH|−45.14422|53.892|−45.14299 (+0.00123)|−45.12389 (+0.02034)|0.02034|−0.341°|

The paired result reproduces the stored order in the complete C12 and E12 calculations at 10 GHz within 7 × 10⁻¹² m, and the complete M16 calculations at 10 and 10.001 GHz within 3 × 10⁻¹⁵ m. This checks the normalization, pole handling and origin. It tests reproduction with the same underlying operators.

## How quickly the pair moves

At 0° azimuth and +60° HH the largest three-method spread occurs at 10,001 MHz. The numerical range is 0.05579 dB there and the phase range is 0.490°. Maximum phase spread across all channels and frequencies is 0.5712° rounded up.

|MHz|C12 dBsm|Depth dB|E12 dBsm (Δ dB)|M16 dBsm (Δ dB)|Range dB|
|---|---:|---:|---:|---:|---:|
|9,995|−45.14615|54.003|−45.14527 (+0.00088)|−45.12952 (+0.01663)|0.01663|
|9,999|−45.14470|53.915|−45.14184 (+0.00285)|−45.12636 (+0.01833)|0.01833|
|10,000|−45.14422|53.892|−45.14299 (+0.00123)|−45.12389 (+0.02034)|0.02034|
|10,001|−45.14371|53.869|−45.14454 (−0.00083)|−45.08875 (+0.05496)|0.05579|
|10,005|−45.14125|53.778|−45.13986 (+0.00139)|−45.13452 (+0.00674)|0.00674|

For the nine frequencies within 1 MHz of center, all six C12 and E12 levels stay within 0.02215 dB of their own center values. M16 stays within 0.03514 dB. Maximum adjacent changes are 0.00555 dB for both GHOST solutions and 0.02549 dB for M16. Across the wider set including 5 MHz offsets, the largest absolute level change from the center is 0.11159 dB. Each comparison to C12 has zero misses among 4,752 azimuth samples, including 1,584 each at depths 0–10, 20–30 and 50–60 dB. The samples represent 66 distinct frequency, elevation and polarization combinations.

## Conditioning and corner resolution

The estimates use the 1-norm of the matrix and the LAPACK inverse-norm estimate from its LU factorization. A relative residual divides the Frobenius norm of the six-column equation residual by the right-hand-side norm. The bases and scaling differ across methods. Compare estimated conditioning within a method. A small residual does not measure discretization error.

Within the nine closely spaced frequencies, M16's largest adjacent change is +0.02549 dB in +60° HH from 10,000.75 to 10,001 MHz. The largest absolute phase step is 0.03934° on that channel. The estimated M16 condition reaches 1.63 million at 9,999.75 MHz and 2.21 million at 10,001 MHz. Its residual stays below 1.6 × 10⁻¹⁵.

The following check uses [four complete magnetic calculations](../../PO_REVIEW_11/R6) at 10,001 MHz and extracts only ±6. Azimuth 0°, elevation +60°, HH. The M16 pair is repeated here to compare two refinements. The ten-point path also changes parent panel length and integration orders. Each timing here covers the complete run through ±32.

|Nodes, local order, halvings|Pair dBsm|Shift from M16 dB|Condition of 6|CPU seconds|Peak MiB|
|---|---:|---:|---:|---:|---:|
|1,320, 8, 12|−44.89306|+0.19570|974,212|52.96|3,857|
|1,480, 8, 16|−45.08875|0|2,208,948|72.74|4,892|
|1,660, 10, 16|−45.09736|−0.00861|3,153,579|101.40|6,063|
|1,640, 8, 20|−45.11835|−0.02960|5,492,056|95.83|5,985|

The M16 to M20 refinement moves this pair by more than the largest M16 frequency step. The small step therefore has numerical uncertainty comparable to its magnitude. Relative to M16 the eight-point path with twenty halvings costs an additional 23.09 CPU seconds and 1,092 MiB on the complete solution. Increasing the condition estimate here coincides with much smaller field changes than seen between 12 and 16 halvings.

## Complete-field sensitivity

[9.999 GHz](total_9999.00.png) · [10 GHz](total_10000.00.png) · [10.001 GHz](total_10001.00.png)

For this separate diagnostic use the complete [C8 solutions from Round 11](../../PO_REVIEW_11/R6) on a fixed 683-interval meridian. Subtract the original complex ±6 term and add each of the new pairs. The signed differences here subtract the original C8 **total**. Every other angular order remains exactly as in C8. The complete M12 calculation on 1,320 magnetic nodes gives a second reference for overall spread. The substitutions are sensitivity calculations only.

At 0° azimuth, +60° elevation and HH, inserting M16 gives the following values.

|GHz|C8 total dBsm|Depth dB|C8 and M12 range dB|M16 inserted dBsm|Shift dB / degrees|
|---|---:|---:|---:|---:|---:|
|9.999|−46.975|64.624|0.031|−46.997|−0.022 / +0.813°|
|10|−47.022|64.672|0.027|−47.044|−0.023 / +0.826°|
|10.001|−47.078|64.728|0.120|−47.141|−0.062 / +0.943°|

All six complete M12 channels are retained for each frequency. The +60° HH difference in phase at 10.001 GHz reaches +8.423° for full M12. [The earlier corner-refinement test](../../PO_REVIEW_11/R6) traced most of that discrepancy to ±4. The M16 substitution changes only ±6.

Across all three frequencies, the largest total changes from inserting C12, E12 and M16 are 0.01489, 0.01345 and 0.06247 dB respectively, rounded up. None gains or loses a 3 dB pass. Against C8 the independent full M12 and all three substitutions have zero misses among 432 samples under 10 dB down, 432 at 40–50 dB, 216 at 50–60 dB and 216 at 60–70 dB. These counts cover 18 distinct comparisons for each method. The small smooth changes do not reproduce a large jump, but the sampled frequencies alone cannot exclude a narrower feature between samples.

## Cost and limits

Computing all 11 pairs for C12 and E12 together took 349.07 CPU seconds, 579.08 elapsed and 429 MiB peak process memory. [Timing](timing.csv) repeats the shared cost on each GHOST row so the two rows should be counted once. The independent M16 check added 105.95 CPU seconds and 106.32 elapsed with peak memory of 1,173 MiB. Single-thread runs shared the machine with other jobs. E12 and M16 add information on formulation sensitivity without increasing the number of passes. The largest estimated conditions were 569,172 for C12, 3,050,638 for E12 and 2,208,948 for M16. Relative residuals stayed below 1.5 × 10⁻¹⁴.

The result concerns only the smooth bare hull. A sixth-order oscillation in a separate faceted discretization could reflect its geometry, current approximation or equation. These checks do not identify a physical resonance, certify any finned return or justify a change to GRIM.

## Pair levels and signed differences over azimuth

|Offset below 10 GHz|Center|Offset above 10 GHz|
|---|---|---|
|[5 MHz](pair_9995.00.png)|[10 GHz](pair_10000.00.png)|[5 MHz](pair_10005.00.png)|
|[1 MHz](pair_9999.00.png)||[1 MHz](pair_10001.00.png)|
|[0.75 MHz](pair_9999.25.png)||[0.75 MHz](pair_10000.75.png)|
|[0.50 MHz](pair_9999.50.png)||[0.50 MHz](pair_10000.50.png)|
|[0.25 MHz](pair_9999.75.png)||[0.25 MHz](pair_10000.25.png)|
