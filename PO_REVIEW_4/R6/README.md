# Round 4 R6 · Short-body subtraction at a touching root

**Adding the complex return change from a 40 mm piece of the 60 mm cylinder reduced misses over 3 dB from 816 to 432, but it spoiled 183 previously acceptable samples and R2 coupling missed none.**

[Every level and signed difference](levels.csv) · [By cut and polarization](summary.csv) · [Misses by depth](depth.csv) · [Complex field check](check.csv) · [Cost](cost.csv) · [R2 controls](../R2/REFERENCE.md)

| PEC test | 3 GHz | 5 GHz |
|---|---|---|
| One rectangular fin | [VV and HH](one_3.png) | [VV and HH](one_5.png) |
| Two swept wings | [VV and HH](pair_3.png) | [VV and HH](pair_5.png) |
| Four swept fins | [VV and HH](four_3.png) | [VV and HH](four_5.png) |

## Experiment

Can the current change on a shortened cylinder substitute for the one on the full body? [The trial](short.py) retains every triangular fin, the conducting root and both end caps. Only the cylinder length and cap positions change between pieces. Compute three complex fields at the same global origin with phase retained throughout.

```
F_estimate = F_GHOST(whole bare) + F_EFIE(piece with fins) − F_EFIE(same piece bare)
```

The first term is the ordinary 80-element GHOST blank from R2, through Fourier order 48. The other terms are external 3D electric field integral equation (EFIE) solves. The comparison labeled R2 uses the coupled solution with root pulses through order 48. Only the coupled comparison has those pulses. Results and scripts were built by Codex outside GRIM, with the unchanged GHOST solver from c7edff98. This is a test of an approximation. No production defect is alleged.

* The flat-ended PEC cylinder is centered on z, radius 20 mm, from −30 to +30 mm. The [R2 fixtures](../R2/fixtures.py) attach zero-thickness radial sheets directly at the wall. The one-fin case is rectangular, azimuth 0°, span 20 mm, root and tip z from −10 to +10 mm. The held-out pair has azimuths 30° and 210°, 30 mm span, root from −10 to +10 mm and tip from −19 to −5 mm. The four-fin case has 90° spacing starting at 0°, 15 mm span, root from −20 to 0 mm and tip from −21 to −9 mm. The swept cases use the same cylinder. There is no fitted coefficient.
* Azimuth 0° to 355° by 5° from +x toward +y, elevations 0°, 15° and 35° up from the waterline, VV and HH. Each of six shape-frequency combinations supplies 432 samples. Rotational repeats remain in the counts. Level is 10 log₁₀(4π |F|²) dBsm for complex meters. Difference is test minus reference. Depth is below the nominal azimuth peak for each shape, frequency, elevation and polarization.
* All short bodies use the R2 tessellation with 12n sides, 2n rings per end and 2n axial intervals on the root. The 30 mm cut keeps the full wings. The pair's tip projects 4 mm beyond that cut's lower cap. The 50 mm cut restores the true lower end on the one-fin and two-wing models and retains that end on the four-fin model. It also moves the upper end on the four-fin model. The cuts therefore test actual cap locations as well as length.

| Length · grid | z for one and pair, mm | z for four, mm | Axial intervals | Triangles one / pair / four |
|---|---|---|---:|---|
| 30 mm · n = 3 | −15 to +15 | −25 to +5 | 10 | 1,584 / 1,728 / 1,704 |
| 40 mm · n = 3 | −20 to +20 | −30 to +10 | 12 | 1,728 / 1,872 / 1,848 |
| 40 mm · n = 4 | −20 to +20 | −30 to +10 | 16 | 3,104 / 3,360 / 3,360 |
| 50 mm · n = 3 | −30 to +20 | −30 to +20 | 15 | 1,944 / 2,088 / 2,064 |
| 60 mm nominal · n = 4 | −30 to +30 | −30 to +30 | 24 | 3,872 / 4,128 / 4,128 |

## Controls

