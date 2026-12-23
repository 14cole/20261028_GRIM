# Track quadrature: cost and required accuracy of the matrix entries

Method: knobs patched from outside the package (`plug.py`), a compiled P1 block engine replacing
`_assemble_multi` (`fastblock.c/.py`, `fastfar.c/.py`), driven by `hq.py` (repository harness imported unchanged,
2 threads, 361 angles, VV+HH). Errors are against the dense double references. "operators cpu s" is process
CPU time inside `_assemble_multi`. No repository file was edited by this track.

**Timing caveat.** The host ran at load 20-59 on 4 cores throughout. Only CPU seconds are used, and identical
configurations varied by up to 1.4x (airfoil:1 production 6.63 / 9.26 s, trap 3.30 / 4.08 s). Treat ratios
below about 1.4 as noise. Wall times are not quotable. One locked timing finished (airfoil:3 compressed production);
there is NO locked production/engine pair. Everything needs re-timing on a quiet machine.

## Conclusions
1. Production rules are over-resolved for a 1e-4 dB target: touching pairs use 800 points, every separated near pair 256.
2. Relaxing orders alone barely reduces dense operator time (within noise), because the vectorized far kernel exists only
   for orders >= 5 and near pairs are few. A compiled block engine is what gives the speed: 3.4x-7.3x
   less operators CPU on five dense cases, 2.0x-2.6x in compressed solves at equal tolerance (airfoil:1, airfoil:3, kite:8).
3. Dense peak RAM is unchanged by any of this (the n^2 matrix sets it). This track saves time, not dense RAM.
4. Independent random relative entry noise: 1e-6 misses on trap and sheet40. Scaling linearly (not run), trap needs about
   1.5e-7 within 40 dB of the peak and 5e-8 for all angles. Smooth quadrature error is far less harmful. Rounding the
   dense matrix to complex64 (LU still double) passes on airfoil:1, trap, sheet40, worst 3.0e-5 dB.
5. Entry accuracy and compression tolerance must move together, otherwise ranks and RAM grow.
6. The default P1 mesh error is 2e-4 to 1.4e-2 dB on the three cases studied, i.e. above the 1e-4 dB target except
   kite3 HH (7e-5 dB).

