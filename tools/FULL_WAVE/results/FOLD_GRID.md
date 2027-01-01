# A folded PEC sheet and a bistatic minimum

At 1.04 GHz the fine public sweep differed from the [Bempp-cl control](BEMPP.md) by 3.2144 dB at 112° azimuth, 23° elevation, HH. The transmitter is fixed at 7°, 23°. Compare a sequence of independent meshes on exactly the same three parallelograms before assigning this change to either program.

Use n divisions in both directions of each parallelogram. The names are program, n, spacing and quadrature. The uniform mesh with n = 8 repeats the three red splits of the original experiment, to roundoff and a permutation. For rim spacing move points toward the four free boundaries. Map a normalized distance u from a free edge to 0.18u + 0.82u². In the transverse direction use half the width on either side. Along the strip use the length of the end panel on each end and leave the middle panel uniform. Retain every crease. Aspect is maximum longest side divided by altitude.

Bempp-cl uses regular degree 4 or 6 and singular order one greater. The separate FULL_WAVE calculation here uses the high quadrature option on these fixed triangles. Every solve uses the electric equation in double precision, without impedance, on a zero-thickness sheet. The original standard and fine public calculations use the automatic meshes.

Check the oriented triangle sets of the two uniform n = 8 constructions on a picometer grid. Even with matching sets, the order, coordinates at roundoff and number of workers differ. At degree four the two Bempp calculations changed by 5.5632e-07 of peak in the complex field, 4.237e-05 dB worst through the floor and 2.0606e-05 dB below it across both cuts.

## Follow the original direction

Show the signed change relative to each of the two finest graded calculations at the direction named above. The complex phase is referenced to the mesh origin. The two programs share a current space. Neither provides an exact field.

| Job | Currents | Aspect | Real mm | Imaginary mm | Magnitude mm | Phase ° | vs Bempp dB | vs FULL_WAVE dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| bem-2-6 | 128 | – | 0.225613 | -0.599508 | 0.640555 | -69.377 | -4.9783 | -5.1595 |
| bem-3-6 | 544 | – | 0.749791 | -0.223505 | 0.782394 | -16.599 | -3.2409 | -3.4221 |
| standard | 3,118 | – | 1.11313 | 0.0952938 | 1.11721 | 4.8931 | -0.1468 | -0.32794 |
| fine | 5,591 | – | 1.12636 | 0.120468 | 1.13278 | 6.1048 | -0.026544 | -0.20769 |
| bem 8/uniform/4 | 544 | 2.78 | 0.749753 | -0.223405 | 0.78233 | -16.593 | -3.2417 | -3.4228 |
| bem 8/rim/4 | 544 | 10.82 | 1.03315 | -0.0219736 | 1.03339 | -1.2184 | -0.82419 | -1.0053 |
| bem 8/rim/6 | 544 | 10.82 | 1.03353 | -0.0232658 | 1.03379 | -1.2896 | -0.82079 | -1.0019 |
| bem 12/rim/4 | 1,248 | 12.72 | 1.10473 | 0.0664805 | 1.10673 | 3.4438 | -0.22866 | -0.4098 |
| bem 12/rim/6 | 1,248 | 12.72 | 1.10501 | 0.0647718 | 1.1069 | 3.3547 | -0.22727 | -0.40841 |
| bem 16/uniform/4 | 2,240 | 2.78 | 0.97889 | -0.0271432 | 0.979266 | -1.5883 | -1.2914 | -1.4726 |
| bem 16/rim/4 | 2,240 | 13.88 | 1.13164 | 0.101662 | 1.1362 | 5.1334 | -0.00034729 | -0.18149 |
| bem 16/rim/6 | 2,240 | 13.88 | 1.13185 | 0.0998849 | 1.13625 | 5.0433 | -9.6433e-16 | -0.18114 |
| fw 8/uniform/1 | 544 | 2.78 | 0.749784 | -0.223506 | 0.782388 | -16.599 | -3.241 | -3.4222 |
| fw 8/rim/1 | 544 | 10.82 | 1.03347 | -0.0232535 | 1.03373 | -1.289 | -0.82128 | -1.0024 |
| fw 12/rim/1 | 1,248 | 12.72 | 1.10497 | 0.0647821 | 1.10687 | 3.3553 | -0.22752 | -0.40867 |
| fw 16/uniform/1 | 2,240 | 2.78 | 0.978898 | -0.0272187 | 0.979277 | -1.5927 | -1.2913 | -1.4725 |
| fw 16/rim/1 | 2,240 | 13.88 | 1.13183 | 0.0998862 | 1.13623 | 5.0434 | -0.00012857 | -0.18127 |
| fw 20/rim/1 | 3,520 | 14.67 | 1.14521 | 0.118016 | 1.15127 | 5.8837 | 0.1141 | -0.067041 |
| fw 24/rim/1 | 5,088 | 15.23 | 1.15301 | 0.128867 | 1.16019 | 6.3772 | 0.18114 | 0 |

