# Round 4 R4 · A touching annular fin as a control for root coupling

**After removing the buried strip and rebuilding the root supports, GHOST’s reused cylinder factors reproduced a finer full solve within 0.061 dB at all 584 elevation samples.**

[All levels and signed differences](levels.csv) · [Misses by cut and polarization](summary.csv) · [Misses by depth](depth.csv) · [Modal systems](systems.csv) · [Mode counts](modes.csv) · [Timing](timed.csv)

| Level and difference plots | 3 GHz | 5 GHz |
|---|---|---|
| Centered ring | [VV and HH](center_3.png) | [VV and HH](center_5.png) |
| Shifted, smaller ring held out | [VV and HH](offset_3.png) | [VV and HH](offset_5.png) |

## What this checks

This is a PEC cylinder with a thick annular fin in electrical contact all the way around. Its boundary has two genuine root corners. All surfaces remain rotationally symmetric, so every Fourier order can be checked separately. The experiment isolates what to do with the old body basis functions at the root. A discrete longitudinal fin couples different orders and also needs a compatible connection to a triangle basis. That case remains outside this control.

* The cylinder runs along z from −30 to +30 mm, with a 20 mm radius and flat ends. The center ring reaches 34 mm radius at z from −5 to +5 mm. The held-out ring reaches 29 mm at z from +5 to +15 mm. The buried 10 mm axial strip is absent from the connected exterior. Neither model has a gap. No tuning on the second shape.
* At 3 and 5 GHz, each model has 73 looks at azimuth 0° from −90° to +90° elevation in 2.5° steps. VV is meridional and HH is azimuthal. The separate +25° elevation cut has 72 azimuths from 0° through 355° every 5°, measured from +x toward +y. GHOST repeats its axisymmetric result by symmetry. The 3D solver evaluates the directions. The shared look appears once in the level file. The summary counts each cut separately. Combining the cuts would heavily weight one elevation.
* Codex built the comparison and the 3D reference outside GRIM. The primary reference uses the repository's unchanged GHOST body-of-revolution solver on the full connected profile. The independent 3D check uses Codex's [earlier closed PEC triangle solver](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell). Both are numerical references. There is no measurement here.

## The correction

[Coupling code](coupling.py) factors the bare CFIE matrix once per Fourier order. Retain a basis function only if its component, meridian node and neighboring segments are unchanged. Matching just its node retains two components at each root corner after their supports have moved. The relative Frobenius change of the nominally unchanged block then reaches 0.04364. Matching the support reduces that maximum to 1.12 × 10⁻¹⁶.

Write H for the action of the bare inverse by triangular solves. Partition the old unknowns into retained u and deleted l. To force zero current on the deleted functions, apply

```
P = H_uu − H_ul (H_ll)⁻¹ H_lu
```

This gives the inverse of the retained principal block. Using H_uu alone lets the old covered strip respond to the new fields. Write the attached matrix as [[A, C], [R, D]], where A is retained and D includes the ring and all changed supports. For each incident field use

```
J_new = (D − R P C)⁻¹ (b_new − R P b_u)
J_u   = P (b_u − C J_new)
```

Both incidence and reception use the attached basis. The test still assembles the full attached operator so that the retained block, whole solution and residual can be verified. It never uses the full attached factorization in the corrected calculation.

* At 3 GHz the order-zero system retains 108 unknowns, removes 18 and adds 50. At 5 GHz these are 172, 26, 90 for the centered ring and 180, 26, 74 for the shifted ring. Order one retains two more at the poles. Maximum estimated 1-norm condition numbers were 2,398.2 for the bare system, 86.7 for H_ll, 154.3 for the local Schur complement and 4,017.5 for the attached system.
* The corrected relative current difference from the direct factorization was at most 4.02 × 10⁻¹⁵. Relative residual was at most 1.77 × 10⁻¹⁵. Same-mesh level discrepancy was below 1.2 × 10⁻¹³ dB through order 16. Each positive order includes its negative partner. Stopping at order four changed some 5 GHz levels by up to 0.5294 dB. Through order five the maximum was 0.0595 dB over both shapes and frequencies.
* The two failure cases below are deliberate external experiments. Neither identifies a defect in the shipped code. A separate approximation adds the full complex field of a short finned cylinder and subtracts that of the same bare short cylinder from the full bare result. Both short cylinders have flat ends and share the ring center and global phase origin. This replaces the remote body with artificial terminations. Lengthening the piece helps the shifted case at 3 GHz but increases misses from 53 to 76 for the centered case at 5 GHz.

