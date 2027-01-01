# Third external comparison on the finned body

The comparator advanced during the study. Use `852b41e3eb7cfc5d68d114abf6c00bdba8b81469` as a third external pin. It changes the convex crease threshold and which edges set the bulk size. Both native binaries and the magnetic share are unchanged from the second pin. Sharp denotes its defaults. × multiplies its bulk target length. First is the earlier [external default](MATCHED.md). Lowercase labels use the corresponding [FULL_WAVE configurations](CURRENT.md). Each solver constructs its own mesh from the same 100 inch GRIM assembly example.

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS threads. One sweep per process, 360 equatorial azimuths, all polarizations. Wall time includes remeshing and final scoring and excludes imports and file I/O for the retrieved fields. Peak is process RSS in MiB. Timing can include brief lower-priority development checks. The third comparator shared the quota with low-priority numerical experiments, including volume solves during its long factorizations. The two implementations were timed on different occasions. The ratios include the effect of varying processor contention. See the [updated amplitudes](sharp_fields.csv) and [each change over 1 dB against the original control](sharp_misses.csv).

**The absolute error is unknown.** Both original and tight controls are FULL_WAVE solutions and may share bias. See [CURRENT](CURRENT.md) for their settings, warnings and costs. Count each angle and co-polarization separately. Split at −40 dB relative to the control peak at each frequency. ΔF compares complex amplitudes to the same peak. Cross is absolute leakage in meters in the symmetry plane. The external solver supplies one cross channel, FULL_WAVE supplies both.

## All settings against each control