## All channels

Use each cut’s reference peak across all four channels. Band reaches −40 dB from peak. Report the largest absolute dB change there and in weaker returns. ΔF is maximum complex difference divided by that peak. See [every change over 1 dB](fold_changes.csv) against each finer calculation. The JSON lines include all new complex values.

### mono against bem 16/rim/6

| Job | Band | ≤1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak dB | ΔF |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| bem-2-6 | 190 | 96.842% | 0 | 1.495 | 2 | 0 | 0.56563 | 0.04113 |
| bem-3-6 | 190 | 100.000% | 0 | 0.68929 | 2 | 0 | 0.3881 | 0.01722 |
| standard | 190 | 100.000% | 0 | 0.13032 | 2 | 0 | 0.19259 | 0.002379 |
| fine | 190 | 100.000% | 0 | 0.11068 | 2 | 0 | 0.12734 | 0.00114 |
| bem 8/uniform/4 | 190 | 100.000% | 0 | 0.6894 | 2 | 0 | 0.38818 | 0.01723 |
| bem 8/rim/4 | 190 | 100.000% | 0 | 0.25485 | 2 | 0 | 0.064697 | 0.005183 |
| bem 8/rim/6 | 190 | 100.000% | 0 | 0.26462 | 2 | 0 | 0.074142 | 0.005263 |
| bem 12/rim/4 | 190 | 100.000% | 0 | 0.063218 | 2 | 0 | 0.020756 | 0.001416 |
| bem 12/rim/6 | 190 | 100.000% | 0 | 0.074376 | 2 | 0 | 0.017743 | 0.00149 |
| bem 16/uniform/4 | 190 | 100.000% | 0 | 0.26265 | 2 | 0 | 0.22382 | 0.006878 |
| bem 16/rim/4 | 190 | 100.000% | 0 | 0.011048 | 2 | 0 | 0.01207 | 0.0002083 |
| fw 8/uniform/1 | 190 | 100.000% | 0 | 0.68931 | 2 | 0 | 0.38807 | 0.01722 |
| fw 8/rim/1 | 190 | 100.000% | 0 | 0.26446 | 2 | 0 | 0.074013 | 0.005265 |
| fw 12/rim/1 | 190 | 100.000% | 0 | 0.074439 | 2 | 0 | 0.01771 | 0.00149 |
| fw 16/uniform/1 | 190 | 100.000% | 0 | 0.26262 | 2 | 0 | 0.22382 | 0.006877 |
| fw 16/rim/1 | 190 | 100.000% | 0 | 0.00020647 | 2 | 0 | 0.00012134 | 7.058e-06 |
| fw 20/rim/1 | 190 | 100.000% | 0 | 0.037288 | 2 | 0 | 0.0097123 | 0.0007748 |
| fw 24/rim/1 | 190 | 100.000% | 0 | 0.059278 | 2 | 0 | 0.015988 | 0.001242 |

### bi against bem 16/rim/6

