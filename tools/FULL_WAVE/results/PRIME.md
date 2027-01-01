# Aircraft holdouts

Use the [Austin PRIME aircraft](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks/Problem%20IV-PRIME%20Aircrafts) as supplied. IVA is closed-duct metal. IVB has the same exterior filled with resin. IVC has curved open ducts in metal. Read all AA or AB triangles in INP format from the archive. Scale meters by 9.1875 / 592.763 for the closed duct and 9.0116 / 581.3927 for the open duct, as specified for sizes s1 and s7 in the problem descriptions. The solver constructs its own frequency mesh. The [University license](../checks/AUSTIN_LICENSE.txt) applies to the benchmark data. For resin at 2.58, 5.12, 7 and 10.25 GHz use εr = 2.96 − 0.0963j, 2.91 − 0.086j, 2.90 − 0.0822j and 2.88 − 0.0785j respectively, with μr = 1. No angular, level or material fit.

Linux x64, AMD EPYC 9V74 80-Core Processor, 4 threads on a four-core quota. Each case runs in a fresh process. Time starts after loading the comparison data, includes reading and remeshing the aircraft and ends after scoring. MiB is peak process RSS. Plans include the mesh and cost forecast only. Labels end with frequency in GHz. The raw controls overlapped short data checks. The first fine run overlapped lower-priority one-thread numerical tests and a one-thread mesh plan. The band preflights used one BLAS thread, with no dense operator, on the same host. The higher frequency sweeps shared brief intervals with low-priority one-thread geometry checks, including a bevel plan during the last IVB run. Raw and standard calculations used the historical NumPy priority order. The fine and band calculations use stable edge priorities. This can add a mesh change beyond the change in spacing. The band trials extend to higher frequencies on AA only with default solver settings. Their reference data were held out of solver development.

## Azimuth convention

The first trial (raw) incorrectly assumed that the INP axes matched the diagrams. Retain those six grids so the large apparent errors are visible. On page one of each problem description the nose points in positive x, with z up. The supplied INP meshes have their narrow nose at minimum x. In the standard runs rotate the input 180° around z before solving. Keep the mesh origin. The table gives the maximum |y| in the first and last 3% of the original x range. Compare the new co-polar fields with the raw fields at 180° minus the look angle. The mirror plane at y = 0 reverses the sign of the cross channels. The error column takes the maximum complex difference on all four channels divided by peak.

| Corrected run | −x end m | +x end m | Reindexed ΔF / peak |
|:---|---:|---:|---:|
| IVA-AA-standard-2.58 | 0.00242995 | 0.0246557 | 3.807e-12 |
| IVC-AA-standard-2.58 | 0.00243004 | 0.0358033 | 3.472e-12 |
| IVB-AA-standard-2.58 | 0.00242995 | 0.0246557 | 9.35e-12 |
| IVA-AB-standard-2.58 | 0.00187331 | 0.0243372 | 5.169e-12 |
| IVC-AB-standard-2.58 | 0.00187338 | 0.0354849 | 5.911e-12 |
| IVB-AB-standard-2.58 | 0.00187331 | 0.0243372 | 4.871e-12 |

## Planning and run cost

