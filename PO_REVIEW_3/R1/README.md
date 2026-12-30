# Round 3 R1 · How much can we trust a full-wave comparison?

**At 21 measured almond looks, two formulations on two meshes all agreed within a range of 0.5 dB, yet both fine solutions differed from the measurement by more than 3 dB.** A small range is useful for rejecting sensitive samples. It does not establish absolute uncertainty.

[Every level](levels.csv) · [Counts by polarization](summary.csv) · [Counts by depth](depth.csv) · [Reference code](check.py) · [Analysis](report.py)

## Measurement check

The primary reference is the smaller PEC almond measured by Kelley et al., from [UT Austin's release](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks) under [its license](AUSTIN_LICENSE.txt). The measurement and stock PO columns are from the [pinned Round 2 comparison](../../PO_REVIEW_2/R5/README.md). The larger measured model is a separate check where frequencies match. Austin supplies no per-look uncertainty. Neither numerical solution supplied the measurements.

Codex ran the [external full-wave code](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell) independently of GRIM. I added a twofold symmetry reduction about x, kept the original edge signs, and repeated the electric-field integral equation (EFIE) with an equal-weight combined-field integral equation (CFIE) using the same basis and surface. Both formulations ran at 2,632 and 4,536 triangles. All 2,166 fine EFIE levels matched the prior dense calculation within 10⁻⁷ dB. The CFIE mixes electric and magnetic equations and shares geometry, quadrature and part of the operator with EFIE. Their errors can be correlated.

Screen on the full range across both equations and both grids, before comparing with the measurements. Keep ranges ≤0.5 dB. Azimuth is 0° at the tip through 180° at the back by 0.5° steps, elevation 0°, VV and HH. The stock PO mesh has 4,536 triangles. The table counts differences strictly over 3 dB, including weak levels. Depth is below the peak over azimuth on the reference cut at fixed frequency, elevation and polarization.

| Samples | Count | EFIE misses | CFIE misses | PO misses |
|---|---:|---:|---:|---:|
| All in band | 2,166 | 38 | 45 | 1,071 |
| Within the screen | 1,636 | 22 | 21 | 646 |
| 0 to <10 dB down, screened | 979 | 0 | 0 | 270 |
| 10 to <20, screened | 593 | 15 | 14 | 330 |
| 20 to <30, screened | 64 | 7 | 7 | 46 |
| Outside the screen | 530 | 16 | 24 | 425 |

At 3.5 GHz, 56.5°/0° VV, the measurement was −39.792 dBsm, 13.523 dB below peak. The scaled second measurement was −40.385. With a four-solution range of 0.223 dB, EFIE gave −36.676 (+3.116 dB), CFIE −36.735 (+3.057), and PO −33.028 (+6.765). Nine of the 22 screened EFIE misses also differed by more than 3 dB from the scaled measurement. Shared modeling and measurement errors remain possible.

[3.5 GHz](almond_3.5.png) · [5.125 GHz](almond_5.125.png) · [7 GHz](almond_7.png)

## Calibration bodies

For the two closed, 0.64 m PEC controls the comparator is fine EFIE. There are no measurements of these bodies. Here the screen tests sensitivity to basis refinement and formulation. Both meshes leave the boundary fixed. The counts apply only to the retained samples. Each cut uses 0° to 348° by 12°, elevations 0° and 15°, VV and HH, with separate unmodified GRIM PO calls at c7edff98 and automatic bounces.

| Body | PO triangles | Reference triangles | Within screen | PO misses within screen | PO disagreements outside screen |
|---|---:|---:|---:|---:|---:|
| Four fins | 608 | 2,432 → 5,472 | 114/240 | 49/114 | 95/126 |
| Swept wing pair | 624 | 2,496 → 5,616 | 135/240 | 62/135 | 71/105 |

At 1 GHz, 180°/0° HH on the wing pair, PO gave −5.739 dBsm against −1.839 for fine EFIE (−3.899 dB, 0 dB down). The range was 0.303 dB. This miss is at the peak. In the numerical-control rows, EFIE minus itself is zero by definition. No accuracy rate for EFIE can be computed from those rows.

[Four fins at 1 GHz](four_1.png) · [3 GHz](four_3.png) · [Wings at 1 GHz](wing_1.png) · [3 GHz](wing_3.png)

## Repeat

Run `bash PO_REVIEW_3/R1/run.sh` from this branch with Linux, Python 3.12, the project dependencies, pandas, Git and g++. To use the saved fields alone run `python PO_REVIEW_3/R1/report.py`. The scripts do not modify GRIM. The files with suffixes 2 and 3 are coarse and fine. The complex array axes are equation (EFIE, CFIE), azimuth, elevation and channel (VV, HH and both cross terms). The PO arrays contain only VV and HH. The cost vector holds wall seconds and cumulative peak process MiB.

One BLAS thread per solve, concurrent work on four CPUs. For both equations together the fine almond calls took 43.1–46.1 s (peak 1,982 MiB), four fins 24.2–26.7 s (927 MiB), and wings 59.3–60.8 s (2,120 MiB). These costs measure the reference calculations. No change to PO is proposed in this test.
