# Current solver on the 100 inch finned body

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS workers. Fresh process per sweep. Short lower-priority numerical checks and report generation shared the host for parts of the default and tight runs. Wall time covers the solve and scoring, including remeshing, assembly, factorization and every field on a 360-azimuth cut at zero elevation. Peak memory is resident MiB. Each solver receives the same GRIM assembly example. Use the external default from [MATCHED](MATCHED.md) without changing its code. The [archived amplitudes](current_fields.csv) for the revised solver use a stable edge priority on equal keys. This can change the mesh from the historical Linux measurements. [Every change over 1 dB](current_misses.csv) includes weak samples.

**Absolute physical error is unknown.** The original finer controls are taken from [MATCHED](MATCHED.md). Tight is a new control with the current mesh generator. Both are computed by FULL_WAVE and can share bias. Weak and main refer to the reference VV and HH magnitudes below and through −40 dB relative to the joint peak at one frequency. ΔF is the largest complex discrepancy divided by that peak. Cross is the largest absolute cross-polar field at a symmetry null, in meters.

Default uses the public settings. Lean uses a slightly coarser bulk target with rim grading. Coarse uses survey sizing. Tight applies higher quadrature, a shorter edge and explicit fin refinement. See [the full options](../checks/current.py). Show the external-default time ratio only when the indicated solver is at least as accurate on all six criteria in MATCHED, including phase-sensitive error. The last table separately uses the scaled comparison runs where available.

## Against original

| GHz | Run | Method | Currents | s | MiB | Ratio | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF / peak | Cross m |
|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | External | external | 11,343 | 42.25 | 1333.8 | – | 716 | 92.18% | 9 | 12.2510 | 4 | 0 | 2.9503 | 0.01489 | 0.0003161 |
| 1.5 | default | dense | 14,544 | 10.31 | 678.9 | 4.10× | 716 | 99.44% | 0 | 1.2215 | 4 | 0 | 1.1053 | 0.004485 | 4.053e-16 |
| 1.5 | lean | axial | 10,440 | 8.12 | 300.4 | – | 716 | 98.32% | 0 | 2.0356 | 4 | 2 | 4.1113 | 0.006962 | 3.425e-16 |
| 1.5 | coarse | axial | 6,612 | 3.80 | 263.4 | – | 716 | 89.39% | 8 | 6.5064 | 4 | 2 | 3.9632 | 0.0202 | 5.306e-16 |
| 1.5 | tight | axial | 27,180 | 33.71 | 558.6 | 1.25× | 716 | 100.00% | 0 | 0.6132 | 4 | 0 | 1.4197 | 0.001687 | 2.998e-16 |
| 1.5 | checked | dense | 23,112 | 135.42 | 1497.4 | 0.31× | 716 | 100.00% | 0 | 0.6218 | 4 | 0 | 0.6231 | 0.001679 | 2.576e-16 |
| 3 | External | external | 24,156 | 265.92 | 5162.1 | – | 648 | 79.48% | 6 | 4.0364 | 72 | 26 | 13.3121 | 0.01095 | 0.0005836 |
| 3 | default | axial | 44,748 | 56.66 | 1713.3 | 4.69× | 648 | 99.38% | 0 | 1.2834 | 72 | 2 | 3.3203 | 0.00293 | 7.981e-16 |
| 3 | lean | axial | 35,892 | 36.19 | 1304.6 | 7.35× | 648 | 99.69% | 0 | 1.3078 | 72 | 2 | 4.9817 | 0.003951 | 7.437e-16 |
| 3 | coarse | axial | 24,744 | 18.56 | 870.1 | – | 648 | 86.73% | 4 | 3.9840 | 72 | 22 | 14.4447 | 0.007503 | 7.157e-16 |
| 3 | tight | axial | 94,488 | 197.04 | 1778.2 | 1.35× | 648 | 100.00% | 0 | 0.8710 | 72 | 4 | 8.3088 | 0.002046 | 6.163e-16 |
| 3 | checked | axial | 75,996 | 838.22 | 2959.1 | 0.32× | 648 | 100.00% | 0 | 0.7791 | 72 | 4 | 8.6445 | 0.00184 | 5.315e-16 |
| 4 | External | external | 35,343 | 761.04 | 10476.9 | – | 512 | 89.84% | 4 | 4.1043 | 208 | 43 | 13.2320 | 0.007741 | 0.0008894 |
| 4 | default | axial | 78,852 | 113.65 | 3245.5 | 6.70× | 512 | 100.00% | 0 | 0.7673 | 208 | 4 | 3.4091 | 0.001435 | 9.911e-16 |
| 4 | lean | axial | 57,912 | 66.02 | 2477.4 | 11.53× | 512 | 99.22% | 0 | 2.7307 | 208 | 4 | 4.7729 | 0.003046 | 1.134e-15 |
| 4 | coarse | axial | 37,488 | 32.51 | 1432.3 | 23.41× | 512 | 94.92% | 0 | 2.1937 | 208 | 36 | 5.9154 | 0.005289 | 1.321e-15 |
| 4 | tight | axial | 147,348 | 479.73 | 2650.0 | 1.59× | 512 | 100.00% | 0 | 0.4331 | 208 | 2 | 3.3844 | 0.001018 | 9.032e-16 |
| 4 | checked | axial | 131,664 | 1943.78 | 6090.9 | 0.39× | 512 | 100.00% | 0 | 0.2840 | 208 | 0 | 2.2047 | 0.000934 | 6.053e-16 |

