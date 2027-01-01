# Updated external comparison on the finned body

The comparator advanced during the study. Use `e84b8b4638921963881225dba30fc8de76e9ad83` as a second external pin. It changes edge sizing and the magnetic share, keeping both native binaries. Revised denotes its defaults. × multiplies its bulk target length. First is the earlier [external default](MATCHED.md). Lowercase labels use the corresponding [FULL_WAVE configurations](CURRENT.md). Each solver constructs its own mesh from the same 100 inch GRIM assembly example.

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS threads. One sweep per process, 360 equatorial azimuths, all polarizations. Wall time includes remeshing and final scoring and excludes imports and file I/O for the retrieved fields. Peak is process RSS in MiB. Timing can include brief lower-priority development checks. In particular the ×1.3 trial at 3 GHz shared the CPU quota with a packaged test and the ×0.87 trial with small numerical checks. These are wall times under that load. See the [updated amplitudes](revised_fields.csv) and [each change over 1 dB against the original control](revised_misses.csv).

**The absolute error is unknown.** Both original and tight controls are FULL_WAVE solutions and may share bias. See [CURRENT](CURRENT.md) for their settings, warnings and costs. Count each angle and co-polarization separately. Split at −40 dB relative to the control peak at each frequency. ΔF compares complex amplitudes to the same peak. Cross is absolute leakage in meters in the symmetry plane. The external solver supplies one cross channel, FULL_WAVE supplies both.

## All settings against each control