## Dense cases: every knob
| case | setting | operators cpu s | total cpu s | peak MiB | VV peak err | VV dB all | VV dB 40 | HH peak err | HH dB all | HH dB 40 | 1e-4 dB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| airfoil:1 | production | 6.63 | 17.7 | 598 | 1.1e-14 | 1.0e-12 | 1.0e-12 | 6.2e-15 | 9.8e-14 | 9.8e-14 | met |
| airfoil:1 | near_rtol=1e-7 | 6.91 | 20.1 | 596 | 1.1e-14 | 1.0e-12 | 1.0e-12 | 6.2e-15 | 9.8e-14 | 9.8e-14 | met |
| airfoil:1 | near_rtol=1e-5 | 6.09 | 19.0 | 597 | 1.1e-14 | 1.0e-12 | 1.0e-12 | 6.2e-15 | 9.8e-14 | 9.8e-14 | met |
| airfoil:1 | near_rtol=1e-4 | 6.83 | 18.8 | 598 | 1.1e-14 | 1.0e-12 | 1.0e-12 | 6.2e-15 | 9.8e-14 | 9.8e-14 | met |
| airfoil:1 | near_rtol=1e-3 | 6.90 | 16.7 | 599 | 1.1e-14 | 1.0e-12 | 1.0e-12 | 6.2e-15 | 9.8e-14 | 9.8e-14 | met |
| airfoil:1 | near_rtol=1e-6 adapt_order=8 | 6.61 | 19.9 | 598 | 7.5e-15 | 1.2e-12 | 1.2e-12 | 6.5e-15 | 1.4e-13 | 1.4e-13 | met |
| airfoil:1 | touch=14 | 6.24 | 21.2 | 600 | 1.5e-14 | 1.9e-12 | 1.9e-12 | 7.7e-15 | 1.5e-13 | 1.5e-13 | met |
| airfoil:1 | touch=10 | 6.09 | 17.6 | 601 | 4.2e-14 | 6.3e-12 | 6.3e-12 | 2.4e-13 | 3.0e-12 | 3.0e-12 | met |
| airfoil:1 | touch=8 | 6.10 | 17.7 | 601 | 1.1e-10 | 3.6e-09 | 3.6e-09 | 5.8e-10 | 6.4e-09 | 6.4e-09 | met |
| airfoil:1 | touch=6 | 5.40 | 16.8 | 602 | 6.9e-08 | 1.8e-06 | 1.8e-06 | 3.6e-07 | 4.1e-06 | 4.1e-06 | met |
| airfoil:1 | touch=5 | 5.04 | 18.2 | 601 | 1.2e-06 | 5.0e-05 | 5.0e-05 | 6.7e-06 | 2.6e-05 | 2.6e-05 | met |
| airfoil:1 | touch=4 | 5.68 | 19.2 | 601 | 2.4e-05 | 1.0e-03 | 1.0e-03 | 1.3e-04 | 9.3e-04 | 9.3e-04 | MISSED |
| airfoil:1 | nearfix=10 | 5.84 | 17.8 | 601 | 4.4e-14 | 7.2e-12 | 7.2e-12 | 1.7e-14 | 7.1e-13 | 7.1e-13 | met |
| airfoil:1 | nearfix=8 | 5.84 | 17.7 | 599 | 3.4e-12 | 6.1e-10 | 6.1e-10 | 6.5e-13 | 2.9e-11 | 2.9e-11 | met |
| airfoil:1 | nearfix=6 | 5.29 | 16.2 | 599 | 8.6e-10 | 1.4e-07 | 1.4e-07 | 4.0e-10 | 1.3e-08 | 1.3e-08 | met |
| airfoil:1 | nearfix=5 | 5.50 | 16.8 | 602 | 1.7e-08 | 3.0e-06 | 3.0e-06 | 4.4e-09 | 2.0e-07 | 2.0e-07 | met |
| airfoil:1 | nearfix=4 | 5.25 | 18.1 | 599 | 3.4e-07 | 5.6e-05 | 5.6e-05 | 1.2e-07 | 4.8e-06 | 4.8e-06 | met |
| airfoil:1 | nearfix=3 | 5.26 | 17.8 | 601 | 2.6e-06 | 4.9e-04 | 4.9e-04 | 7.9e-07 | 1.4e-05 | 1.4e-05 | MISSED |
| airfoil:1 | far=5 wfar=same | 7.63 | 20.9 | 604 | 3.1e-12 | 2.3e-10 | 2.3e-10 | 8.6e-13 | 1.0e-11 | 1.0e-11 | met |
| airfoil:1 | far=4 wfar=same | 7.32 | 20.7 | 596 | 1.7e-10 | 3.5e-08 | 3.5e-08 | 1.2e-10 | 1.3e-09 | 1.3e-09 | met |
| airfoil:1 | far=3 wfar=same | 6.53 | 16.7 | 598 | 5.5e-08 | 3.1e-06 | 3.1e-06 | 7.0e-09 | 1.9e-07 | 1.9e-07 | met |
| airfoil:1 | far=2 wfar=same | 5.73 | 17.9 | 614 | 1.5e-05 | 3.4e-04 | 3.4e-04 | 8.6e-07 | 1.4e-05 | 1.4e-05 | MISSED |
| airfoil:1 | far=1 wfar=same | 6.94 | 20.9 | 596 | 1.5e-05 | 3.4e-04 | 3.4e-04 | 8.6e-07 | 1.4e-05 | 1.4e-05 | MISSED |
| airfoil:1 | atten=20 | 7.07 | 21.4 | 599 | 2.4e-11 | 2.0e-09 | 2.0e-09 | 9.1e-13 | 2.8e-11 | 2.8e-11 | met |
| airfoil:1 | engine=block fast=1e-8 | 1.93 | 11.1 | 602 | 2.1e-09 | 3.2e-07 | 3.2e-07 | 1.2e-09 | 2.7e-08 | 2.7e-08 | met |
| airfoil:1 | engine=block fast=1e-6 touch=6 nearfix=4 far=2 | 2.38 | 16.8 | 599 | 1.4e-06 | 3.3e-05 | 3.3e-05 | 4.1e-07 | 5.9e-06 | 5.9e-06 | met |
| airfoil:1 | noise=1e-5 | 5.80 | 16.4 | 598 | 3.9e-05 | 5.5e-03 | 5.5e-03 | 3.3e-06 | 1.7e-04 | 1.7e-04 | MISSED |
| airfoil:1 | c64=1 | 5.75 | 17.8 | 598 | 2.0e-07 | 2.8e-05 | 2.8e-05 | 1.2e-08 | 4.1e-07 | 4.1e-07 | met |
| trap | production | 3.30 | 10.0 | 322 | 3.9e-15 | 4.3e-13 | 2.7e-13 | 4.4e-15 | 4.8e-13 | 4.8e-13 | met |
| trap | engine=block fast=1e-8 | 0.66 | 7.7 | 319 | 5.6e-09 | 8.1e-07 | 4.0e-07 | 5.3e-09 | 9.3e-07 | 5.9e-07 | met |
| trap | far=3 wfar=same | 4.55 | 14.1 | 322 | 7.0e-08 | 7.4e-06 | 3.8e-06 | 8.2e-08 | 6.8e-06 | 3.3e-06 | met |
| trap | far=2 wfar=same | 3.87 | 12.6 | 323 | 1.5e-05 | 2.3e-03 | 1.1e-03 | 1.8e-05 | 1.6e-03 | 1.3e-03 | MISSED |
| trap | nearfix=4 | 3.84 | 12.5 | 326 | 4.1e-08 | 1.7e-05 | 1.2e-05 | 5.6e-08 | 7.0e-05 | 2.2e-05 | met |
| trap | touch=5 | 3.20 | 11.9 | 320 | 7.0e-05 | 5.0e-03 | 1.6e-03 | 7.3e-05 | 2.7e-03 | 2.1e-03 | MISSED |
| trap | noise=1e-5 | 4.74 | 15.2 | 323 | 1.7e-05 | 6.7e-03 | 5.9e-03 | 1.7e-05 | 1.9e-02 | 6.4e-03 | MISSED |
| trap | c64=1 | 4.96 | 13.7 | 323 | 1.9e-07 | 7.2e-06 | 7.2e-06 | 1.6e-07 | 7.6e-06 | 7.6e-06 | met |
| trap | noise=1e-6 | 4.98 | 13.6 | 323 | 1.7e-06 | 6.7e-04 | 5.9e-04 | 1.7e-06 | 1.9e-03 | 6.4e-04 | MISSED |
| trap | atten=14 | 3.77 | 10.9 | 325 | 3.9e-15 | 4.3e-13 | 2.7e-13 | 4.4e-15 | 4.8e-13 | 4.8e-13 | met |
| trap | engine=block fast=1e-6 touch=6 nearfix=4 far=2 | 0.44 | 8.6 | 319 | 8.6e-06 | 8.5e-04 | 6.2e-04 | 9.4e-06 | 9.8e-04 | 9.3e-04 | MISSED |
| sheet40 | production | 3.41 | 6.5 | 242 | 5.6e-15 | 8.3e-14 | 8.3e-14 | 5.6e-15 | 1.8e-13 | 1.8e-13 | met |
| sheet40 | engine=block fast=1e-8 | 0.47 | 3.9 | 248 | 5.9e-09 | 6.9e-08 | 6.9e-08 | 2.3e-07 | 5.4e-06 | 5.4e-06 | met |
| sheet40 | far=3 wfar=same | 4.84 | 10.7 | 242 | 1.2e-08 | 1.3e-07 | 1.3e-07 | 5.6e-08 | 1.3e-06 | 1.3e-06 | met |
| sheet40 | far=2 wfar=same | 5.00 | 11.0 | 241 | 4.4e-06 | 4.7e-05 | 4.7e-05 | 1.7e-05 | 3.9e-04 | 3.9e-04 | MISSED |
| sheet40 | nearfix=4 | 4.71 | 10.8 | 230 | 3.5e-08 | 3.2e-07 | 3.2e-07 | 8.4e-07 | 1.9e-05 | 1.9e-05 | met |
| sheet40 | touch=5 | 4.14 | 8.7 | 239 | 6.5e-06 | 7.8e-05 | 7.8e-05 | 1.8e-05 | 4.0e-04 | 4.0e-04 | MISSED |
| sheet40 | noise=1e-5 | 5.40 | 13.3 | 243 | 6.5e-05 | 7.8e-04 | 7.8e-04 | 1.8e-04 | 4.6e-03 | 4.6e-03 | MISSED |
| sheet40 | c64=1 | 5.15 | 9.9 | 231 | 1.7e-06 | 2.6e-05 | 2.6e-05 | 3.8e-07 | 3.0e-05 | 3.0e-05 | met |
| sheet40 | noise=1e-6 | 4.15 | 9.0 | 233 | 6.5e-06 | 7.8e-05 | 7.8e-05 | 1.8e-05 | 4.6e-04 | 4.6e-04 | MISSED |
| sheet40 | atten=14 | 3.40 | 6.9 | 238 | 5.6e-15 | 8.3e-14 | 8.3e-14 | 5.6e-15 | 1.8e-13 | 1.8e-13 | met |
| sheet40 | engine=block fast=1e-6 touch=6 nearfix=4 far=2 | 0.36 | 5.3 | 249 | 1.1e-06 | 1.3e-05 | 1.3e-05 | 1.4e-05 | 3.4e-04 | 3.4e-04 | MISSED |
| kite:8 | production | 24.80 | 67.4 | 1651 | 1.2e-15 | 1.1e-13 | 1.1e-13 | 2.1e-15 | 9.5e-14 | 9.5e-14 | met |
| kite:8 | engine=block fast=1e-8 | 7.17 | 45.9 | 1650 | 8.8e-09 | 2.9e-07 | 2.9e-07 | 5.2e-09 | 1.7e-07 | 1.7e-07 | met |
| slabs4 | engine=block fast=1e-8 | 3.40 | 36.6 | 1088 | 1.4e-07 | 1.2e-05 | 1.2e-05 | 2.3e-08 | 9.1e-07 | 9.1e-07 | met |
| slabs4 | production | 17.08 | 56.7 | 1092 | 2.3e-13 | 1.3e-11 | 1.3e-11 | 8.7e-14 | 6.3e-12 | 6.3e-12 | met |
| airfoil:3 | production (compressed) | 19.62 | 66.3 | 880 | 8.5e-13 | 8.4e-10 | 2.4e-10 | 2.0e-12 | 1.4e-10 | 1.4e-10 | met |
| airfoil:3 | production | 28.01 | 128.5 | 3765 | 8.3e-14 | 3.2e-12 | 2.1e-12 | 3.1e-14 | 1.2e-12 | 1.2e-12 | met |
| blob3 | production | 6.17 | 15.8 | 453 | 1.1e-15 | 2.8e-13 | 2.8e-13 | 1.8e-15 | 1.7e-13 | 1.7e-13 | met |