The nominal whole-vehicle reference is the [R2 direct solver](../R2/direct.py) at n = 4 with ordinary diagonals. Galerkin currents on the cylinder and sheet exchange flux through two independent zero-sum combinations on every three-triangle root edge. The full reference and the piece solver share Codex's [triangle kernels](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell) and the same root constraint. The R2 reference uses no GHOST modes. At 2,577 of 2,592 samples the range of n = 3 and n = 4, each with normal and flipped diagonals, is ≤0.5 dB. The other 15 are one-fin VV at 5 GHz, marked with triangles in the plots. The largest range is 0.997 dB. Shared errors can survive this numerical screen. Absolute uncertainty is unknown and no measurements enter this test.

The ordinary GHOST blanks from all three R2 configurations agree within 1.4 × 10⁻¹⁶ m. The 30 and 40 mm bare pieces are solved once per frequency and mesh. A displacement Δz multiplies their co-polar field by exp(2i k Δz sin elevation). A separate 3 GHz, n = 3 solve of the shifted 40 mm blank checked that sign and factor to within 1.1 × 10⁻¹⁶ m. The finned pieces are solved directly at their listed positions.

A [full-length control](check.py) replaced the short term with the n = 3 whole finned field minus a separately solved n = 3 whole blank. Blank levels differed from GHOST by at most 0.366 dB and phases by at most 1.31°. The recombined levels stayed within 1.64 dB of the n = 4 reference at every sample. This checks normalization and coherent addition without truncation. The control uses R2 whole-vehicle data, so it cannot serve as an independent prediction.

## What gets better and worse

A miss means a signed difference whose magnitude exceeds 3 dB. Recovery and loss are relative to the ordinary GHOST blank on the same look. The last column uses only the held-out swept pair and four-fin case.

| Estimate | Misses / 2,592 | Misses / 2,577 settled | Recovered | Lost | Misses / 1,728 held out |
|---|---:|---:|---:|---:|---:|
| Bare | 816 | 801 | — | — | 602 |
| 30 mm · n = 3 | 594 | 579 | 505 | 283 | 390 |
| 40 mm · n = 3 | 430 | 415 | 573 | 187 | 284 |
| 40 mm · n = 4 | 432 | 417 | 567 | 183 | 288 |
| 50 mm · n = 3 | 123 | 112 | 734 | 41 | 68 |
| R2 coupled · order 48 | 0 | 0 | 816 | 0 | 0 |

On the swept pair at 5 GHz the 40 mm calculation recovered 62 misses but introduced 68. The 50 mm model recovered 106 and introduced eight. Across the two held-out models, 40 mm recovered 438 and lost 124. At 50 mm the corresponding counts were 550 and 16. Every one of the 68 remaining 50 mm held-out misses exceeded 3 dB against each of the four whole-body references.

| Case · GHz | Bare VV / HH | 30 mm VV / HH | 40 mm fine VV / HH | 50 mm VV / HH |
|---|---:|---:|---:|---:|
| One · 3 | 18 / 88 | 40 / 32 | 38 / 10 | 17 / 10 |
| One · 5 | 50 / 58 | 74 / 58 | 68 / 28 | 26 / 2 |
| Pair · 3 | 62 / 142 | 48 / 32 | 20 / 28 | 0 / 20 |
| Pair · 5 | 68 / 54 | 86 / 76 | 88 / 40 | 24 / 0 |
| Four · 3 | 28 / 64 | 36 / 0 | 20 / 24 | 0 / 0 |
| Four · 5 | 80 / 104 | 100 / 12 | 60 / 8 | 24 / 0 |

Each polarization has 216 samples in each row. All 41 new misses at 50 mm are within 10 dB of the reference peak. Six samples reach 20 dB down and the deepest is 28.90 dB down.

| Depth | Samples | Bare | 30 mm | 40 mm fine | 50 mm | R2 |
|---|---:|---:|---:|---:|---:|---:|
| 0 to <10 dB | 2,391 | 713 | 477 | 311 | 66 | 0 |
| 10 to <20 dB | 195 | 97 | 111 | 117 | 53 | 0 |
| 20 to <30 dB | 6 | 6 | 6 | 4 | 4 | 0 |

## Why subtraction fails

A local full-wave solve includes the junction current, but that current responds to the shortened cylinder and its artificial ends. Subtracting the blank leaves this altered interaction in the result. The test cannot separate errors from the removed sidewall and from moving the cap. Both change the complex increment, which can cancel the whole-body field at the wrong angle.