| Case | Run | Input faces | Currents | Estimate s | Estimate GB | s | MiB | Residual | Alerts or refusal |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|:---|
| IVA-AA-raw-2.58 | plan | 10,404 | 7368 | 10.54 | 0.95 | 1.84 | 79.0 | – | – |
| IVC-AA-raw-2.58 | plan | 12,236 | 12564 | 31.43 | 2.39 | 2.51 | 80.7 | – | – |
| IVB-AA-raw-2.58 | plan | 10,404 | 11946 | 42.21 | 2.33 | 2.09 | 91.2 | – | – |
| IVA-AB-raw-2.58 | plan | 20,360 | 7128 | 9.94 | 0.91 | 2.46 | 84.8 | – | – |
| IVC-AB-raw-2.58 | plan | 23,626 | 11829 | 28.18 | 2.28 | 3.58 | 88.4 | – | – |
| IVB-AB-raw-2.58 | plan | 20,360 | 11328 | 37.96 | 2.15 | 2.94 | 105.3 | – | – |
| IVA-AA-raw-2.58 | PRIME | 10,404 | 7368 | 10.54 | 0.95 | 10.71 | 658.5 | 8.276e-11 | – |
| IVC-AA-raw-2.58 | PRIME | 12,236 | 12564 | 31.43 | 2.39 | 25.84 | 1683.5 | 1.714e-10 | – |
| IVB-AA-raw-2.58 | PRIME | 10,404 | 11946 | 42.21 | 2.33 | 35.61 | 1523.6 | 2.991e-13 | – |
| IVA-AB-raw-2.58 | PRIME | 20,360 | 7128 | 9.94 | 0.91 | 19.55 | 628.2 | 7.255e-11 | – |
| IVC-AB-raw-2.58 | PRIME | 23,626 | 11829 | 28.18 | 2.28 | 26.78 | 1588.6 | 2.428e-10 | – |
| IVB-AB-raw-2.58 | PRIME | 20,360 | 11328 | 37.96 | 2.15 | 30.37 | 1392.2 | 3.671e-13 | – |
| IVA-AA-standard-2.58 | PRIME | 10,404 | 7368 | 10.54 | 0.95 | 10.98 | 659.9 | 7.906e-11 | – |
| IVC-AA-standard-2.58 | PRIME | 12,236 | 12564 | 31.43 | 2.39 | 24.51 | 1684.5 | 1.68e-10 | – |
| IVB-AA-standard-2.58 | PRIME | 10,404 | 11946 | 42.21 | 2.33 | 25.58 | 1524.2 | 2.829e-13 | – |
| IVA-AB-standard-2.58 | PRIME | 20,360 | 7128 | 9.94 | 0.91 | 10.54 | 629.9 | 7.185e-11 | – |
| IVC-AB-standard-2.58 | PRIME | 23,626 | 11829 | 28.18 | 2.28 | 27.77 | 1589.1 | 2.447e-10 | – |
| IVB-AB-standard-2.58 | PRIME | 20,360 | 11328 | 37.96 | 2.15 | 21.98 | 1394.0 | 3.966e-13 | – |
| IVB-AA-fine-2.58 | plan | 10,404 | 18138 | 349.72 | 4.88 | 1.97 | 91.5 | – | – |
| IVB-AB-fine-2.58 | plan | 20,360 | 20808 | 465.50 | 6.30 | 3.29 | 108.0 | – | – |
| IVB-AA-fine-2.58 | PRIME | 10,404 | 18138 | 349.72 | 4.88 | 105.16 | 3344.7 | 3.617e-13 | – |
| IVB-AB-fine-2.58 | PRIME | 20,360 | 20808 | 465.50 | 6.30 | 129.63 | 4368.5 | 1.244e-12 | – |
| IVA-AA-band-5.12 | plan | 10,404 | 7368 | 10.66 | 0.98 | 2.51 | 81.2 | – | Sampled geometry error exceeds 0.08 radians. Refine the mesh |
| IVC-AA-band-5.12 | plan | 12,236 | 12564 | 31.72 | 2.45 | 3.64 | 83.0 | – | – |
| IVB-AA-band-5.12 | plan | 10,404 | 14940 | 68.27 | 3.51 | 3.31 | 93.5 | – | – |
| IVA-AA-band-7 | plan | 10,404 | 8253 | 13.36 | 1.21 | 2.54 | 80.5 | – | Sampled geometry error exceeds 0.08 radians. Refine the mesh |
| IVC-AA-band-7 | plan | 12,236 | 14079 | 41.28 | 3.06 | 4.40 | 83.3 | – | Sampled geometry error exceeds 0.08 radians. Refine the mesh |
| IVB-AA-band-7 | plan | 10,404 | 21294 | 150.78 | 6.73 | 4.21 | 93.1 | – | – |
| IVA-AA-band-10.25 | plan | 10,404 | 12222 | 30.40 | 2.44 | 3.39 | 82.0 | – | – |
| IVC-AA-band-10.24 | plan | 12,236 | 20037 | 95.60 | 5.96 | 4.59 | 87.3 | – | – |
| IVB-AA-band-10.25 | plan | 10,404 | 39606 | 492.17 | 4.15 | 3.54 | 100.0 | – | – |
| IVA-AA-band-5.12 | PRIME | 10,404 | 7368 | 10.66 | 0.98 | 11.27 | 675.9 | 1.981e-11 | Sampled geometry error exceeds 0.08 radians. Refine the mesh |
| IVC-AA-band-5.12 | PRIME | 12,236 | 12564 | 31.72 | 2.45 | 27.86 | 1716.3 | 5.571e-11 | – |
| IVB-AA-band-5.12 | PRIME | 10,404 | 14940 | 68.27 | 3.51 | 56.88 | 2340.4 | 1.472e-14 | – |
| IVA-AA-band-7 | PRIME | 10,404 | 8253 | 13.36 | 1.21 | 15.21 | 826.4 | 7.682e-12 | Sampled geometry error exceeds 0.08 radians. Refine the mesh |
| IVC-AA-band-7 | PRIME | 12,236 | 14079 | 41.28 | 3.06 | 52.31 | 2135.9 | 3.95e-11 | Sampled geometry error exceeds 0.08 radians. Refine the mesh |
| IVB-AA-band-7 | PRIME | 10,404 | 21294 | 150.78 | 6.73 | 120.85 | 4619.5 | 1.184e-13 | – |
| IVA-AA-band-10.25 | PRIME | 10,404 | 12222 | 30.40 | 2.44 | 26.87 | 1682.9 | 5.713e-12 | – |
| IVC-AA-band-10.24 | PRIME | 12,236 | 20037 | 95.60 | 5.96 | 77.51 | 4195.9 | 5.537e-11 | – |
| IVB-AA-band-10.25 | PRIME | 10,404 | 39606 | 492.17 | 4.15 | 336.03 | 4813.6 | 1.035e-05 | – |

