# How often did the verification warning identify a bad look?

Apply the public `verify=true` option unchanged to the higher-frequency [Austin PRIME holdouts](PRIME.md). Use the same orientation, sizes, published frequencies and material properties as that report. The reference computation supplies VV and HH magnitudes on 361 azimuths at half-degree spacing. It has its own errors. The available laboratory measurements give separate comparisons below. Neither is used to construct the runtime warnings. [University license](../checks/AUSTIN_LICENSE.txt).

Linux x64, AMD EPYC 9V74 80-Core Processor, four native and BLAS workers on a four-core quota. Run each case in a fresh process. The host also ran short file, build and low priority solver checks. Elapsed seconds start after reading the control tables and cover aircraft input, meshing, both solves and runtime checks. MiB is process peak RSS including the subsequent `.grim` round trip, comparison and scoring. Plan seconds sum the two estimates. Plan GB is the larger decimal memory estimate. Refusal times include all work up to that point.

The separate **paged** row repeats the resin job with reciprocal factors and packed temporary files to fit the available memory. It keeps both meshes. Count it in the aggregates only if the original job was refused. Its preliminary plan overlapped a longer solve.

| Case, GHz | Coarse | Fine | Plan s | Plan GB | s | MiB | Residual | Repeats ΔF / peak | Alerts |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| IVA-AA-5.12 | 7,368 | 9,453 | 68.3 | 2.333 | 33.36 | 1299.3 | 1.76e-11 | 5.853e-12 | 2 |
| IVA-AB-5.12 | 7,128 | 9,858 | 72.1 | 2.484 | 36.45 | 1392.0 | 2.732e-11 | – | 4 |
| IVC-AA-5.12 | 12,564 | 15,753 | 191.1 | 5.104 | 83.80 | 3025.8 | 7.572e-11 | 3.946e-12 | 2 |
| IVC-AB-5.12 | 11,829 | 15,999 | 191.5 | 5.237 | 154.47 | 3337.7 | 8.013e-11 | – | 4 |
| IVB-AA-5.12 | 14,940 | 21,222 | 571.7 | 8.537 | 209.56 | 4950.0 | 4.425e-13 | 6.248e-12 | 3 |
| IVB-AB-5.12 | 14,292 | 22,764 | 644.6 | 9.595 | 192.10 | 5643.4 | 6.366e-14 | – | 3 |
| IVA-AA-7 | 8,253 | 11,223 | 93.4 | 3.009 | 51.21 | 1716.6 | 1.09e-11 | 9.994e-12 | 4 |
| IVC-AA-7 | 14,079 | 18,384 | 260.2 | 6.563 | 125.23 | 3993.9 | 7.53e-11 | 6.156e-12 | 4 |
| IVB-AA-7 | 21,294 | 37,830 | 1692.7 | 8.584 | 438.22 | 4987.9 | 9.569e-06 | 9.575e-12 | 2 |
| IVA-AA-10.25 | 12,222 | 21,012 | 317.9 | 8.187 | 121.43 | 5093.8 | 8.559e-12 | 7.396e-12 | 3 |
| IVC-AA-10.24 | 20,037 | 30,015 | 661.6 | 7.574 | 200.88 | 4678.1 | 1.171e-05 | 6.71e-12 | 2 |
| IVB-AA-10.25 | – | – | 5630.44 | 14.188 | 303.32 | 5529.0 | – | – | Refused |
| IVB-AA-10.25-paged | 39,606 | 69,282 | 3822.4 | 4.115 | 2965.04 | 2577.8 | 1.449e-05 | 9.671e-06 | 3 |

Repeats compares all four coarser fields to the original AA defaults on the same angles. The verification run disables angular interpolation. The residual and number of distinct alerts are from the returned fine result, including refinement alerts. The [raw records](prime_audit.jsonl) retain coarse diagnostics and every alert.

* IVB-AA-10.25 — Estimated 14.19 GB exceeds available budget 13.30 GB