`far=1` is identical to `far=2` (the package enforces a floor of 2). near_rtol changes nothing down to 1e-3 (only 156
adaptive pairs, converged at depth 0). atten=14 changed nothing on trap/sheet40; on airfoil:1 only atten=20 was completed.
Relative to production each single knob meets 1e-4 dB on all tested cases at touch >= 6 (airfoil:1 only),
nearfix >= 4, far >= 3. touch=5 fails on trap and sheet40; far=2 fails on all three. touch=6/8 singly was not run on
trap/sheet40; there touch=8 is covered only through the engine (touch=8 nearfix=6 far=3), which passes.

## Compressed solves: entries and tolerance interact
`loosen` = tolerance preset of the loosen track's plugin (read only). dB40 = VV, HH within 40 dB of the peak.
```
airfoil:1.prod                                                              op 95.8 inv 55.5 MiB rank 69 coef 10.63M peak 363 cpu 28.1 ops_cpu 8.88 dB40 1.2e-10 2.6e-11
airfoil:1.engine_block_fast_1e-8                                            op 214.2 inv 113.1 MiB rank 301 coef 20.07M peak 721 cpu 35.7 ops_cpu 5.51 dB40 3.2e-07 2.7e-08
airfoil:1.loosen_1e-7                                                       op 71.9 inv 44.1 MiB rank 53 coef 6.85M peak 312 cpu 21.1 ops_cpu 7.53 dB40 3.0e-05 2.7e-06
airfoil:1.loosen_1e-7_engine_block_fast_1e-8                                op 73.6 inv 44.1 MiB rank 53 coef 7.18M peak 316 cpu 13.0 ops_cpu 2.94 dB40 3.6e-05 2.0e-06
airfoil:1.loosen_1e-7_engine_block_fast_1e-10_far_4_touch_10_nearfix_8      op 71.9 inv 44.1 MiB rank 53 coef 6.85M peak 320 cpu 10.9 ops_cpu 2.86 dB40 3.0e-05 2.6e-06
airfoil:1.loosen_1e-6_engine_block_fast_1e-8                                op 69.1 inv 39.2 MiB rank 46 coef 6.82M peak 308 cpu 9.7 ops_cpu 2.13 dB40 4.1e-04 7.5e-05
airfoil:3.loosen_1e-7                                                       op 228.7 inv 138.0 MiB rank 62 coef 25.85M peak 718 cpu 50.4 ops_cpu 14.45 dB40 4.6e-05 1.4e-05
airfoil:3.loosen_1e-7_engine_block_fast_1e-8                                op 340.6 inv 138.0 MiB rank 62 coef 44.79M peak 916 cpu 60.5 ops_cpu 9.07 dB40 7.4e-05 1.0e-05
kite:8.loosen_1e-7                                                          op 140.6 inv 106.1 MiB rank 139 coef 17.12M peak 613 cpu 50.8 ops_cpu 15.46 dB40 4.6e-06 3.9e-06
kite:8.loosen_1e-7_engine_block_fast_1e-8                                   op 140.6 inv 106.1 MiB rank 139 coef 17.12M peak 613 cpu 30.1 ops_cpu 6.34 dB40 4.7e-06 3.9e-06
airfoil:3.loosen_1e-7_engine_block_fast_1e-10_far_4_touch_10_nearfix_8      op 228.7 inv 138.0 MiB rank 62 coef 25.85M peak 726 cpu 41.8 ops_cpu 7.17 dB40 4.5e-05 1.4e-05
```
airfoil:3 with loosen=1e-7 gives 1.6e-4 dB over all angles (4.6e-5 within 40 dB) with production entries too, so that miss
comes from the tolerance, not from the entries. loosen=1e-6 misses (4.1e-4 dB on airfoil:1).
Reason for the fast=1e-10 kernel on the airfoil: panels are sized for the coating, so |k|L is only 0.014 in air and Maue
W entries lose about 1/(kL)^2 = 5000 to cancellation. A one-step rsqrt (5e-9, non-smooth) gave 4e-6 far-block error;
the second Newton step gave 1.2e-7 (runs/far_error.*.json).

