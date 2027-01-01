# Retiming the public settings after optimization

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, four BLAS and native workers. One fresh process per public solve. The 100 inch GRIM rocket, all four polarizations, 360 monostatic azimuths on the zero elevation cut. Time includes meshing and scoring. MiB is peak process RSS. The jobs share a host with development work. These are single observations. Other loads and changes in sustained CPU clock affect the ratios.

Delivery, deliveryRim and deliveryCoarse repeat **default**, **lean** and **coarse** from [CURRENT](CURRENT.md) with matching options. Checked adds the second resolution where available. Compare to the first, revised and sharp external defaults in [MATCHED](MATCHED.md), [REVISED](REVISED.md) and [SHARP](SHARP.md). The external solver runs remain pinned to those measurements. [New fields](delivery_fields.csv), [raw timings and diagnostics](delivery_runs.jsonl), [every new co-polar error](delivery_errors.csv).

## Changed computational path

Compare the same settings on the two FULL_WAVE revisions. Keep the largest absolute field difference in meters across every channel. Band and weak are maximum co-polar dB differences through and below 40 dB down from the previous peak. Agreement here does not test spatial accuracy.

| GHz | Run | Currents | Prior s | s | MiB | Estimate s | Mesh s | Integration s | Reduction s | Compression s | Factor s | Solve s | Residual | ΔF m | Band | Weak |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | delivery | 14,544 | 10.31 | 23.02 | 679.4 | 9.77 | 1.34 | 5.32 | 0.61 | 0.00 | 8.39 | 0.95 | 4.112e-12 | 0 | 0 | 0 |
| 3 | delivery | 44,748 | 56.66 | 115.40 | 1774.5 | 62.70 | 4.33 | 42.70 | 12.52 | 28.71 | 12.55 | 2.00 | 5.042e-06 | 0 | 0 | 0 |
| 4 | delivery | 78,852 | 113.65 | 310.08 | 3381.1 | 166.44 | 5.80 | 76.43 | 26.67 | 54.15 | 83.25 | 14.20 | 6.338e-06 | 0 | 0 | 0 |
| 1.5 | deliveryRim | 10,440 | 8.12 | 34.68 | 297.7 | 7.44 | 0.88 | 5.63 | 0.48 | 23.23 | 1.05 | 0.24 | 3.423e-06 | 0 | 0 | 0 |
| 3 | deliveryRim | 35,892 | 36.19 | 87.61 | 1357.3 | 43.81 | 2.31 | 24.91 | 7.74 | 23.53 | 10.67 | 1.52 | 5.108e-06 | 0 | 0 | 0 |
| 4 | deliveryRim | 57,912 | 66.02 | 212.71 | 2408.5 | 96.23 | 5.28 | 64.93 | 27.88 | 52.73 | 37.02 | 3.66 | 6.762e-06 | 0 | 0 | 0 |
| 1.5 | deliveryCoarse | 6,612 | 3.80 | 9.55 | 263.4 | 4.17 | 0.64 | 1.57 | 0.09 | 0.41 | 3.34 | 0.29 | 2.281e-06 | 0 | 0 | 0 |
| 3 | deliveryCoarse | 24,744 | 18.56 | 60.30 | 882.0 | 37.42 | 2.62 | 13.55 | 10.00 | 22.87 | 3.55 | 1.14 | 4.618e-06 | 0 | 0 | 0 |
| 4 | deliveryCoarse | 37,488 | 32.51 | 77.16 | 1440.3 | 81.33 | 2.76 | 22.35 | 5.97 | 14.17 | 15.10 | 4.25 | 5.209e-06 | 0 | 0 | 0 |

## Two mesh controls

Neither control is independent truth. Within each control split at its own VV and HH peak minus 40 dB. Give the in-band fraction within 1 dB, in-band count over 3 dB and maximum, weak count over 3 dB and maximum, and largest complex co-polar error divided by peak. The independent [audit](ACCEPTANCE.md) reads the real and imaginary components again and recomputes each score.