| GHz | Control | Run | Currents | Wall s | MiB | Main | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF / peak | Cross m |
|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | original | First | 11,343 | 42.25 | 1333.8 | 716 | 92.18% | 9 | 12.2510 | 4 | 0 | 2.9503 | 0.01489 | 0.0003161 |
| 1.5 | original | Revised | 13,506 | 61.50 | 1771.1 | 716 | 99.72% | 0 | 1.0600 | 4 | 0 | 0.9180 | 0.004722 | 0.0002652 |
| 1.5 | original | ×1.2 | 10,011 | 35.70 | 1056.0 | 716 | 99.58% | 0 | 1.4975 | 4 | 0 | 0.9363 | 0.00844 | 0.000423 |
| 1.5 | original | ×0.8 | 18,222 | 144.07 | 3072.0 | 716 | 99.86% | 0 | 1.0172 | 4 | 0 | 0.6453 | 0.003929 | 0.0001181 |
| 1.5 | original | ×0.65 | 29,751 | 570.96 | 7503.1 | 716 | 99.72% | 0 | 1.2144 | 4 | 0 | 0.5005 | 0.004745 | 0.000124 |
| 1.5 | original | default | 14,544 | 10.31 | 678.9 | 716 | 99.44% | 0 | 1.2215 | 4 | 0 | 1.1053 | 0.004485 | 4.053e-16 |
| 1.5 | original | lean | 10,440 | 8.12 | 300.4 | 716 | 98.32% | 0 | 2.0356 | 4 | 2 | 4.1113 | 0.006962 | 3.425e-16 |
| 1.5 | original | coarse | 6,612 | 3.80 | 263.4 | 716 | 89.39% | 8 | 6.5064 | 4 | 2 | 3.9632 | 0.0202 | 5.306e-16 |
| 1.5 | original | checked | 23,112 | 135.42 | 1497.4 | 716 | 100.00% | 0 | 0.6218 | 4 | 0 | 0.6231 | 0.001679 | 2.576e-16 |
| 1.5 | tight | First | 11,343 | 42.25 | 1333.8 | 716 | 92.04% | 10 | 12.4396 | 4 | 0 | 2.9367 | 0.0158 | 0.0003161 |
| 1.5 | tight | Revised | 13,506 | 61.50 | 1771.1 | 716 | 99.58% | 0 | 1.1213 | 4 | 0 | 0.7388 | 0.004875 | 0.0002652 |
| 1.5 | tight | ×1.2 | 10,011 | 35.70 | 1056.0 | 716 | 99.72% | 0 | 1.0742 | 4 | 0 | 1.2939 | 0.008286 | 0.000423 |
| 1.5 | tight | ×0.8 | 18,222 | 144.07 | 3072.0 | 716 | 99.72% | 0 | 1.2096 | 4 | 0 | 1.0754 | 0.003397 | 0.0001181 |
| 1.5 | tight | ×0.65 | 29,751 | 570.96 | 7503.1 | 716 | 99.72% | 0 | 1.4068 | 4 | 0 | 1.1169 | 0.004179 | 0.000124 |
| 1.5 | tight | default | 14,544 | 10.31 | 678.9 | 716 | 99.16% | 0 | 1.4037 | 4 | 0 | 1.3083 | 0.005018 | 4.053e-16 |
| 1.5 | tight | lean | 10,440 | 8.12 | 300.4 | 716 | 98.60% | 0 | 1.8433 | 4 | 0 | 2.6916 | 0.007588 | 3.425e-16 |
| 1.5 | tight | coarse | 6,612 | 3.80 | 263.4 | 716 | 91.06% | 8 | 6.6949 | 4 | 0 | 2.5435 | 0.02092 | 5.306e-16 |
| 1.5 | tight | checked | 23,112 | 135.42 | 1497.4 | 716 | 100.00% | 0 | 0.5422 | 4 | 0 | 0.7966 | 0.001851 | 2.576e-16 |
| 3 | original | First | 24,156 | 265.92 | 5162.1 | 648 | 79.48% | 6 | 4.0364 | 72 | 26 | 13.3121 | 0.01095 | 0.0005836 |
| 3 | original | Revised | 27,219 | 392.99 | 6429.1 | 648 | 97.22% | 0 | 2.1706 | 72 | 11 | 7.3763 | 0.005698 | 0.0005656 |
| 3 | original | ×1.3 | 15,993 | 140.01 | 2442.6 | 648 | 85.80% | 3 | 6.2295 | 72 | 23 | 8.1144 | 0.0123 | 0.001501 |
| 3 | original | ×0.87 | 33,045 | 744.01 | 9199.8 | 648 | 98.46% | 0 | 1.7739 | 72 | 6 | 9.4772 | 0.00342 | 0.0002245 |
| 3 | original | default | 44,748 | 56.66 | 1713.3 | 648 | 99.38% | 0 | 1.2834 | 72 | 2 | 3.3203 | 0.00293 | 7.981e-16 |
| 3 | original | lean | 35,892 | 36.19 | 1304.6 | 648 | 99.69% | 0 | 1.3078 | 72 | 2 | 4.9817 | 0.003951 | 7.437e-16 |
| 3 | original | coarse | 24,744 | 18.56 | 870.1 | 648 | 86.73% | 4 | 3.9840 | 72 | 22 | 14.4447 | 0.007503 | 7.157e-16 |
| 3 | original | checked | 75,996 | 838.22 | 2959.1 | 648 | 100.00% | 0 | 0.7791 | 72 | 4 | 8.6445 | 0.00184 | 5.315e-16 |
| 3 | tight | First | 24,156 | 265.92 | 5162.1 | 656 | 76.07% | 14 | 8.2499 | 64 | 26 | 16.1121 | 0.0123 | 0.0005836 |
| 3 | tight | Revised | 27,219 | 392.99 | 6429.1 | 656 | 97.87% | 0 | 2.0907 | 64 | 10 | 6.4944 | 0.006089 | 0.0005656 |
| 3 | tight | ×1.3 | 15,993 | 140.01 | 2442.6 | 656 | 84.45% | 4 | 6.8571 | 64 | 23 | 10.8808 | 0.01247 | 0.001501 |
| 3 | tight | ×0.87 | 33,045 | 744.01 | 9199.8 | 656 | 99.54% | 0 | 1.6940 | 64 | 5 | 8.1983 | 0.003766 | 0.0002245 |
| 3 | tight | default | 44,748 | 56.66 | 1713.3 | 656 | 99.39% | 0 | 1.4818 | 64 | 6 | 5.7462 | 0.002814 | 7.981e-16 |
| 3 | tight | lean | 35,892 | 36.19 | 1304.6 | 656 | 99.39% | 0 | 1.5062 | 64 | 6 | 5.7423 | 0.003445 | 7.437e-16 |
| 3 | tight | coarse | 24,744 | 18.56 | 870.1 | 656 | 81.40% | 8 | 6.5469 | 64 | 22 | 10.8309 | 0.008195 | 7.157e-16 |
| 3 | tight | checked | 75,996 | 838.22 | 2959.1 | 656 | 100.00% | 0 | 0.3602 | 64 | 0 | 1.5247 | 0.001038 | 5.315e-16 |
| 4 | original | First | 35,343 | 761.04 | 10476.9 | 512 | 89.84% | 4 | 4.1043 | 208 | 43 | 13.2320 | 0.007741 | 0.0008894 |
| 4 | original | Revised | 39,000 | 1028.03 | 12644.3 | 512 | 99.61% | 0 | 1.4852 | 208 | 8 | 8.2892 | 0.007386 | 0.0007713 |
| 4 | original | ×1.22 | 31,953 | 651.32 | 8747.1 | 512 | 96.88% | 0 | 2.5517 | 208 | 24 | 9.4617 | 0.008547 | 0.001212 |
| 4 | original | default | 78,852 | 113.65 | 3245.5 | 512 | 100.00% | 0 | 0.7673 | 208 | 4 | 3.4091 | 0.001435 | 9.911e-16 |
| 4 | original | lean | 57,912 | 66.02 | 2477.4 | 512 | 99.22% | 0 | 2.7307 | 208 | 4 | 4.7729 | 0.003046 | 1.134e-15 |
| 4 | original | coarse | 37,488 | 32.51 | 1432.3 | 512 | 94.92% | 0 | 2.1937 | 208 | 36 | 5.9154 | 0.005289 | 1.321e-15 |
| 4 | original | checked | 131,664 | 1943.78 | 6090.9 | 512 | 100.00% | 0 | 0.2840 | 208 | 0 | 2.2047 | 0.000934 | 6.053e-16 |
| 4 | tight | First | 35,343 | 761.04 | 10476.9 | 514 | 88.72% | 3 | 4.0665 | 206 | 51 | 12.0943 | 0.008703 | 0.0008894 |
| 4 | tight | Revised | 39,000 | 1028.03 | 12644.3 | 514 | 99.81% | 0 | 1.0614 | 206 | 10 | 7.1515 | 0.007548 | 0.0007713 |
| 4 | tight | ×1.22 | 31,953 | 651.32 | 8747.1 | 514 | 97.28% | 0 | 2.3073 | 206 | 26 | 8.9456 | 0.0087 | 0.001212 |
| 4 | tight | default | 78,852 | 113.65 | 3245.5 | 514 | 100.00% | 0 | 0.8440 | 206 | 0 | 2.8290 | 0.001499 | 9.911e-16 |
| 4 | tight | lean | 57,912 | 66.02 | 2477.4 | 514 | 99.61% | 0 | 1.0998 | 206 | 8 | 4.7665 | 0.00336 | 1.134e-15 |
| 4 | tight | coarse | 37,488 | 32.51 | 1432.3 | 514 | 94.16% | 0 | 2.2704 | 206 | 40 | 6.9809 | 0.005578 | 1.321e-15 |
| 4 | tight | checked | 131,664 | 1943.78 | 6090.9 | 514 | 100.00% | 0 | 0.3275 | 206 | 0 | 1.1796 | 0.000503 | 6.053e-16 |

