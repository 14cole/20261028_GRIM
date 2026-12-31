# R5 · Enforce zero electric field inside the bare conductor

**Adding interior electric equations reduces the largest 28 kHz step from 14.670 to 0.0105 dB and eliminates the 3 dB misses on both frequency cuts, but leaves up to 19.86° of total phase error.**

[10 GHz total](total0.png) · [Offset total](total1.png) · [10 GHz orders ±6](pair0.png) · [Offset orders ±6](pair1.png)

Run `bash PO_REVIEW_14/R5/run.sh` from the review checkout. Use `python -B PO_REVIEW_14/R5/check.py` for saved fields. Codex built the quadrilateral electric solver, interior test and timing comparisons outside GRIM. The smooth combined and electric references come from GHOST. No application code changed.

## Fixed test

Use the bare 96 × 8 inch PEC ogive drawing at 10 and 10.000028 GHz from [Round 13 R9](../../PO_REVIEW_13/R9). Remove all fins and close their footprints. Fix 871 meridian intervals and 96 angular cells, 83,616 panels, 167,136 fluxes. Keep the Q346 orders 3, 4 and 6 for far, near and singular integrations and order 4 for incident and receiving waves. There is no angular truncation. Use the complex amplitudes from all 96 sectors, including both signs of every angular pair.

Azimuth is 0° through 355° by 5° from +x toward +y. The nose is along +z. Elevation is −60°, 0° and +60° above the waterline, VV and HH. A 15° turn spans four sectors, so three azimuths determine the sampled polygonal response. The 432 samples include repetitions of six smooth responses. Subtract the 1,019-interval smooth combined result. The smooth reference spread includes the electric equation on the same intervals. This is numerical agreement, with no measured uncertainty bound and a slight physical difference between the round and faceted walls. Use the peak over elevations at each polarization and frequency for depth. Count absolute errors strictly over 3 dB. The ±6 contribution and the complex sum of all orders have separate comparisons.

## Why test the interior

On a closed perfect conductor the total electric field should vanish inside. A large interior field can accompany a very small residual of a discretized surface equation. This gives a check which uses neither GHOST nor the desired exterior answer.

Use 24 sampling rings. Put eight at 59% of the local radius and sixteen at 78%, with different axial offsets. Each has one point on every sector bisector. Reserve a further 31 rings at 47% radius and different axial stations. They enter the assessment only. The [point definitions and solver](test.py) use the same rule at both frequencies. The [kernel](inside.cpp) integrates the interior field with the same bilinear current mapping and a separate five-point product Gauss rule. It includes the gradient times the basis divergence. A second calculation with the dyadic Green function and seven points on six rings agrees within 4.74 × 10⁻¹² in relative matrix norm.

For each angular order write the original Galerkin system as Zx = b and the internal equations as Ax = g. Let D contain the physical lengths of the tested basis integrals, using the mean local width for a circumferential flux and mean meridian length on the two adjacent panels for an axial flux. The added equations are soft constraints.

```
minimize  ‖D⁻¹(Zx − b)‖² + λ² ‖Ax − g‖²
x₀ = Z⁻¹b       Y = AZ⁻¹D       x = x₀ + Z⁻¹Dy
```

Reuse the LU factors. Solve the smaller least squares problem for y through the singular values s of Y, using the factors s/(s² + 1/λ²). An independent tall QR solve for order 6 at weight 1 agrees within 8.77 × 10⁻¹⁴ in relative current norm at both frequencies. The unconstrained fields reproduce the previous per-order amplitudes within 1.0 × 10⁻¹⁴ m. The largest singular value of Y occurs at order 6 and grows from 5,169 to 34,321 at the offset.

## What changed

At azimuth 0°, weight 1 on 24 rings gives the following complete levels. Depth, spread and both errors are in dB. Positive errors mean higher return than the smooth control.

|MHz|Elevation and polarization|Control dBsm|Depth|Spread|Q346 dBsm (error)|Constrained dBsm (error)|
|---:|---|---:|---:|---:|---:|---:|
|10000|+60° VV|−32.673|50.314|0.026|−33.520 (−0.847)|−33.680 (−1.007)|
|10000|+60° HH|−47.018|64.667|0.123|−42.220 (+4.798)|−47.101 (−0.083)|
|10000.028|+60° VV|−32.707|50.347|0.059|−18.850 (+13.857)|−33.680 (−0.973)|
|10000.028|+60° HH|−47.014|64.663|0.122|−32.999 (+14.015)|−47.101 (−0.088)|

On the 31 unused rings the +60° VV interior RMS per Cartesian component at 0° azimuth falls from 1.017 to 0.00238 at the center and from 6.734 to 0.00238 at the offset, for a unit incident electric vector. At the offset the scaled surface residual grows from numerical zero to 0.000381 RMS. The two changes together show that the surface equations admitted a solution with a large nonphysical interior field.

|Depth below smooth peak|Samples per frequency|Q346 misses, center / offset|Weight 1 misses, center / offset|
|---|---:|---:|---:|
|Under 10 dB|144|0 / 0|0 / 0|
|40 to under 50 dB|144|0 / 72|0 / 0|
|50 to under 60 dB|72|0 / 72|0 / 0|
|60 to under 70 dB|72|72 / 72|0 / 0|
|All|432|72 / 216|0 / 0|

The gain is one distinct channel at the center and three at the offset. At 10 GHz 216 samples move farther from the reference in absolute dB, including +60° VV. At the offset 144 do. The very weak +60° HH phase error remains +19.858° at the center. Weight 0.1, weight 10 and just the eight rings at weight 1 also have zero 3 dB misses, with maximum total discrepancies of 1.760, 1.956 and 2.630 dB over both frequencies. This sensitivity rules out a 0.5 dB reference claim. The 28 kHz offset was chosen for stress in the previous round. These counts do not measure prevalence over frequency.

[All levels](levels.csv.gz) · [0° cuts](cuts.csv) · [By depth](depth.csv) · [Summary](counts.csv) · [Every step](steps.csv.gz) · [Largest steps](sensitivity.csv) · [Interior and surface residuals](internal.csv)

## Cost and scope

[Single-run timing](single.csv) uses fresh processes and identical saved 10 GHz matrix blocks. Assembly took 196.96 CPU seconds, 1,310 MiB peak and 2.376 GB temporary disk. The original field solve took 23.42 CPU seconds and 207.56 MiB. The 24-ring weight 1 solve took 28.17 CPU seconds and 317.12 MiB. That adds 4.75 CPU seconds and 109.56 MiB in the solve stage. The peak for the whole run is still set by assembly. Elapsed solve times under shared load were 40.46 and 67.37 seconds. [All diagnostic costs](timing.csv) include the unused rings, weight trials and independent checks.

This remedy applies to the external closed-conductor calculation. It leaves the tab untouched. A smooth comparison on the bare hull cannot establish a gain on a finned one.
