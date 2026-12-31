# Supplied sphere, can, disk and spindle

Linux x64 on AMD EPYC 9V74 80-Core Processor. Four-core quota, four native and BLAS threads. Each example ran in a new process. The total uses the sum of wall seconds for the tests and maximum process peak RSS in MiB. Some of the earlier runs overlapped development and short tests. Timings are indicative. The inputs and reference frequencies are fixed. Both solvers use their own automatic sizing. The external solver is at `9f3ea0a0147df0587cea2e44eb8eae80a0510d09`. The comparisons use the complex amplitudes provided by the fixture generator. It uses a spherical series for the ball and GHOST for the other three bodies. The archived baseline and FULL_WAVE runs were recorded at `b8f03b0` and `f5edf86` respectively. Later versions can change the numbers.

Score both VV and HH for every look. The band includes magnitudes down to 40 dB below the joint reference peak at each frequency. Count the rest as weak. The last column is the largest absolute complex field difference divided by that peak. Read all changes exceeding 1 dB for [FULL_WAVE](auto_outliers.csv) and the [external solver](early_outliers.csv) under the run name `base_round`.

| Body | Solver | Wall s | MiB | Band | Within 1 dB | Percent | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ball | External | 26.24 | 359.5 | 8,688 | 8,688 | 100.000% | 0 | 0.04381 | 0 | 0 | 0 | 0.012308 |
| ball | FULL_WAVE | 22.75 | 189.2 | 8,688 | 8,688 | 100.000% | 0 | 0.042832 | 0 | 0 | 0 | 0.011566 |
| can | External | 64.78 | 1093.4 | 7,216 | 7,192 | 99.667% | 0 | 2.6335 | 24 | 5 | 3.1812 | 0.010447 |
| can | FULL_WAVE | 25.20 | 272.4 | 7,216 | 7,215 | 99.986% | 0 | 1.0211 | 24 | 2 | 3.4762 | 0.0088083 |
| disk | External | 25.55 | 585.8 | 7,166 | 7,156 | 99.860% | 0 | 1.224 | 74 | 2 | 3.1528 | 0.0074449 |
| disk | FULL_WAVE | 36.19 | 306.2 | 7,166 | 7,166 | 100.000% | 0 | 0.81411 | 74 | 0 | 2.3912 | 0.0028722 |
| spindle | External | 147.57 | 2040.3 | 4,233 | 4,154 | 98.134% | 5 | 5.6509 | 111 | 9 | 9.4745 | 0.027287 |
| spindle | FULL_WAVE | 31.78 | 415.0 | 4,233 | 4,223 | 99.764% | 0 | 2.1566 | 111 | 4 | 7.0568 | 0.010027 |
| All | External | 264.14 | 2040.3 | 27,303 | 27,190 | 99.586% | 5 | 5.6509 | 209 | 16 | 9.4745 | 0.027287 |
| All | FULL_WAVE | 115.92 | 415.0 | 27,303 | 27,292 | 99.960% | 0 | 2.1566 | 209 | 6 | 7.0568 | 0.011566 |

## Individual runs

