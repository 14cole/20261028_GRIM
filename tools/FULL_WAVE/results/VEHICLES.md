# Four original drawings, one missing fin and one physical layer

[Review input tree](https://github.com/14cole/20261028_GRIM/tree/3a24b0fa18d9957d63466f554bdc97f2c4ed7163/orchestration/reviews/accuracy_goal) at `3a24b0fa18d9957d63466f554bdc97f2c4ed7163`. [Input digests and axes](vehicle_inputs.json). [Supplied F arrays](vehicle_controls.npz). Each grid contains all 724 monostatic directions. Use VV and HH for the comparisons with archived fields. Preserve both complex cross channels for the mesh comparisons.

**Absolute threshold.** Compute σ = 4π|F|² in m². If the comparison value is at least −40 dBsm, count a miss for an absolute difference greater than 3 dB. Otherwise count a miss if the test reaches or exceeds −40 dBsm. A crossing from below counts even for a difference smaller than 3 dB. A weak look can get arbitrarily weaker. Worst dB and the percentage within 1 dB cover the first group only. Complex is max |F − F₀| divided by max |F₀|, across all listed channels in one run. Combined rows take the worst of these fractions and pool the sample counts.

[Every miss](vehicle_misses.csv) gives the zero-based sample row, nose angle, tab azimuth, elevation, channel, control and computed levels, signed error, reason and complex difference magnitude in meters. [Machine-readable scores](vehicle_scores.csv) and [all run warnings](vehicle_alerts.csv) accompany it. Group prefixes keep repeats separate. No run uses a mixture of samples from competing grids.

The arrays have rows in increasing elevation 0°, 10°, 20°, 30°. Within each cut the azimuth decreases from 90° to −90°, or 0° to 180° from the nose. The input coordinates are rotated from (x,y,z) to (y,z,x) to match the tab. The public GRIM archive uses ascending azimuth. Both vertical signs cancel in VV. Surface impedance is 1.4 + 65j Ω. For body-only cases, faces with a vertex beyond the polygonal barrel by more than 0.1 mm are bare. The reference solutions are the review’s high-resolution numerical controls. Some of the new meshes have more currents than these controls. Geometry and discretization uncertainty remain on both sides of the comparison.

Use the four CAD files unchanged in these comparisons. The initial grid requests 0.115 wavelengths at 1.5 GHz and 0.154 at 3 GHz with edge grading 0.50. The second uses fine quadrature, 0.085 and 0.115 wavelengths, grading 0.425. Both refine fins and tips. The bare combined equation has magnetic weight 0.01. The impedance equation uses separate electric and magnetic currents. See `checks/vehicles.py`.

### Geometry and paired grid definitions

For `seven` remove the +x aft fin on the 84 in canards drawing in its original frame. Repair the opening on the two original polygon flats, then retain the +y half and its mirror to remove small triangulation asymmetries. The intact mirrored skin differs by up to 0.126924 mm in two-way sampling at CAD vertices, edge midpoints and centroids. The modified skin has 2,120 faces and one detected mirror, y = 0. The closed volume fell by 214.18 cm³. PEC and full impedance coverage use the same underlying geometry. The constitutive law can change the automatic mesh.

For `layer` use the repository’s 100 in scaled finned rocket (`rocket.stl`) with a conformal 2 mm dielectric on PEC, relative ε = 2.72 − 0.08j and μ = 1. Resolve both surfaces by transmission equations. At sharp edges cap miters beyond three thicknesses. These are physical changes at the edges. For both sets, A requests 0.240 wavelengths and B 0.208 using survey quadrature. The layer target accounts for its shorter wavelength. A is coarser than survey. Agreement between the two meshes cannot establish the error against truth. See `checks/vehicle_sizes.py`.

### Resources and checks

Use four native workers and four BLAS threads, one process per measurement. Linux has a four-core quota and a 16 GiB memory ceiling, shared with short development checks. Windows uses hosted x64 runners. Wall and process CPU seconds include preparation by the solver, meshing, assembly, solution and field evaluation. They exclude fixture preparation, GRIM export and reload. Peak MiB is the process high-water mark through the solve, RSS on Linux and working set on Windows. Scratch GB is the maximum logical temporary file extent in decimal GB. It excludes grid files and includes reused extents only once. See each `scratch_io` record for cumulative reads and writes. Residual is a projected check on the solved equations. Inside is maximum sampled interior electric field relative to incidence, where available. Neither is a bound on RCS error.

| Host | OS | CPU | Threads | Python | NumPy | SciPy |
|---|---|---|---:|---|---|---|
| H1 | linux | AMD EPYC 9V74 80-Core Processor | 4 | 3.12.14 | 2.3.5 | 1.17.0 |
| H2 | win32 | AMD EPYC 9V74 80-Core Processor | 4 | 3.11.9 | 2.4.6 | 1.17.1 |
| H3 | win32 | INTEL(R) XEON(R) PLATINUM 8573C | 4 | 3.11.9 | 2.4.6 | 1.17.1 |
| H4 | win32 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 4 | 3.11.9 | 2.4.6 | 1.17.1 |
| H5 | win32 | AMD EPYC 7763 64-Core Processor | 4 | 3.11.9 | 2.4.6 | 1.17.1 |
| H6 | win32 | AMD EPYC 9V45 96-Core Processor | 4 | 3.11.9 | 2.4.6 | 1.17.1 |

## Linux repeat of complete cases

[Records](vehicle_linux.jsonl) and [all complex fields](vehicle_linux.npz).

| Test | Host | Currents | Sectors | Wall s | CPU s | Peak MiB | Scratch GB | Residual | Inside | Alerts |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cruise-pec-1.5 | H1 | 19,836 | 1 | 446.54 | 1433.95 | 1697.9 | 1.024 | 7.521e-06 | 0.02354 | 1 |
| seven-pec-3-A | H1 | 9,357 | 2 | 53.27 | 180.73 | 311.2 | 0.337 | 9.172e-06 | 0.1692 | 5 |
| seven-pec-3-B | H1 | 13,017 | 2 | 118.69 | 376.85 | 418.6 | 0.670 | 1.027e-05 | 0.09601 | 2 |

### Against supplied controls

| Test | Control | ≥−40 | ≤1 dB % | >3 dB | Worst dB | Below −40 | Crossed −40 | Total misses | Complex |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| cruise-pec-1.5 | 34,644 currents | 1,447 | 99.378 | 0 | 2.1967 | 1 | 0 | 0 | 0.0056948 |

### Mesh differences

B is the finer comparison mesh. No truth field is available. The two-channel row is a subset of the four-channel row. The CSV counts each sample once.

| Test | Control | ≥−40 | ≤1 dB % | >3 dB | Worst dB | Below −40 | Crossed −40 | Total misses | Complex |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| seven-pec-3-A all | seven-pec-3-B | 2,829 | 90.385 | 19 | 6.3558 | 67 | 17 | 36 | 0.0060567 |
| seven-pec-3-A VV HH | seven-pec-3-B | 1,442 | 94.730 | 5 | 4.9496 | 6 | 3 | 8 | 0.0060567 |

## Windows, original drawings

[Actions run 53196513217](https://github.com/14cole/20261028_GRIM/actions/runs/53196513217) at `4cb270db160b7f7ce2aefed4118367499bec19ff`.
Every entry has its own process. Different jobs can have different host CPUs.

[Records](vehicle_review.jsonl) and [all complex fields](vehicle_review.npz).

| Test | Host | Currents | Sectors | Wall s | CPU s | Peak MiB | Scratch GB | Residual | Inside | Alerts |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| canards-pec-1.5 | H2 | 15,201 | 1 | 71.38 | 206.05 | 1150.0 | 0.589 | 4.529e-06 | 0.02097 | 1 |
| canards-pec-3 | H2 | 29,412 | 1 | 233.35 | 703.34 | 3116.8 | 1.976 | 9.063e-06 | 0.04684 | 1 |
| codex-pec-1.5 | H3 | 13,317 | 1 | 42.78 | 96.83 | 819.9 | 0.379 | 6.543e-06 | 0.02157 | 1 |
| codex-pec-3 | H3 | 28,251 | 1 | 162.39 | 390.59 | 2496.8 | 1.468 | 6.177e-06 | 0.05834 | 1 |
| cruciform-pec-1.5 | H4 | 25,056 | 1 | 232.99 | 654.88 | 2559.7 | 1.580 | 6.475e-06 | 0.02064 | 1 |
| cruciform-pec-3 | H4 | 47,673 | 1 | 812.88 | 2426.61 | 7227.3 | 5.459 | 9.937e-06 | 0.06114 | 1 |
| cruise-pec-1.5 | H2 | 19,836 | 1 | 133.84 | 402.41 | 1744.9 | 1.026 | 8.623e-06 | 0.02354 | 1 |
| cruise-pec-3 | H2 | 39,717 | 1 | 537.53 | 1710.48 | 5146.1 | 3.753 | 8.978e-06 | 0.05433 | 1 |
| canards-body-1.5 | H3 | 23,999 | 1 | 127.41 | 359.14 | 1508.6 | 0.656 | 9.206e-06 | 0.1036 | 1 |
| canards-all-1.5 | H3 | 30,852 | 1 | 172.87 | 517.78 | 2237.8 | 1.126 | 8.762e-06 | 0.1043 | 1 |
| cruise-body-1.5 | H5 | 32,228 | 1 | 254.41 | 801.38 | 2241.8 | 1.105 | 1.412e-05 | 0.1306 | 1 |
| cruise-all-1.5 | H5 | 40,962 | 1 | 447.61 | 1488.80 | 3478.4 | 2.006 | 1.414e-05 | 0.1265 | 1 |

### Against supplied controls

| Test | Control | ≥−40 | ≤1 dB % | >3 dB | Worst dB | Below −40 | Crossed −40 | Total misses | Complex |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| canards-pec-1.5 | 27,366 currents | 1,447 | 98.687 | 3 | 4.4654 | 1 | 0 | 3 | 0.0057695 |
| canards-pec-3 | 42,720 currents | 1,442 | 97.642 | 2 | 5.2442 | 6 | 2 | 4 | 0.0043569 |
| codex-pec-1.5 | 22,044 currents | 1,446 | 100.000 | 0 | 0.69294 | 2 | 0 | 0 | 0.0034856 |
| codex-pec-3 | 34,872 currents | 1,426 | 98.738 | 0 | 2.7743 | 22 | 1 | 1 | 0.0082191 |
| cruciform-pec-1.5 | 43,932 currents | 1,446 | 97.441 | 3 | 5.3873 | 2 | 2 | 5 | 0.0051244 |
| cruciform-pec-3 | 64,938 currents | 1,441 | 96.391 | 2 | 4.0817 | 7 | 2 | 4 | 0.0052921 |
| cruise-pec-1.5 | 34,644 currents | 1,447 | 99.378 | 0 | 2.1969 | 1 | 0 | 0 | 0.0056949 |
| cruise-pec-3 | 51,180 currents | 1,444 | 98.199 | 2 | 6.891 | 4 | 1 | 3 | 0.0067335 |
| canards-body-1.5 | 31,612 currents | 1,448 | 98.964 | 0 | 2.7917 | 0 | 0 | 0 | 0.0065817 |
| canards-all-1.5 | 40,896 currents | 1,447 | 98.341 | 1 | 4.7233 | 1 | 1 | 2 | 0.0077703 |
| cruise-body-1.5 | 38,348 currents | 1,448 | 98.619 | 2 | 4.7045 | 0 | 0 | 2 | 0.010865 |
| cruise-all-1.5 | 49,512 currents | 1,447 | 98.894 | 0 | 2.7636 | 1 | 0 | 0 | 0.01137 |
| All PEC | supplied | 11,539 | 98.310 | 12 | 6.891 | 45 | 8 | 20 | 0.0082191 |
| All Coated | supplied | 5,790 | 98.705 | 3 | 4.7233 | 2 | 1 | 4 | 0.01137 |
| All cases | supplied | 17,329 | 98.442 | 15 | 6.891 | 47 | 9 | 24 | 0.01137 |

## Windows, original drawings at finer resolution

[Actions run 53197482537](https://github.com/14cole/20261028_GRIM/actions/runs/53197482537) at `97533964922ec9a12d8dd38c6a9c18ac2ccd3e64`.
Every entry has its own process. Different jobs can have different host CPUs.

[Records](vehicle_fine.jsonl) and [all complex fields](vehicle_fine.npz).

| Test | Host | Currents | Sectors | Wall s | CPU s | Peak MiB | Scratch GB | Residual | Inside | Alerts |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fine-canards-pec-1.5 | H6 | 25,872 | 1 | 173.14 | 509.20 | 1954.9 | 1.119 | 8.007e-06 | 0.007984 | 1 |
| fine-canards-pec-3 | H6 | 50,787 | 1 | 450.16 | 1354.47 | 5257.7 | 3.649 | 8.479e-06 | 0.01512 | 1 |
| fine-codex-pec-1.5 | H5 | 22,986 | 1 | 159.49 | 470.84 | 1401.4 | 0.751 | 9.656e-06 | 0.007614 | 1 |
| fine-codex-pec-3 | H5 | 44,556 | 1 | 497.85 | 1512.53 | 3706.9 | 2.487 | 9.864e-06 | 0.03332 | 1 |
| fine-cruciform-pec-1.5 | H3 | 40,050 | 1 | 501.99 | 1483.58 | 3846.1 | 2.597 | 8.663e-06 | 0.007874 | 1 |
| fine-cruciform-pec-3 | H3 | 78,153 | 1 | 1655.33 | 4904.59 | 9530.7 | 8.745 | 1.011e-05 | 0.01896 | 2 |
| fine-cruise-pec-1.5 | H5 | 34,176 | 1 | 434.64 | 1379.30 | 2963.6 | 1.982 | 1.109e-05 | 0.00925 | 1 |
| fine-cruise-pec-3 | H5 | 69,375 | 1 | 1684.51 | 5573.95 | 8689.1 | 8.275 | 1.165e-05 | 0.02462 | 1 |
| fine-canards-body-1.5 | H3 | 41,656 | 1 | 613.29 | 1939.80 | 2481.5 | 1.174 | 1.21e-05 | 0.05349 | 1 |
| fine-canards-all-1.5 | H3 | 52,920 | 1 | 736.81 | 2413.16 | 3729.4 | 1.960 | 1.13e-05 | 0.05358 | 1 |
| fine-cruise-body-1.5 | H2 | 55,953 | 1 | 750.85 | 2506.64 | 3823.4 | 2.050 | 1.353e-05 | 0.07359 | 1 |
| fine-cruise-all-1.5 | H2 | 69,684 | 1 | 958.59 | 3290.80 | 5547.1 | 3.241 | 1.169e-05 | 0.07692 | 1 |

### Against supplied controls

| Test | Control | ≥−40 | ≤1 dB % | >3 dB | Worst dB | Below −40 | Crossed −40 | Total misses | Complex |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| fine-canards-pec-1.5 | 27,366 currents | 1,447 | 99.171 | 0 | 2.7892 | 1 | 0 | 0 | 0.0037297 |
| fine-canards-pec-3 | 42,720 currents | 1,442 | 98.960 | 0 | 2.3393 | 6 | 2 | 2 | 0.0029332 |
| fine-codex-pec-1.5 | 22,044 currents | 1,446 | 100.000 | 0 | 0.51916 | 2 | 0 | 0 | 0.0032313 |
| fine-codex-pec-3 | 34,872 currents | 1,426 | 99.088 | 0 | 2.6309 | 22 | 0 | 0 | 0.0081832 |
| fine-cruciform-pec-1.5 | 43,932 currents | 1,446 | 98.479 | 0 | 2.6436 | 2 | 1 | 1 | 0.0034285 |
| fine-cruciform-pec-3 | 64,938 currents | 1,441 | 97.432 | 1 | 3.7631 | 7 | 2 | 3 | 0.0048436 |
| fine-cruise-pec-1.5 | 34,644 currents | 1,447 | 99.862 | 0 | 1.4553 | 1 | 0 | 0 | 0.0035132 |
| fine-cruise-pec-3 | 51,180 currents | 1,444 | 99.100 | 1 | 3.7161 | 4 | 0 | 1 | 0.0048402 |
| fine-canards-body-1.5 | 31,612 currents | 1,448 | 99.033 | 0 | 2.104 | 0 | 0 | 0 | 0.0054682 |
| fine-canards-all-1.5 | 40,896 currents | 1,447 | 98.825 | 1 | 3.3433 | 1 | 1 | 2 | 0.0066523 |
| fine-cruise-body-1.5 | 38,348 currents | 1,448 | 99.240 | 0 | 2.2745 | 0 | 0 | 0 | 0.010048 |
| fine-cruise-all-1.5 | 49,512 currents | 1,447 | 99.378 | 0 | 2.4855 | 1 | 0 | 0 | 0.0085062 |
| All PEC | supplied | 11,539 | 99.012 | 2 | 3.7631 | 45 | 5 | 7 | 0.0081832 |
| All Coated | supplied | 5,790 | 99.119 | 1 | 3.3433 | 2 | 1 | 2 | 0.010048 |
| All cases | supplied | 17,329 | 99.048 | 3 | 3.7631 | 47 | 6 | 9 | 0.010048 |

## One missing fin at three frequencies

[Actions run 53197012577](https://github.com/14cole/20261028_GRIM/actions/runs/53197012577) at `0ed9adf4cb24221e88957b5b6c4530ef4c7ab6fc`.
Every entry has its own process. Different jobs can have different host CPUs.

[Records](vehicle_pairs.jsonl) and [all complex fields](vehicle_pairs.npz).

| Test | Host | Currents | Sectors | Wall s | CPU s | Peak MiB | Scratch GB | Residual | Inside | Alerts |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| seven-pec-3-A | H2 | 9,357 | 2 | 18.60 | 46.91 | 334.7 | 0.337 | 9.355e-06 | 0.1692 | 5 |
| seven-pec-3-B | H2 | 13,017 | 2 | 30.31 | 73.41 | 450.2 | 0.671 | 1.085e-05 | 0.09601 | 2 |
| seven-pec-6-A | H2 | 36,144 | 2 | 121.66 | 334.88 | 1490.3 | 2.299 | 1.649e-05 | 0.3353 | 4 |
| seven-pec-6-B | H2 | 50,094 | 2 | 215.56 | 614.16 | 2148.8 | 3.340 | 1.726e-05 | 0.1702 | 3 |
| seven-pec-10-A | H2 | 96,012 | 2 | 875.00 | 2634.55 | 5373.4 | 7.748 | 2.2e-05 | 0.639 | 3 |
| seven-pec-10-B | H2 | 129,510 | 2 | 1426.30 | 4281.20 | 7877.6 | 11.264 | 2.37e-05 | 0.2935 | 2 |
| seven-all-3-A | H2 | 19,230 | 2 | 46.65 | 131.16 | 544.1 | 0.578 | 1.323e-05 | 0.3801 | 5 |
| seven-all-3-B | H2 | 27,102 | 2 | 75.38 | 213.83 | 735.8 | 0.844 | 1.599e-05 | 0.2896 | 3 |
| seven-all-6-A | H5 | 74,028 | 2 | 446.68 | 1392.20 | 3361.1 | 2.936 | 1.849e-05 | 0.9047 | 4 |
| seven-all-6-B | H5 | 103,212 | 2 | 815.85 | 2600.28 | 5000.8 | 4.386 | 2.428e-05 | 0.4248 | 3 |
| seven-all-10-A | H3 | 197,544 | 2 | 3360.99 | 9239.66 | 9486.4 | 13.290 | 2.021e-05 | 0.6848 | 3 |
| seven-all-10-B | H5 | 267,912 | 2 | 8806.31 | 23132.02 | 9330.0 | 26.420 | 2.431e-05 | 0.5296 | 4 |

### Mesh differences

B is the finer comparison mesh. No truth field is available. The two-channel row is a subset of the four-channel row. The CSV counts each sample once.

| Test | Control | ≥−40 | ≤1 dB % | >3 dB | Worst dB | Below −40 | Crossed −40 | Total misses | Complex |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| seven-pec-3-A all | seven-pec-3-B | 2,829 | 90.385 | 19 | 6.3554 | 67 | 17 | 36 | 0.0060566 |
| seven-pec-3-A VV HH | seven-pec-3-B | 1,442 | 94.730 | 5 | 4.9497 | 6 | 3 | 8 | 0.0060566 |
| seven-pec-6-A all | seven-pec-6-B | 2,741 | 87.523 | 33 | 12.34 | 155 | 17 | 50 | 0.002821 |
| seven-pec-6-A VV HH | seven-pec-6-B | 1,439 | 94.024 | 9 | 12.34 | 9 | 1 | 10 | 0.002821 |
| seven-pec-10-A all | seven-pec-10-B | 2,648 | 84.026 | 49 | 10.416 | 248 | 42 | 91 | 0.0072446 |
| seven-pec-10-A VV HH | seven-pec-10-B | 1,442 | 89.043 | 18 | 10.416 | 6 | 4 | 22 | 0.0072446 |
| seven-all-3-A all | seven-all-3-B | 2,848 | 87.956 | 41 | 12.443 | 48 | 9 | 50 | 0.0094664 |
| seven-all-3-A VV HH | seven-all-3-B | 1,446 | 88.174 | 19 | 12.443 | 2 | 1 | 20 | 0.0094664 |
| seven-all-6-A all | seven-all-6-B | 2,797 | 79.192 | 93 | 18.585 | 99 | 21 | 114 | 0.0082443 |
| seven-all-6-A VV HH | seven-all-6-B | 1,444 | 86.911 | 22 | 7.6748 | 4 | 3 | 25 | 0.0082443 |
| seven-all-10-A all | seven-all-10-B | 2,725 | 73.688 | 124 | 26.934 | 171 | 40 | 164 | 0.0079502 |
| seven-all-10-A VV HH | seven-all-10-B | 1,443 | 82.467 | 36 | 14.968 | 5 | 4 | 40 | 0.0079502 |

## Explicit dielectric layer at 3 GHz

[Actions run 53197012577](https://github.com/14cole/20261028_GRIM/actions/runs/53197012577) at `0ed9adf4cb24221e88957b5b6c4530ef4c7ab6fc`.
Every entry has its own process. Different jobs can have different host CPUs.

[Records](vehicle_layer.jsonl) and [all complex fields](vehicle_layer.npz).

| Test | Host | Currents | Sectors | Wall s | CPU s | Peak MiB | Scratch GB | Residual | Inside | Alerts |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| layer-3-A | H2 | 130,632 | 8 | 409.51 | 1277.73 | 3888.2 | 4.879 | 2.439e-05 | 0.007288 | 4 |
| layer-3-B | H2 | 182,364 | 8 | 732.14 | 2323.20 | 5954.1 | 7.291 | 2.944e-05 | 0.006943 | 3 |

### Mesh differences

B is the finer comparison mesh. No truth field is available. The two-channel row is a subset of the four-channel row. The CSV counts each sample once.

| Test | Control | ≥−40 | ≤1 dB % | >3 dB | Worst dB | Below −40 | Crossed −40 | Total misses | Complex |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| layer-3-A all | layer-3-B | 2,516 | 95.747 | 12 | 10.045 | 380 | 1 | 13 | 0.0067342 |
| layer-3-A VV HH | layer-3-B | 1,442 | 97.295 | 2 | 10.045 | 6 | 1 | 3 | 0.0067342 |

The coating depth is nominal. At a sharp corner the beveled mesh cannot keep an exact 2 mm normal offset everywhere. The solver recorded the following geometry checks on the remeshed supports.

* layer-3-A — Beveled 256 convex edges at 264 ridge vertices. Maximum offset 2.9211 times depth. Normal advance 0.94892 to 1.0956 times depth.
* layer-3-B — Beveled 256 convex edges at 264 ridge vertices. Maximum offset 2.9268 times depth. Normal advance 0.95063 to 1.0925 times depth.

## Same input on both platforms

Linux against Windows, all channels. Mesh counts can agree even if coordinates or current ordering differ. This tests repeatability, independent of truth.

| Test | Control | ≥−40 | ≤1 dB % | >3 dB | Worst dB | Below −40 | Crossed −40 | Total misses | Complex |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| cruise-pec-1.5 | review | 2,515 | 100.000 | 0 | 0.00073364 | 381 | 0 | 0 | 8.3781e-07 |
| seven-pec-3-A | pairs | 2,836 | 100.000 | 0 | 0.00099098 | 60 | 0 | 0 | 4.8822e-07 |
| seven-pec-3-B | pairs | 2,829 | 100.000 | 0 | 0.0011275 | 67 | 0 | 0 | 6.4927e-07 |

## Repeat

Run from `tools/FULL_WAVE` in the repository. Recreate the retained report with `python -m checks.vehicle_report` offline. To reproduce new measurements on either system use the commands below. The first command needs Git access to the public repository.

~~~sh
python -m checks.vehicles fetch
python -m checks.vehicle_runs review
python -m checks.vehicle_runs fine
python -m checks.vehicle_runs seven-pec-3-A seven-pec-3-B seven-all-3-A seven-all-3-B
python -m checks.vehicle_runs seven-pec-6-A seven-pec-6-B seven-all-6-A seven-all-6-B
python -m checks.vehicle_runs seven-pec-10-A seven-pec-10-B seven-all-10-A seven-all-10-B
python -m checks.vehicle_runs layer-3-A layer-3-B
python -m checks.vehicle_report local
~~~

A single tag also works, for example `python -m checks.vehicles seven-all-10-B plan` for the estimate and `python -m checks.vehicle_runs seven-all-10-B` for the actual solve. The driver tests the GRIM archive after timing and prints compressed fields for CI. Local grids and the fresh score files are in `scratch/vehicles`. The full-scale timings can take hours. Use a local drive with free space for the forecast or accept a possible cap refusal. A preflight estimate is never counted as a solve.

To import CI measurements, save each timing-step log including all `FW_VEH` lines as `scratch/vehicles/winJOB.packet`. See the run and job identifiers in the JSONL records. Generate the corresponding archives with these commands.

~~~sh
python -m checks.vehicle_archive review 164733678927 164733678931 164733678933 164733678992 164733679026 164733679085
python -m checks.vehicle_archive fine 164736731554 164736731569 164736731743 164736731753 164736731759 164736731808
python -m checks.vehicle_archive pairs 164735234321 164735234415 164735234461 164735234474 164735234517 164735234612 164735234710
python -m checks.vehicle_archive layer 164735234511
~~~
