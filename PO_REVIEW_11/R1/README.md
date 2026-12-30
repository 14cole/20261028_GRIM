# R1 · A magnetic-field check of the 10 GHz bare hull

**A new magnetic-field calculation on the smooth bare hull agreed with GHOST's combined-field result within 0.023 dB and 0.361° at 10 GHz after refining the corners.**

[Every azimuth and signed difference](levels.csv.gz) · [Distinct levels](unique.csv) · [Depth](depth.csv) · [Counts](summary.csv) · [Timing and memory](timing.csv) · [Paired gains and losses](comparison.csv) · [Angular truncation](caps.csv)

Run `bash PO_REVIEW_11/R1/run.sh` in the review checkout. This builds the [ring integrator](rings.cpp), solves [the magnetic equation](magnetic.py) and compares the archived [10 GHz](../../PO_REVIEW_9/R5) and [3 and 5 GHz](../../PO_REVIEW_9/R3) smooth controls. For saved data use `python -B PO_REVIEW_11/R1/check.py`. Codex built this solver, sphere calculation and comparison scripts outside GRIM. No GRIM or GHOST code is imported in these runs. GHOST at [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) produced the earlier control fields. This is an independent numerical check. It cannot bound common physical error and includes no measurements.

## Independent calculation

Use the exterior magnetic-field integral equation (MFIE) on a closed perfect conductor. With exp(+iωt), let G = exp(−ikR)/(4πR), n be the outward normal, and d the unit vector toward the observer. Normalize free-space impedance to one. For a unit incident electric vector e the equations are

```
J/2 − n × PV ∫ ∇G × J′ dS′ = n × (−d × e) exp(ik d·x)
F = −ik/(4π) ∫ (e·J) exp(ik d·x) dS
level = 10 log10(4π |F|²) dBsm.
```

PV denotes the principal value. Expand the two tangential current components in azimuthal Fourier modes. At each meridian Gauss node collocate this equation for both components. The diagonal includes the exterior half jump. The matrix uses the three angular moments with weights 1, 1 − cos φ and sin φ. Computing the latter two directly or by recurrence avoids subtracting nearly identical singular terms. Integrate close rings in angular intervals that grow with separation. Use 54 midpoint samples on the folded half-circle for distant rings. Split a self panel on the target node, map each half by a cubic and interpolate the unknown from the panel's Gauss nodes. Refine neighboring panels according to separation. On the two co-polarized channels the negative mode gives the same contribution as the positive mode by reflection in the look plane. Sum the complex contributions before computing level. The aft plane is the phase origin.

The [analytic sphere checks](metrics.py) use the PEC spherical Bessel and outgoing Hankel series through orders 55 and 80 with a two-way translation factor for a center at z = 83 mm. At 10 GHz, radii 46 and 101.6 mm test the receiving sign, polarization, area, magnitude and phase. At 0°/+60° HH the larger sphere gives −14.95596184 dBsm analytically and −14.95596195 dBsm with 176 meridian nodes, about −0.00000011 dB, 0 dB down. Over both spheres the 66 and 108 node runs agree within 0.000090 dB and 0.000282°. At 104 and 176 nodes this falls below 0.000002 dB and 0.000016°. No sample misses 3 dB. The two series truncations agree to numerical precision.

[46 mm sphere](small_ball.png) · [101.6 mm sphere](large_ball.png) · [Initial hull meshes](spacing.png) · [Corner refinement](corners.png) · [Final checks](last.png) · [3 GHz](three.png) · [5 GHz](five.png)

## Geometry and resolution

The bare hull retains the 96 × 8 inch body from drawing A. An aft disk of radius 67.7333 mm meets the 254 mm taper. The cylinder of radius 101.6 mm runs to z = 1,828.8 mm. The 609.6 mm tangent ogive follows a circular arc to the nose on +z. This implementation uses the exact arc at quadrature points. GHOST's control uses a segmented generatrix. Azimuth is 0° through 355° in 5° steps from +x toward +y. Elevation is −60°, 0° or +60° up from the waterline, VV and HH. The smooth body has exactly six distinct responses per frequency. Each occurs 72 times in the tables. Each azimuth cut is flat, so the depth groups use the highest of the three elevations at the same polarization and frequency.

The signed differences subtract the finer smooth GHOST combined-field integral equation (CFIE) result. At 10 GHz its two controls have 683 and 1,019 intervals and 33 as the recorded mode count. Their largest discrepancies are 0.029 dB and 0.335°. Below, g counts successive halvings at the first and last panels touching the aft rim and taper shoulder, and at the tip. The tangent join at the front of the cylinder is smooth. The medium and rim runs keep the same parent panels and eight nodes per panel. Coarse uses six nodes per panel. The fine run also shortens the parent panels. Each system has two unknowns per node per Fourier order. The standard calculation includes 0 through ±36. The audit increases the cap to 38, incident and receiving angular samples from 160 to 192, meridian corrections from 15 to 20 points, near angular order from 11 to 15 and distant half-circle samples from 54 to 72.