## Results

Counts are absolute errors strictly over 3 dB, including weak levels. Each cell gives VV / HH misses out of 73 per polarization. The 56-per-wavelength coupled calculation had zero misses against the 112-per-wavelength reference in every row.

| Ring · GHz | Bare | 20 mm piece | 36 mm piece | Free strip currents | Match node only | Corrected |
|---|---:|---:|---:|---:|---:|---:|
| Center · 3 | 50 / 50 | 47 / 34 | 38 / 40 | 16 / 34 | 8 / 0 | 0 / 0 |
| Center · 5 | 46 / 51 | 39 / 14 | 46 / 30 | 21 / 0 | 0 / 0 | 0 / 0 |
| Shifted · 3 | 23 / 21 | 55 / 15 | 12 / 2 | 11 / 0 | 1 / 0 | 0 / 0 |
| Shifted · 5 | 43 / 59 | 33 / 30 | 24 / 26 | 31 / 20 | 0 / 1 | 0 / 0 |
| Total recovered by corrected coupling | 343 | 267 | 218 | 133 | 10 | — |

The corrected solve lost zero samples at 3 dB. On the held-out ring it recovered 62 misses from free strip currents and two from matching only the nodes. Restricting the totals to the 580 samples that pass the reference check gives 339, 263, 214, 129 and nine recoveries in table order. On the separate azimuth cuts the bare cylinder missed 504 of 576, each local difference missed 216, and the other three methods missed zero. These flat cuts alone would miss the root sensitivity.

| Depth below peak | Samples | Bare | 20 mm | 36 mm | Free strip | Node only | Corrected |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 to <10 dB | 394 | 216 | 189 | 146 | 80 | 8 | 0 |
| 10 to <20 dB | 178 | 116 | 71 | 62 | 43 | 1 | 0 |
| 20 to <30 dB | 7 | 6 | 2 | 5 | 5 | 0 | 0 |
| 30 to <40 dB | 4 | 4 | 4 | 4 | 4 | 1 | 0 |
| ≥40 dB | 1 | 1 | 1 | 1 | 1 | 0 | 0 |

The following are signed test minus reference examples at azimuth 0°. Range is the eight-solution spread. Depth is measured against the peak of the reference elevation cut for that ring, frequency and polarization.

| Ring · GHz · elevation · pol | Test | Test dBsm | Ref dBsm | Δ dB | Depth dB | Range dB |
|---|---|---:|---:|---:|---:|---:|
| Center · 3 · −72.5° · HH | Free strip | −45.915 | −26.402 | −19.513 | 3.837 | 0.275 |
| Center · 3 · −72.5° · HH | Corrected | −26.431 | −26.402 | −0.029 | 3.837 | 0.275 |
| Center · 3 · −77.5° · VV | Node only | −29.358 | −25.822 | −3.535 | 7.177 | 0.333 |
| Center · 3 · −27.5° · VV | 20 mm | −41.555 | −21.188 | −20.367 | 2.543 | 0.138 |
| Center · 3 · −90° · VV | 36 mm | −40.754 | −22.565 | −18.189 | 3.920 | 0.227 |
| Shifted · 3 · +32.5° · VV | Corrected | −34.455 | −34.395 | −0.061 | 17.081 | 0.331 |

## Reference checks

[Profile solves](bor.py) and [refinement](refine.py) start with a piecewise straight meridian, rounding up the number of elements on each segment for at least 14 per wavelength. Subdivide each into 2, 4 or 8 for the 28, 56 and 112 grids. The centered ring uses 80 / 160 elements at 3 GHz and 132 / 264 at 5 GHz on the last two grids. The shifted ring uses 80 / 160 and 128 / 256. Full-profile GHOST calls use a modal tolerance of 10⁻⁷. The nominal level comes from the 112 grid with an equal-weight combined-field equation (CFIE). The electric-field equation (EFIE) is a separate check.