## Discretization error (dense, production quadrature; peak = peak RSS in MiB)
```
airfoil:1: reference P3 ppw 10 (N=5110)
  P1 ppw 20 N= 2996 matrix  137.0 MiB peak    599 cpu   23.5 ops   9.3 | VV peak 1.2e-05 dB40 1.1e-03 dBall 1.1e-03 | HH peak 6.0e-06 dB40 2.1e-04 dBall 2.1e-04
  P2 ppw  3 N= 1346 matrix   27.6 MiB peak    269 cpu    8.5 ops   5.7 | VV peak 2.1e-05 dB40 1.8e-03 dBall 1.8e-03 | HH peak 5.4e-05 dB40 1.8e-03 dBall 1.8e-03
  P2 ppw  5 N= 2014 matrix   61.9 MiB peak    384 cpu   13.0 ops   6.0 | VV peak 1.5e-05 dB40 1.3e-03 dBall 1.3e-03 | HH peak 3.4e-05 dB40 1.2e-03 dBall 1.2e-03
  P2 ppw  7 N= 2726 matrix  113.4 MiB peak    556 cpu   16.5 ops   7.8 | VV peak 6.9e-06 dB40 5.7e-04 dBall 5.7e-04 | HH peak 7.5e-06 dB40 2.6e-04 dBall 2.6e-04
  P2 ppw 10 N= 3410 matrix  177.4 MiB peak    775 cpu   22.4 ops   9.7 | VV peak 5.4e-06 dB40 4.4e-04 dBall 4.4e-04 | HH peak 4.0e-06 dB40 1.4e-04 dBall 1.4e-04
  P3 ppw  3 N= 2014 matrix   61.9 MiB peak    390 cpu   11.0 ops   6.6 | VV peak 6.6e-06 dB40 5.3e-04 dBall 5.3e-04 | HH peak 2.3e-05 dB40 7.8e-04 dBall 7.8e-04
  P3 ppw  5 N= 3016 matrix  138.8 MiB peak    627 cpu   16.0 ops   6.1 | VV peak 4.1e-06 dB40 3.3e-04 dBall 3.3e-04 | HH peak 1.5e-05 dB40 5.1e-04 dBall 5.1e-04
  P3 ppw 10 N= 5110 matrix  398.4 MiB peak   1484 cpu   45.1 ops  13.5 | VV peak 0.0e+00 dB40 0.0e+00 dBall 0.0e+00 | HH peak 0.0e+00 dB40 0.0e+00 dBall 0.0e+00
trap: reference P3 ppw 14 (N=4668)
  P1 ppw 20 N= 2210 matrix   74.5 MiB peak    323 cpu   10.8 ops   4.1 | VV peak 7.1e-05 dB40 7.3e-03 dBall 1.4e-02 | HH peak 1.0e-04 dB40 9.4e-03 dBall 1.2e-02
  P1 ppw 40 N= 4404 matrix  295.9 MiB peak    830 cpu   30.5 ops   8.1 | VV peak 9.5e-06 dB40 7.9e-04 dBall 8.1e-04 | HH peak 1.3e-05 dB40 1.3e-03 dBall 1.7e-03
  P2 ppw  5 N= 1136 matrix   19.7 MiB peak    181 cpu    4.8 ops   2.1 | VV peak 1.4e-04 dB40 3.4e-02 dBall 5.7e-02 | HH peak 1.5e-04 dB40 2.5e-02 dBall 4.1e-02
  P2 ppw  7 N= 1576 matrix   37.9 MiB peak    259 cpu    7.8 ops   3.2 | VV peak 5.5e-05 dB40 1.5e-02 dBall 2.6e-02 | HH peak 4.3e-05 dB40 1.1e-02 dBall 1.8e-02
  P2 ppw 10 N= 2232 matrix   76.0 MiB peak    347 cpu   10.9 ops   4.2 | VV peak 2.3e-05 dB40 6.5e-03 dBall 1.1e-02 | HH peak 1.3e-05 dB40 5.0e-03 dBall 7.4e-03
  P3 ppw  3 N= 1050 matrix   16.8 MiB peak    195 cpu    5.2 ops   2.2 | VV peak 9.7e-05 dB40 2.8e-02 dBall 5.1e-02 | HH peak 5.5e-05 dB40 2.1e-02 dBall 3.6e-02
  P3 ppw  5 N= 1704 matrix   44.3 MiB peak    267 cpu    5.4 ops   2.7 | VV peak 3.3e-05 dB40 9.3e-03 dBall 1.7e-02 | HH peak 1.8e-05 dB40 7.0e-03 dBall 1.0e-02
  P3 ppw 10 N= 3348 matrix  171.0 MiB peak    541 cpu   16.3 ops   5.5 | VV peak 5.0e-06 dB40 1.4e-03 dBall 2.6e-03 | HH peak 2.4e-06 dB40 9.6e-04 dBall 1.3e-03
  P3 ppw 14 N= 4668 matrix  332.5 MiB peak    943 cpu   34.0 ops   8.4 | VV peak 0.0e+00 dB40 0.0e+00 dBall 0.0e+00 | HH peak 0.0e+00 dB40 0.0e+00 dBall 0.0e+00
kite3: reference P3 ppw 14 (N=5250)
  P1 ppw 20 N= 2322 matrix   82.3 MiB peak    444 cpu   19.3 ops   8.8 | VV peak 6.9e-05 dB40 3.6e-03 dBall 3.6e-03 | HH peak 8.0e-07 dB40 7.2e-05 dBall 7.2e-05
  P1 ppw 40 N= 4206 matrix  269.9 MiB peak   1085 cpu   51.2 ops  21.8 | VV peak 1.1e-05 dB40 5.3e-04 dBall 5.3e-04 | HH peak 9.6e-08 dB40 6.7e-06 dBall 6.7e-06
  P2 ppw  5 N= 1800 matrix   49.4 MiB peak    354 cpu   12.9 ops   6.0 | VV peak 4.2e-05 dB40 1.1e-03 dBall 1.1e-03 | HH peak 1.9e-06 dB40 4.1e-05 dBall 4.1e-05
  P2 ppw  7 N= 2060 matrix   64.8 MiB peak    411 cpu   15.0 ops   7.0 | VV peak 1.6e-05 dB40 3.3e-04 dBall 3.3e-04 | HH peak 5.2e-07 dB40 1.8e-05 dBall 1.8e-05
  P2 ppw 10 N= 2572 matrix  100.9 MiB peak    546 cpu   21.5 ops  10.1 | VV peak 1.8e-06 dB40 7.0e-05 dBall 7.0e-05 | HH peak 2.5e-08 dB40 1.8e-06 dBall 1.8e-06
  P3 ppw  3 N= 2700 matrix  111.2 MiB peak    575 cpu   19.5 ops   7.5 | VV peak 9.4e-08 dB40 2.7e-06 dBall 2.7e-06 | HH peak 1.8e-08 dB40 5.4e-07 dBall 5.4e-07
  P3 ppw  5 N= 2700 matrix  111.2 MiB peak    575 cpu   20.9 ops   7.9 | VV peak 9.4e-08 dB40 2.7e-06 dBall 2.7e-06 | HH peak 1.8e-08 dB40 5.4e-07 dBall 5.4e-07
  P3 ppw 10 N= 3858 matrix  227.1 MiB peak    978 cpu   38.4 ops  13.0 | VV peak 2.1e-09 dB40 6.2e-08 dBall 6.2e-08 | HH peak 3.5e-09 dB40 9.8e-08 dBall 9.8e-08
  P3 ppw 14 N= 5250 matrix  420.6 MiB peak   1614 cpu   71.1 ops  20.4 | VV peak 0.0e+00 dB40 0.0e+00 dBall 0.0e+00 | HH peak 0.0e+00 dB40 0.0e+00 dBall 0.0e+00
```
References are the finest P3 runs, not exact: on trap (corner singularities, slow convergence) and airfoil:1 the reference
itself is probably uncertain at several 1e-4 dB, so small differences there are not resolved. Below about 5 panels per
wavelength the geometry's own minimum panel counts take over (kite3 P3 ppw 3 and 5 are the same mesh).