## Fastest settings passing on both controls

Use one fixed configuration per frequency for both controls. Band requires at least 99% within 1 dB and every sample within 3 dB through the floor. All also requires every weaker sample within 3 dB. The 3 dB only test drops the 1 dB goal. Revised default sets six thresholds using the revised default. Match fixes one external run and checks those same six criteria individually against both controls. A FULL_WAVE run must equal or improve its percentage, both maxima, both miss counts and peak-normalized complex discrepancy. A dash means no qualifying run in the experiment. Ratios divide external time and memory by FULL_WAVE time and memory.

| GHz | Criterion | External | FULL_WAVE | Time | Memory |
|---:|:---|:---|:---|---:|---:|
| 1.5 | Band | ×1.2 (35.70 s, 1056.0 MiB) | default (10.31 s, 678.9 MiB) | 3.46× | 1.56× |
| 1.5 | All | ×1.2 (35.70 s, 1056.0 MiB) | default (10.31 s, 678.9 MiB) | 3.46× | 1.56× |
| 1.5 | 3 dB only | ×1.2 (35.70 s, 1056.0 MiB) | default (10.31 s, 678.9 MiB) | 3.46× | 1.56× |
| 1.5 | Revised default | Revised (61.50 s, 1771.1 MiB) | – | – | – |
| 1.5 | Match ×1.2 | ×1.2 (35.70 s, 1056.0 MiB) | checked (135.42 s, 1497.4 MiB) | 0.26× | 0.71× |
| 1.5 | Match Revised | Revised (61.50 s, 1771.1 MiB) | – | – | – |
| 1.5 | Match ×0.8 | ×0.8 (144.07 s, 3072.0 MiB) | checked (135.42 s, 1497.4 MiB) | 1.06× | 2.05× |
| 1.5 | Match ×0.65 | ×0.65 (570.96 s, 7503.1 MiB) | – | – | – |
| 3 | Band | – | lean (36.19 s, 1304.6 MiB) | – | – |
| 3 | All | – | – | – | – |
| 3 | 3 dB only | – | – | – | – |
| 3 | Revised default | Revised (392.99 s, 6429.1 MiB) | lean (36.19 s, 1304.6 MiB) | 10.86× | 4.93× |
| 3 | Match ×1.3 | ×1.3 (140.01 s, 2442.6 MiB) | lean (36.19 s, 1304.6 MiB) | 3.87× | 1.87× |
| 3 | Match Revised | Revised (392.99 s, 6429.1 MiB) | lean (36.19 s, 1304.6 MiB) | 10.86× | 4.93× |
| 3 | Match ×0.87 | ×0.87 (744.01 s, 9199.8 MiB) | checked (838.22 s, 2959.1 MiB) | 0.89× | 3.11× |
| 4 | Band | Revised (1028.03 s, 12644.3 MiB) | lean (66.02 s, 2477.4 MiB) | 15.57× | 5.10× |
| 4 | All | – | checked (1943.78 s, 6090.9 MiB) | – | – |
| 4 | 3 dB only | – | checked (1943.78 s, 6090.9 MiB) | – | – |
| 4 | Revised default | Revised (1028.03 s, 12644.3 MiB) | default (113.65 s, 3245.5 MiB) | 9.05× | 3.90× |
| 4 | Match ×1.22 | ×1.22 (651.32 s, 8747.1 MiB) | default (113.65 s, 3245.5 MiB) | 5.73× | 2.70× |
| 4 | Match Revised | Revised (1028.03 s, 12644.3 MiB) | default (113.65 s, 3245.5 MiB) | 9.05× | 3.90× |