| Job | Band | ≤1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak dB | ΔF |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| bem-2-6 | 192 | 96.354% | 2 | 6.782 | 0 | 0 | 0 | 0.04963 |
| bem-3-6 | 192 | 98.958% | 1 | 3.2409 | 0 | 0 | 0 | 0.02137 |
| standard | 192 | 100.000% | 0 | 0.1468 | 0 | 0 | 0 | 0.003414 |
| fine | 192 | 100.000% | 0 | 0.081583 | 0 | 0 | 0 | 0.001193 |
| bem 8/uniform/4 | 192 | 98.958% | 1 | 3.2417 | 0 | 0 | 0 | 0.02136 |
| bem 8/rim/4 | 192 | 100.000% | 0 | 0.82419 | 0 | 0 | 0 | 0.007604 |
| bem 8/rim/6 | 192 | 100.000% | 0 | 0.82079 | 0 | 0 | 0 | 0.007676 |
| bem 12/rim/4 | 192 | 100.000% | 0 | 0.22866 | 0 | 0 | 0 | 0.002117 |
| bem 12/rim/6 | 192 | 100.000% | 0 | 0.22727 | 0 | 0 | 0 | 0.002202 |
| bem 16/uniform/4 | 192 | 99.479% | 0 | 1.2914 | 0 | 0 | 0 | 0.008298 |
| bem 16/rim/4 | 192 | 100.000% | 0 | 0.0062437 | 0 | 0 | 0 | 0.0001761 |
| fw 8/uniform/1 | 192 | 98.958% | 1 | 3.241 | 0 | 0 | 0 | 0.02137 |
| fw 8/rim/1 | 192 | 100.000% | 0 | 0.82128 | 0 | 0 | 0 | 0.007675 |
| fw 12/rim/1 | 192 | 100.000% | 0 | 0.22752 | 0 | 0 | 0 | 0.002201 |
| fw 16/uniform/1 | 192 | 99.479% | 0 | 1.2913 | 0 | 0 | 0 | 0.008306 |
| fw 16/rim/1 | 192 | 100.000% | 0 | 0.00012857 | 0 | 0 | 0 | 5.19e-06 |
| fw 20/rim/1 | 192 | 100.000% | 0 | 0.1141 | 0 | 0 | 0 | 0.00115 |
| fw 24/rim/1 | 192 | 100.000% | 0 | 0.18114 | 0 | 0 | 0 | 0.001845 |

### mono against fw 24/rim/1

| Job | Band | ≤1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak dB | ΔF |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| bem-2-6 | 190 | 96.842% | 0 | 1.5542 | 2 | 0 | 0.58162 | 0.04216 |
| bem-3-6 | 190 | 100.000% | 0 | 0.74856 | 2 | 0 | 0.37783 | 0.01825 |
| standard | 190 | 100.000% | 0 | 0.15477 | 2 | 0 | 0.18231 | 0.003064 |
| fine | 190 | 100.000% | 0 | 0.074816 | 2 | 0 | 0.11707 | 0.001372 |
| bem 8/uniform/4 | 190 | 100.000% | 0 | 0.74867 | 2 | 0 | 0.3779 | 0.01825 |
| bem 8/rim/4 | 190 | 100.000% | 0 | 0.31413 | 2 | 0 | 0.074974 | 0.006402 |
| bem 8/rim/6 | 190 | 100.000% | 0 | 0.3239 | 2 | 0 | 0.084418 | 0.006483 |
| bem 12/rim/4 | 190 | 100.000% | 0 | 0.12249 | 2 | 0 | 0.036744 | 0.00266 |
| bem 12/rim/6 | 190 | 100.000% | 0 | 0.13365 | 2 | 0 | 0.032598 | 0.002733 |
| bem 16/uniform/4 | 190 | 100.000% | 0 | 0.32192 | 2 | 0 | 0.21354 | 0.007894 |
| bem 16/rim/4 | 190 | 100.000% | 0 | 0.048282 | 2 | 0 | 0.02063 | 0.001168 |
| bem 16/rim/6 | 190 | 100.000% | 0 | 0.059278 | 2 | 0 | 0.015988 | 0.001243 |
| fw 8/uniform/1 | 190 | 100.000% | 0 | 0.74858 | 2 | 0 | 0.3778 | 0.01825 |
| fw 8/rim/1 | 190 | 100.000% | 0 | 0.32373 | 2 | 0 | 0.08429 | 0.006484 |
| fw 12/rim/1 | 190 | 100.000% | 0 | 0.13371 | 2 | 0 | 0.032455 | 0.002734 |
| fw 16/uniform/1 | 190 | 100.000% | 0 | 0.3219 | 2 | 0 | 0.21354 | 0.007893 |
| fw 16/rim/1 | 190 | 100.000% | 0 | 0.059481 | 2 | 0 | 0.015866 | 0.001244 |
| fw 20/rim/1 | 190 | 100.000% | 0 | 0.02199 | 2 | 0 | 0.0062755 | 0.0004679 |