|Run|Nodes / g|Max panel length, mm|Max absolute dB / degrees|CPU s / peak MiB|
|---|---:|---:|---:|---:|
|Coarse|726 / 3|23.88|3.674 / 15.819|13.63 / 1,352|
|Medium|1,000 / 4|24.23|1.372 / 6.906|28.08 / 2,496|
|Fine|1,208 / 5|20.19|0.692 / 3.686|45.57 / 3,603|
|Rim 8|1,160 / 8|24.23|0.171 / 1.043|42.08 / 3,329|
|Rim 12|1,320 / 12|24.23|0.023 / 0.360|59.93 / 4,284|
|Audit|1,320 / 12|24.23|0.025 / 0.360|69.79 / 4,512|
|Rim 16|1,480 / 16|24.23|0.023 / 0.296|81.07 / 5,429|

## Levels and cost

The table gives dBsm at 0° azimuth and the signed difference from the finer CFIE control. Depth and range are in dB. Phase subtracts the control in the complex ratio.

|Elevation, polarization|CFIE|Depth / range|Rim 12 (Δ dB)|Rim 16 (Δ dB)|Rim 12 / 16 phase error|
|---|---:|---:|---:|---:|---:|
|−60° VV|−25.527|43.168 / 0.029|−25.533 (−0.006)|−25.509 (+0.018)|−0.166° / −0.182°|
|−60° HH|−25.727|43.376 / 0.001|−25.729 (−0.002)|−25.726 (+0.001)|+0.175° / +0.046°|
|0° VV|+17.641|0 / <0.001|+17.641 (+0.00008)|+17.641 (+0.00008)|+0.0007° / +0.0002°|
|0° HH|+17.650|0 / <0.001|+17.650 (+0.00005)|+17.650 (+0.00004)|+0.0001° / +0.0001°|
|+60° VV|−32.673|50.314 / 0.008|−32.660 (+0.013)|−32.650 (+0.023)|−0.360° / −0.296°|
|+60° HH|−47.018|64.667 / 0.004|−46.995 (+0.023)|−47.008 (+0.009)|−0.214° / −0.117°|

The only 3 dB misses at 10 GHz were coarse −60° VV, −29.201 dBsm (−3.674), 72/144 samples at 40 to under 50 dB down. There were zero misses among 144 samples below 10 dB depth, 72 from 50 to under 60 and 72 from 60 to under 70. Fine gained those 72 passes at an additional 31.94 CPU seconds and 2,251 MiB. Rim 12 gained no additional 3 dB passes over medium. It eliminated all 144 differences over 0.5 dB at an extra 31.85 CPU seconds and 1,789 MiB. The smooth 1,019-interval GHOST control took 139.10 CPU seconds and 564 MiB on an earlier run. These single-worker timings depend on host load.

The audit changed levels by at most 0.0021 dB and phase by 0.025° from rim 12. At rim 16 they moved up to 0.0244 dB and 0.130°. Absolute level error against the nominal control rose on 216 samples with this last refinement. The 1-norm condition estimate reached 723,102 with a maximum relative solve residual under 2 × 10⁻¹⁵. Truncating the rim 12 result to ±32 moved levels by less than 0.000001 dB. This cross-check supports the smooth reference at these angles. The angular convergence and sphere tests alone cannot settle the response at the rim.

## Check at lower frequencies

Repeat g = 4 and 12 with the same parent-panel prescription and modes through ±24. The GHOST controls use 8, 12 and 16 intervals per wavelength with 16 nominal. Their level spreads reach 0.034 and 0.033 dB at 3 and 5 GHz. At 3 GHz, 432 → 752 nodes cut the maximum absolute error from 0.738 to 0.020 dB and phase discrepancy from 3.083° to 0.177°. At 5 GHz, 592 → 912 nodes cut them from 1.066 to 0.033 dB and 8.758° to 0.228°. For example, 5 GHz at 0°/+60° HH gives −35.532 dBsm on the finer CFIE control, 50.349 dB down, against −34.465 (+1.066) before refinement and −35.499 (+0.033) afterward. Costs rose by 8.92 and 11.45 CPU seconds and 656 and 824 MiB. No sample crossed 3 dB. At 5 GHz the absolute level discrepancy increased on 144 samples.

The magnetic calculation is useful as an independent check of this bare PEC shape. It carries no fins or coating and cannot establish the accuracy of a finned vehicle.