| GHz | Control | Run | Currents | Wall s | MiB | Main | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF / peak | Cross m |
|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | original | First | 11,343 | 42.25 | 1333.8 | 716 | 92.18% | 9 | 12.2510 | 4 | 0 | 2.9503 | 0.01489 | 0.0003161 |
| 1.5 | original | Sharp | 13,401 | 129.22 | 1754.9 | 716 | 99.72% | 0 | 1.0680 | 4 | 0 | 0.9209 | 0.004718 | 0.0002711 |
| 1.5 | original | default | 14,544 | 10.31 | 678.9 | 716 | 99.44% | 0 | 1.2215 | 4 | 0 | 1.1053 | 0.004485 | 4.053e-16 |
| 1.5 | original | lean | 10,440 | 8.12 | 300.4 | 716 | 98.32% | 0 | 2.0356 | 4 | 2 | 4.1113 | 0.006962 | 3.425e-16 |
| 1.5 | original | coarse | 6,612 | 3.80 | 263.4 | 716 | 89.39% | 8 | 6.5064 | 4 | 2 | 3.9632 | 0.0202 | 5.306e-16 |
| 1.5 | original | checked | 23,112 | 135.42 | 1497.4 | 716 | 100.00% | 0 | 0.6218 | 4 | 0 | 0.6231 | 0.001679 | 2.576e-16 |
| 1.5 | tight | First | 11,343 | 42.25 | 1333.8 | 716 | 92.04% | 10 | 12.4396 | 4 | 0 | 2.9367 | 0.0158 | 0.0003161 |
| 1.5 | tight | Sharp | 13,401 | 129.22 | 1754.9 | 716 | 99.58% | 0 | 1.1252 | 4 | 0 | 0.7380 | 0.004871 | 0.0002711 |
| 1.5 | tight | default | 14,544 | 10.31 | 678.9 | 716 | 99.16% | 0 | 1.4037 | 4 | 0 | 1.3083 | 0.005018 | 4.053e-16 |
| 1.5 | tight | lean | 10,440 | 8.12 | 300.4 | 716 | 98.60% | 0 | 1.8433 | 4 | 0 | 2.6916 | 0.007588 | 3.425e-16 |
| 1.5 | tight | coarse | 6,612 | 3.80 | 263.4 | 716 | 91.06% | 8 | 6.6949 | 4 | 0 | 2.5435 | 0.02092 | 5.306e-16 |
| 1.5 | tight | checked | 23,112 | 135.42 | 1497.4 | 716 | 100.00% | 0 | 0.5422 | 4 | 0 | 0.7966 | 0.001851 | 2.576e-16 |
| 3 | original | First | 24,156 | 265.92 | 5162.1 | 648 | 79.48% | 6 | 4.0364 | 72 | 26 | 13.3121 | 0.01095 | 0.0005836 |
| 3 | original | Sharp | 27,060 | 614.05 | 6331.2 | 648 | 97.22% | 0 | 2.1715 | 72 | 12 | 7.4816 | 0.005698 | 0.000552 |
| 3 | original | default | 44,748 | 56.66 | 1713.3 | 648 | 99.38% | 0 | 1.2834 | 72 | 2 | 3.3203 | 0.00293 | 7.981e-16 |
| 3 | original | lean | 35,892 | 36.19 | 1304.6 | 648 | 99.69% | 0 | 1.3078 | 72 | 2 | 4.9817 | 0.003951 | 7.437e-16 |
| 3 | original | coarse | 24,744 | 18.56 | 870.1 | 648 | 86.73% | 4 | 3.9840 | 72 | 22 | 14.4447 | 0.007503 | 7.157e-16 |
| 3 | original | checked | 75,996 | 838.22 | 2959.1 | 648 | 100.00% | 0 | 0.7791 | 72 | 4 | 8.6445 | 0.00184 | 5.315e-16 |
| 3 | tight | First | 24,156 | 265.92 | 5162.1 | 656 | 76.07% | 14 | 8.2499 | 64 | 26 | 16.1121 | 0.0123 | 0.0005836 |
| 3 | tight | Sharp | 27,060 | 614.05 | 6331.2 | 656 | 97.87% | 0 | 2.0917 | 64 | 10 | 6.4421 | 0.006089 | 0.000552 |
| 3 | tight | default | 44,748 | 56.66 | 1713.3 | 656 | 99.39% | 0 | 1.4818 | 64 | 6 | 5.7462 | 0.002814 | 7.981e-16 |
| 3 | tight | lean | 35,892 | 36.19 | 1304.6 | 656 | 99.39% | 0 | 1.5062 | 64 | 6 | 5.7423 | 0.003445 | 7.437e-16 |
| 3 | tight | coarse | 24,744 | 18.56 | 870.1 | 656 | 81.40% | 8 | 6.5469 | 64 | 22 | 10.8309 | 0.008195 | 7.157e-16 |
| 3 | tight | checked | 75,996 | 838.22 | 2959.1 | 656 | 100.00% | 0 | 0.3602 | 64 | 0 | 1.5247 | 0.001038 | 5.315e-16 |
| 4 | original | First | 35,343 | 761.04 | 10476.9 | 512 | 89.84% | 4 | 4.1043 | 208 | 43 | 13.2320 | 0.007741 | 0.0008894 |
| 4 | original | Sharp | 38,823 | 2156.78 | 12503.3 | 512 | 99.61% | 0 | 1.4894 | 208 | 7 | 8.4265 | 0.007381 | 0.000778 |
| 4 | original | default | 78,852 | 113.65 | 3245.5 | 512 | 100.00% | 0 | 0.7673 | 208 | 4 | 3.4091 | 0.001435 | 9.911e-16 |
| 4 | original | lean | 57,912 | 66.02 | 2477.4 | 512 | 99.22% | 0 | 2.7307 | 208 | 4 | 4.7729 | 0.003046 | 1.134e-15 |
| 4 | original | coarse | 37,488 | 32.51 | 1432.3 | 512 | 94.92% | 0 | 2.1937 | 208 | 36 | 5.9154 | 0.005289 | 1.321e-15 |
| 4 | original | checked | 131,664 | 1943.78 | 6090.9 | 512 | 100.00% | 0 | 0.2840 | 208 | 0 | 2.2047 | 0.000934 | 6.053e-16 |
| 4 | tight | First | 35,343 | 761.04 | 10476.9 | 514 | 88.72% | 3 | 4.0665 | 206 | 51 | 12.0943 | 0.008703 | 0.0008894 |
| 4 | tight | Sharp | 38,823 | 2156.78 | 12503.3 | 514 | 99.81% | 0 | 1.0770 | 206 | 9 | 7.2888 | 0.007543 | 0.000778 |
| 4 | tight | default | 78,852 | 113.65 | 3245.5 | 514 | 100.00% | 0 | 0.8440 | 206 | 0 | 2.8290 | 0.001499 | 9.911e-16 |
| 4 | tight | lean | 57,912 | 66.02 | 2477.4 | 514 | 99.61% | 0 | 1.0998 | 206 | 8 | 4.7665 | 0.00336 | 1.134e-15 |
| 4 | tight | coarse | 37,488 | 32.51 | 1432.3 | 514 | 94.16% | 0 | 2.2704 | 206 | 40 | 6.9809 | 0.005578 | 1.321e-15 |
| 4 | tight | checked | 131,664 | 1943.78 | 6090.9 | 514 | 100.00% | 0 | 0.3275 | 206 | 0 | 1.1796 | 0.000503 | 6.053e-16 |

## Fastest settings passing on both controls

Use one fixed configuration per frequency for both controls. Band requires at least 99% within 1 dB and every sample within 3 dB through the floor. All also requires every weaker sample within 3 dB. The 3 dB only test drops the 1 dB goal. Sharp default sets six thresholds using the sharp default. Match fixes one external run and checks those same six criteria individually against both controls. A FULL_WAVE run must equal or improve its percentage, both maxima, both miss counts and peak-normalized complex discrepancy. A dash means no qualifying run in the experiment. Ratios divide external time and memory by FULL_WAVE time and memory.