On the 5 GHz pair at 85° azimuth and +35° elevation in VV, the 40 mm increment differs from the required one by only −0.47 dB in magnitude but +38.66° in phase. The bare cylinder is +2.05 dB high there. After the correction it is 13.28 dB low. Median absolute increment phase errors for 30, 40 and 50 mm were 30.22°, 20.00° and 10.69°. At the 432 misses of the fine 40 mm trial the median was 43.85°. Small true increments can have poorly determined phase.

| Case · GHz | Az / el · pol | Estimate | Test dBsm | Direct dBsm | Δ dB | Depth dB | Range dB |
|---|---|---|---:|---:|---:|---:|---:|
| One · 5 | 120° / +35° HH | 40 mm fine | −68.361 | −34.898 | −33.464 | 9.274 | 0.086 |
| One · 5 | 120° / +35° HH | 50 mm | −34.279 | −34.898 | +0.619 | 9.274 | 0.086 |
| Pair · 5 | 85° / +35° VV | 40 mm fine | −46.534 | −33.255 | −13.279 | 7.633 | 0.095 |
| Pair · 5 | 170° / +35° VV | 50 mm | −54.219 | −38.155 | −16.064 | 12.534 | 0.241 |
| Four · 3 | 45° / +35° HH | 40 mm fine | −21.714 | −21.169 | −0.546 | 0.000 | 0.119 |

Refining the 40 mm grid from n = 3 to 4 shifted only 14 samples across 3 dB. The median absolute mesh change was 0.022 dB and the 90th percentile was 0.089 dB. Near the one-fin false null in the table the prediction moved by −3.42 dB on refinement. Its exact depth is sensitive but the failure is present on both grids. The 30 and 50 mm results each use one grid, so their own numerical uncertainty is less well characterized.

## Cost

[Piece costs](cost.csv) include the finned and blank solves for both frequencies and all three models on a shared Linux host. One worker solves all 216 directions in both polarizations. Each solve has its own process. Timings exclude interpreter startup and output. The standard GHOST blank is already available from R2, so costs below are additional to that blank. For each frequency and length the three shapes share one blank. The extra translated and full-length checks are excluded.

| Piece | CPU s | Wall s | Peak MiB |
|---|---:|---:|---:|
| 30 mm · n = 3 | 35.94 | 39.70 | 453.4 |
| 40 mm · n = 3 | 43.97 | 46.80 | 525.0 |
| 40 mm · n = 4 | 147.05 | 148.78 | 1,594.2 |
| 50 mm · n = 3 | 56.51 | 60.10 | 642.1 |

For context the [R2 runs](r2_cost.csv) logged 227.64 wall seconds and 2,383 MiB peak for six direct n = 4 solutions. Coupled R2 logged 147.55 seconds through order 48 and 828.4 MiB peak, including setup for a cap of 64. The [separate scaled runs](../R2/costs.csv) capped at order 48 took 119.89 seconds and 661.3 MiB. These runs used different solver paths and shared a host. The fine 40 mm shortcut has no demonstrated speed advantage over R2 and uses more memory.

**Recommendation.** Prefer the coupled root calculation on these small targets. Retaining 50 of the original 60 mm improved the subtraction, yet 112 settled samples still failed. These short cylinders do not establish a usable truncation distance on a full-size rocket.

## Reproduce

From the review checkout on Linux run `bash PO_REVIEW_4/R6/run.sh` using Git, g++, NumPy, SciPy, pandas and Matplotlib in the project Python environment. The [Round 3 helper](../../PO_REVIEW_3/R1/prepare.sh) builds the pinned external kernels in temporary storage. The script uses the committed R2 whole-body and coupled arrays, changes the cylinder generator in the review process only, runs the pieces and regenerates all R6 outputs. For analysis from saved fields, run `python -B PO_REVIEW_4/R6/score.py && python -B PO_REVIEW_4/R6/check.py`.

Each main NPZ filename gives target, n, piece length in mm and GHz. The complex amp array indexes azimuth, elevation and then VV / HH. The short40 columns are n = 4. The short40_coarse columns are n = 3. Increment ratios and phases compare the piece's complex increment with the nominal whole-vehicle field minus the ordinary GHOST blank. [Summary](summary.csv) gives misses against all four references or at least one under outside_all_4 and outside_any_4. The two scopes count all looks and those passing the 0.5 dB screen. Reference variants, cut depths and mesh sensitivity remain available in the level file.
