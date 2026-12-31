# How far two survey meshes missed a weak return

Take the largest magnitude change through the −40 dB floor and the largest below it in the varying sweep from [the frequency study](SPECTRUM.md). The two original solutions used the same settings except for the frequency used to size the mesh. Compare both against a substantially finer direct control. These samples were selected after seeing the changes. They measure individual failures and cannot estimate their prevalence. **None of the controls is physical truth.**

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, four BLAS and native threads. Each single-frequency test uses a fresh process. Wall seconds include the mesh, all 1,080 azimuths at 16° elevation and all field components. Exclude the file read and scoring. MiB gives peak process RSS including those steps. Use both co-polar channels to compare with the external solver. The shared row reuses the saved direct 48-frequency grid (27.91 s, 126.7 MiB). No additional solve was timed. The external implementation is pinned to `9f3ea0a0147df0587cea2e44eb8eae80a0510d09`. See [the setup](../METHOD.md#reproducing-the-comparison).

## Resolution and signs

Shared uses the mesh at 0.93 GHz throughout. Survey remeshes at the physical frequency. Both use a deliberately reduced minimum of 110. Probes adds 64 interior points in total and the full-polarization lossless power test. Check repeats survey with verification and returns its finer grid. Screen uses the original survey defaults. Standard and fine use their respective defaults with dense factors and direct directions. Edge uses fine quadrature, a minimum of 7,900 currents and 0.015 magnetic share. External uses its own mesh. The numeric suffix is the percent of its original target length. ΔdB and phase are the candidate minus fine. Split the full cut using the fine control peak at the actual frequency. Reclassification across the floor is possible.

All signed co-polar [changes over 3 dB](band_detail_misses.csv) include the physical angle. The raw records also give the selected complex fields for all runs. Alerts below are from the original runs before the explicit warning for bulk targets coarser than survey.

## 0.919787234 GHz at 112.666667° VV

The fine amplitude magnitude is 0.003937501 m. The original comparison was -12.098 dB. The two rows can each have a larger discrepancy than the change between them.

| Method | Currents | Wall s | MiB | Selected ΔdB | Phase ° | ΔF in m | Main within 1 dB | Main >3 | Main worst dB | Weak >3 | Weak worst dB | Alerts |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shared | 219 | – | – | -8.0200 | +97.676 | 0.0044266 | 95.972% | 46 | 9.381 | 0 | 0 | – |
| survey | 210 | 0.397 | 116.4 | -20.1178 | +163.750 | 0.0043118 | 96.111% | 49 | 20.12 | 0 | 0 | 0 |
| probes | 210 | 0.700 | 121.6 | -20.1178 | +163.750 | 0.0043118 | 96.111% | 49 | 20.12 | 0 | 0 | 0 |
| check | 408 | 2.412 | 158.7 | -3.8347 | +4.488 | 0.001427 | 97.407% | 27 | 6.051 | 0 | 0 | 2 |
| screen | 1,185 | 2.652 | 338.1 | -1.5111 | +1.868 | 0.00063966 | 98.519% | 0 | 2.558 | 0 | 0 | 0 |
| standard | 3,258 | 6.246 | 607.7 | -0.4246 | +0.570 | 0.0001917 | 100.000% | 0 | 0.7249 | 0 | 0 | 0 |
| fine | 6,705 | 36.565 | 1605.8 | +0.0000 | +0.000 | 0 | 100.000% | 0 | 0 | 0 | 0 | 0 |
| edge | 10,962 | 68.975 | 3636.4 | +0.1519 | -0.403 | 7.4878e-05 | 100.000% | 0 | 0.304 | 0 | 0 | 0 |
| external | 762 | 1.169 | 108.6 | -3.9215 | +18.546 | 0.0017526 | 97.361% | 22 | 11.91 | 0 | 0 | – |
| external55 | 2,331 | 2.932 | 208.3 | -1.4873 | +3.955 | 0.00066799 | 98.657% | 2 | 3.144 | 0 | 0 | – |
| external30 | 6,855 | 15.580 | 642.0 | -0.5388 | +1.039 | 0.00024674 | 99.907% | 0 | 1.036 | 0 | 0 | – |

### Internal checks

| Method | Maximum inside | RMS inside | Residual | Reciprocity / peak | Lossless violation | Selected refinement dB |
|:---|---:|---:|---:|---:|---:|---:|
| survey | 0.1153 | 0.0335 | 4.598e-15 | 0.0009671 | – | – |
| standard | 0.004422 | 0.00102 | 3.794e-11 | 2.783e-05 | – | – |
| fine | 0.001537 | 0.0004425 | 1.06e-10 | 1.012e-05 | – | – |
| edge | 0.002119 | 0.0004212 | 3.587e-10 | 3.196e-06 | – | – |
| screen | 0.009582 | 0.003082 | 6.356e-15 | 7.9e-05 | – | – |
| probes | 0.1434 | 0.03664 | 4.598e-15 | 0.0009671 | 0.4883% | – |
| check | 0.0434 | 0.01172 | 6.686e-15 | 0.0001947 | – | +16.2831 |

### Does verification find these misses?

Use the same comparison between check and survey to flag both runs. Count magnitude and local complex flags per co-polar sample, with the peak taken over all four channels. A miss exceeds 3 dB against the separate fine control. The lossless test above examines just the first solved direction.

| Run | Co-polar samples | Magnitude flags | Complex flags | Misses | Misses without magnitude flag | Misses with neither flag |
|:---|---:|---:|---:|---:|---:|---:|
| survey | 2,160 | 66 | 118 | 49 | 2 | 0 |
| check | 2,160 | 66 | 118 | 27 | 3 | 0 |

* check — 194 samples differ by over 1 dB under refinement
* check — 75 additional samples passed the magnitude check but changed in phase enough to exceed the local complex tolerance

## 0.923617021 GHz at 109.666667° VV

The fine amplitude magnitude is 0.00478682 m. The original comparison was +12.192 dB. The two rows can each have a larger discrepancy than the change between them.

| Method | Currents | Wall s | MiB | Selected ΔdB | Phase ° | ΔF in m | Main within 1 dB | Main >3 | Main worst dB | Weak >3 | Weak worst dB | Alerts |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shared | 219 | – | – | -25.7727 | -31.170 | 0.0045779 | 95.648% | 52 | 25.77 | 0 | 0 | – |
| survey | 219 | 0.430 | 118.3 | -13.5803 | -83.688 | 0.0047816 | 95.231% | 53 | 16.68 | 0 | 0 | 0 |
| probes | 219 | 0.663 | 123.3 | -13.5803 | -83.688 | 0.0047816 | 95.231% | 53 | 16.68 | 0 | 0 | 0 |
| check | 411 | 2.205 | 156.8 | -2.7482 | -7.747 | 0.0014109 | 97.315% | 7 | 3.828 | 0 | 0 | 2 |
| screen | 1,185 | 2.652 | 338.2 | -1.1981 | -2.512 | 0.00064711 | 98.519% | 0 | 1.451 | 0 | 0 | 0 |
| standard | 3,258 | 6.455 | 607.5 | -0.3365 | -0.548 | 0.00018735 | 100.000% | 0 | 0.4505 | 0 | 0 | 0 |
| fine | 6,705 | 31.755 | 1605.3 | +0.0000 | +0.000 | 0 | 100.000% | 0 | 0 | 0 | 0 | 0 |
| edge | 10,962 | 75.356 | 3637.9 | +0.1330 | +0.053 | 7.4006e-05 | 100.000% | 0 | 0.1658 | 0 | 0 | 0 |
| external | 765 | 0.916 | 107.9 | -3.8705 | +1.032 | 0.0017226 | 97.315% | 23 | 5.059 | 0 | 0 | – |
| external55 | 2,340 | 3.343 | 209.4 | -1.3292 | -0.575 | 0.00068067 | 98.241% | 0 | 1.667 | 0 | 0 | – |
| external30 | 6,864 | 15.709 | 639.9 | -0.4538 | -0.381 | 0.00024565 | 100.000% | 0 | 0.559 | 0 | 0 | – |

### Internal checks

| Method | Maximum inside | RMS inside | Residual | Reciprocity / peak | Lossless violation | Selected refinement dB |
|:---|---:|---:|---:|---:|---:|---:|
| survey | 0.1203 | 0.02962 | 4.773e-15 | 0.0006582 | – | – |
| standard | 0.00442 | 0.001036 | 4.802e-11 | 2.839e-05 | – | – |
| fine | 0.001534 | 0.0004465 | 1.002e-10 | 1.012e-05 | – | – |
| edge | 0.002108 | 0.0004216 | 3.422e-10 | 3.215e-06 | – | – |
| screen | 0.00957 | 0.003216 | 6.524e-15 | 8.208e-05 | – | – |
| probes | 0.1203 | 0.02998 | 4.773e-15 | 0.0006582 | 0.4516% | – |
| check | 0.04625 | 0.01237 | 4.804e-15 | 0.0002177 | – | +10.8321 |

### Does verification find these misses?

Use the same comparison between check and survey to flag both runs. Count magnitude and local complex flags per co-polar sample, with the peak taken over all four channels. A miss exceeds 3 dB against the separate fine control. The lossless test above examines just the first solved direction.

| Run | Co-polar samples | Magnitude flags | Complex flags | Misses | Misses without magnitude flag | Misses with neither flag |
|:---|---:|---:|---:|---:|---:|---:|
| survey | 2,160 | 91 | 164 | 53 | 1 | 0 |
| check | 2,160 | 91 | 164 | 7 | 1 | 0 |

* check — 91 samples differ by over 1 dB under refinement
* check — 73 additional samples passed the magnitude check but changed in phase enough to exceed the local complex tolerance


## Reproduce from tools/FULL_WAVE

Use the varying direct command in SPECTRUM.md first. The shared row needs its saved fields. The final command reads only committed data.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.band_detail fine 0 || exit
  python -m checks.band_detail shared 0 || exit
  python -m checks.band_detail survey 0 || exit
  python -m checks.band_detail standard 0 || exit
  python -m checks.band_detail external 0 || exit
  python -m checks.band_detail external55 0 || exit
  python -m checks.band_detail fine 1 || exit
  python -m checks.band_detail shared 1 || exit
  python -m checks.band_detail survey 1 || exit
  python -m checks.band_detail standard 1 || exit
  python -m checks.band_detail external 1 || exit
  python -m checks.band_detail external55 1 || exit
) >results/band_detail.jsonl
(
  python -m checks.band_detail probes 0 || exit
  python -m checks.band_detail check 0 || exit
  python -m checks.band_detail screen 0 || exit
  python -m checks.band_detail edge 0 || exit
  python -m checks.band_detail external30 0 || exit
  python -m checks.band_detail probes 1 || exit
  python -m checks.band_detail check 1 || exit
  python -m checks.band_detail screen 1 || exit
  python -m checks.band_detail edge 1 || exit
  python -m checks.band_detail external30 1 || exit
) >results/band_more.jsonl
python -m checks.band_detail_report results/band_detail.jsonl results/band_more.jsonl --collect
python -m checks.band_detail_report results/band_detail.jsonl results/band_more.jsonl
~~~