## Against tight

| GHz | Run | Method | Currents | s | MiB | Ratio | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF / peak | Cross m |
|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | External | external | 11,343 | 42.25 | 1333.8 | – | 716 | 92.04% | 10 | 12.4396 | 4 | 0 | 2.9367 | 0.0158 | 0.0003161 |
| 1.5 | default | dense | 14,544 | 10.31 | 678.9 | 4.10× | 716 | 99.16% | 0 | 1.4037 | 4 | 0 | 1.3083 | 0.005018 | 4.053e-16 |
| 1.5 | lean | axial | 10,440 | 8.12 | 300.4 | 5.20× | 716 | 98.60% | 0 | 1.8433 | 4 | 0 | 2.6916 | 0.007588 | 3.425e-16 |
| 1.5 | coarse | axial | 6,612 | 3.80 | 263.4 | – | 716 | 91.06% | 8 | 6.6949 | 4 | 0 | 2.5435 | 0.02092 | 5.306e-16 |
| 1.5 | checked | dense | 23,112 | 135.42 | 1497.4 | 0.31× | 716 | 100.00% | 0 | 0.5422 | 4 | 0 | 0.7966 | 0.001851 | 2.576e-16 |
| 3 | External | external | 24,156 | 265.92 | 5162.1 | – | 656 | 76.07% | 14 | 8.2499 | 64 | 26 | 16.1121 | 0.0123 | 0.0005836 |
| 3 | default | axial | 44,748 | 56.66 | 1713.3 | 4.69× | 656 | 99.39% | 0 | 1.4818 | 64 | 6 | 5.7462 | 0.002814 | 7.981e-16 |
| 3 | lean | axial | 35,892 | 36.19 | 1304.6 | 7.35× | 656 | 99.39% | 0 | 1.5062 | 64 | 6 | 5.7423 | 0.003445 | 7.437e-16 |
| 3 | coarse | axial | 24,744 | 18.56 | 870.1 | 14.33× | 656 | 81.40% | 8 | 6.5469 | 64 | 22 | 10.8309 | 0.008195 | 7.157e-16 |
| 3 | checked | axial | 75,996 | 838.22 | 2959.1 | 0.32× | 656 | 100.00% | 0 | 0.3602 | 64 | 0 | 1.5247 | 0.001038 | 5.315e-16 |
| 4 | External | external | 35,343 | 761.04 | 10476.9 | – | 514 | 88.72% | 3 | 4.0665 | 206 | 51 | 12.0943 | 0.008703 | 0.0008894 |
| 4 | default | axial | 78,852 | 113.65 | 3245.5 | 6.70× | 514 | 100.00% | 0 | 0.8440 | 206 | 0 | 2.8290 | 0.001499 | 9.911e-16 |
| 4 | lean | axial | 57,912 | 66.02 | 2477.4 | 11.53× | 514 | 99.61% | 0 | 1.0998 | 206 | 8 | 4.7665 | 0.00336 | 1.134e-15 |
| 4 | coarse | axial | 37,488 | 32.51 | 1432.3 | 23.41× | 514 | 94.16% | 0 | 2.2704 | 206 | 40 | 6.9809 | 0.005578 | 1.321e-15 |
| 4 | checked | axial | 131,664 | 1943.78 | 6090.9 | 0.39× | 514 | 100.00% | 0 | 0.3275 | 206 | 0 | 1.1796 | 0.000503 | 6.053e-16 |

