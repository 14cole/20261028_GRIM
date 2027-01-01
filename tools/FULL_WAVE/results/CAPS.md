# Closing a physical layer over a ridge

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. One process per run. t1 ran at reduced priority with other numerical jobs. t4 uses four native and BLAS workers with brief checks sharing the host. Time includes meshing, the Maxwell solve and scoring. MiB is peak process RSS. See [the basis and checks](../METHOD.md#prisms-for-metal-backed-layers).

Use the [flat bicone and finned rocket](BEVEL.md) at 1.7 and 1.5 GHz respectively for comparisons. The number after flat counts sides of the input polygon. The smallest polygons also use minimum 144. G64 is the GHOST meridian calculation. At each of 181 polar angles test VV and HH against the smooth bicone. Rocket controls are full interface calculations in the same legacy mesh ordering on the 360-angle equator. They are mesh comparisons with no absolute truth. Larger rocket plans use current ordering. An h specifies tangential spacing in air wavelengths. That can miss waves in the layer. d is the number of intervals through 2 mm and p the exponent in the first tangential lift. The changed cells include neighbors sharing the new traces. Double retries the four projected residual failures with double precision, a 3e−6 rank tolerance, unpacked factors and no angle interpolant. These runs check the numerical result. Thread count and machine load differ.

## Complete sweeps

| Test | Unknowns | Cells | Collapsed | Changed | s | MiB | Residual | Interior max | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| flat24-survey-d1p1-t1 | 2,354 | 672 | 192 | 288 | 4.00 | 85.8 | 1.344e-05 | 0.1716 | 2.821e-18 |
| flat24-survey-d1p1-t4 | 2,354 | 672 | 192 | 288 | 3.97 | 86.4 | 1.499e-05 | 0.1716 | 2.821e-18 |
| flat72-survey-d1p1-t4 | 2,186 | 624 | 160 | 240 | 4.66 | 84.2 | 1.157e-05 | 0.1577 | 2.934e-18 |
| flat72-standard-d1p1-t4 | 5,210 | 1,488 | 288 | 432 | 6.62 | 134.7 | 3.184e-05 | 0.0285 | 2.616e-18 |
| flat24-survey-d1p3-t4 | 2,354 | 672 | 192 | 288 | 4.88 | 86.1 | 1.061e-05 | 0.1756 | 2.863e-18 |
| flat72-survey-d1p3-t4 | 2,186 | 624 | 160 | 240 | 4.95 | 84.5 | 1.626e-05 | 0.1516 | 2.998e-18 |
| flat72-standard-d1p3-t4 | 5,210 | 1,488 | 288 | 432 | 15.21 | 134.9 | 3.781e-05 | 0.02893 | 2.607e-18 |
| flat24-survey-d2p1-t4 | 3,700 | 1,344 | 192 | 288 | 5.00 | 104.6 | 1.865e-05 | 0.1749 | 2.859e-18 |
| flat72-survey-d2p1-t4 | 3,436 | 1,248 | 160 | 240 | 6.99 | 99.8 | 1.732e-05 | 0.1527 | 2.985e-18 |
| flat72-standard-d2p1-t4 | 8,188 | 2,976 | 288 | 432 | 9.21 | 217.4 | 2.866e-05 | 0.0289 | 2.609e-18 |
| flat24-survey-d2p3-t4 | 3,700 | 1,344 | 192 | 288 | 3.40 | 103.3 | 2.321e-05 | 0.177 | 2.881e-18 |
| flat72-survey-d2p3-t4 | 3,436 | 1,248 | 160 | 240 | 7.63 | 99.9 | 2.305e-05 | 0.1505 | 3.014e-18 |
| flat72-standard-d2p3-t4 | 8,188 | 2,976 | 288 | 432 | 6.02 | 217.5 | 4.16e-05 | 0.02912 | 2.606e-18 |
| flat144-standard-d1p2-t4 | 5,938 | 1,696 | 320 | 480 | 7.53 | 151.2 | 1.312e-05 | 0.01222 | 1.28e-18 |
| flat72-fine-d1p2-t4 | 11,090 | 3,168 | 576 | 864 | 18.48 | 179.7 | 5.817e-05 | 0.02867 | 1.365e-18 |
| flat72-fine-d2p2-t1-double | 17,428 | 6,336 | 576 | 864 | 60.41 | 410.8 | 9.785e-05 | 0.0285 | 1.357e-18 |
| rocket1.5-h0.16-d1p2-t1-double | 24,222 | 6,920 | 400 | 624 | 100.88 | 543.6 | 2.408e-05 | 0.1611 | 4.968e-16 |
| rocket1.5-survey-d1p2-t1-double | 46,006 | 13,144 | 528 | 816 | 222.27 | 1044.6 | 3.215e-05 | 0.04137 | 3.198e-16 |
| rocket1.5-survey-d2p2-t1-double | 72,296 | 26,288 | 528 | 816 | 485.34 | 1470.7 | 0.0001501 | 0.04129 | 3.206e-16 |

## Difference in field

Split the reference at −40 dB. ΔF is the maximum complex discrepancy divided by the peak reference magnitude. [Every error above 1 dB](cap_misses.csv).

| Test | Control | Band | ≤1 dB | >3 | Worst dB | Weak | >3 | Weak dB | ΔF |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| flat24-survey-d1p1-t1 | G64 | 337 | 64.69% | 10 | 3.5750 | 25 | 0 | 1.6294 | 0.02579 |
| flat24-survey-d1p1-t4 | G64 | 337 | 64.69% | 10 | 3.5750 | 25 | 0 | 1.6294 | 0.02579 |
| flat72-survey-d1p1-t4 | G64 | 337 | 67.66% | 0 | 2.7119 | 25 | 0 | 1.4720 | 0.02473 |
| flat72-standard-d1p1-t4 | G64 | 337 | 75.07% | 0 | 2.6364 | 25 | 0 | 1.4493 | 0.02442 |
| flat24-survey-d1p3-t4 | G64 | 337 | 88.13% | 0 | 1.9817 | 25 | 0 | 0.9004 | 0.01637 |
| flat72-survey-d1p3-t4 | G64 | 337 | 99.41% | 0 | 1.0264 | 25 | 0 | 0.7451 | 0.01635 |
| flat72-standard-d1p3-t4 | G64 | 337 | 99.41% | 0 | 1.0131 | 25 | 0 | 0.6638 | 0.01617 |
| flat24-survey-d2p1-t4 | G64 | 337 | 72.40% | 0 | 2.4182 | 25 | 0 | 1.0785 | 0.0192 |
| flat72-survey-d2p1-t4 | G64 | 337 | 96.44% | 0 | 1.4685 | 25 | 0 | 0.9254 | 0.01758 |
| flat72-standard-d2p1-t4 | G64 | 337 | 97.63% | 0 | 1.4194 | 25 | 0 | 0.8625 | 0.01709 |
| flat24-survey-d2p3-t4 | G64 | 337 | 91.10% | 0 | 1.7480 | 25 | 0 | 0.6990 | 0.01417 |
| flat72-survey-d2p3-t4 | G64 | 337 | 100.00% | 0 | 0.6532 | 25 | 0 | 0.5503 | 0.014 |
| flat72-standard-d2p3-t4 | G64 | 337 | 100.00% | 0 | 0.7514 | 25 | 0 | 0.4573 | 0.01331 |
| flat144-standard-d1p2-t4 | G64 | 337 | 98.81% | 0 | 1.1558 | 25 | 0 | 0.8065 | 0.01803 |
| flat72-fine-d1p2-t4 | G64 | 337 | 98.22% | 0 | 1.1941 | 25 | 0 | 0.7546 | 0.01512 |
| flat72-fine-d2p2-t1-double | G64 | 337 | 100.00% | 0 | 0.7015 | 25 | 0 | 0.4299 | 0.01069 |
| rocket1.5-h0.16-d1p2-t1-double | survey | 714 | 85.15% | 18 | 5.1464 | 6 | 2 | 3.7477 | 0.02801 |
| rocket1.5-h0.16-d1p2-t1-double | standard | 714 | 88.24% | 10 | 4.2019 | 6 | 2 | 3.4438 | 0.02525 |
| rocket1.5-h0.16-d1p2-t1-double | fine | 714 | 92.72% | 6 | 3.6528 | 6 | 2 | 3.7369 | 0.02026 |
| rocket1.5-survey-d1p2-t1-double | survey | 714 | 85.15% | 16 | 4.7897 | 6 | 2 | 3.8639 | 0.0279 |
| rocket1.5-survey-d1p2-t1-double | standard | 714 | 88.80% | 8 | 3.9616 | 6 | 0 | 1.8440 | 0.02536 |
| rocket1.5-survey-d1p2-t1-double | fine | 714 | 93.56% | 2 | 3.2493 | 6 | 0 | 2.2809 | 0.02009 |
| rocket1.5-survey-d2p2-t1-double | survey | 714 | 88.24% | 12 | 4.4148 | 6 | 2 | 5.6118 | 0.02538 |
| rocket1.5-survey-d2p2-t1-double | standard | 714 | 93.28% | 6 | 3.3937 | 6 | 0 | 2.4084 | 0.02281 |
| rocket1.5-survey-d2p2-t1-double | fine | 714 | 95.24% | 0 | 2.6813 | 6 | 0 | 0.7760 | 0.01754 |

## Plans only

The elapsed time and peak RSS apply to preflight. Other numbers are estimates.

| Test | Plan s | MiB | Unknowns | Estimate s | RAM GB | Budget GB | Disk GB |
|:---|---:|---:|---:|---:|---:|---:|---:|
| rocket1.5-survey-d1p2-t1 | 10.19 | 141.9 | 46,006 | 528.4 | 1.547 | 6.846 | 1.302 |
| rocket3-h0.24-d1p2-t4 | 7.12 | 134.3 | 43,318 | 120.1 | 1.538 | 12.259 | 1.155 |
| rocket3-h0.215-d1p2-t4 | 6.83 | 150.3 | 56,170 | 202.5 | 2.026 | 12.311 | 1.936 |
| rocket10-h0.24-d1p2-t4 | 52.05 | 599.4 | 390,238 | 11134.2 | 12.355 | 12.355 | 27.700 |
| rocket10-h0.215-d1p2-t4 | 62.47 | 723.2 | 508,874 | 19367.3 | 19.336 | 11.717 | 27.700 |

## Warnings and refusals

* flat24-survey-d1p1-t1. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat24-survey-d1p1-t1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* flat24-survey-d1p1-t1. Exterior fields fail to cancel inside the body (maximum 0.172 times the incident field). Check mesh resolution, resonances and material interfaces
* rocket1.5-h0.24-d1p2-t1 refused after 3.18 s, 95.0 MiB. Remeshed bevel no longer follows the original ridge. Refine or draw explicit interfaces
* rocket1.5-survey-d1p2-t1. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat24-survey-d1p1-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat24-survey-d1p1-t4. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* flat24-survey-d1p1-t4. Exterior fields fail to cancel inside the body (maximum 0.172 times the incident field). Check mesh resolution, resonances and material interfaces
* flat72-survey-d1p1-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat72-survey-d1p1-t4. Exterior fields fail to cancel inside the body (maximum 0.158 times the incident field). Check mesh resolution, resonances and material interfaces
* flat72-standard-d1p1-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat24-survey-d1p3-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat24-survey-d1p3-t4. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* flat24-survey-d1p3-t4. Exterior fields fail to cancel inside the body (maximum 0.176 times the incident field). Check mesh resolution, resonances and material interfaces
* flat72-survey-d1p3-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat72-survey-d1p3-t4. Exterior fields fail to cancel inside the body (maximum 0.152 times the incident field). Check mesh resolution, resonances and material interfaces
* flat72-standard-d1p3-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat24-survey-d2p1-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat24-survey-d2p1-t4. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* flat24-survey-d2p1-t4. Exterior fields fail to cancel inside the body (maximum 0.175 times the incident field). Check mesh resolution, resonances and material interfaces
* flat72-survey-d2p1-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat72-survey-d2p1-t4. Exterior fields fail to cancel inside the body (maximum 0.153 times the incident field). Check mesh resolution, resonances and material interfaces
* flat72-standard-d2p1-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat24-survey-d2p3-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat24-survey-d2p3-t4. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* flat24-survey-d2p3-t4. Exterior fields fail to cancel inside the body (maximum 0.177 times the incident field). Check mesh resolution, resonances and material interfaces
* flat72-survey-d2p3-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat72-survey-d2p3-t4. Exterior fields fail to cancel inside the body (maximum 0.15 times the incident field). Check mesh resolution, resonances and material interfaces
* flat72-standard-d2p3-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat144-standard-d1p2-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat72-fine-d1p2-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat72-fine-d1p2-t4. Projected current residual exceeds 5e-5. Tighten the rank tolerance
* flat72-fine-d2p2-t4 refused after 30.95 s, 302.2 MiB. Hierarchical solve failed the projected residual check (0.000209). Tighten the rank tolerance or use double precision or dense LU
* rocket1.5-h0.24-d1p2-t4 refused after 1.95 s, 95.2 MiB. Remeshed bevel no longer follows the original ridge. Refine or draw explicit interfaces
* rocket1.5-h0.194-d1p2-t4 refused after 3.67 s, 95.6 MiB. Remeshed bevel no longer follows the original ridge. Refine or draw explicit interfaces
* rocket1.5-h0.16-d1p2-t4 refused after 37.72 s, 343.7 MiB. Hierarchical solve failed the projected residual check (0.000466). Tighten the rank tolerance or use double precision or dense LU
* rocket1.5-survey-d1p2-t4 refused after 114.58 s, 490.5 MiB. Hierarchical solve failed the projected residual check (0.000272). Tighten the rank tolerance or use double precision or dense LU
* rocket1.5-survey-d2p2-t4 refused after 149.63 s, 656.5 MiB. Hierarchical solve failed the projected residual check (0.000689). Tighten the rank tolerance or use double precision or dense LU
* rocket3-h0.24-d1p2-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* rocket3-h0.24-d1p2-t4. Sampled geometry error exceeds 0.08 radians. Refine the mesh
* rocket3-h0.24-d1p2-t4. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket3-h0.215-d1p2-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* rocket3-h0.215-d1p2-t4. Sampled geometry error exceeds 0.08 radians. Refine the mesh
* rocket3-h0.215-d1p2-t4. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket10-h0.24-d1p2-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* rocket10-h0.24-d1p2-t4. Sampled geometry error exceeds 0.08 radians. Refine the mesh
* rocket10-h0.24-d1p2-t4. Scratch cap below 30.04 GB forecast. Compressed blocks may exceed available storage
* rocket10-h0.24-d1p2-t4. The estimated factors exceed RAM. Completed blocks can move to disk. Large ranks or dense fallback can still exceed the working budget
* rocket10-h0.24-d1p2-t4. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket10-h0.215-d1p2-t4. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* rocket10-h0.215-d1p2-t4. Sampled geometry error exceeds 0.08 radians. Refine the mesh
* rocket10-h0.215-d1p2-t4. Scratch cap below 44.89 GB forecast. Compressed blocks may exceed available storage
* rocket10-h0.215-d1p2-t4. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket10-h0.215-d1p2-t4. Estimated 19.34 GB exceeds available budget 11.72 GB
* flat72-fine-d2p2-t1-double. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat72-fine-d2p2-t1-double. An acute material edge opens to 11.3 degrees. Refine near the edge and check against a different mesh or independent solution
* flat72-fine-d2p2-t1-double. Projected current residual exceeds 5e-5. Tighten the rank tolerance
* rocket1.5-h0.16-d1p2-t1-double. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* rocket1.5-h0.16-d1p2-t1-double. An acute material edge opens to 11.7 degrees. Refine near the edge and check against a different mesh or independent solution
* rocket1.5-h0.16-d1p2-t1-double. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket1.5-h0.16-d1p2-t1-double. Exterior fields fail to cancel inside the body (maximum 0.161 times the incident field). Check mesh resolution, resonances and material interfaces
* rocket1.5-survey-d1p2-t1-double. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* rocket1.5-survey-d1p2-t1-double. An acute material edge opens to 11.2 degrees. Refine near the edge and check against a different mesh or independent solution
* rocket1.5-survey-d2p2-t1-double. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* rocket1.5-survey-d2p2-t1-double. An acute material edge opens to 11.2 degrees. Refine near the edge and check against a different mesh or independent solution
* rocket1.5-survey-d2p2-t1-double. Projected current residual exceeds 5e-5. Tighten the rank tolerance

## Reproduce

First regenerate [the beveled reference fields](BEVEL.md) or use their archived CSV. Raw amplitudes and diagnostics in [cap_smoke](cap_smoke.jsonl), [cap_flat](cap_flat.jsonl), [cap_rocket](cap_rocket.jsonl), [cap_plans](cap_plans.jsonl), [cap_double](cap_double.jsonl).

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.cap_trials flat survey 1 1 --sides 24 --ghz 1.7 --options '{"quality":"survey","bevel_ratio":3.0,"threads":1,"algorithm":"symmetric","minimum":144}' || exit
  nice -n 19 python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 1.5 --plan --free 0.24 --options '{"quality":"survey","bevel_ratio":3.0,"threads":1,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":1e-05,"leaf_size":2048}' || exit
  nice -n 19 python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 1.5 --plan --options '{"quality":"survey","bevel_ratio":3.0,"threads":1,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":1e-05,"leaf_size":2048}' || exit
) >results/cap_smoke.jsonl
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.cap_trials flat survey 1 1 --sides 24 --ghz 1.7 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","minimum":144}' || exit
  python -m checks.cap_trials flat survey 1 1 --sides 72 --ghz 1.7 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
  python -m checks.cap_trials flat standard 1 1 --sides 72 --ghz 1.7 --options '{"quality":"standard","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
  python -m checks.cap_trials flat survey 1 3 --sides 24 --ghz 1.7 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","minimum":144}' || exit
  python -m checks.cap_trials flat survey 1 3 --sides 72 --ghz 1.7 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
  python -m checks.cap_trials flat standard 1 3 --sides 72 --ghz 1.7 --options '{"quality":"standard","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
  python -m checks.cap_trials flat survey 2 1 --sides 24 --ghz 1.7 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","minimum":144}' || exit
  python -m checks.cap_trials flat survey 2 1 --sides 72 --ghz 1.7 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
  python -m checks.cap_trials flat standard 2 1 --sides 72 --ghz 1.7 --options '{"quality":"standard","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
  python -m checks.cap_trials flat survey 2 3 --sides 24 --ghz 1.7 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","minimum":144}' || exit
  python -m checks.cap_trials flat survey 2 3 --sides 72 --ghz 1.7 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
  python -m checks.cap_trials flat standard 2 3 --sides 72 --ghz 1.7 --options '{"quality":"standard","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
  python -m checks.cap_trials flat standard 1 2 --sides 144 --ghz 1.7 --options '{"quality":"standard","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
  python -m checks.cap_trials flat fine 1 2 --sides 72 --ghz 1.7 --options '{"quality":"fine","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
  python -m checks.cap_trials flat fine 2 2 --sides 72 --ghz 1.7 --options '{"quality":"fine","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric"}' || exit
) >results/cap_flat.jsonl
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 1.5 --free 0.24 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":1e-05,"leaf_size":2048}' || exit
  python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 1.5 --free 0.194 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":1e-05,"leaf_size":2048}' || exit
  python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 1.5 --free 0.16 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":1e-05,"leaf_size":2048}' || exit
  python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 1.5 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":1e-05,"leaf_size":2048}' || exit
  python -m checks.cap_trials rocket survey 2 2 --sides 72 --ghz 1.5 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":1e-05,"leaf_size":2048}' || exit
) >results/cap_rocket.jsonl
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 3 --plan --stable --free 0.24 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 3 --plan --stable --free 0.215 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 10 --plan --stable --free 0.24 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 10 --plan --stable --free 0.215 --options '{"quality":"survey","bevel_ratio":3.0,"threads":4,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
) >results/cap_plans.jsonl
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.cap_trials flat fine 2 2 --sides 72 --ghz 1.7 --options '{"quality":"fine","bevel_ratio":3.0,"threads":1,"algorithm":"symmetric","precision":"double","rank_tolerance":3e-06,"pack_scratch":false,"angular_interpolation":false}' || exit
  nice -n 19 python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 1.5 --free 0.16 --options '{"quality":"survey","bevel_ratio":3.0,"threads":1,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":false,"rank_tolerance":3e-06,"leaf_size":2048,"precision":"double","angular_interpolation":false}' || exit
  nice -n 19 python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 1.5 --options '{"quality":"survey","bevel_ratio":3.0,"threads":1,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":false,"rank_tolerance":3e-06,"leaf_size":2048,"precision":"double","angular_interpolation":false}' || exit
  nice -n 19 python -m checks.cap_trials rocket survey 2 2 --sides 72 --ghz 1.5 --options '{"quality":"survey","bevel_ratio":3.0,"threads":1,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":false,"rank_tolerance":3e-06,"leaf_size":2048,"precision":"double","angular_interpolation":false}' || exit
) >results/cap_double.jsonl
python -m checks.cap_report --double
~~~