## Errors against each independent source

The UT Austin reference calculation (ref) and measurements (meas.m1 through meas.m3) supply magnitudes of VV and HH. Use the equivalent s1 values as tabulated by the authors. The additional measurements on larger physical models are rescored from the saved complex fields in [a separate record](prime_scales.jsonl). The IVC high band uses 10.24 GHz and meas.m3. Count each half-degree sample from 0° through 180° at zero elevation. The floor is 40 dB below the joint peak of the named source. UT ref rows compare the published calculation directly with measurement. Weak samples have separate counts and maxima. Keep [all exceptions above 3 dB](prime_misses.csv) and [all four computed complex amplitudes](prime_fields.csv), even where there is no control.

| Case | Source | Through floor | Within 1 dB | >3 dB | Worst dB | Az, channel | Weak | Weak >3 | Weak worst dB |
|:---|:---|---:|---:|---:|---:|:---|---:|---:|---:|
| IVA-AA-raw-2.58 | ref | 722 | 10.94% | 424 | 12.350 | 21° VV | 0 | 0 | 0.000 |
| IVA-AA-raw-2.58 | meas.m1 | 722 | 13.02% | 408 | 19.537 | 106° VV | 0 | 0 | 0.000 |
| IVC-AA-raw-2.58 | ref | 722 | 10.53% | 460 | 13.118 | 25° HH | 0 | 0 | 0.000 |
| IVC-AA-raw-2.58 | meas.m1 | 722 | 11.08% | 447 | 14.201 | 25° HH | 0 | 0 | 0.000 |
| IVB-AA-raw-2.58 | ref | 712 | 41.99% | 198 | 21.033 | 147° HH | 10 | 10 | 16.665 |
| IVB-AA-raw-2.58 | meas.m1 | 713 | 39.13% | 206 | 21.379 | 147° HH | 9 | 9 | 21.730 |
| IVA-AB-raw-2.58 | ref | 722 | 11.63% | 420 | 12.477 | 21° VV | 0 | 0 | 0.000 |
| IVA-AB-raw-2.58 | meas.m1 | 722 | 13.71% | 408 | 19.519 | 106° VV | 0 | 0 | 0.000 |
| IVC-AB-raw-2.58 | ref | 722 | 10.66% | 461 | 13.046 | 25° HH | 0 | 0 | 0.000 |
| IVC-AB-raw-2.58 | meas.m1 | 722 | 11.22% | 448 | 14.128 | 25° HH | 0 | 0 | 0.000 |
| IVB-AB-raw-2.58 | ref | 712 | 43.96% | 200 | 21.019 | 147° HH | 10 | 10 | 16.675 |
| IVB-AB-raw-2.58 | meas.m1 | 713 | 41.09% | 203 | 21.365 | 147° HH | 9 | 9 | 21.720 |
| IVA-AA-standard-2.58 | ref | 722 | 99.45% | 0 | 1.043 | 158° VV | 0 | 0 | 0.000 |
| IVA-AA-standard-2.58 | meas.m1 | 722 | 90.30% | 4 | 9.927 | 106° VV | 0 | 0 | 0.000 |
| IVC-AA-standard-2.58 | ref | 722 | 99.45% | 0 | 1.559 | 25° HH | 0 | 0 | 0.000 |
| IVC-AA-standard-2.58 | meas.m1 | 722 | 90.17% | 11 | 5.082 | 106.5° VV | 0 | 0 | 0.000 |
| IVB-AA-standard-2.58 | ref | 712 | 99.72% | 0 | 1.099 | 167° HH | 10 | 0 | 1.241 |
| IVB-AA-standard-2.58 | meas.m1 | 713 | 84.85% | 12 | 4.364 | 35° VV | 9 | 4 | 4.915 |
| IVA-AB-standard-2.58 | ref | 722 | 99.31% | 0 | 1.093 | 158.5° VV | 0 | 0 | 0.000 |
| IVA-AB-standard-2.58 | meas.m1 | 722 | 91.55% | 4 | 9.889 | 106° VV | 0 | 0 | 0.000 |
| IVC-AB-standard-2.58 | ref | 722 | 99.45% | 0 | 1.698 | 25° HH | 0 | 0 | 0.000 |
| IVC-AB-standard-2.58 | meas.m1 | 722 | 90.86% | 13 | 5.227 | 106.5° VV | 0 | 0 | 0.000 |
| IVB-AB-standard-2.58 | ref | 712 | 98.31% | 0 | 1.572 | 138.5° VV | 10 | 1 | 3.365 |
| IVB-AB-standard-2.58 | meas.m1 | 713 | 87.24% | 20 | 4.812 | 35° VV | 9 | 6 | 7.189 |
| IVB-AA-fine-2.58 | ref | 712 | 100.00% | 0 | 0.721 | 167.5° HH | 10 | 0 | 0.819 |
| IVB-AA-fine-2.58 | meas.m1 | 713 | 87.10% | 8 | 4.132 | 35° VV | 9 | 3 | 4.644 |
| IVB-AB-fine-2.58 | ref | 712 | 100.00% | 0 | 0.552 | 138.5° VV | 10 | 0 | 0.968 |
| IVB-AB-fine-2.58 | meas.m1 | 713 | 89.06% | 9 | 4.212 | 35° VV | 9 | 4 | 4.423 |
| IVA-AA-band-5.12 | ref | 719 | 92.63% | 3 | 4.141 | 127.5° HH | 3 | 2 | 10.033 |
| IVA-AA-band-5.12 | meas.m2 | 719 | 71.91% | 43 | 15.268 | 139° HH | 3 | 2 | 10.725 |
| IVA-AA-band-5.12 | meas.m1 | 722 | 63.30% | 31 | 13.179 | 116.5° HH | 0 | 0 | 0.000 |
| IVC-AA-band-5.12 | ref | 721 | 95.56% | 1 | 4.217 | 10.5° VV | 1 | 1 | 21.551 |
| IVC-AA-band-5.12 | meas.m2 | 718 | 80.36% | 24 | 7.829 | 139° HH | 4 | 4 | 12.732 |
| IVC-AA-band-5.12 | meas.m1 | 714 | 58.26% | 28 | 10.343 | 144° VV | 8 | 7 | 13.180 |
| IVB-AA-band-5.12 | ref | 708 | 95.20% | 2 | 5.218 | 161° HH | 14 | 6 | 6.929 |
| IVB-AA-band-5.12 | meas.m1 | 710 | 72.54% | 26 | 9.651 | 9° VV | 12 | 7 | 19.181 |
| IVA-AA-band-7 | ref | 719 | 84.28% | 8 | 5.671 | 89.5° HH | 3 | 3 | 12.620 |
| IVA-AA-band-7 | meas.m2 | 719 | 55.91% | 66 | 11.037 | 174° VV | 3 | 3 | 10.734 |
| IVA-AA-band-7 | meas.m1 | 719 | 62.87% | 48 | 13.714 | 89.5° HH | 3 | 1 | 11.845 |
| IVC-AA-band-7 | ref | 720 | 86.53% | 7 | 8.471 | 56.5° HH | 2 | 2 | 12.276 |
| IVC-AA-band-7 | meas.m2 | 720 | 69.86% | 37 | 14.297 | 56.5° HH | 2 | 2 | 12.745 |
| IVC-AA-band-7 | meas.m1 | 716 | 46.93% | 63 | 10.081 | 87.5° HH | 6 | 6 | 15.571 |
| IVB-AA-band-7 | ref | 719 | 86.65% | 7 | 4.084 | 10° VV | 3 | 1 | 32.186 |
| IVB-AA-band-7 | meas.m1 | 718 | 71.59% | 48 | 13.808 | 10° VV | 4 | 3 | 14.119 |
| IVA-AA-band-10.25 | ref | 716 | 83.80% | 8 | 5.390 | 30° VV | 6 | 4 | 13.646 |
| IVA-AA-band-10.25 | meas.m2 | 716 | 54.33% | 66 | 17.104 | 40° VV | 6 | 5 | 11.866 |
| IVA-AA-band-10.25 | meas.m1 | 720 | 55.97% | 79 | 19.125 | 176.5° HH | 2 | 2 | 15.456 |
| IVC-AA-band-10.24 | ref | 718 | 75.91% | 18 | 6.777 | 141° VV | 4 | 3 | 16.066 |
| IVC-AA-band-10.24 | meas.m3 | 720 | 70.00% | 41 | 9.483 | 141° VV | 2 | 2 | 11.863 |
| IVB-AA-band-10.25 | ref | 719 | 79.97% | 10 | 6.043 | 8° VV | 3 | 2 | 9.577 |
| IVB-AA-band-10.25 | meas.m1 | 720 | 58.06% | 72 | 16.305 | 7.5° VV | 2 | 2 | 19.288 |
| UT ref IVA 2.58 | meas.m1 | 722 | 90.30% | 5 | 10.784 | 106° VV | 0 | 0 | 0.000 |
| UT ref IVA 5.12 | meas.m1 | 722 | 70.78% | 24 | 13.748 | 139° HH | 0 | 0 | 0.000 |
| UT ref IVA 5.12 | meas.m2 | 719 | 71.63% | 22 | 16.365 | 139° HH | 3 | 3 | 7.825 |
| UT ref IVA 7 | meas.m1 | 719 | 64.26% | 54 | 15.818 | 56° VV | 3 | 2 | 12.490 |
| UT ref IVA 7 | meas.m2 | 719 | 57.30% | 54 | 10.688 | 114° HH | 3 | 2 | 16.168 |
| UT ref IVA 10.25 | meas.m1 | 720 | 53.19% | 64 | 17.998 | 63° VV | 2 | 2 | 14.977 |
| UT ref IVA 10.25 | meas.m2 | 716 | 60.34% | 68 | 21.763 | 40° VV | 6 | 5 | 13.565 |
| UT ref IVB 2.58 | meas.m1 | 713 | 89.06% | 7 | 3.952 | 35° VV | 9 | 2 | 3.825 |
| UT ref IVB 5.12 | meas.m1 | 710 | 75.92% | 25 | 11.529 | 161.5° HH | 12 | 7 | 17.422 |
| UT ref IVB 7 | meas.m1 | 718 | 71.31% | 53 | 41.226 | 36.5° HH | 4 | 3 | 17.517 |
| UT ref IVB 10.25 | meas.m1 | 720 | 51.53% | 73 | 18.301 | 133.5° VV | 2 | 2 | 16.363 |
| UT ref IVC 2.58 | meas.m1 | 722 | 91.55% | 12 | 5.200 | 72° VV | 0 | 0 | 0.000 |
| UT ref IVC 5.12 | meas.m1 | 714 | 67.23% | 33 | 9.902 | 144° VV | 8 | 7 | 18.895 |
| UT ref IVC 5.12 | meas.m2 | 718 | 82.87% | 23 | 21.795 | 11° VV | 4 | 4 | 11.769 |
| UT ref IVC 7 | meas.m1 | 716 | 47.77% | 37 | 18.581 | 151.5° HH | 6 | 5 | 13.132 |
| UT ref IVC 7 | meas.m2 | 720 | 79.86% | 17 | 17.714 | 151.5° HH | 2 | 2 | 7.813 |
| UT ref IVC 10.24 | meas.m3 | 720 | 82.64% | 18 | 21.729 | 85.5° HH | 2 | 2 | 7.954 |