## Sensitivity to the control

A sample can cross the floor just because the control changes. Apply the −40 dB test to each control with its own joint peak. Divide the samples according to whether they are above or at both floors, just one, or neither. Compare the two control magnitudes directly in dB. Where they differ by more than 6 dB no prediction can be within 3 dB of both. The last two columns show the worst public default difference to either control among those samples. The weak group is included. [Individual cases over 1 dB](current_controls.csv).

| GHz | Floors met | Samples | Control >1 | >3 | >6 | Worst dB | Look | Default worst dB | Default >3 |
|---:|:---|---:|---:|---:|---:|---:|:---|---:|---:|
| 1.5 | Both | 716 | 0 | 0 | 0 | 0.6132 | 304° HH | 1.4037 | 0 |
| 1.5 | Neither | 4 | 2 | 0 | 0 | 1.4197 | 313° HH | 1.3083 | 0 |
| 3 | Both | 648 | 0 | 0 | 0 | 0.8710 | 26° HH | 1.4818 | 0 |
| 3 | One | 8 | 2 | 0 | 0 | 1.4718 | 217° VV | 0.9721 | 0 |
| 3 | Neither | 64 | 14 | 4 | 2 | 8.3088 | 49° HH | 5.7462 | 6 |
| 4 | Both | 508 | 0 | 0 | 0 | 0.4331 | 29° VV | 0.8440 | 0 |
| 4 | One | 10 | 0 | 0 | 0 | 0.3130 | 210° VV | 0.5090 | 0 |
| 4 | Neither | 202 | 20 | 2 | 0 | 3.3844 | 29° HH | 3.4091 | 4 |

## Resource estimates and diagnostics

Compare memory estimates in decimal GB with process RSS above. Disk is peak scratch in decimal GB, including factors where applicable. The projected residual and sampled interior cancellation are diagnostics. Neither bounds the error at a weak look.

| GHz | Label | Estimate s | Estimate GB | Scratch GB | Max interior | Residual | Warnings |
|---:|:---|---:|---:|---:|---:|---:|:---|
| 1.5 | default | 9.8 | 1.00 | 0.000 | 0.02607 | 4.112e-12 | – |
| 3 | default | 62.7 | 3.42 | 0.000 | 0.1086 | 5.042e-06 | – |
| 4 | default | 166.4 | 6.65 | 0.000 | 0.2388 | 6.338e-06 | Exterior fields fail to cancel inside the body (maximum 0.239 times the incident field). Check mesh resolution, resonances and material interfaces |
| 1.5 | lean | 7.4 | 0.61 | 0.000 | 0.05195 | 3.423e-06 | – |
| 3 | lean | 43.8 | 2.66 | 0.000 | 0.04464 | 5.108e-06 | – |
| 4 | lean | 96.2 | 4.61 | 0.000 | 0.2294 | 6.762e-06 | Exterior fields fail to cancel inside the body (maximum 0.229 times the incident field). Check mesh resolution, resonances and material interfaces |
| 1.5 | coarse | 4.2 | 0.51 | 0.000 | 0.06069 | 2.281e-06 | Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh |
| 3 | coarse | 37.4 | 1.72 | 0.000 | 0.2049 | 4.618e-06 | Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh / Exterior fields fail to cancel inside the body (maximum 0.205 times the incident field). Check mesh resolution, resonances and material interfaces |
| 4 | coarse | 81.3 | 2.79 | 0.000 | 0.1455 | 5.209e-06 | Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh |
| 1.5 | tight | 114.7 | 1.06 | 0.434 | 0.0124 | 4.319e-06 | – |
| 3 | tight | 1360.9 | 3.47 | 2.558 | 0.01111 | 5.844e-06 | – |
| 4 | tight | 3358.6 | 5.21 | 4.523 | 0.02379 | 5.8e-06 | – |
| 1.5 | checked | 78.6 | 2.21 | 0.000 | 0.01078 | 1.894e-10 | 2 samples differ by over 1 dB under refinement / 2 additional samples passed the magnitude check but changed in phase enough to exceed the local complex tolerance / Geometry sensitivity at 68 samples near larger returns. Check HH at az 182, el 0 degrees and inspect fullwave.review --motion |
| 3 | checked | 881.0 | 6.36 | 0.000 | 0.01603 | 5.911e-06 | 2 samples differ by over 1 dB under refinement / 8 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement / 4 additional samples passed the magnitude check but changed in phase enough to exceed the local complex tolerance / Geometry sensitivity at 30 samples near larger returns. Check HH at az 182, el 0 degrees and inspect fullwave.review --motion |
| 4 | checked | 2651.8 | 12.39 | 0.000 | 0.01834 | 7.826e-06 | 6 additional samples are sensitive to mesh changes at nearby angles. Check these small returns against an independent control / 2 samples differ by over 1 dB under refinement / 10 additional samples passed the magnitude check but changed in phase enough to exceed the local complex tolerance / Geometry sensitivity at 14 samples near larger returns. Check HH at az 251, el 0 degrees and inspect fullwave.review --motion |

