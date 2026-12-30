# R5 · Separate mesh checks on the 96 × 8 inch four-fin rocket

**At 5 GHz, 224 oblique samples passed the 0.5 dB numerical screen and PO missed 172 of them by over 3 dB, while at 10 GHz no oblique sample passed.**

[Every level and signed difference](levels.csv) · [Cuts and common directions](cuts.csv) · [Depth](depth.csv) · [Totals](totals.csv) · [Separate changes](sensitivity.csv) · [Solver cost and conditioning](timing.csv) · [Tab cost](tab.csv)

## What changed since Round 6

Codex built the full-wave comparison outside GRIM using the [R4 sector solver](../R4), GHOST round-surface operators and a triangular electric field integral equation (EFIE) for the fins and surrounding wall. Current flows through the actual root edges. The field on each circular interface couples the wall and round sections in both directions. [Round 6](../../PO_REVIEW_6/R5) compared this construction to independent whole-surface calculations on much smaller bodies. At full size there is no independent whole-surface solution or measurement. The ranges below estimate numerical sensitivity. They cannot bound a common bias or establish physical accuracy within 0.5 dB.

The [full-size geometry](../../PO_REVIEW_6/R7/long.py) stays fixed. A perfectly conducting 96 inch body on +z has a 10 inch aft taper from two-thirds radius, a 4 inch radius cylinder to station 72 inches and a 24 inch tangent ogive. Four swept fins at 12°, 102°, 192° and 282° replace 3.75° of skin apiece at stations 2 to 8 inches. Each tip spans 16.93 to 93.13 mm axially, extends 76.2 mm out from the middle root chord and is 5 mm thick. Azimuth runs from +x to +y, 0° to 355° by 5°, elevation −60°, 0° and +60° from the waterline, VV and HH. Each frequency has 432 samples. The four 90° sectors repeat the same coupled solution. Counts describe this grid, with no independence assumption.