## When is the external default closer?

For the two defaults compare absolute dB errors per sample. Lower counts the samples where FULL_WAVE has the smaller error. Higher counts the opposite. Max excess is the largest absolute error of FULL_WAVE minus the corresponding absolute error of Revised, retaining the sign of the difference. The last two columns give signed RCS changes at that sample. Both references can share systematic errors with FULL_WAVE.

| GHz | Control | Band | Samples | Lower | Higher | Max excess dB | Look | FULL_WAVE dB | Revised dB |
|---:|:---|:---|---:|---:|---:|---:|:---|---:|---:|
| 1.5 | original | main | 716 | 360 | 356 | +1.0985 | 246° HH | -1.2152 | -0.1167 |
| 1.5 | original | weak | 4 | 2 | 2 | +1.0644 | 308° HH | +1.1053 | +0.0409 |
| 1.5 | tight | main | 716 | 326 | 390 | +1.0985 | 246° HH | -1.4037 | -0.3053 |
| 1.5 | tight | weak | 4 | 0 | 4 | +0.8066 | 227° HH | -1.3083 | -0.5017 |
| 3 | original | main | 648 | 438 | 210 | +1.1140 | 138° VV | +1.2834 | +0.1694 |
| 3 | original | weak | 72 | 47 | 25 | +0.9717 | 217° VV | +0.9721 | +0.0004 |
| 3 | tight | main | 656 | 425 | 231 | +1.1140 | 138° VV | +1.4818 | +0.3678 |
| 3 | tight | weak | 64 | 41 | 23 | +5.2968 | 301° HH | +5.7462 | +0.4494 |
| 4 | original | main | 512 | 357 | 155 | +0.7171 | 259° HH | -0.7673 | +0.0502 |
| 4 | original | weak | 208 | 122 | 86 | +2.7311 | 121° VV | -3.1019 | -0.3709 |
| 4 | tight | main | 514 | 340 | 174 | +0.8175 | 259° HH | -0.8440 | -0.0265 |
| 4 | tight | weak | 206 | 120 | 86 | +2.7311 | 121° VV | -2.7463 | -0.0152 |