## Common accuracy criteria

Band requires all samples through the floor within 3 dB and at least 99% within 1 dB. All adds a 3 dB limit below the floor. The 3 dB only row requires this limit at every look with no 1 dB threshold. Fast external requires matching or beating the six errors for the fastest comparison code run even when its errors are large. Exclude the tight control from the speed search. Ratios divide external by FULL_WAVE. A dash means there was no qualifying run.

Include the additional external resolution settings in [EQUAL](EQUAL.md) when searching for the fastest case on this CPU.

| GHz | Control | Test | External | FULL_WAVE | Time ratio | RAM ratio |
|---:|:---|:---|:---|:---|---:|---:|
| 1.5 | original | Band | – | default (10.31 s, 678.9 MiB) | – | – |
| 1.5 | original | All | – | default (10.31 s, 678.9 MiB) | – | – |
| 1.5 | original | 3 dB only | ×0.65 (346.68 s, 6157.3 MiB) | default (10.31 s, 678.9 MiB) | 33.64× | 9.07× |
| 1.5 | original | Fast external | ×1.3 (15.41 s, 686.5 MiB) | coarse (3.80 s, 263.4 MiB) | 4.05× | 2.61× |
| 3 | original | Band | – | lean (36.19 s, 1304.6 MiB) | – | – |
| 3 | original | All | – | – | – | – |
| 3 | original | 3 dB only | – | – | – | – |
| 3 | original | Fast external | ×1.4 (52.64 s, 1601.0 MiB) | coarse (18.56 s, 870.1 MiB) | 2.84× | 1.84× |
| 4 | original | Band | – | lean (66.02 s, 2477.4 MiB) | – | – |
| 4 | original | All | – | checked (1943.78 s, 6090.9 MiB) | – | – |
| 4 | original | 3 dB only | – | checked (1943.78 s, 6090.9 MiB) | – | – |
| 4 | original | Fast external | ×1.3 (356.53 s, 6025.9 MiB) | coarse (32.51 s, 1432.3 MiB) | 10.97× | 4.21× |
| 1.5 | tight | Band | ×0.55 (558.78 s, 8639.5 MiB) | default (10.31 s, 678.9 MiB) | 54.21× | 12.73× |
| 1.5 | tight | All | ×0.55 (558.78 s, 8639.5 MiB) | default (10.31 s, 678.9 MiB) | 54.21× | 12.73× |
| 1.5 | tight | 3 dB only | ×0.65 (346.68 s, 6157.3 MiB) | lean (8.12 s, 300.4 MiB) | 42.68× | 20.49× |
| 1.5 | tight | Fast external | ×1.3 (15.41 s, 686.5 MiB) | lean (8.12 s, 300.4 MiB) | 1.90× | 2.28× |
| 3 | tight | Band | – | lean (36.19 s, 1304.6 MiB) | – | – |
| 3 | tight | All | – | checked (838.22 s, 2959.1 MiB) | – | – |
| 3 | tight | 3 dB only | – | checked (838.22 s, 2959.1 MiB) | – | – |
| 3 | tight | Fast external | ×1.4 (52.64 s, 1601.0 MiB) | coarse (18.56 s, 870.1 MiB) | 2.84× | 1.84× |
| 4 | tight | Band | – | lean (66.02 s, 2477.4 MiB) | – | – |
| 4 | tight | All | – | default (113.65 s, 3245.5 MiB) | – | – |
| 4 | tight | 3 dB only | – | default (113.65 s, 3245.5 MiB) | – | – |
| 4 | tight | Fast external | ×1.3 (356.53 s, 6025.9 MiB) | coarse (32.51 s, 1432.3 MiB) | 10.97× | 4.21× |