The first IVB-AA-10.25 refusal cost 303.318 s and 5529.0 MiB. After preflighting **both** grids the [repeat](before_assembly.jsonl) with the same 13.30 GB budget took 9.372 s and 123.2 MiB. A guard checked that neither current solve started. Both stopped for the same reason before a field was available. There is no accuracy comparison for the refusals.

[Paged plan](prime_pageplan.jsonl) and [paged run](prime_page.jsonl).

## Coverage against the reference computation

A bad look differs by more than 3 dB from the published computation. Define the scoring floor from that computation, 40 dB below its peak. The solver sees only its own fields. It uses the larger of the two computed magnitudes and the finer grid’s peak to classify a sample. Through its own floor flag a magnitude change over 1 dB. Below the floor use 3 dB and exclude values more than 80 dB below peak. A complex change divided by the larger amplitude can also flag a sample at the corresponding amplitude tolerance even if the magnitudes agree. This is the per-sample test, independent of run-wide warnings.

Count how many **bad** looks the magnitude test found and how many either test found. Flags includes all co-polar samples marked, even those in tolerance. Quiet dB is the largest error left unmarked in the indicated band. A dash means no samples. [Every bad look and the local flag](verified_exceptions.csv) and [both returned fields](verified_aircraft.csv) allow a separate audit. The weak columns refer to reference magnitudes below the scoring floor.

| Run | Grid | Through | ≤1 dB | Worst dB | Flags | Bad | Magnitude | Either | Quiet dB | Weak | Weak worst | Bad weak | Either | Quiet weak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| IVA-AA-5.12 | coarse | 719 | 92.63% | 4.1407 | 28 | 3 | 0 | 2 | 3.0542 | 3 | 10.0332 | 2 | 2 | – |
| IVA-AA-5.12 | fine | 719 | 97.22% | 4.1209 | 28 | 2 | 0 | 1 | 3.1623 | 3 | 8.6145 | 2 | 2 | – |
| IVA-AB-5.12 | coarse | 719 | 93.32% | 4.9488 | 72 | 5 | 3 | 3 | 4.4802 | 3 | 9.4387 | 2 | 2 | – |
| IVA-AB-5.12 | fine | 719 | 97.22% | 4.2781 | 72 | 1 | 0 | 0 | 4.2781 | 3 | 11.6776 | 1 | 1 | – |
| IVC-AA-5.12 | coarse | 721 | 95.56% | 4.2167 | 43 | 1 | 1 | 1 | 1.5692 | 1 | 21.5511 | 1 | 1 | – |
| IVC-AA-5.12 | fine | 721 | 97.78% | 3.1928 | 43 | 1 | 1 | 1 | 1.9818 | 1 | 16.9292 | 1 | 1 | – |
| IVC-AB-5.12 | coarse | 721 | 91.26% | 10.5917 | 120 | 5 | 5 | 5 | 2.3289 | 1 | 20.7741 | 1 | 1 | – |
| IVC-AB-5.12 | fine | 721 | 96.12% | 4.3133 | 120 | 1 | 1 | 1 | 2.2982 | 1 | 22.0154 | 1 | 1 | – |
| IVB-AA-5.12 | coarse | 708 | 95.20% | 5.2175 | 30 | 2 | 2 | 2 | 2.0075 | 14 | 6.9285 | 6 | 5 | 3.8998 |
| IVB-AA-5.12 | fine | 708 | 95.34% | 3.3911 | 30 | 1 | 1 | 1 | 1.6300 | 14 | 7.3823 | 9 | 8 | 4.6139 |
| IVB-AB-5.12 | coarse | 708 | 97.32% | 2.2006 | 17 | 0 | 0 | 0 | 1.4596 | 14 | 4.8716 | 5 | 2 | 3.6342 |
| IVB-AB-5.12 | fine | 708 | 99.86% | 1.1630 | 17 | 0 | 0 | 0 | 0.9020 | 14 | 13.3860 | 1 | 1 | 1.8103 |
| IVA-AA-7 | coarse | 719 | 84.28% | 5.6706 | 127 | 8 | 3 | 7 | 4.1520 | 3 | 12.6202 | 3 | 3 | – |
| IVA-AA-7 | fine | 719 | 85.26% | 6.4058 | 127 | 14 | 8 | 13 | 5.0968 | 3 | 17.2438 | 3 | 3 | – |
| IVC-AA-7 | coarse | 720 | 86.53% | 8.4710 | 48 | 7 | 3 | 4 | 4.6585 | 2 | 12.2758 | 2 | 2 | – |
| IVC-AA-7 | fine | 720 | 91.11% | 8.6894 | 48 | 5 | 2 | 3 | 4.1411 | 2 | 11.4677 | 2 | 2 | – |
| IVB-AA-7 | coarse | 719 | 86.65% | 4.0836 | 2 | 7 | 0 | 1 | 4.0836 | 3 | 32.1865 | 1 | 0 | 32.1865 |
| IVB-AA-7 | fine | 719 | 89.43% | 3.9573 | 2 | 6 | 0 | 1 | 3.9447 | 3 | 31.1059 | 2 | 0 | 31.1059 |
| IVA-AA-10.25 | coarse | 716 | 83.80% | 5.3896 | 23 | 8 | 3 | 4 | 4.5238 | 6 | 13.6458 | 4 | 2 | 8.2148 |
| IVA-AA-10.25 | fine | 716 | 86.45% | 4.1324 | 23 | 5 | 2 | 3 | 3.8522 | 6 | 11.3583 | 4 | 2 | 8.3401 |
| IVC-AA-10.24 | coarse | 718 | 75.91% | 6.7775 | 12 | 18 | 3 | 6 | 6.7775 | 4 | 16.0657 | 3 | 3 | 1.6623 |
| IVC-AA-10.24 | fine | 718 | 78.97% | 5.7625 | 12 | 17 | 1 | 3 | 5.7625 | 4 | 12.7567 | 2 | 2 | 0.8973 |
| IVB-AA-10.25-paged | coarse | 719 | 79.97% | 6.0433 | 3 | 10 | 0 | 2 | 6.0433 | 3 | 9.5768 | 2 | 1 | 9.5768 |
| IVB-AA-10.25-paged | fine | 719 | 82.48% | 6.1706 | 3 | 10 | 0 | 2 | 6.1706 | 3 | 9.5966 | 2 | 1 | 9.5966 |