| Body | GHz | Solver | Currents | Wall s | MiB | Band | Within 1 dB | Percent | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ball | 0.5 | External | 2,421 | 4.22 | 183.0 | 1,448 | 1,448 | 100.000% | 0 | 0.0055759 | 0 | 0 | 0 | 0.0007929 |
| ball | 0.5 | FULL_WAVE | 3,096 | 4.30 | 188.8 | 1,448 | 1,448 | 100.000% | 0 | 0.0056271 | 0 | 0 | 0 | 0.00078981 |
| ball | 1 | External | 2,421 | 3.12 | 183.6 | 1,448 | 1,448 | 100.000% | 0 | 0.027215 | 0 | 0 | 0 | 0.0034094 |
| ball | 1 | FULL_WAVE | 3,096 | 3.86 | 189.0 | 1,448 | 1,448 | 100.000% | 0 | 0.027148 | 0 | 0 | 0 | 0.0034261 |
| ball | 1.3091 | External | 2,421 | 3.25 | 183.1 | 1,448 | 1,448 | 100.000% | 0 | 0.032113 | 0 | 0 | 0 | 0.0057525 |
| ball | 1.3091 | FULL_WAVE | 3,096 | 3.90 | 189.2 | 1,448 | 1,448 | 100.000% | 0 | 0.033996 | 0 | 0 | 0 | 0.0056511 |
| ball | 1.5 | External | 2,421 | 3.89 | 183.9 | 1,448 | 1,448 | 100.000% | 0 | 0.04381 | 0 | 0 | 0 | 0.008347 |
| ball | 1.5 | FULL_WAVE | 3,096 | 4.33 | 188.7 | 1,448 | 1,448 | 100.000% | 0 | 0.041043 | 0 | 0 | 0 | 0.0079903 |
| ball | 2 | External | 2,421 | 3.89 | 183.9 | 1,448 | 1,448 | 100.000% | 0 | 0.020378 | 0 | 0 | 0 | 0.012308 |
| ball | 2 | FULL_WAVE | 3,096 | 3.44 | 188.8 | 1,448 | 1,448 | 100.000% | 0 | 0.013246 | 0 | 0 | 0 | 0.011566 |
| ball | 3 | External | 4,626 | 7.88 | 359.5 | 1,448 | 1,448 | 100.000% | 0 | 0.038435 | 0 | 0 | 0 | 0.010124 |
| ball | 3 | FULL_WAVE | 3,096 | 2.92 | 189.0 | 1,448 | 1,448 | 100.000% | 0 | 0.042832 | 0 | 0 | 0 | 0.010793 |
| can | 0.75 | External | 1,392 | 2.03 | 116.9 | 1,448 | 1,448 | 100.000% | 0 | 0.15318 | 0 | 0 | 0 | 0.0076394 |
| can | 0.75 | FULL_WAVE | 9,504 | 3.54 | 206.1 | 1,448 | 1,448 | 100.000% | 0 | 0.04879 | 0 | 0 | 0 | 0.0034767 |
| can | 1 | External | 1,497 | 2.18 | 119.9 | 1,448 | 1,432 | 98.895% | 0 | 2.6335 | 0 | 0 | 0 | 0.0069841 |
| can | 1 | FULL_WAVE | 9,504 | 4.89 | 214.4 | 1,448 | 1,448 | 100.000% | 0 | 0.87719 | 0 | 0 | 0 | 0.002426 |
| can | 1.5 | External | 4,389 | 9.65 | 342.7 | 1,442 | 1,442 | 100.000% | 0 | 0.76498 | 6 | 1 | 3.0231 | 0.0062047 |
| can | 1.5 | FULL_WAVE | 9,504 | 3.00 | 235.2 | 1,442 | 1,442 | 100.000% | 0 | 0.45402 | 6 | 0 | 1.3854 | 0.0044836 |
| can | 2 | External | 5,454 | 14.01 | 460.1 | 1,442 | 1,440 | 99.861% | 0 | 1.3075 | 6 | 2 | 3.0239 | 0.0069496 |
| can | 2 | FULL_WAVE | 9,504 | 6.30 | 267.3 | 1,442 | 1,441 | 99.931% | 0 | 1.0211 | 6 | 0 | 2.3648 | 0.0060157 |
| can | 3 | External | 9,771 | 36.91 | 1093.4 | 1,436 | 1,430 | 99.582% | 0 | 1.6321 | 12 | 2 | 3.1812 | 0.010447 |
| can | 3 | FULL_WAVE | 12,312 | 7.46 | 272.4 | 1,436 | 1,436 | 100.000% | 0 | 0.86273 | 12 | 2 | 3.4762 | 0.0088083 |
| disk | 1 | External | 534 | 0.82 | 76.0 | 1,448 | 1,444 | 99.724% | 0 | 1.224 | 0 | 0 | 0 | 0.0074449 |
| disk | 1 | FULL_WAVE | 13,824 | 3.83 | 258.8 | 1,448 | 1,448 | 100.000% | 0 | 0.15572 | 0 | 0 | 0 | 0.0016978 |
| disk | 1.5 | External | 912 | 1.04 | 91.8 | 1,446 | 1,442 | 99.723% | 0 | 1.0241 | 2 | 0 | 0.85752 | 0.0059556 |
| disk | 1.5 | FULL_WAVE | 13,824 | 2.91 | 271.1 | 1,446 | 1,446 | 100.000% | 0 | 0.29731 | 2 | 0 | 0.18892 | 0.002278 |
| disk | 2 | External | 1,491 | 2.28 | 120.2 | 1,446 | 1,446 | 100.000% | 0 | 0.36696 | 2 | 0 | 0.031748 | 0.0062072 |
| disk | 2 | FULL_WAVE | 13,824 | 8.00 | 280.3 | 1,446 | 1,446 | 100.000% | 0 | 0.14154 | 2 | 0 | 0.36311 | 0.0022968 |
| disk | 3 | External | 3,972 | 5.53 | 304.2 | 1,444 | 1,442 | 99.861% | 0 | 1.1229 | 4 | 0 | 0.94391 | 0.0047584 |
| disk | 3 | FULL_WAVE | 13,824 | 8.29 | 286.9 | 1,444 | 1,444 | 100.000% | 0 | 0.81411 | 4 | 0 | 0.82546 | 0.0028722 |
| disk | 5 | External | 6,369 | 15.87 | 585.8 | 1,382 | 1,382 | 100.000% | 0 | 0.77408 | 66 | 2 | 3.1528 | 0.0039923 |
| disk | 5 | FULL_WAVE | 15,984 | 13.16 | 306.2 | 1,382 | 1,382 | 100.000% | 0 | 0.52446 | 66 | 0 | 2.3912 | 0.0027882 |
| spindle | 1 | External | 4,533 | 9.69 | 366.2 | 1,430 | 1,412 | 98.741% | 0 | 2.8136 | 18 | 2 | 3.7887 | 0.023089 |
| spindle | 1 | FULL_WAVE | 16,416 | 6.24 | 339.9 | 1,430 | 1,430 | 100.000% | 0 | 0.64015 | 18 | 2 | 4.116 | 0.004751 |
| spindle | 1.5 | External | 8,412 | 32.18 | 893.8 | 1,414 | 1,407 | 99.505% | 1 | 3.1148 | 34 | 2 | 9.4745 | 0.0084699 |
| spindle | 1.5 | FULL_WAVE | 16,416 | 8.92 | 357.7 | 1,414 | 1,410 | 99.717% | 0 | 2.1566 | 34 | 2 | 7.0568 | 0.0058115 |
| spindle | 2 | External | 14,085 | 105.69 | 2040.3 | 1,389 | 1,335 | 96.112% | 4 | 5.6509 | 59 | 5 | 4.7662 | 0.027287 |
| spindle | 2 | FULL_WAVE | 20,520 | 16.61 | 415.0 | 1,389 | 1,383 | 99.568% | 0 | 1.8492 | 59 | 0 | 2.0409 | 0.010027 |

## Reproduce

From tools/FULL_WAVE with the pinned GRIM checkout and [external test dependency](../METHOD.md#reproducing-the-comparison). The last command also works with the archived results alone. Use the two run names to select rows if a CSV contains additional series. When regenerating the fields, pass the two new CSV paths in the report command.

~~~bash
mkdir -p scratch/fixtures
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures odd
python -m checks.baseline_family >results/base_round.jsonl
python -m checks.family --prefix auto >results/family_auto.jsonl
python -m checks.outliers results/base_round.jsonl >scratch/family-external.csv
python -m checks.outliers results/family_auto.jsonl >scratch/family-auto.csv
python -m checks.family_report --base results/base_round.jsonl --full results/family_auto.jsonl --base-csv results/early_outliers.csv --full-csv results/auto_outliers.csv --output results/FAMILY.md
~~~