## Match every measured baseline setting

External without a multiplier uses the original edge target. Scale factors multiply its target length. Show the co-polar percentage within 1 dB through the floor and both worst changes in dB for each external setting. For each one search for the fastest FULL_WAVE run at least as accurate on **all six** metrics. Even this stronger comparison depends on the chosen control.

| GHz | Control | External | Within 1 dB | Worst dB | Weak dB | FULL_WAVE | Time ratio | RAM ratio |
|---:|:---|:---|---:|---:|---:|:---|---:|---:|
| 1.5 | original | ×1.3 (15.41 s, 686.5 MiB) | 82.96% | 14.6651 | 8.3919 | coarse (3.80 s, 263.4 MiB) | 4.05× | 2.61× |
| 1.5 | original | External (42.25 s, 1333.8 MiB) | 92.18% | 12.2510 | 2.9503 | default (10.31 s, 678.9 MiB) | 4.10× | 1.96× |
| 1.5 | original | ×0.8 (88.86 s, 2312.3 MiB) | 96.65% | 5.1064 | 3.4832 | default (10.31 s, 678.9 MiB) | 8.62× | 3.41× |
| 1.5 | original | ×0.65 (346.68 s, 6157.3 MiB) | 98.88% | 2.4719 | 1.9968 | default (10.31 s, 678.9 MiB) | 33.64× | 9.07× |
| 1.5 | original | ×0.55 (558.78 s, 8639.5 MiB) | 98.46% | 2.0207 | 2.0665 | default (10.31 s, 678.9 MiB) | 54.21× | 12.73× |
| 3 | original | ×1.4 (52.64 s, 1601.0 MiB) | 54.78% | 8.9979 | 22.4937 | coarse (18.56 s, 870.1 MiB) | 2.84× | 1.84× |
| 3 | original | External (265.92 s, 5162.1 MiB) | 79.48% | 4.0364 | 13.3121 | lean (36.19 s, 1304.6 MiB) | 7.35× | 3.96× |
| 3 | original | ×0.87 (483.96 s, 7630.3 MiB) | 85.80% | 5.1884 | 12.7298 | lean (36.19 s, 1304.6 MiB) | 13.37× | 5.85× |
| 3 | original | ×0.78 (704.61 s, 9476.0 MiB) | 89.66% | 2.9556 | 18.5925 | lean (36.19 s, 1304.6 MiB) | 19.47× | 7.26× |
| 4 | original | ×1.3 (356.53 s, 6025.9 MiB) | 75.59% | 8.3587 | 15.1409 | coarse (32.51 s, 1432.3 MiB) | 10.97× | 4.21× |
| 4 | original | External (761.04 s, 10476.9 MiB) | 89.84% | 4.1043 | 13.2320 | coarse (32.51 s, 1432.3 MiB) | 23.41× | 7.31× |
| 4 | original | ×0.95 (1037.20 s, 12954.5 MiB) | 90.62% | 3.6932 | 12.3600 | coarse (32.51 s, 1432.3 MiB) | 31.90× | 9.04× |
| 1.5 | tight | ×1.3 (15.41 s, 686.5 MiB) | 82.54% | 14.8537 | 6.9722 | lean (8.12 s, 300.4 MiB) | 1.90× | 2.28× |
| 1.5 | tight | External (42.25 s, 1333.8 MiB) | 92.04% | 12.4396 | 2.9367 | lean (8.12 s, 300.4 MiB) | 5.20× | 4.44× |
| 1.5 | tight | ×0.8 (88.86 s, 2312.3 MiB) | 96.65% | 5.2949 | 2.0635 | default (10.31 s, 678.9 MiB) | 8.62× | 3.41× |
| 1.5 | tight | ×0.65 (346.68 s, 6157.3 MiB) | 98.74% | 2.6604 | 0.5771 | – | – | – |
| 1.5 | tight | ×0.55 (558.78 s, 8639.5 MiB) | 99.30% | 2.2092 | 0.6468 | – | – | – |
| 3 | tight | ×1.4 (52.64 s, 1601.0 MiB) | 54.12% | 9.1985 | 18.9376 | coarse (18.56 s, 870.1 MiB) | 2.84× | 1.84× |
| 3 | tight | External (265.92 s, 5162.1 MiB) | 76.07% | 8.2499 | 16.1121 | coarse (18.56 s, 870.1 MiB) | 14.33× | 5.93× |
| 3 | tight | ×0.87 (483.96 s, 7630.3 MiB) | 80.95% | 5.3868 | 14.0751 | lean (36.19 s, 1304.6 MiB) | 13.37× | 5.85× |
| 3 | tight | ×0.78 (704.61 s, 9476.0 MiB) | 84.30% | 4.0757 | 19.3150 | lean (36.19 s, 1304.6 MiB) | 19.47× | 7.26× |
| 4 | tight | ×1.3 (356.53 s, 6025.9 MiB) | 75.10% | 6.6600 | 16.2570 | coarse (32.51 s, 1432.3 MiB) | 10.97× | 4.21× |
| 4 | tight | External (761.04 s, 10476.9 MiB) | 88.72% | 4.0665 | 12.0943 | coarse (32.51 s, 1432.3 MiB) | 23.41× | 7.31× |
| 4 | tight | ×0.95 (1037.20 s, 12954.5 MiB) | 90.66% | 3.3504 | 11.2223 | coarse (32.51 s, 1432.3 MiB) | 31.90× | 9.04× |