## Revised solver costs

The plan and cap are in GiB. No execution or field comparison for a configuration above the allocation guard. See measured errors above.

| GHz | Scale | Currents | Plan GiB | Cap GiB | Mesh s | Fill s | Factor s | Fields s |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | 1 | 13,506 | 2.072 | 13.25 | 1.78 | 20.01 | 32.39 | 7.31 |
| 3 | 1 | 27,219 | 6.560 | 13.25 | 2.69 | 93.08 | 273.29 | 23.93 |
| 4 | 1 | 39,000 | 12.653 | 13.25 | 2.97 | 160.93 | 815.91 | 48.23 |
| 1.5 | 1.2 | 10,011 | 1.376 | 11.00 | 0.88 | 14.43 | 15.63 | 4.76 |
| 1.5 | 0.8 | 18,222 | 3.299 | 11.00 | 1.55 | 42.40 | 87.20 | 12.91 |
| 1.5 | 0.65 | 29,751 | 7.695 | 11.00 | 2.62 | 120.54 | 411.87 | 35.93 |
| 3 | 1.3 | 15,993 | 2.678 | 11.00 | 1.39 | 33.66 | 79.30 | 25.64 |
| 3 | 0.87 | 33,045 | 9.314 | 11.00 | 4.14 | 168.45 | 531.93 | 39.48 |
| 4 | 1.22 | 31,953 | 8.759 | 11.00 | 2.90 | 129.55 | 483.79 | 35.08 |

## Repeat in tools/FULL_WAVE

Use a trusted Git checkout with the base dependencies in [METHOD](../METHOD.md). The following runs code from the second pin. To rescore only, run the last command without `--collect`. First regenerate CURRENT with the corresponding set of runs. The earlier controls are reloaded from the committed fields or restored to scratch if needed.

~~~bash
git fetch --depth=1 --filter=blob:none --no-tags origin e84b8b4638921963881225dba30fc8de76e9ad83
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.equal 1.5 1 --limit 13.25 --revised || exit
  python -m checks.equal 3 1 --limit 13.25 --revised || exit
  python -m checks.equal 4 1 --limit 13.25 --revised || exit
) >results/revised.jsonl
(
  python -m checks.equal 1.5 1.2 --limit 11 --revised || exit
  python -m checks.equal 1.5 0.8 --limit 11 --revised || exit
  python -m checks.equal 1.5 0.65 --limit 11 --revised || exit
  python -m checks.equal 3 1.3 --limit 11 --revised || exit
  python -m checks.equal 3 0.87 --limit 11 --revised || exit
  python -m checks.equal 4 1.22 --limit 11 --revised || exit
) >results/revised_scale.jsonl
python -m checks.revised_report --collect --checked results/revised.jsonl results/revised_scale.jsonl
~~~