| GHz | Criterion | External | FULL_WAVE | Time | Memory |
|---:|:---|:---|:---|---:|---:|
| 1.5 | Band | Sharp (129.22 s, 1754.9 MiB) | default (10.31 s, 678.9 MiB) | 12.54× | 2.59× |
| 1.5 | All | Sharp (129.22 s, 1754.9 MiB) | default (10.31 s, 678.9 MiB) | 12.54× | 2.59× |
| 1.5 | 3 dB only | Sharp (129.22 s, 1754.9 MiB) | default (10.31 s, 678.9 MiB) | 12.54× | 2.59× |
| 1.5 | Sharp default | Sharp (129.22 s, 1754.9 MiB) | – | – | – |
| 1.5 | Match Sharp | Sharp (129.22 s, 1754.9 MiB) | – | – | – |
| 3 | Band | – | lean (36.19 s, 1304.6 MiB) | – | – |
| 3 | All | – | – | – | – |
| 3 | 3 dB only | – | – | – | – |
| 3 | Sharp default | Sharp (614.05 s, 6331.2 MiB) | lean (36.19 s, 1304.6 MiB) | 16.97× | 4.85× |
| 3 | Match Sharp | Sharp (614.05 s, 6331.2 MiB) | lean (36.19 s, 1304.6 MiB) | 16.97× | 4.85× |
| 4 | Band | Sharp (2156.78 s, 12503.3 MiB) | lean (66.02 s, 2477.4 MiB) | 32.67× | 5.05× |
| 4 | All | – | checked (1943.78 s, 6090.9 MiB) | – | – |
| 4 | 3 dB only | – | checked (1943.78 s, 6090.9 MiB) | – | – |
| 4 | Sharp default | Sharp (2156.78 s, 12503.3 MiB) | default (113.65 s, 3245.5 MiB) | 18.98× | 3.85× |
| 4 | Match Sharp | Sharp (2156.78 s, 12503.3 MiB) | default (113.65 s, 3245.5 MiB) | 18.98× | 3.85× |

## When is the external default closer?

For the two defaults compare absolute dB errors per sample. Lower counts the samples where FULL_WAVE has the smaller error. Higher counts the opposite. Max excess is the largest absolute error of FULL_WAVE minus the corresponding absolute error of Sharp, retaining the sign of the difference. The last two columns give signed RCS changes at that sample. Both references can share systematic errors with FULL_WAVE.

| GHz | Control | Band | Samples | Lower | Higher | Max excess dB | Look | FULL_WAVE dB | Sharp dB |
|---:|:---|:---|---:|---:|---:|---:|:---|---:|---:|
| 1.5 | original | main | 716 | 356 | 360 | +1.1134 | 246° HH | -1.2152 | -0.1018 |
| 1.5 | original | weak | 4 | 2 | 2 | +1.0272 | 308° HH | +1.1053 | +0.0781 |
| 1.5 | tight | main | 716 | 330 | 386 | +1.1134 | 246° HH | -1.4037 | -0.2904 |
| 1.5 | tight | weak | 4 | 0 | 4 | +0.8096 | 227° HH | -1.3083 | -0.4988 |
| 3 | original | main | 648 | 442 | 206 | +1.1195 | 138° VV | +1.2834 | +0.1639 |
| 3 | original | weak | 72 | 47 | 25 | +0.9632 | 217° VV | +0.9721 | +0.0089 |
| 3 | tight | main | 656 | 425 | 231 | +1.1195 | 138° VV | +1.4818 | +0.3623 |
| 3 | tight | weak | 64 | 41 | 23 | +5.3879 | 301° HH | +5.7462 | +0.3583 |
| 4 | original | main | 512 | 357 | 155 | +0.7356 | 259° HH | -0.7673 | +0.0317 |
| 4 | original | weak | 208 | 122 | 86 | +2.7772 | 59° VV | -3.1019 | -0.3248 |
| 4 | tight | main | 514 | 340 | 174 | +0.7990 | 259° HH | -0.8440 | -0.0451 |
| 4 | tight | weak | 206 | 120 | 86 | +2.7209 | 121° VV | -2.7463 | +0.0254 |

## Sharp solver costs

The plan and cap are in GiB. No execution or field comparison for a configuration above the allocation guard. See measured errors above.

| GHz | Scale | Currents | Plan GiB | Cap GiB | Mesh s | Fill s | Factor s | Fields s |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | 1 | 13,401 | 2.048 | 13.25 | 2.17 | 43.61 | 71.58 | 11.85 |
| 3 | 1 | 27,060 | 6.491 | 13.25 | 2.30 | 126.85 | 424.16 | 60.74 |
| 4 | 1 | 38,823 | 12.546 | 13.25 | 3.96 | 429.02 | 1601.47 | 122.33 |

## Repeat in tools/FULL_WAVE

Use a trusted Git checkout with the base dependencies in [METHOD](../METHOD.md). The following runs code from the third pin. To rescore only, run the last command without `--collect`. First regenerate CURRENT with the corresponding set of runs. The earlier controls are reloaded from the committed fields or restored to scratch if needed.

~~~bash
git fetch --depth=1 --filter=blob:none --no-tags origin 852b41e3eb7cfc5d68d114abf6c00bdba8b81469
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.equal 1.5 1 --limit 13.25 --sharp || exit
  python -m checks.equal 3 1 --limit 13.25 --sharp || exit
  python -m checks.equal 4 1 --limit 13.25 --sharp || exit
) >results/sharp.jsonl
python -m checks.revised_report --collect --sharp --checked results/sharp.jsonl
~~~