## Higher frequency warnings

Count default band runs on the AA input. Use only the published computation here. A miss is any co-polar sample above 3 dB error in the indicated set. A warning is any alert in the solver record, even if unrelated to the missed sample. This is a small validation set. A quiet run can be inaccurate.

| Alert | Cases | Through-floor miss | Weak miss | Below 99% within 1 dB | Worst through floor dB |
|:---|---:|---:|---:|---:|---:|
| Yes | 3 | 3 | 3 | 3 | 8.4710 |
| No | 6 | 6 | 6 | 6 | 6.7775 |

## Reproduce

Use Bash in tools/FULL_WAVE. Only the downloaded archives are needed to check the stored fields using `--check`. The command without that option or `--collect` regenerates the tables from committed data alone. Mesh and measurement files stay in ignored scratch storage.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.austin_download --aircraft --descriptions
(
  python -m checks.prime IVA --mesh AA --band 0 --tag standard --options '{}' --plan --historical || exit
  python -m checks.prime IVC --mesh AA --band 0 --tag standard --options '{}' --plan --historical || exit
  python -m checks.prime IVB --mesh AA --band 0 --tag standard --options '{}' --plan --historical || exit
  python -m checks.prime IVA --mesh AB --band 0 --tag standard --options '{}' --plan --historical || exit
  python -m checks.prime IVC --mesh AB --band 0 --tag standard --options '{}' --plan --historical || exit
  python -m checks.prime IVB --mesh AB --band 0 --tag standard --options '{}' --plan --historical || exit
) >results/prime_plan.jsonl
(
  python -m checks.prime IVA --mesh AA --band 0 --tag standard --options '{}' --historical || exit
  python -m checks.prime IVC --mesh AA --band 0 --tag standard --options '{}' --historical || exit
  python -m checks.prime IVB --mesh AA --band 0 --tag standard --options '{}' --historical || exit
  python -m checks.prime IVA --mesh AB --band 0 --tag standard --options '{}' --historical || exit
  python -m checks.prime IVC --mesh AB --band 0 --tag standard --options '{}' --historical || exit
  python -m checks.prime IVB --mesh AB --band 0 --tag standard --options '{}' --historical || exit
) >results/prime_standard.jsonl
(
  python -m checks.prime IVA --mesh AA --band 0 --tag standard --options '{}' --published --historical || exit
  python -m checks.prime IVC --mesh AA --band 0 --tag standard --options '{}' --published --historical || exit
  python -m checks.prime IVB --mesh AA --band 0 --tag standard --options '{}' --published --historical || exit
  python -m checks.prime IVA --mesh AB --band 0 --tag standard --options '{}' --published --historical || exit
  python -m checks.prime IVC --mesh AB --band 0 --tag standard --options '{}' --published --historical || exit
  python -m checks.prime IVB --mesh AB --band 0 --tag standard --options '{}' --published --historical || exit
) >results/prime_oriented.jsonl
(
  python -m checks.prime IVB --mesh AA --band 0 --tag fine --options '{"quality":"fine"}' --plan --published --historical || exit
  python -m checks.prime IVB --mesh AB --band 0 --tag fine --options '{"quality":"fine"}' --plan --published --historical || exit
) >results/prime_fineplan.jsonl
(
  python -m checks.prime IVB --mesh AA --band 0 --tag fine --options '{"quality":"fine"}' --published || exit
  python -m checks.prime IVB --mesh AB --band 0 --tag fine --options '{"quality":"fine"}' --published || exit
) >results/prime_fine.jsonl
(
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
  python -m checks.prime IVA --mesh AA --band 1 --tag band --options '{}' --plan --published || exit
  python -m checks.prime IVC --mesh AA --band 1 --tag band --options '{}' --plan --published || exit
  python -m checks.prime IVB --mesh AA --band 1 --tag band --options '{}' --plan --published || exit
  python -m checks.prime IVA --mesh AA --band 2 --tag band --options '{}' --plan --published || exit
  python -m checks.prime IVC --mesh AA --band 2 --tag band --options '{}' --plan --published || exit
  python -m checks.prime IVB --mesh AA --band 2 --tag band --options '{}' --plan --published || exit
  python -m checks.prime IVA --mesh AA --band 3 --tag band --options '{}' --plan --published || exit
  python -m checks.prime IVC --mesh AA --band 3 --tag band --options '{}' --plan --published || exit
  python -m checks.prime IVB --mesh AA --band 3 --tag band --options '{}' --plan --published || exit
) >results/prime_sweepplan.jsonl
(
  python -m checks.prime IVA --mesh AA --band 1 --tag band --options '{}' --published || exit
  python -m checks.prime IVC --mesh AA --band 1 --tag band --options '{}' --published || exit
  python -m checks.prime IVB --mesh AA --band 1 --tag band --options '{}' --published || exit
  python -m checks.prime IVA --mesh AA --band 2 --tag band --options '{}' --published || exit
  python -m checks.prime IVC --mesh AA --band 2 --tag band --options '{}' --published || exit
  python -m checks.prime IVB --mesh AA --band 2 --tag band --options '{}' --published || exit
  python -m checks.prime IVA --mesh AA --band 3 --tag band --options '{}' --published || exit
  python -m checks.prime IVC --mesh AA --band 3 --tag band --options '{}' --published || exit
  python -m checks.prime IVB --mesh AA --band 3 --tag band --options '{}' --published || exit
) >results/prime_bands.jsonl
python -m checks.prime_report results/prime_plan.jsonl results/prime_standard.jsonl results/prime_oriented.jsonl results/prime_fineplan.jsonl results/prime_fine.jsonl results/prime_sweepplan.jsonl results/prime_bands.jsonl --collect
python -m checks.prime_report results/prime_plan.jsonl results/prime_standard.jsonl results/prime_oriented.jsonl results/prime_fineplan.jsonl results/prime_fine.jsonl results/prime_sweepplan.jsonl results/prime_bands.jsonl
~~~
