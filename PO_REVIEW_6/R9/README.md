# R9 · The Austin almond at the frequency listed for each model

**At the larger model's reported 2.575 GHz (5.150 GHz equivalent), fine EFIE missed the measurement by more than 3 dB on 114 of 1,442 samples, including 54 of the 1,070 passing the numerical screen.**

[All measurements and signed differences](levels.csv) · [By polarization](summary.csv) · [Depth](depth.csv) · [Totals](totals.csv) · [Paired changes](paired.csv) · [Solver cost](timing.csv)

## What changed

[Round 2](../../PO_REVIEW_2/R5) kept the small model as reference and excluded frequencies that did not match it. This test uses the full measured grid, including 360 additional azimuths per polarization. The [UT Austin IIIA release](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks/Problem%20III-Almonds) gives three different frequencies for its second cut. The m1 file lists 5.125 GHz, m2 lists 2.575 GHz and the supplied simulation lists 5.120 GHz. That simulation is excluded here. I ran the two measurement frequencies separately in equivalent small-model units.

The [source ZIP](IIIA.zip) is the authors' unaltered archive at commit 300010c5. The university's [license](AUSTIN_LICENSE.txt) permits redistribution with its notice. The notice and digest were checked before copying. The [reader](study.py) checks the archive against the prior digest, uses only meas.m1 and meas.m2 and applies no fit or angular shift. The authors already reduced the twice-size m2 levels by 10 log₁₀(4) dB. Only the frequency column is doubled. The experiment takes those metadata literally. An independent frequency calibration and per-angle measurement uncertainty are unavailable.

The reference is the measured PEC almond at 0° elevation, azimuth 0° to 180° every 0.25° from the tip (+x), through +y to the rounded end. Each cut has 721 VV and 721 HH samples. Depth uses that measurement's peak for the given polarization and frequency. All differences subtract the measured dBsm. At common equivalent frequencies the m2 and m1 measurements differ by more than 3 dB at 26 of 1,442 samples at 3.5 GHz and 48 at 7 GHz. These differences show repeatability across physical models with shared biases possible. They cannot be interpreted as uncertainty bars for either of the middle cuts.

## Counts over 3 dB

| Equivalent GHz · primary measurement | PO VV / HH | External EFIE VV / HH | External CFIE VV / HH | Azimuth plots |
|---|---:|---:|---:|---|
| 3.500 · m1 | 439 / 363 | — | — | [Levels and differences](azimuth_3.5.png) |
| 5.125 · m1 | 378 / 373 | 9 / 12 | 8 / 16 | [Levels and differences](azimuth_5.125.png) |
| 5.150 · m2 | 388 / 361 | 58 / 56 | 58 / 59 | [Levels and differences](azimuth_5.15.png) |
| 7.000 · m1 | 293 / 292 | — | — | [Levels and differences](azimuth_7.png) |

The submitted PO code at 596312f7 missed 2,887 of 5,768 across these cuts. On the 2,166 common earlier samples, maximum change from c7edff98 was below 0.0000004 dB. The over-3 count stayed 1,071. At the 2,160 newly included quarter-degree samples on those same three frequencies it was 1,067. No round-body option is available. The solver rejected the almond's 3:1 elliptical section.

| Depth | 5.125 GHz n | PO / EFIE misses | 5.150 GHz n | PO / EFIE misses |
|---|---:|---:|---:|---:|
| 0 to <10 dB | 730 | 242 / 0 | 763 | 250 / 12 |
| 10 to <20 dB | 648 | 475 / 5 | 616 | 464 / 77 |
| 20 to <30 dB | 64 | 34 / 16 | 63 | 35 / 25 |

At 54.25°/0° VV the numerical solutions agree closely with one another yet disagree with the physical data. Differences below are signed, with the range over EFIE and CFIE on both meshes.

| Equivalent GHz | Measured dBsm | PO dBsm | Δ dB | EFIE dBsm | Δ dB | Depth dB | Range dB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5.125 | −49.716 | −36.999 | +12.718 | −44.557 | +5.160 | 24.452 | 0.475 |
| 5.150 | −52.834 | −36.957 | +15.877 | −42.559 | +10.274 | 28.286 | 0.478 |

![Larger measured model at its stated frequency](azimuth_5.15.png)

Among the 1,043 paired samples where both numerical ranges are ≤0.5 dB, 45 measured changes disagree with EFIE changes by more than 3 dB. Across all 1,442 paired samples the count is 115. This test changes both the physical article and equivalent frequency. The discrepancies cannot be assigned uniquely to calibration, fabrication, solver error or the nominal frequency labels. Do not pool these as repeat measurements at a common frequency.

## Independent computations and repeat

The [geometry](../../PO_REVIEW_2/R5/almond.py) uses the 9.936 in Austin length and the same two-arc almond as before. Codex built the [twofold whole-body solver](whole.py) outside GRIM using the [external Galerkin kernels](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell). The electric field integral equation and equal-weight combined equation use 2,632 and 4,536 triangles. The reported levels use the finer mesh, identical to the PO input. The numerical spread tests mesh and equation sensitivity, with no bound on shared errors. At 5.125 GHz, 15 of 1,053 screened samples missed in EFIE. At 5.150 GHz, 45 VV and 9 HH missed among the 1,070 screened samples.

All four PO frequencies together used 7.82 CPU s and 16.92 wall s with 167.9 MiB peak. The four external jobs (two frequencies, two meshes, both equations) used 164.70 CPU s, 537.43 summed wall s and 2,543.3 MiB peak. One thread per job on shared Linux. No code or physical remedy is inferred.

Run `bash PO_REVIEW_6/R9/run.sh` from the review checkout with Linux, Git, g++, project dependencies, NumPy, SciPy, pandas and Matplotlib. For the stored evidence use `python -B PO_REVIEW_6/R9/score.py`. The raw measurements, UT calculations and Codex calculations have distinct origins.
