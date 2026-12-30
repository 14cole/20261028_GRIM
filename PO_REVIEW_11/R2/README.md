# R2 · Switch the field equation on identical smooth meshes

**At 10 GHz switching the smooth reference from combined-field to electric-field changed the largest phase discrepancy on the 527-interval shell from 50.711° to 50.608°, so the choice of reference equation alone cannot explain the discrepancy.**

[9.95 GHz](azimuth_9.95.png) · [10 GHz](azimuth_10.png) · [10.05 GHz](azimuth_10.05.png) · [Frequency](frequency.png) · [Angular orders](modes.png) · [Polygonal shell](shell.png)

Run `bash PO_REVIEW_11/R2/run.sh` in this review checkout. To verify saved fields, tables and modal sums offline, run `python -B PO_REVIEW_11/R2/check.py`. Codex built the controls and reuse checks outside GRIM. Both smooth formulations use the GHOST body-of-revolution solver at [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e). They share its basis, assembly and radiation calculation. Codex also built the [separate quadrilateral shell solver](../../PO_REVIEW_9/R1/AUDIT.md) outside GRIM. The comparisons measure numerical sensitivity without an absolute error bound or physical measurements.

## Test

Start from the [Round 9 smooth profile](../../PO_REVIEW_9/R3/smooth.py) of the 96 × 8 inch perfectly conducting hull. Remove the fins. Its radius increases from 67.73 to 101.60 mm over 254 mm, then stays constant to station 1,828.8 mm. A 609.6 mm tangent ogive ends on +z at station 2,438.4 mm. The aft disk center is the phase origin. The angular coordinate is continuous, while line segments approximate the meridian. The density setting p gives the requested intervals per wavelength before meshing and grading.

Compare the combined-field integral equation (CFIE, electric weight 0.5) with the pure electric-field integral equation (EFIE). The review calls the explicit diagnostic formulation in GHOST's lower-level `solve_bor` function. The [mesh check](same_nodes.py) observes the inputs that the original CFIE dispatch passes to that function. The [archived coordinates](cfie_nodes.npz) agree exactly with each corresponding diagnostic mesh. The two equations use the same points at each frequency and density. Changing frequency remeshes the prescribed shape.

The [10 GHz reference](../../PO_REVIEW_9/R5) uses p = 12. Fresh direct CFIE runs reproduce the archived dispatch fields within 6.3 × 10⁻¹⁶ m at p = 8 and exactly at p = 12. The 9.95 and 10.05 GHz references use p = 10 with p = 8 checks. The two CFIE levels on each cut define its reported spread. All spreads are under 0.5 dB. A signed formulation difference subtracts CFIE on the same mesh. An error against nominal subtracts the finer CFIE result. Phases are principal arguments of complex ratios. No frequency unwrapping is assumed.

Azimuth runs from +x toward +y at 0° through 355° by 5°. Elevations are −60°, 0° and +60° from the waterline, VV and HH. Rotational symmetry leaves six distinct responses per frequency. The 72 repeated azimuths on each cut have zero depth below their own cut maximum. For useful depth groups also report depth below the peak across elevations for that frequency and polarization. Levels are 10 log₁₀(4π |F|²) dBsm for F in meters. Misses use absolute differences strictly over 3 dB before rounding.

[Every sample and phase](levels.csv) · [Summary](summary.csv) · [Each cut](cuts.csv) · [Depth](depth.csv) · [Refinement](refinement.csv) · [Solver diagnostics](timing.csv) · [Modes](modes.csv)

## Signed levels and frequency checks

At each frequency the weakest return is +60° HH. These examples use 0° azimuth and apply to its 71 repeats. Parentheses subtract CFIE at the same density in dB and degrees. Depth is measured from the finer CFIE level. The range is the CFIE difference across densities.

|GHz|Depth / range dB|CFIE p = 8, dBsm|EFIE p = 8, dBsm (Δ)|Finer CFIE, dBsm|Finer EFIE, dBsm (Δ)|
|---|---:|---:|---:|---:|---:|
|9.95|68.183 / 0.004|−50.561|−51.217 (−0.656, −3.281°)|−50.557|−50.769 (−0.212, −0.483°)|
|10|64.667 / 0.004|−47.022|−45.829 (+1.193, +5.223°)|−47.018|−47.141 (−0.123, −0.103°)|
|10.05|65.228 / 0.003|−47.561|−47.815 (−0.254, +4.889°)|−47.565|−47.630 (−0.066, +1.214°)|

On the finer grids, five of six maximum formulation changes in level or phase occurred at +60° HH. The exception is level at 10.05 GHz, where −60° VV, 51.017 dB down, gives −33.355 dBsm CFIE and −33.262 EFIE (+0.093 dB, −0.436°) with a CFIE spread of 0.004 dB.

No EFIE field misses 3 dB against either CFIE control at the same frequency. For each EFIE density group that is 0/432, 0/360, 0/288 and 0/216 at depths of 0–10, 40–50, 50–60 and 60–70 dB, respectively. The finer EFIE improves the absolute difference to nominal on every sample. It gains and loses zero 3 dB passes and gains 144 within 0.5 dB, all in the deepest band.

