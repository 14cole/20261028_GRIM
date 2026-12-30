# PO SOLVER CROSS REVIEW 2 (Codex): R5

**On the 9.936 in Austin PEC almond, PO missed 1,071 and the Codex full-wave solver missed 38 of 2,166 measured looks by more than 3 dB at 3.5, 5.125 and 7 GHz.**

GRIM revision `c7edff98ee165cc1e925faa015015b7656e497e1`. The test used the actual saved single-frequency PO fields with automatic bounces. Every attempt to use “Solve the round body with GHOST” stopped with the message that the mesh has no round body. That is the correct applicability check for this almond, whose elliptical cross section is three times wider than it is high. No hybrid value exists.

## Evidence

The primary reference is the **m1 measurement** at each frequency. The grid runs from 0° at the tip (+x) through 90° (+y) to 180° at the rounded end. Elevation is 0°. Each entry counts strict absolute differences over 3 dB among 361 VV or 361 HH samples. All levels count. Differences in [levels.csv](levels.csv) and the plots are test minus m1. Depth is below the maximum m1 level on that frequency and polarization cut. Each observation counts once, with no assumption that adjacent samples are statistically independent.

| GHz | PO VV / HH | Codex EFIE VV / HH | UT computed VV / HH | Scaled m2 VV / HH |
|---|---|---|---|---|
| [3.5](azimuth_3.5.png) | 218 / 182 | 14 / 0 | 15 / 0 | 9 / 4 |
| [5.125](azimuth_5.125.png) | 190 / 187 | 5 / 6 | — | — |
| [7](azimuth_7.png) | 147 / 147 | 4 / 9 | 5 / 11 | 16 / 7 |
| [10.25](azimuth_10.25.png) | 119 / 110 | 16 / 55 | 18 / 63 | 16 / 26 |

10.25 GHz is a separate check above the requested band. At 5.125 GHz the other archive entries labeled `fx2` do not match the primary reference. The simulation column says 5.120 GHz and the large measurement column says 2.575 GHz, equivalent to 5.150 GHz. The problem description lists 5.125 GHz for the computation. The comparison leaves both columns blank there. Codex and PO ran at the m1 frequency itself.

[Every look](levels.csv) · [Misses by depth](depth.csv) · [Mesh changes](mesh.csv) · [Source inventory](inventory.csv)

| GHz | Azimuth | Pol. | m1 dBsm | dB down | m2 − m1 dB | PO dBsm (Δ dB) | Codex dBsm (Δ dB) | UT dBsm (Δ dB) |
|---|---|---|---|---|---|---|---|---|
| 3.5 | 120° | VV | −40.628 | 14.359 | −0.207 | −30.400 (+10.228) | −40.316 (+0.312) | −40.376 (+0.253) |
| 3.5 | 130° | HH | −52.207 | 31.743 | +10.600 | −28.151 (+24.056) | −51.802 (+0.405) | −49.288 (+2.919) |

**Measurement uncertainty.** The files have no per-angle uncertainty bars. For matching frequencies, `diff_m2` records the signed spread between the two physical targets. The larger target has twice the length, at half the frequency. Austin has already subtracted 10 log₁₀(4) dB from its data. This spread includes manufacturing and measurement differences and cannot bound shared errors. The second example shows how a deep minimum can move. Its apparent 0.405 dB agreement with the independent solution is far smaller than the 10.600 dB difference between measurements. No numerical claim of absolute experimental accuracy follows.