## One 128 x 128 paired query, one thread, best of repeats, ms
| case | query | production | engine fast=1e-10 far=4 touch=10 nearfix=8 | Python routing alone |
|---|---|---|---|---|
| kite:8 | near | 132 | 12.6 | 3.0 |
| kite:8 | adjacent | 40.5 | 10.8 | 4.1 |
| kite:8 | far contiguous | 16.1 | 8.4 | 3.6 |
| kite:8 | far, scattered columns | 32.8 | 12.2 | 4.1 |
| kite:8 | all scattered | 96.9 | 20.6 | 3.0 |
| airfoil:3 | near | 108 | 19.0 | 10.1 |
| airfoil:3 | adjacent | 34.5 | 11.7 | 7.5 |
| airfoil:3 | far contiguous | 11.5 | 7.9 | 8.0 |
| airfoil:3 | far, scattered columns | 20.1 | 15.4 | 8.8 |
| airfoil:3 | all scattered | 66.6 | 29.0 | 8.8 |

Single airfoil:3 near entries differ by O(1) relatively, but by at most 4e-10 of the largest entry (cancelling entries).
In production near blocks 87-90% of the time is near_integration (touching and 256-point rules). With the engine,
Python routing (full-length node maps rebuilt per query, np.unique, sparse mass slicing) is 15-100% of a query.