### bi against fw 24/rim/1

| Job | Band | ≤1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak dB | ΔF |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| bem-2-6 | 192 | 96.354% | 2 | 6.9319 | 0 | 0 | 0 | 0.05144 |
| bem-3-6 | 192 | 98.958% | 1 | 3.4221 | 0 | 0 | 0 | 0.02318 |
| standard | 192 | 100.000% | 0 | 0.32794 | 0 | 0 | 0 | 0.004721 |
| fine | 192 | 100.000% | 0 | 0.20769 | 0 | 0 | 0 | 0.001876 |
| bem 8/uniform/4 | 192 | 98.958% | 1 | 3.4228 | 0 | 0 | 0 | 0.02317 |
| bem 8/rim/4 | 192 | 99.479% | 0 | 1.0053 | 0 | 0 | 0 | 0.009447 |
| bem 8/rim/6 | 192 | 99.479% | 0 | 1.0019 | 0 | 0 | 0 | 0.009519 |
| bem 12/rim/4 | 192 | 100.000% | 0 | 0.4098 | 0 | 0 | 0 | 0.003961 |
| bem 12/rim/6 | 192 | 100.000% | 0 | 0.40841 | 0 | 0 | 0 | 0.004046 |
| bem 16/uniform/4 | 192 | 98.958% | 0 | 1.4726 | 0 | 0 | 0 | 0.01012 |
| bem 16/rim/4 | 192 | 100.000% | 0 | 0.18149 | 0 | 0 | 0 | 0.001759 |
| bem 16/rim/6 | 192 | 100.000% | 0 | 0.18114 | 0 | 0 | 0 | 0.001845 |
| fw 8/uniform/1 | 192 | 98.958% | 1 | 3.4222 | 0 | 0 | 0 | 0.02318 |
| fw 8/rim/1 | 192 | 99.479% | 0 | 1.0024 | 0 | 0 | 0 | 0.009518 |
| fw 12/rim/1 | 192 | 100.000% | 0 | 0.40867 | 0 | 0 | 0 | 0.004046 |
| fw 16/uniform/1 | 192 | 98.958% | 0 | 1.4725 | 0 | 0 | 0 | 0.01012 |
| fw 16/rim/1 | 192 | 100.000% | 0 | 0.18127 | 0 | 0 | 0 | 0.001845 |
| fw 20/rim/1 | 192 | 100.000% | 0 | 0.067041 | 0 | 0 | 0 | 0.0006953 |

## Independent integrations on the same graded triangles

For each job here use the same n and spacing in both programs. Combine both cuts for this additional check against Bempp-cl.

| Bempp job | Band | ≤1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak dB | ΔF |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| bem 8/uniform/4 | 382 | 100.000% | 0 | 0.0006517 | 2 | 0 | 0.00050786 | 1.322e-05 |
| bem 8/rim/4 | 382 | 100.000% | 0 | 0.0096976 | 2 | 0 | 0.009316 | 0.0001887 |
| bem 8/rim/6 | 382 | 100.000% | 0 | 0.00048492 | 2 | 0 | 0.00021185 | 7.007e-06 |
| bem 12/rim/4 | 382 | 100.000% | 0 | 0.011299 | 2 | 0 | 0.011913 | 0.0002164 |
| bem 12/rim/6 | 382 | 100.000% | 0 | 0.00025602 | 2 | 0 | 0.00014335 | 6.655e-06 |
| bem 16/uniform/4 | 382 | 100.000% | 0 | 0.00028067 | 2 | 0 | 0.00029517 | 8.305e-06 |
| bem 16/rim/4 | 382 | 100.000% | 0 | 0.01125 | 2 | 0 | 0.012145 | 0.000215 |
| bem 16/rim/6 | 382 | 100.000% | 0 | 0.00020647 | 2 | 0 | 0.00012134 | 7.058e-06 |