On the finer CFIE grids the −60° VV level changes from −22.874 to −25.527 to −33.355 dBsm with phases −92.271°, −54.872° and −112.926°. Those large changes between frequencies coexist with maximum changes under mesh refinement of 0.029 dB and 0.457° across all channels. A large frequency derivative by itself cannot distinguish numerical drift from a physical interference pattern. These three samples do not resolve the path of the phase between frequencies.

## Resolution and resources

|GHz|p|Intervals|Maximum formulation change, dB / degrees|CFIE CPU s / peak MiB|EFIE CPU s / peak MiB|
|---|---:|---:|---:|---:|---:|
|9.95|8|679|0.656 / 3.281|70.49 / 1,186|24.45 / 793|
|9.95|10|847|0.212 / 0.483|92.92 / 1,172|40.19 / 795|
|10|8|683|1.193 / 5.223|74.38 / 1,154|25.65 / 798|
|10|12|1,019|0.123 / 0.103|139.10 / 564|47.67 / 547|
|10.05|8|686|0.254 / 4.889|67.81 / 1,260|25.15 / 801|
|10.05|10|854|0.093 / 1.214|91.88 / 1,121|38.66 / 801|

These are one-worker timings on a shared Linux host. The central CFIE column uses the original Round 9 controls. Additional direct repeats and full timings appear in [timing.csv](timing.csv). The endpoints use one solve per setting. Resource use includes automatic assembly and memory planning, which can vary with mesh size. Across three frequencies the extra EFIE resolution costs 51.27 CPU seconds for effectively the same peak of 801 MiB. For CFIE the corresponding increase is 111.23 CPU seconds. Its peak falls from 1,260 to 1,172 MiB in these runs. EFIE is faster but more sensitive to refinement. Keep CFIE as the smooth control.

## Condition estimates and angular contributions

The GHOST progress callback exposes each complex contribution just after it enters the sum. The [diagnostic](control.py) reads that contribution without altering the solver. Order zero appears once. Each positive index combines ±m. Every sweep reached |m| = 33, including the two quiet tail orders. Both the azimuth-independent sum and a second sum over the EFIE minus CFIE increments are checked. The [mode file](modes.csv) pairs p = 8 and 12 at 10 GHz and the finer density at the neighboring frequencies. The column `excluding_m_mm` measures the absolute discrepancy of the sum of the remaining orders. It is a cancellation diagnostic.

On the p = 8 grid, the worst EFIE condition estimates were 1.58 × 10⁸, 3.35 × 10⁸ and 3.52 × 10⁹ at 9.95, 10 and 10.05 GHz. All occurred at |m| = 14. At |m| = 9 the estimates were between 6.45 × 10⁶ and 6.86 × 10⁶. The worst-conditioned case has the smallest maximum p = 8 level shift of the three frequencies. Conditioning alone cannot identify the offending scattered order.

At 10 GHz, p = 8, |m| = 8 contributes the largest absolute complex discrepancy at each oblique response. At +60° HH its magnitude is 0.260 mm, versus 0.078 mm at |m| = 9. The discrepancy summed over all orders is 0.222 mm and would be 0.277 mm without ±9. Thus ±9 partly cancels the difference on this particular smooth mesh. This ranking is specific to the difference between formulations.

At 10 GHz on the finer mesh, ±9 contributes only 0.0062 mm to the discrepancy at +60° HH. On the finer meshes at 9.95 and 10.05 GHz, ±9 contributes the largest difference on both oblique HH cuts, 0.0126–0.0295 mm. Neither the size nor the rank of a single order on one grid explains the shell discrepancy by itself.

## Does comparing like equations resolve the 10 GHz phase problem?

Recheck the [Round 9 shell](../../PO_REVIEW_9/R5/axial) with 96 angular cells and either 527 or 789 meridian intervals. Base and high use graded integration starting at Gauss orders 2/4/6 and 3/5/8. Both shell calculations solve the electric-field equation. This comparison holds the shell field fixed and changes only the smooth comparison at 1,019 intervals.

|Shell|Max absolute dB vs smooth CFIE / EFIE|Max absolute phase vs smooth CFIE / EFIE|Over 3 dB vs CFIE / EFIE|
|---|---:|---:|---:|
|527 base|1.890 / 2.013|50.711° / 50.608°|0 / 0|
|527 high|5.619 / 5.496|35.667° / 35.770°|72 / 72|
|789 base|0.765 / 0.642|2.078° / 1.996°|0 / 0|
|789 high|0.684 / 0.663|8.865° / 8.967°|0 / 0|

At 0°/+60° HH the 527 base shell gives −45.127 dBsm, +2.013 dB and −50.608° relative to smooth EFIE. Raising integration order on that same shell gives −52.636 dBsm, −5.496 dB and +35.770°. All 72 misses occur at this one repeated look, 64.667 dB below the HH maximum. The smooth reference switch gains and loses zero passes. See [levels](shell.csv) and [depth counts](shell_depth.csv).

The discrepancy persists when both solvers use EFIE. Refinement and integration still matter. These data cannot separate polygonal geometry, basis choice, quadrature and conditioning, establish an interior resonance, or certify a finned reference.