| GHz | Method | s | MiB | Original ≤1 | >3 | Max | Weak >3 | Max weak | ΔF | Tight ≤1 | >3 | Max | Weak >3 | Max weak | ΔF |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | first | 42.25 | 1333.8 | 92.18% | 9 | 12.2510 | 0 | 2.9503 | 0.01489 | 92.04% | 10 | 12.4396 | 0 | 2.9367 | 0.0158 |
| 1.5 | revised | 61.50 | 1771.1 | 99.72% | 0 | 1.0600 | 0 | 0.9180 | 0.004722 | 99.58% | 0 | 1.1213 | 0 | 0.7388 | 0.004875 |
| 1.5 | sharp | 129.22 | 1754.9 | 99.72% | 0 | 1.0680 | 0 | 0.9209 | 0.004718 | 99.58% | 0 | 1.1252 | 0 | 0.7380 | 0.004871 |
| 1.5 | delivery | 23.02 | 679.4 | 99.44% | 0 | 1.2215 | 0 | 1.1053 | 0.004485 | 99.16% | 0 | 1.4037 | 0 | 1.3083 | 0.005018 |
| 1.5 | deliveryRim | 34.68 | 297.7 | 98.32% | 0 | 2.0356 | 2 | 4.1113 | 0.006962 | 98.60% | 0 | 1.8433 | 0 | 2.6916 | 0.007588 |
| 1.5 | deliveryCoarse | 9.55 | 263.4 | 89.39% | 8 | 6.5064 | 2 | 3.9632 | 0.0202 | 91.06% | 8 | 6.6949 | 0 | 2.5435 | 0.02092 |
| 1.5 | checked | 135.42 | 1497.4 | 100.00% | 0 | 0.6218 | 0 | 0.6231 | 0.001679 | 100.00% | 0 | 0.5422 | 0 | 0.7966 | 0.001851 |
| 3 | first | 265.92 | 5162.1 | 79.48% | 6 | 4.0364 | 26 | 13.3121 | 0.01095 | 76.07% | 14 | 8.2499 | 26 | 16.1121 | 0.0123 |
| 3 | revised | 392.99 | 6429.1 | 97.22% | 0 | 2.1706 | 11 | 7.3763 | 0.005698 | 97.87% | 0 | 2.0907 | 10 | 6.4944 | 0.006089 |
| 3 | sharp | 614.05 | 6331.2 | 97.22% | 0 | 2.1715 | 12 | 7.4816 | 0.005698 | 97.87% | 0 | 2.0917 | 10 | 6.4421 | 0.006089 |
| 3 | delivery | 115.40 | 1774.5 | 99.38% | 0 | 1.2834 | 2 | 3.3203 | 0.00293 | 99.39% | 0 | 1.4818 | 6 | 5.7462 | 0.002814 |
| 3 | deliveryRim | 87.61 | 1357.3 | 99.69% | 0 | 1.3078 | 2 | 4.9817 | 0.003951 | 99.39% | 0 | 1.5062 | 6 | 5.7423 | 0.003445 |
| 3 | deliveryCoarse | 60.30 | 882.0 | 86.73% | 4 | 3.9840 | 22 | 14.4447 | 0.007503 | 81.40% | 8 | 6.5469 | 22 | 10.8309 | 0.008195 |
| 3 | checked | 838.22 | 2959.1 | 100.00% | 0 | 0.7791 | 4 | 8.6445 | 0.00184 | 100.00% | 0 | 0.3602 | 0 | 1.5247 | 0.001038 |
| 4 | first | 761.04 | 10476.9 | 89.84% | 4 | 4.1043 | 43 | 13.2320 | 0.007741 | 88.72% | 3 | 4.0665 | 51 | 12.0943 | 0.008703 |
| 4 | revised | 1028.03 | 12644.3 | 99.61% | 0 | 1.4852 | 8 | 8.2892 | 0.007386 | 99.81% | 0 | 1.0614 | 10 | 7.1515 | 0.007548 |
| 4 | sharp | 2156.78 | 12503.3 | 99.61% | 0 | 1.4894 | 7 | 8.4265 | 0.007381 | 99.81% | 0 | 1.0770 | 9 | 7.2888 | 0.007543 |
| 4 | delivery | 310.08 | 3381.1 | 100.00% | 0 | 0.7673 | 4 | 3.4091 | 0.001435 | 100.00% | 0 | 0.8440 | 0 | 2.8290 | 0.001499 |
| 4 | deliveryRim | 212.71 | 2408.5 | 99.22% | 0 | 2.7307 | 4 | 4.7729 | 0.003046 | 99.61% | 0 | 1.0998 | 8 | 4.7665 | 0.00336 |
| 4 | deliveryCoarse | 77.16 | 1440.3 | 94.92% | 0 | 2.1937 | 36 | 5.9154 | 0.005289 | 94.16% | 0 | 2.2704 | 40 | 6.9809 | 0.005578 |
| 4 | checked | 1943.78 | 6090.9 | 100.00% | 0 | 0.2840 | 0 | 2.2047 | 0.000934 | 100.00% | 0 | 0.3275 | 0 | 1.1796 | 0.000503 |

## Matching each external default

A setting must match or improve all six measures for **each** control. Choose the fastest eligible one from the three new timings. Divide the external time and memory by its time and memory. A dash means the tested settings did not qualify. This selection is retrospective. An external solver can itself fail the accuracy goal.

| GHz | External | Matched setting | Time | Memory |
|---:|:---|:---|---:|---:|
| 1.5 | first | delivery | 1.84× | 1.96× |
| 1.5 | revised | – | – | – |
| 1.5 | sharp | – | – | – |
| 3 | first | deliveryRim | 3.04× | 3.80× |
| 3 | revised | deliveryRim | 4.49× | 4.74× |
| 3 | sharp | deliveryRim | 7.01× | 4.66× |
| 4 | first | deliveryCoarse | 9.86× | 7.27× |
| 4 | revised | delivery | 3.32× | 3.74× |
| 4 | sharp | delivery | 6.96× | 3.70× |

## Repeat in tools/FULL_WAVE

Use the retained controls, or first reproduce the referenced reports. Omit `--collect` to rebuild the tables from committed fields.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.current delivery --ghz 1.5 --options '{"threads":4}' || exit
  python -m checks.current delivery --ghz 3 --options '{"threads":4}' || exit
  python -m checks.current delivery --ghz 4 --options '{"threads":4}' || exit
  python -m checks.current deliveryRim --ghz 1.5 --options '{"algorithm":"axial","spacing":0.183,"grading":0.69,"fin_refine":true,"threads":4}' || exit
  python -m checks.current deliveryRim --ghz 3 --options '{"algorithm":"axial","spacing":0.183,"grading":0.69,"fin_refine":true,"threads":4}' || exit
  python -m checks.current deliveryRim --ghz 4 --options '{"algorithm":"axial","spacing":0.183,"grading":0.69,"fin_refine":true,"threads":4}' || exit
  python -m checks.current deliveryCoarse --ghz 1.5 --options '{"algorithm":"axial","quality":"survey","threads":4}' || exit
  python -m checks.current deliveryCoarse --ghz 3 --options '{"algorithm":"axial","quality":"survey","threads":4}' || exit
  python -m checks.current deliveryCoarse --ghz 4 --options '{"algorithm":"axial","quality":"survey","threads":4}' || exit
) >results/delivery_runs.jsonl
python -m checks.delivery_report --collect
python -m checks.audit --write
~~~