### Aggregate without counting both CAD meshes together

| Input | Grid | Range | Samples | Within 1 dB | Flags | Bad | Found | Missed | Worst quiet dB |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| AA | coarse | Through | 6459 | 86.72% | 316 | 64 | 29 | 35 | 6.7775 |
| AA | coarse | Weak | 39 | 7.69% | 30 | 24 | 19 | 5 | 32.1865 |
| AA | fine | Through | 6459 | 89.33% | 316 | 61 | 28 | 33 | 6.1706 |
| AA | fine | Weak | 39 | 10.26% | 30 | 27 | 21 | 6 | 31.1059 |
| AB | coarse | Through | 2148 | 93.95% | 209 | 10 | 8 | 2 | 4.4802 |
| AB | coarse | Weak | 18 | 11.11% | 8 | 8 | 5 | 3 | 3.6342 |
| AB | fine | Through | 2148 | 97.72% | 209 | 2 | 1 | 1 | 4.2781 |
| AB | fine | Weak | 18 | 16.67% | 8 | 3 | 3 | 0 | 1.8103 |

## Against measured magnitudes

Use the authors’ equivalent s1 frequency and sample tables for each available physical model. Each measurement has its own floor.

| Run | Grid | Source | Through | ≤1 dB | Bad | Worst dB | Weak | Bad weak | Weak worst dB |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| IVA-AA-5.12 | coarse | meas.m1 | 722 | 63.30% | 31 | 13.1793 | 0 | 0 | 0.0000 |
| IVA-AA-5.12 | coarse | meas.m2 | 719 | 71.91% | 43 | 15.2680 | 3 | 2 | 10.7251 |
| IVA-AA-5.12 | fine | meas.m1 | 722 | 63.99% | 33 | 11.9927 | 0 | 0 | 0.0000 |
| IVA-AA-5.12 | fine | meas.m2 | 719 | 70.24% | 35 | 14.6094 | 3 | 2 | 9.5129 |
| IVA-AB-5.12 | coarse | meas.m1 | 722 | 68.01% | 51 | 17.5377 | 0 | 0 | 0.0000 |
| IVA-AB-5.12 | coarse | meas.m2 | 719 | 72.88% | 36 | 20.1544 | 3 | 1 | 3.6831 |
| IVA-AB-5.12 | fine | meas.m1 | 722 | 72.58% | 31 | 23.4719 | 0 | 0 | 0.0000 |
| IVA-AB-5.12 | fine | meas.m2 | 719 | 72.18% | 34 | 17.5820 | 3 | 3 | 19.5027 |
| IVC-AA-5.12 | coarse | meas.m1 | 714 | 58.26% | 28 | 10.3431 | 8 | 7 | 13.1799 |
| IVC-AA-5.12 | coarse | meas.m2 | 718 | 80.36% | 24 | 7.8287 | 4 | 4 | 12.7320 |
| IVC-AA-5.12 | fine | meas.m1 | 714 | 62.61% | 27 | 10.5560 | 8 | 7 | 13.1108 |
| IVC-AA-5.12 | fine | meas.m2 | 718 | 83.15% | 21 | 7.7496 | 4 | 4 | 12.2662 |
| IVC-AB-5.12 | coarse | meas.m1 | 714 | 60.92% | 31 | 15.3185 | 8 | 7 | 13.2286 |
| IVC-AB-5.12 | coarse | meas.m2 | 718 | 80.50% | 29 | 16.6993 | 4 | 4 | 17.6060 |
| IVC-AB-5.12 | fine | meas.m1 | 714 | 59.24% | 27 | 10.8397 | 8 | 8 | 14.3066 |
| IVC-AB-5.12 | fine | meas.m2 | 718 | 79.94% | 20 | 7.0511 | 4 | 4 | 15.2946 |
| IVB-AA-5.12 | coarse | meas.m1 | 710 | 72.54% | 26 | 9.6510 | 12 | 7 | 19.1806 |
| IVB-AA-5.12 | fine | meas.m1 | 710 | 74.08% | 29 | 15.4929 | 12 | 6 | 20.2660 |
| IVB-AB-5.12 | coarse | meas.m1 | 710 | 73.38% | 28 | 16.4009 | 12 | 7 | 19.6230 |
| IVB-AB-5.12 | fine | meas.m1 | 710 | 75.63% | 28 | 24.9153 | 12 | 8 | 18.5854 |
| IVA-AA-7 | coarse | meas.m1 | 719 | 62.87% | 48 | 13.7139 | 3 | 1 | 11.8454 |
| IVA-AA-7 | coarse | meas.m2 | 719 | 55.91% | 66 | 11.0369 | 3 | 3 | 10.7335 |
| IVA-AA-7 | fine | meas.m1 | 719 | 60.36% | 53 | 14.4492 | 3 | 3 | 12.8360 |
| IVA-AA-7 | fine | meas.m2 | 719 | 55.77% | 84 | 8.8980 | 3 | 2 | 9.3602 |
| IVC-AA-7 | coarse | meas.m1 | 716 | 46.93% | 63 | 10.0807 | 6 | 6 | 15.5705 |
| IVC-AA-7 | coarse | meas.m2 | 720 | 69.86% | 37 | 14.2974 | 2 | 2 | 12.7451 |
| IVC-AA-7 | fine | meas.m1 | 716 | 46.37% | 62 | 13.0009 | 6 | 6 | 15.4148 |
| IVC-AA-7 | fine | meas.m2 | 720 | 72.08% | 37 | 10.1007 | 2 | 2 | 11.7561 |
| IVB-AA-7 | coarse | meas.m1 | 718 | 71.59% | 48 | 13.8082 | 4 | 3 | 14.1189 |
| IVB-AA-7 | fine | meas.m1 | 718 | 71.45% | 46 | 13.6693 | 4 | 3 | 14.5363 |
| IVA-AA-10.25 | coarse | meas.m1 | 720 | 55.97% | 79 | 19.1254 | 2 | 2 | 15.4560 |
| IVA-AA-10.25 | coarse | meas.m2 | 716 | 54.33% | 66 | 17.1037 | 6 | 5 | 11.8660 |
| IVA-AA-10.25 | fine | meas.m1 | 720 | 55.14% | 69 | 17.9204 | 2 | 2 | 14.9979 |
| IVA-AA-10.25 | fine | meas.m2 | 716 | 56.70% | 66 | 18.3911 | 6 | 5 | 12.5831 |
| IVC-AA-10.24 | coarse | meas.m3 | 720 | 70.00% | 41 | 9.4827 | 2 | 2 | 11.8631 |
| IVC-AA-10.24 | fine | meas.m3 | 720 | 73.19% | 39 | 9.0985 | 2 | 2 | 11.3011 |
| IVB-AA-10.25-paged | coarse | meas.m1 | 720 | 58.06% | 72 | 16.3052 | 2 | 2 | 19.2879 |
| IVB-AA-10.25-paged | fine | meas.m1 | 720 | 57.92% | 72 | 15.7036 | 2 | 2 | 19.2363 |