## Reproduce in tools/FULL_WAVE

Use the controls from MATCHED and the external trials where applicable. The plan file includes additional verification estimates. Rebuild from the committed records alone by omitting `--collect` in the last command.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
for tag in default lean tight checked; do python -m checks.current "$tag" --plan || exit; done >results/current_plans.jsonl
(
  python -m checks.current default --ghz 1.5 --options '{"threads":4}' || exit
  python -m checks.current default --ghz 3 --options '{"threads":4}' || exit
  python -m checks.current default --ghz 4 --options '{"threads":4}' || exit
  python -m checks.current lean --ghz 1.5 --options '{"algorithm":"axial","spacing":0.183,"grading":0.69,"fin_refine":true,"threads":4}' || exit
  python -m checks.current lean --ghz 3 --options '{"algorithm":"axial","spacing":0.183,"grading":0.69,"fin_refine":true,"threads":4}' || exit
  python -m checks.current lean --ghz 4 --options '{"algorithm":"axial","spacing":0.183,"grading":0.69,"fin_refine":true,"threads":4}' || exit
  python -m checks.current coarse --ghz 1.5 --options '{"algorithm":"axial","quality":"survey","threads":4}' || exit
  python -m checks.current coarse --ghz 3 --options '{"algorithm":"axial","quality":"survey","threads":4}' || exit
  python -m checks.current coarse --ghz 4 --options '{"algorithm":"axial","quality":"survey","threads":4}' || exit
) >results/current_runs.jsonl
(
  python -m checks.current tight --ghz 1.5 --options '{"quality":"fine","spacing":0.115,"grading":0.52,"fin_refine":true,"algorithm":"axial","leaf_size":1536,"rank_tolerance":5e-06,"scratch_dir":"scratch","scratch_gb":23.5,"cache_waves":true,"threads":4}' || exit
  python -m checks.current tight --ghz 3 --options '{"quality":"fine","spacing":0.115,"grading":0.52,"fin_refine":true,"algorithm":"axial","leaf_size":1536,"rank_tolerance":5e-06,"scratch_dir":"scratch","scratch_gb":23.5,"cache_waves":true,"threads":4}' || exit
  python -m checks.current tight --ghz 4 --options '{"quality":"fine","spacing":0.115,"grading":0.52,"fin_refine":true,"algorithm":"axial","leaf_size":1536,"rank_tolerance":5e-06,"scratch_dir":"scratch","scratch_gb":23.5,"cache_waves":true,"threads":4}' || exit
) >results/current_tight.jsonl
(
  python -m checks.current checked --ghz 1.5 --options '{"verify":true,"threads":4}' || exit
  python -m checks.current checked --ghz 3 --options '{"verify":true,"threads":4}' || exit
  python -m checks.current checked --ghz 4 --options '{"verify":true,"threads":4}' || exit
) >results/checked_runs.jsonl
python -m checks.current_report --collect results/current_runs.jsonl results/current_tight.jsonl results/checked_runs.jsonl --external results/equal.jsonl results/equal_more.jsonl
~~~