## Failures and gaps
- airfoil:3 DENSE with the engine: not measured. The run (about 3.6 GB) appears to be the process the kernel killed for
  memory (size, time and missing output match); not retried on the shared host. airfoil:3 has compressed results only.
- The preset fast=1e-10 far=4 touch=10 nearfix=8 was run end to end only on compressed airfoil:1 and airfoil:3.
- The loose preset (fast=1e-6 touch=6 nearfix=4 far=2) misses on trap and sheet40.
- Not run: kernel table degree/tolerance, far_ratio on its own, nearfix 5/6 and touch 6/8 singly on trap/sheet40, single
  knobs on kite:8, slabs4, airfoil:3, the lossy far microbenchmark (degree-12 table rejected), blob3 with the engine.
- The engine is P1 only; P2/P3 rows use production quadrature.
- The first compressed airfoil:3 run with the engine at production tolerance was stopped after 18 min at 2 GB RSS.
- Operational error: a too broad `pkill` pattern of this track also stopped another track's driver,
  tracks/loosen/sweep1.sh (pid 10679), at about 04:29 UTC. Its running solve survived; airfoil:3 at the relaxed
  tolerances and kite:8, blob:12, trap, sheet40, slabs4 were left unlaunched. Reported to the main conversation, not restarted.
  That track has since written result files for all of those cases (5 to 8 tolerances each, checked in tracks/loosen/runs);
  whether its sweep is complete is for that track to say.