I ran both estimator settings from [41aabfea](https://github.com/14cole/20261028_GRIM/tree/41aabfea436872bfef0e7a5c8cd0489cd7363c6a), automatic bounces, on the same 14,752-triangle closed STL at all three frequencies together. “Option” enables **Solve the round body with GHOST**. The external coupled calculation is separate. The estimator's round-body setting does not activate the coupled solver.

### Mesh and uncertainty

The [new driver](fixed.py) holds both artificial circular seams at z = 38.1 and 215.9 mm. They now stay 12.7 mm beyond both ends of the roots when the band mesh changes. In [Round 6 R7](../../PO_REVIEW_6/R7), the grid sequence changed both the spacing and the seam position. This test uses finer meshes and replaces the coarse-grid checks with separate changes around a common nominal solution. The larger number of eligible looks reflects this change of test as well as refinement.

| Band n | Circumferential intervals | Triangles | Current unknowns | Longest edge, mm | At 10 GHz, wavelengths |
|---:|---:|---:|---:|---:|---:|
| 4 | 64 | 3,136 | 4,768 | 21.639 | 0.722 |
| 5 | 80 | 4,896 | 7,424 | 16.365 | 0.546 |
| 6 | 96 | 6,864 | 10,392 | 14.532 | 0.485 |

The two round sections together have 367, 550 or 733 meridian intervals for parameters p = 8, 12 or 16. A label such as g5p12 denotes band 5 with 550 meridian intervals. The reversed grid 5 diagonals increase its longest edge to 24.334 mm. The angular limit is ±24 at 3 and 5 GHz and ±40 at 10 GHz.

**Nominal is g5p12.** Screen each look on the range from minimum to maximum of eight levels. The first six are nominal, g4p12, g6p12, g5p12 with reversed diagonals, g5p12 with eight fewer modes per side and g5p12 with finer triangle quadrature. The last check raises the rules for the triangle matrix and incident field. It leaves the shell coupling quadrature fixed. Complete the two-by-two band and meridian comparison with g4p8 and g5p8 at 3 and 5 GHz, or g4p16 and g5p16 at 10 GHz. The g4p8 fields come from the archived Round 6 double-density runs. An extended check also includes g4p8 at 10 GHz. None of these selections use the PO results.

Each row gives the level in dBsm as 10 log₁₀(4π |F|²), with F in meters. Differences subtract nominal. Depth uses the nominal azimuth peak at fixed frequency, elevation and polarization. Crosses in the plots mark a range greater than 0.5 dB. A miss exceeds 3 dB in magnitude on the unrounded result.

| GHz | Tab settings and sensitivity over azimuth |
|---:|---|
| 3 | [PO and option](tab_full_3.png) · [Band](band_full_3.png) · [Shell](shell_full_3.png) · [Quadrature and modes](integration_full_3.png) |
| 5 | [PO and option](tab_full_5.png) · [Band](band_full_5.png) · [Shell](shell_full_5.png) · [Quadrature and modes](integration_full_5.png) |
| 10 | [PO and option](tab_full_10.png) · [Band](band_full_10.png) · [Shell](shell_full_10.png) · [Quadrature and modes](integration_full_10.png) · [Earlier shell](older_full_10.png) |

## Does PO improve at the same angles?

**On the 224 oblique samples that passed at both 3 and 5 GHz, PO missed 152 → 172 and the option missed 140 → 108.** The corresponding median absolute discrepancies were 4.938 → 5.432 dB and 3.611 → 2.707 dB. The repeated sectors give 56 distinct samples per 90° sector on this intersection. This comparison supports a gain for the option at 5 GHz on this drawing. It does not establish a general frequency trend. No oblique directions qualify for a three-frequency comparison.

All 144 broadside samples passed at all three frequencies, and both tab settings stayed within 3 dB of nominal there. The median absolute discrepancy at 3, 5 and 10 GHz was 0.226, 0.134 and 0.277 dB for PO and 0.107, 0.122 and 0.599 dB for the option. Including g4p8 at 10 GHz did not change eligibility.

| Oblique samples | Within 0.5 dB range / 288 | PO misses >3 dB | Option misses >3 dB | Gained / lost | Larger absolute discrepancy with option |
|---|---:|---:|---:|---:|---:|
| 3 GHz | 284 | 192 | 172 | 36 / 16 | 112 |
| 5 GHz | 224 | 172 | 108 | 76 / 12 | 68 |
| 10 GHz | 0 | — | — | — | — |

Of the 364 screened PO misses, 360 exceed 3 dB against **every** one of the eight levels. For the option the count is 272 of 280. Across all 940 eligible samples, 368 PO and 280 option differences exceed 3 dB against **at least one** control. The plots and tables keep all 1,296 calculations. Without screening, the PO / option totals are 196 / 176, 216 / 160 and 160 / 164 across successive frequencies. At 10 GHz every single oblique sample differs by over 3 dB against at least one control for both tab settings. Raw counts there depend strongly on which calculation is chosen.

| Elevation and polarization | 3 GHz eligible | PO / option misses | 5 GHz eligible | PO / option misses |
|---|---:|---:|---:|---:|
| −60° VV | 68 | 52 / 28 | 52 | 36 / 20 |
| −60° HH | 72 | 40 / 44 | 44 | 24 / 20 |
| +60° VV | 72 | 48 / 56 | 72 | 60 / 32 |
| +60° HH | 72 | 52 / 44 | 56 | 52 / 36 |

![5 GHz levels and signed differences for both tab settings](tab_full_5.png)

| GHz · az / el / pol | Nominal dBsm | PO dBsm (Δ dB) | Option dBsm (Δ dB) | Depth / range, dB |
|---|---:|---:|---:|---:|
| 3 · 35° / +60° HH | −17.308 | −42.367 (−25.058) | −25.317 (−8.009) | 0.000 / 0.032 |
| 3 · 35° / +60° VV | −26.876 | −36.107 (−9.232) | −54.327 (−27.451) | 4.300 / 0.079 |
| 5 · 55° / +60° VV | −18.652 | −30.701 (−12.049) | −33.183 (−14.531) | 0.000 / 0.154 |
| 5 · 55° / −60° VV | −24.909 | −24.069 (+0.840) | −20.309 (+4.600) | 7.006 / 0.484 |
| 10 · 65° / 0° HH | +17.008 | +17.538 (+0.530) | +17.920 (+0.912) | 2.496 / 0.178 |
| 10 · 20° / +60° VV, excluded | −41.592 | −31.416 (+10.177) | −30.889 (+10.703) | 18.598 / 18.572 |

| Depth, dB | All | PO / option misses | Screened | PO / option misses |
|---|---:|---:|---:|---:|
| 0 to <10 | 1,088 | 432 / 348 | 868 | 312 / 220 |
| 10 to <20 | 188 | 120 / 132 | 68 | 48 / 56 |
| 20 to <30 | 20 | 20 / 20 | 4 | 4 / 4 |

Large discrepancies include the strongest return on two cuts. In the 10–20 dB depth band the option lost eight net eligible looks. All four eligible samples deeper than 20 dB are copies of one direction. Compared with the 596312f7 tab results on this same STL, 224 of 1,296 levels per setting shifted by over 0.000001 dB. No shift exceeded 0.286 dB for PO or 0.306 dB for the option.

## What still limits the reference?

Each cell below gives median and maximum absolute changes over all 288 oblique samples. The [full comparison](sensitivity.csv) also separates broadside and counts changes over both thresholds.

| Single change | 3 GHz, dB | 5 GHz, dB | 10 GHz, dB |
|---|---:|---:|---:|
| Shell 8 → 12 at band 4 | 0.018 / 0.388 | 0.053 / 1.585 | 2.021 / 27.645 |
| Band 4 → 5 at shell 12 | 0.020 / 0.170 | 0.077 / 0.547 | 7.700 / 21.615 |
| Band 5 → 6 at shell 12 | 0.011 / 0.158 | 0.030 / 0.333 | 1.949 / 15.054 |
| Flip band 5 diagonals | 0.016 / 0.104 | 0.116 / 1.605 | 6.010 / 23.119 |
| Finer triangle integration | 0.001 / 0.011 | 0.014 / 0.199 | 4.478 / 16.780 |
| Restore eight modes per side | <0.001 / 0.008 | <0.001 / 0.003 | 0.006 / 0.079 |

At 10 GHz the integration change alone moved the excluded 20°/+60° VV example from −41.592 to −24.812 dBsm (+16.780 dB). It moved 184 of 288 oblique results by over 3 dB. A denser shell alone also leaves large differences. With p = 16, band 4 → 5 moved **all 288** by more than 0.5 dB and 236 by over 3 dB. At fixed band 5 the change from shell 12 to 16 had median 1.419 and maximum 10.018 dB. The angular expansion was the least sensitive of these controls.

The highest final relative residual was below 1.27 × 10⁻¹⁴. The largest estimated condition numbers reached 2.25 × 10⁵ in the reduced system and 8.52 × 10⁷ on the round sections. The largest sampled kernel interpolation error ratio was below 8.03 × 10⁻¹⁴. These diagnostics test the discrete system. The mesh and quadrature changes show why small residuals do not establish convergence.

**Decision.** Use the eligible 3 and 5 GHz cuts for diagnosing discrepancies on this model. At 10 GHz, resolve the band integration and longest edges together, then repeat the end-section change with that finer band. Reject the present oblique levels for judging either tab setting. A separate whole-surface or measured check remains necessary for an absolute error claim.

## Cost and reproduction

| GHz | Nominal CPU / elapsed s | Peak MiB | Band 6 CPU / elapsed s | Peak MiB |
|---:|---:|---:|---:|---:|
| 3 | 99.60 / 274.82 | 1,200 | 145.35 / 282.77 | 1,670 |
| 5 | 102.26 / 274.54 | 1,188 | 157.06 / 436.62 | 1,675 |
| 10 | 151.23 / 434.41 | 1,598 | 215.38 / 390.20 | 2,203 |

The 19 new coupled solves used 2,287.94 CPU seconds in total, including lower-order checkpoints. The two tab calls over all three frequencies took 7.78 → 207.19 CPU seconds and 8.36 → 350.16 elapsed seconds, with 199 → 1,904 MiB peak. Enabling the option cost 199.41 extra CPU seconds and about 1,705 MiB more peak memory for a gain of 112 eligible levels and loss of 28. Jobs shared a four-core Linux guest under varying load, with one BLAS thread per job. CPU and elapsed times exclude compilation and plotting. Peaks are process high-water marks.

Run `bash PO_REVIEW_7/R5/run.sh` in this review checkout with Git, g++, the GRIM and GHOST Python requirements, NumPy, SciPy, pandas and Matplotlib 3.7+. The script reuses the three g4p8 controls, rebuilds the 19 new coupled cases and runs the pinned application in temporary storage. Use `python -B PO_REVIEW_7/R5/check.py` to verify the archived calculations offline or `python -B PO_REVIEW_7/R5/score.py` to reproduce the tables and plots.
