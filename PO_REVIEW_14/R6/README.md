# R6 · Interior constraints on a different bare hull

**On the conical hull the extra interior equations gain no 3 dB passes and can increase the exterior phase error to 20.65°.**

[Complete return and GHOST](reference.png) · [Q246 total](total_Q246.png) · [Q346 total](total_Q346.png) · [Q246 orders ±6](pair_Q246.png) · [Q346 orders ±6](pair_Q346.png)

Run `bash PO_REVIEW_14/R6/run.sh` from the review checkout. Check saved fields with `python -B PO_REVIEW_14/R6/check.py`. Codex built the closed polygonal electric solvers, interior test and smooth magnetic controls outside GRIM. The companion tab calculation uses the existing GHOST option. There are no measured error bounds.

## Transfer test

Use the [R3 cone](../R3) at 10 GHz without fins. It holds the 96 × 8 inch PEC hull dimensions, disk, aft taper and cylinder fixed, replacing the last 24 inches of tangent ogive with a straight cone. The aft end is the phase origin and the nose is on +z. The prescribed azimuths are 0° to 355° by 5° from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. The 432 samples include symmetry repetitions. There are six distinct smooth channels.

Keep the [R5 trial](../R5) unchanged, with 24 rings and weight 1 as the primary comparison. Use the same radial fractions of the new profile, the same z coordinates, and the same 31 unused rings. Also report the weight and ring variations. Q246 matches the finned R3 reference integration. Q346 matches the previous ogive experiment, so the change of shape can be examined separately from integration. Both have 871 × 96 cells, 167,136 currents and a complete sum of angular orders. Compare the Q246 baseline with the bare term of the independently executed full R3 solve. Q346 uses a separate 18-azimuth drive and solve on the same blocks as a numerical replay. Only the fitted calculations use the additional interior field equations.

For a smooth comparison the [independent magnetic solver](../../PO_REVIEW_11/R1) integrates circular rings on the exact piecewise straight meridian. Use eight Gauss nodes per meridian panel with successive halvings at the rim, both joins and tip. Use 12 halvings as the nominal and eight as the companion. Both retain 0 through ±34. The spread column uses these two calculations. The [GHOST tab check](../R4) is the bare complex term captured separately on drawings A and B. Use A in the plot. The two runs agree within 1.1 × 10⁻⁹ m. This term is distinct from the GHOST option's complete finned result.

A positive difference means a higher return than the nominal smooth magnetic calculation. Depth is below its peak over elevations for that polarization and quantity. A miss requires an absolute discrepancy over 3 dB before rounding. For each rule, gains and losses use its own unconstrained baseline. The ±6 contribution has a separate reference and depth.

[All samples](levels.csv.gz) · [0° cuts](cuts.csv) · [Counts](counts.csv) · [By depth](depth.csv) · [Internal fields](internal.csv) · [Electric timings](timing.csv) · [Smooth checks](smooth.csv)

## Outcome on the cone

At 0° azimuth and +60° elevation, smooth magnetic gives −31.661 dBsm VV and −46.311 HH. The depths below peak are 48.970 and 63.633 dB. The smooth grid differences are 0.034 and 0.005 dB. The following entries are dBsm with signed errors in dB.

|Method|VV|HH|Largest absolute total phase error across all looks|
|---|---:|---:|---:|
|Bare GHOST|−31.694 (−0.033)|−46.316 (−0.005)|0.25°|
|Q246|−32.226 (−0.566)|−47.334 (−1.024)|4.70°|
|Q246 plus interior equations|−32.833 (−1.172)|−47.838 (−1.528)|16.98°|
|Q346|−32.173 (−0.512)|−47.517 (−1.206)|4.56°|
|Q346 plus interior equations|−32.731 (−1.070)|−46.968 (−0.657)|20.65°|

No method or variant has a 3 dB miss on the 432 totals. That includes 144 under 10 dB down, 216 at 40–50 and 72 at 60–70. The separate ±6 comparison also has zero misses. For Q246, adding the primary constraints increases absolute level error on 360 samples. For Q346 it increases error on 288. Reducing weight to 0.1 brings every sampled total within 0.433 dB for both rules, yet the worst phase errors still exceed 13°. Choosing a weight from this cone result would require another held-back calculation.

At 0°/+60° VV the RMS per component on the 31 unused rings falls from 0.04189 to 0.00310 on Q246, and from 0.04215 to 0.00241 on Q346. The maximum singular value of the R5 interior sensitivity matrix at order 6 is 44.2 and 42.6, respectively. For Q346 it was 5,169 on the ogive and 34,321 just 28 kHz higher. The cone's largest value over all orders is 328 on Q246 and 293 on Q346. Reducing the interior residual does not guarantee improved exterior agreement. These results give no validated cutoff for deciding when to intervene.

## Checks and cost

The two smooth magnetic grids use 1,288 and 1,512 nodes. They differ by at most 0.0443 dB, and the last angular pair changes the complete level by less than 0.0000000271 dB. They take 56.18 and 88.36 CPU seconds at 3,882 and 5,384 MiB peak. The tab's bare GHOST result agrees with the finer grid within 0.0333 dB and 0.247°. The magnetic and electric calculations use different smooth and faceted surfaces, and the spread between numerical controls is not an absolute error bound.

The two unconstrained replays agree with their separate calculations within 2.23 × 10⁻¹⁵ m. The six-ring dyadic check agrees with the primary interior kernel within 3.10 × 10⁻¹¹ in relative norm. The direct order-6 tall QR comparison agrees within 1.38 × 10⁻¹⁴ in relative current norm.

[Individual timings](single.csv) reuse the same blocks for each pair. Q246 assembly took 54.75 CPU seconds. The field solve took 22.75 CPU seconds unconstrained and 24.96 with 24 rings. Q346 assembly took 181.25 CPU seconds. The corresponding solves took 24.09 and 24.34. Both trials raised solve memory from about 213 to 325 MiB with assembly still setting the electric peak at 1,313 MiB. Each single-worker process measured one solve under shared load. The timing differences are small compared with run-to-run variation. Each block file took 2.376 GB of temporary space. The full diagnostic timings include testing the 31 unused rings and all weights.
