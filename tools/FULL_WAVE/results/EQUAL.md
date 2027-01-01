# Letting the external solver choose shorter or longer edges

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS threads. One large solver process at a time. Report generation, low-priority checks including a small two-worker trial at 3 GHz and brief compiler and emulator jobs at 4 GHz shared the host. Repeat the [isolated comparison](MATCHED.md) on the same 100 inch finned body, 360 monostatic azimuths, in-plane. Multiply the external edge target at `9f3ea0a0147df0587cea2e44eb8eae80a0510d09` by each listed scale. Scale 1 uses the defaults from the original comparison. The code of the comparison solver is unchanged. Both solvers get to choose their own mesh and use the same fields for scoring. Wall seconds include remeshing through the last field and error scoring. Exclude imports, original CAD loading, the separate plan call and saving the arrays. MiB is process peak RSS.

**These tests measure sensitivity to resolution.** The reference is a finer FULL_WAVE calculation with the same material and shape assumptions. A bias common to both FULL_WAVE calculations could favor it. The external code is a further estimate of the scatter, with no data proving either exact. See [the round-body series and GHOST comparisons](FAMILY.md) for other targets with independent controls.

Compare all VV and HH samples. The band extends down to 40 dB below the joint control peak at each frequency. Score weaker samples separately. ΔF / peak includes phase. At the cross-polarization null show the largest absolute field in meters. [Scaled fields](equal_fields.csv), [all differences over 1 dB](equal_misses.csv) and [original complex fields](matched_fields.csv) support rescoring.

| GHz | Solver | Scale | Currents | Wall s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak | Cross m |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | External | 1.3 | 7,527 | 15.41 | 686.5 | 716 | 82.96% | 16 | 14.6651 | 4 | 2 | 8.3919 | 0.02071 | 0.000856 |
| 1.5 | External | 1 | 11,343 | 42.25 | 1333.8 | 716 | 92.18% | 9 | 12.2510 | 4 | 0 | 2.9503 | 0.01489 | 0.000316 |
| 1.5 | External | 0.8 | 15,519 | 88.86 | 2312.3 | 716 | 96.65% | 2 | 5.1064 | 4 | 2 | 3.4832 | 0.009907 | 0.000131 |
| 1.5 | External | 0.65 | 26,661 | 346.68 | 6157.3 | 716 | 98.88% | 0 | 2.4719 | 4 | 0 | 1.9968 | 0.005216 | 0.000123 |
| 1.5 | External | 0.55 | 31,887 | 558.78 | 8639.5 | 716 | 98.46% | 0 | 2.0207 | 4 | 0 | 2.0665 | 0.005893 | 0.000113 |
| 1.5 | Standard | – | 10,248 | 6.40 | 410.8 | 716 | 93.30% | 2 | 4.2208 | 4 | 0 | 1.8020 | 0.01071 | 4.01e-16 |
| 1.5 | Fins auto | – | 14,544 | 8.26 | 679.3 | 716 | 99.44% | 0 | 1.3212 | 4 | 0 | 1.1459 | 0.004358 | 3.73e-16 |
| 1.5 | Fins axial | – | 14,544 | 9.69 | 410.0 | 716 | 99.44% | 0 | 1.3212 | 4 | 0 | 1.1458 | 0.004358 | 3.73e-16 |
| 3 | External | 1.4 | 12,588 | 52.64 | 1601.0 | 648 | 54.78% | 83 | 8.9979 | 72 | 44 | 22.4937 | 0.02823 | 0.0012 |
| 3 | External | 1 | 24,156 | 265.92 | 5162.1 | 648 | 79.48% | 6 | 4.0364 | 72 | 26 | 13.3121 | 0.01095 | 0.000584 |
| 3 | External | 0.87 | 29,751 | 483.96 | 7630.3 | 648 | 85.80% | 2 | 5.1884 | 72 | 17 | 12.7298 | 0.008843 | 0.000568 |
| 3 | External | 0.78 | 33,615 | 704.61 | 9476.0 | 648 | 89.66% | 0 | 2.9556 | 72 | 19 | 18.5925 | 0.009435 | 0.000238 |
| 3 | Standard | – | 34,248 | 39.03 | 2945.3 | 648 | 97.84% | 0 | 1.9046 | 72 | 8 | 9.7007 | 0.003479 | 8.04e-16 |
| 3 | Fins axial | – | 44,796 | 67.04 | 1775.6 | 648 | 99.69% | 0 | 1.2844 | 72 | 0 | 2.4584 | 0.003077 | 7.9e-16 |
| 3 | Fins auto | – | 44,796 | 89.79 | 4774.1 | 648 | 99.69% | 0 | 1.2842 | 72 | 0 | 2.4571 | 0.003077 | 7.9e-16 |
| 4 | External | 1.3 | 26,328 | 356.53 | 6025.9 | 512 | 75.59% | 15 | 8.3587 | 208 | 78 | 15.1409 | 0.01049 | 0.0013 |
| 4 | External | 1 | 35,343 | 761.04 | 10476.9 | 512 | 89.84% | 4 | 4.1043 | 208 | 43 | 13.2320 | 0.007741 | 0.000889 |
| 4 | External | 0.95 | 39,834 | 1037.20 | 12954.5 | 512 | 90.62% | 5 | 3.6932 | 208 | 40 | 12.3600 | 0.007131 | 0.00059 |
| 4 | Fins axial | – | 78,972 | 116.26 | 3454.3 | 512 | 100.00% | 0 | 0.7762 | 208 | 4 | 3.0786 | 0.001416 | 9.75e-16 |
| 4 | Standard | – | 56,928 | 125.61 | 7462.7 | 512 | 98.05% | 0 | 1.8263 | 208 | 4 | 3.9099 | 0.002692 | 1.33e-15 |
| 4 | Fins auto | – | 78,972 | 135.89 | 3217.7 | 512 | 100.00% | 0 | 0.7763 | 208 | 4 | 3.0784 | 0.001416 | 9.75e-16 |