## Commands
```
cd /home/user/20261028_GRIM/tools/GHOST; S=/tmp/scratch; T=$S/tracks/quadrature
$S/venv/bin/python $T/hq.py airfoil:1 dense --param engine=block --param fast=1e-8 --ref $S/ref/airfoil:1.361.npz --json out.json
$S/venv/bin/python $T/hq.py airfoil:3 compressed --param loosen=1e-7 --param engine=block --param fast=1e-10 --param far=4 --param touch=10 --param nearfix=8 --ref $S/ref/airfoil:3.361.npz --json out.json
$S/venv/bin/python $T/hq.py trap dense --param touch=5 --ref $S/ref/trap.361.npz --json out.json
$S/venv/bin/python $T/hq.py kite3 dense --degree 2 --ppw 7 --save f.npz --json f.json; $S/venv/bin/python $T/meshcmp.py airfoil:1 trap kite3
cd $T; OPENBLAS_NUM_THREADS=1 $S/venv/bin/python check_block.py kite:8 fast=1e-10 far=4 touch=10 nearfix=8
$S/venv/bin/python calibrate_light.py; $S/venv/bin/python far_error.py; $S/venv/bin/python routing.py kite:8
```
Queues: sweep1.sh, sweep2.sh, queue1.sh, queue2.sh, queue3.sh, ranks.sh, ranks2.sh, mesh.sh, mesh2.sh. Raw JSON: runs/. Order tables: cal/light.log.