[3D solves](triangles.py) use closed triangulations with 24, 48, 64 sectors at 6, 3, 2 mm meridian pitches. At 64 sectors the centered and shifted shapes have 8,192 and 7,680 triangles, or 12,288 and 11,520 RWG unknowns. Both equations use signed cyclic reduction. A separate 336-triangle, 12-sector check against dense assembly agreed to under 5 × 10⁻¹⁵ m in complex field. Across the 584 comparisons the 64-sector EFIE maximum discrepancy was 0.443 dB or less. The CFIE maximum was 0.603 dB, with two over 0.5 dB.

The numerical range spans both equations on both the 56 and 112 GHOST grids and the 48 and 64 sector 3D grids. A range ≤0.5 dB marks a sample as settled. This spread includes faceting error and shared discretization effects can still remain. Absolute error is unknown. Four shifted-ring HH samples at 5 GHz fail this check, at −47.5°, −45°, −42.5° and −40° elevation. Black triangles flag them in the plot. At −42.5° the spread reaches 1.350 dB. A [96-sector follow-up](null.py) with 15,360 triangles and 23,040 unknowns gives +0.073 dB EFIE and −0.656 dB CFIE relative to the nominal level there. All four remain in the totals. The follow-up does not change the screen.

Threshold sensitivity matters for the smaller effects. Of the ten nominal node-only misses, four are over 3 dB whichever of the eight reference solutions is used. For the free strip the corresponding count is 129 of 133. For the corrected solution, even picking the most discrepant of the eight at each sample gives zero 3 dB misses. The summary reports both extremes.

## Cost and scope

[Separate-process timings](timed.py) cover one cold solve for each geometry and frequency, including operator preparation and all 73 elevation angles in both polarizations. Each method has its own process. Wall and CPU seconds are summed over the four cases, while memory is peak resident process size. This was a shared Linux host with one solver worker. Timing excludes interpreter startup, plotting and data export.

| Method | CPU s | Wall s | Peak MiB |
|---|---:|---:|---:|
| Direct attached | 18.38 | 19.08 | 158.7 |
| Corrected reuse | 29.64 | 33.84 | 185.5 |
| 20 mm difference | 38.40 | 41.35 | 408.9 |
| 36 mm difference | 38.13 | 45.57 | 467.1 |

The direct and corrected runs use the same streaming assembly and orders 0 through 16 on the 56 grid. Corrected reuse costs an extra 11.26 CPU seconds and 26.8 MiB on these small targets because it prepares both geometries. The piece runs use GHOST's automatic assembly and stopping rule for three full-wave calls and include a fresh bare solve. Reusing a result between designs would change that comparison. The 64-sector 3D checks took 8.0 to 9.7 CPU seconds per case for both equations together. The separate 96-sector test took 20.75 CPU seconds and peaked at 1,224.3 MiB.

**Recommendation.** For this family use the single connected GHOST profile directly. Keep the constrained inverse as a regression control for a future nonaxisymmetric coupling implementation. It would need to build just the changed blocks and show a measured advantage on several designs sharing one body.

## Reproduce

From the repository root on this review branch, run `bash PO_REVIEW_4/R4/run.sh` with the project Python environment, NumPy, SciPy, pandas, Matplotlib, Git and g++ on Linux. The script checks GHOST and the backend against `c7edff98ee165cc1e925faa015015b7656e497e1` and uses the [Round 3 helper](../../PO_REVIEW_3/R1/prepare.sh) to extract and compile the pinned external solver in a temporary directory. For saved complex fields alone use `python PO_REVIEW_4/R4/score.py`.

The `bor` arrays use equation, minimum elements per wavelength, cylinder length in mm and ring flag. The `refine` arrays store the 112 grid. Both use look and polarization axes, VV then HH. The `tri` and `null` arrays prepend an equation axis, EFIE then CFIE. The `seam` partial sums use order, labeled method, elevation and polarization axes. Fields are complex meters with level 10 log₁₀(4π |F|²) in dBsm. The `*_cost.csv` files record run details and cumulative process peaks. The independent cold comparisons are in [timed.csv](timed.csv).