## Repeat in tools/FULL_WAVE

Fetch the same archives as [PRIME](PRIME.md). Run the final command without either switch to rebuild the report from the committed files. To repeat the historical refusal use code at `13ee4ac` for the initial 12 pairs and the same memory limit. The solver now checks the two plans together. Run `before_assembly` on current code with the archived initial refusal. Its test assumes that particular memory ceiling.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.prime_audit IVA 1 --mesh AA --plan || exit
  python -m checks.prime_audit IVA 1 --mesh AB --plan || exit
  python -m checks.prime_audit IVC 1 --mesh AA --plan || exit
  python -m checks.prime_audit IVC 1 --mesh AB --plan || exit
  python -m checks.prime_audit IVB 1 --mesh AA --plan || exit
  python -m checks.prime_audit IVB 1 --mesh AB --plan || exit
  python -m checks.prime_audit IVA 2 --mesh AA --plan || exit
  python -m checks.prime_audit IVC 2 --mesh AA --plan || exit
  python -m checks.prime_audit IVB 2 --mesh AA --plan || exit
  python -m checks.prime_audit IVA 3 --mesh AA --plan || exit
  python -m checks.prime_audit IVC 3 --mesh AA --plan || exit
  python -m checks.prime_audit IVB 3 --mesh AA --plan || exit
) >results/prime_auditplan.jsonl
(
  python -m checks.prime_audit IVA 1 --mesh AA || exit
  python -m checks.prime_audit IVA 1 --mesh AB || exit
  python -m checks.prime_audit IVC 1 --mesh AA || exit
  python -m checks.prime_audit IVC 1 --mesh AB || exit
  python -m checks.prime_audit IVB 1 --mesh AA || exit
  python -m checks.prime_audit IVB 1 --mesh AB || exit
  python -m checks.prime_audit IVA 2 --mesh AA || exit
  python -m checks.prime_audit IVC 2 --mesh AA || exit
  python -m checks.prime_audit IVB 2 --mesh AA || exit
  python -m checks.prime_audit IVA 3 --mesh AA || exit
  python -m checks.prime_audit IVC 3 --mesh AA || exit
  python -m checks.prime_audit IVB 3 --mesh AA || exit
) >results/prime_audit.jsonl
python -m checks.before_assembly >results/before_assembly.jsonl
python -m checks.prime_audit IVB 3 --mesh AA --paged --plan >results/prime_pageplan.jsonl
python -m checks.prime_audit IVB 3 --mesh AA --paged >results/prime_page.jsonl
python -m checks.prime_audit_report --collect --check --paged
~~~