**Mesh and method.** The mesh follows [Simpson et al., Appendix C, equations 59–60](https://arxiv.org/abs/1704.07128), with the rounded arc constants expressed using their common exact join and endpoint ratios. The length comes from Austin (0.2523744 m). The point is toward +x. The closed meshes have 32 × 20, 48 × 28 and 64 × 36 longitudinal and angular divisions, giving 1,240, 2,632 and 4,536 triangles. PO reads the same vertices from ASCII STL. The table and plots use the finest mesh. `po_movement` and `efie_movement` are absolute dB changes from the middle to the finest mesh, with no rows removed. At 120° VV these movements are just 0.184 and 0.064 dB, yet PO is 10.228 dB high. This establishes a discrepancy on a small, smooth target even without fins. These tests alone cannot assign it to a particular code path.

Across all 2,166 in-band comparisons, the final mesh change exceeded 0.5 dB on 736 PO and 26 EFIE samples. Even among the remaining 1,430 PO samples, 596 missed by over 3 dB. At 3.5 and 7 GHz the two measurements differ by more than 3 dB on 36 of 1,444 samples. Their median absolute difference is 0.657 dB. The two full-wave codes differ by a median 0.056 dB, with 29 of 1,444 above 0.5 dB and none above 3 dB. That level of agreement between simulations does not establish the same accuracy against measurements.

**Independent check.** Codex wrote the [electric field integral equation solver](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell) separately from GRIM. It uses Galerkin RWG currents with 6,804 unknowns on the last surface. Local mesh changes and comparison with UT's ARCHIE-AIM are numerical checks. Neither supplies the experimental reference. Both can be sensitive to near-null levels. The 1,240-triangle calculation at 10.25 GHz is particularly poorly resolved.

## Measured and calculated sources

- The [Austin RCS Benchmark Suite](https://doi.org/10.21227/tbn0-sv67) lists CC BY 4.0 on DataPort, whose file links require subscription. The actual files used here came from the [authors' public GitHub release](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks), with [the UT Austin license](AUSTIN_LICENSE.txt) checked before downloading data. Its terms accompany all copies in this directory. No additional restrictions are imposed.
- In [IIIA](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks/Problem%20III-Almonds/Problem%20Set%20IIIA-PEC%20Almonds), `meas.m1` and `meas.m2` contain physical [Rye Canyon measurements by Kelley et al.](https://doi.org/10.1109/MAP.2019.2955702). `ref` contains simulations made at UT Austin with ARCHIE-AIM on a roughly 0.6 mm mean edge mesh. For both types we read the frequency and angles directly. Every second measured sample on the 0.25° grid coincides with the benchmark's 0.5° grid. No angular fitting, interpolation or level calibration was used.
- The inventory also verifies the contents of the [aircraft sets](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks/Problem%20IV-PRIME%20Aircrafts) associated with the [EXPEDITE-RCS work](https://doi.org/10.47037/2020.ACES.J.351173). IVA (closed, PEC), IVB (closed, resin) and IVC (open, PEC) contain 14, 8 and 14 measurement files, plus 8, 8 and 10 calculated files. A file is one polarization cut. These counts describe the checked archive contents only. The frequency column can refer to the scaled equivalent for some aircraft files. The internal descriptors specify the physical model sizes.
- The original [Woo et al. EMCC measurements](https://doi.org/10.1109/74.210840) are distinct from Kelley et al.'s later tests of the same nominal almond geometry. The [NASA catalog](https://ntrs.nasa.gov/citations/19930051013) lists the almond, ogive, double ogive, cone-sphere and cone-sphere with a gap as measured. Its record provides metadata only. I could not verify an openly licensed source for those original numerical measurements. No originals were copied and no error against those five EMCC datasets is claimed.

## Repeat

From the review branch with the pinned GRIM sources, Linux, Python 3.12, project dependencies, g++ and network access to raw.githubusercontent.com, run

```bash
bash PO_REVIEW_2/R5/repeat.sh
```

The script checks the application diff, verifies source hashes, compiles the independent kernel in a temporary directory and regenerates the CSVs and plots here. The run used NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8, one BLAS thread and one PO worker. Expect several minutes. No application files are edited.

## Azimuth cuts

![3.5 GHz](azimuth_3.5.png)
![5.125 GHz](azimuth_5.125.png)
![7 GHz](azimuth_7.png)
![10.25 GHz, additional check](azimuth_10.25.png)