## Cost and internal tests

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. One worker per program, one low-priority process per program alongside other work. Peak RSS is cumulative within a process. Times include building the fixed mesh, integration, solution and the two complete cuts. Early calls include compilation. Reciprocity and direct bistatic radiation discrepancies are relative to the corresponding peak. See [the initial trials](BEMPP.md) for their timings.

| Job | Wall s | CPU s | MiB | Residual | Reciprocity | Direct |
|:---|---:|---:|---:|---:|---:|---:|
| bem 8/uniform/4 | 238.184 | 181.143 | 568.3 | 1.3091e-14 | 5.0829e-09 | 1.5327e-15 |
| bem 8/rim/4 | 36.959 | 26.185 | 571.4 | 1.0552e-14 | 2.5672e-07 | 1.4459e-15 |
| bem 8/rim/6 | 129.705 | 102.927 | 571.4 | 1.064e-14 | 3.6768e-08 | 1.6296e-15 |
| bem 12/rim/4 | 118.724 | 82.626 | 642.1 | 1.6683e-14 | 1.9933e-07 | 1.9693e-15 |
| bem 12/rim/6 | 403.632 | 298.184 | 642.1 | 1.6104e-14 | 2.1802e-08 | 2.1555e-15 |
| bem 16/uniform/4 | 316.440 | 192.206 | 774.8 | 3.3381e-14 | 1.4154e-09 | 3.9551e-15 |
| bem 16/rim/4 | 256.424 | 196.791 | 777.7 | 2.4897e-14 | 1.283e-07 | 2.5173e-15 |
| bem 16/rim/6 | 1617.509 | 892.743 | 777.7 | 2.5592e-14 | 1.3803e-08 | 2.8952e-15 |
| fw 8/uniform/1 | 8.588 | 5.761 | 76.4 | 1.493e-14 | 1.6694e-07 | – |
| fw 8/rim/1 | 8.663 | 5.591 | 76.8 | 1.4352e-14 | 3.4497e-08 | – |
| fw 12/rim/1 | 27.836 | 15.919 | 128.6 | 2.4741e-14 | 8.6958e-09 | – |
| fw 16/uniform/1 | 34.602 | 18.996 | 296.3 | 3.8226e-14 | 4.3186e-08 | – |
| fw 16/rim/1 | 45.855 | 30.671 | 296.3 | 3.5539e-14 | 3.2956e-09 | – |
| fw 20/rim/1 | 88.159 | 46.453 | 577.6 | 4.7915e-14 | 1.5355e-09 | – |
| fw 24/rim/1 | 165.635 | 81.933 | 1092.5 | 6.4489e-14 | 7.8689e-10 | – |

## Repeat from tools/FULL_WAVE

The report alone uses the archived records and fields in [BEMPP](BEMPP.md). For fresh integrations follow the optional install in that report.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH=scratch/bemlib NUMBA_CACHE_DIR="$PWD/scratch/bemcache" NUMBA_NUM_THREADS=1
nice -n 19 python -m checks.fold_grid bem 8/uniform/4 8/rim/4 8/rim/6 12/rim/4 12/rim/6 16/uniform/4 16/rim/4 16/rim/6 >results/fold_bem.jsonl
unset PYTHONPATH NUMBA_CACHE_DIR NUMBA_NUM_THREADS
nice -n 19 python -m checks.fold_grid fw 8/uniform/1 8/rim/1 12/rim/1 16/uniform/1 16/rim/1 20/rim/1 24/rim/1 >results/fold_fw.jsonl
python -m checks.fold_grid_report
~~~