## Fastest observed at common thresholds

Band requires at least 99% within 1 dB and every in-band sample within 3 dB. All additionally requires every weaker sample within 3 dB. The 3 dB only row requires this limit at every look, with no 1 dB threshold. For a separate test, take the fastest external setting in the table, then search for a FULL_WAVE setting that matches or improves on its score on all six measures in [MATCHED.md](MATCHED.md). This last test compares performance at the accuracy of that external setting, which can fall well short of the target. Use only actual measurements. A dash means there is no qualifying run. Ratios divide external by FULL_WAVE.

| GHz | Criterion | External | FULL_WAVE | Time ratio | RAM ratio |
|---:|:---|:---|:---|---:|---:|
| 1.5 | Band | – | Fins auto (8.26 s, 679 MiB) | – | – |
| 1.5 | All | – | Fins auto (8.26 s, 679 MiB) | – | – |
| 1.5 | 3 dB only | ×0.65 (346.68 s, 6157 MiB) | Fins auto (8.26 s, 679 MiB) | 41.99× | 9.06× |
| 1.5 | Fast external | ×1.3 (15.41 s, 686 MiB) | Standard (6.40 s, 411 MiB) | 2.41× | 1.67× |
| 3 | Band | – | Fins axial (67.04 s, 1776 MiB) | – | – |
| 3 | All | – | Fins axial (67.04 s, 1776 MiB) | – | – |
| 3 | 3 dB only | – | Fins axial (67.04 s, 1776 MiB) | – | – |
| 3 | Fast external | ×1.4 (52.64 s, 1601 MiB) | Standard (39.03 s, 2945 MiB) | 1.35× | 0.54× |
| 4 | Band | – | Fins axial (116.26 s, 3454 MiB) | – | – |
| 4 | All | – | – | – | – |
| 4 | 3 dB only | – | – | – | – |
| 4 | Fast external | ×1.3 (356.53 s, 6026 MiB) | Fins axial (116.26 s, 3454 MiB) | 3.07× | 1.74× |

## Planning limits

The comparator harness guards the allocation before matrix assembly. GiB here means 2³⁰ bytes.
At 4 GHz, scale 0.95, the 11 GiB allowance was too small. The run above used 13.25 GiB as the allowance and finished.

| GHz | Scale | Currents | Estimated GiB | Limit GiB | Over |
|---:|---:|---:|---:|---:|:---|
| 1.5 | 0.45 | 44,529 | 16.226 | 11 | yes |
| 4 | 0.95 | 39,834 | 13.163 | 11 | yes |

## Reproduce from tools/FULL_WAVE

Use the external source and runtime described in [METHOD.md](../METHOD.md). Run the [original comparison](MATCHED.md) first or retain its archived complex fields. Rebuild this report alone by omitting `--collect` in the last command.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.equal 1.5 1.3 --limit 11 || exit
  python -m checks.equal 1.5 0.8 --limit 11 || exit
  python -m checks.equal 1.5 0.65 --limit 11 || exit
  python -m checks.equal 1.5 0.55 --limit 11 || exit
  python -m checks.equal 1.5 0.45 --limit 11 || exit
  python -m checks.equal 3 1.4 --limit 11 || exit
  python -m checks.equal 3 0.87 --limit 11 || exit
  python -m checks.equal 3 0.78 --limit 11 || exit
  python -m checks.equal 4 1.3 --limit 11 || exit
  python -m checks.equal 4 0.95 --limit 11 || exit
) >results/equal.jsonl
(
  python -m checks.equal 4 0.95 --limit 13.25 || exit
) >results/equal_more.jsonl
python -m checks.equal_report --collect results/equal.jsonl results/equal_more.jsonl
~~~
