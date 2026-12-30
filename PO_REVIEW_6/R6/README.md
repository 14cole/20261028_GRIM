# R6 · Four rotation sectors and desktop memory

**Four sectors reproduced the unsplit mixed solver within 2.49 × 10⁻¹³ dB across all 1,728 final levels, using 53.08 versus 123.37 CPU seconds through the matching order 24 checkpoints on the two finest jobs.**

[Signed levels](levels.csv) · [All depths](depth.csv) · [Times, conditioning and field checks](diagnostics.csv) · [Storage model](capacity.csv) · [Solver](sectors.py)

## Same system, smaller factors

Use the [tapered four-fin target](../R5/geometry.md), one extra wall row at both ends, identical meridian and triangle quadrature, and all 432 co-polar samples at each mesh and frequency. The external Codex implementation uses the same GHOST modal operators as the [unsplit comparison](../R5/mix.py). No code in GRIM is changed. This checks one algebraic transformation. The expected difference is zero. It gives no estimate of physical uncertainty.

Map each triangle and the signs of its three current basis functions by a 90° rotation. Verify the full connectivity and four-step return. A normalized signed sum with weights exp(i j p π/2)/2 for rotations p = 0 to 3 defines a basis U for each sector j. The band matrix becomes Uᴴ L U in that sector. The implementation checks that applying the matrix before or after projection gives the same action. A shell harmonic m sees only sector j = m modulo 4. Match the upper and lower half-edge flux at the actual seam radii, eliminate each shell harmonic against its sector and use the opposite sector for the receive transpose. All sectors contribute to each look. Transform the root currents back before comparing them. The angular kernel table is filled in strips of 40 quadrature rows.

| n · GHz | Band triangles | Unknowns → per sector | Order limit | CPU s, unsplit → sectors | Peak MiB, unsplit → sectors | Level and Δ |
|---|---:|---:|---:|---:|---:|---|
| 2 · 3 | 704 | 1,072 → 268 | 16 | 5.09 → 3.78 | 201.4 → 136.9 | [VV and HH](comparison_2_3.png) |
| 3 · 3 | 1,488 | 2,256 → 564 | 32 | 24.12 → 12.33 | 530.0 → 377.5 | [VV and HH](comparison_3_3.png) |
| 4 · 3 | 2,688 | 4,064 → 1,016 | 32 | 80.82 → 28.45 | 1,359.5 → 1,075.3 | [VV and HH](comparison_4_3.png) |
| 4 · 5 | 2,688 | 4,064 → 1,016 | 32 | 84.92 → 30.38 | 1,369.5 → 1,074.9 | [VV and HH](comparison_4_5.png) |

The unsplit runs include two extra blocked-current controls at the last order only. For matched work, take the checkpoint at 24 on both n = 4 jobs with tables prepared through 32. At 3 GHz the CPU time was 60.68 → 25.63 s, wall 94.49 → 89.93 s and peak 1,244.6 → 1,075.3 MiB. At 5 GHz it was 62.69 → 27.45 s, wall 98.25 → 117.80 s and peak 1,255.3 → 1,074.9 MiB. CPU decreased by 57%. Wall time increased in the second comparison on the shared host. One solver thread. Asymmetric bodies lack this fourfold reduction.

Azimuth runs from 0° to 355° by 5° from +x toward +y. Elevations are −60°, 0° and +60° relative to the waterline. Depth uses the unsplit peak on that cut. At 5 GHz, n = 4, 75°/+60° HH, the sector level was −46.60451542402630 vs −46.60451542402655 dBsm (+2.49 × 10⁻¹³ dB, 15.425 dB down). Zero gains or losses over 3 dB, 0/1,712 discrepancies in the first 10 dB and 0/16 from 10 to 20 dB down. Over all saved order limits the maximum relative L2 differences were 2.10 × 10⁻¹⁵ for complex fields and 1.21 × 10⁻¹³ for root flux. Estimated 1-norm condition numbers reached about 123,001 for a sector and 1.03 million for a shell block. A small residual cannot rule out a shared discretization error.

## Desktop planning

The [storage calculation](capacity.py) builds the actual root bands of the [96 × 8 inch model](../R7/long.py) for n = 2 through 12. It counts triangle unknowns N, meridian intervals m and distinct quadrature locations q. An order limit M uses 16 × 5m × q × (M + 2) bytes for the complex kernel table. The four reduced matrices together require 16 N²/4 bytes. The current code still assembles a full triangle matrix before reduction.

For a planning estimate take the larger of the triangle assembly stage (three dense arrays plus two incident matrices) and the modal stage (table, sector matrices, drives and estimated work arrays), with 512 MiB extra. The CSV also gives a lower storage bound. These are decimal GB. This allowance omits unrelated desktop load, and allocator behavior and kernel workspace can vary. The machine here has 16 GiB. No 32 or 64 GB system was benchmarked.

| Nominal RAM | Last n under the planning estimate | Band rows | Estimated GB | Next n, GB | Longest triangle edge in wavelengths, 3 / 5 / 10 GHz |
|---|---:|---:|---:|---:|---:|
| 32 GB | 9 | 23,088 | 26.44 | 38.88 | 0.093 / 0.155 / 0.311 |
| 64 GB | 11 | 33,248 | 54.06 | 78.76 | 0.081 / 0.135 / 0.271 |

The fill dominates both projected maxima even at order 40. This is an estimate for a specified shape and implementation. Frequency by itself does not determine fit or accuracy. Even n = 11 has locally long edges at 10 GHz. The next memory saving to test is direct assembly of one rotated sector against the full band before projecting. The [full-size study](../R7) reports actual runs separately.

From this review checkout use `bash PO_REVIEW_6/R6/run.sh` with Linux, Git, g++, the GRIM and GHOST Python dependencies, pandas, SciPy and Matplotlib 3.7+. The script reuses the four saved R5 controls. Run `python -B PO_REVIEW_6/R6/evaluate.py` to compare stored solutions. All scripts and data are Codex review artifacts.
