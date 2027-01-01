# Current solver on the 100 inch finned body

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS workers. Fresh process per sweep. Short lower-priority, single-threaded tests shared the host during part of the default runs. Wall time covers the solve and scoring, including remeshing, assembly, factorization and every field on a 360-azimuth cut at zero elevation. Peak memory is resident MiB. Each solver receives the same GRIM assembly example. Use the external default from [MATCHED](MATCHED.md) without changing its code. The [archived amplitudes](current_fields.csv) for the revised solver use a stable edge priority on equal keys. This can change the mesh from the historical Linux measurements. [Every change over 1 dB](current_misses.csv) includes weak samples.

**Absolute physical error is unknown.** The original finer controls are taken from [MATCHED](MATCHED.md). Tight is a new control with the current mesh generator. Both are computed by FULL_WAVE and can share bias. Weak and main refer to the reference VV and HH magnitudes below and through −40 dB relative to the joint peak at one frequency. ΔF is the largest complex discrepancy divided by that peak. Cross is the largest absolute cross-polar field at a symmetry null, in meters.

Default uses the public settings. Lean uses a slightly coarser bulk target with rim grading. Coarse uses survey sizing. Tight applies higher quadrature, a shorter edge and explicit fin refinement. See [the full options](../checks/current.py). Show the external-default time ratio only when the indicated solver is at least as accurate on all six criteria in MATCHED, including phase-sensitive error. The last table separately uses the scaled comparison runs where available.

## Against original

| GHz | Run | Method | Currents | s | MiB | Ratio | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF / peak | Cross m |
|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | External | external | 11,343 | 42.25 | 1333.8 | – | 716 | 92.18% | 9 | 12.2510 | 4 | 0 | 2.9503 | 0.01489 | 0.0003161 |
| 1.5 | default | dense | 14,544 | 10.31 | 678.9 | 4.10× | 716 | 99.44% | 0 | 1.2215 | 4 | 0 | 1.1053 | 0.004485 | 4.053e-16 |
| 1.5 | lean | axial | 10,440 | 8.12 | 300.4 | – | 716 | 98.32% | 0 | 2.0356 | 4 | 2 | 4.1113 | 0.006962 | 3.425e-16 |
| 1.5 | coarse | axial | 6,612 | 3.80 | 263.4 | – | 716 | 89.39% | 8 | 6.5064 | 4 | 2 | 3.9632 | 0.0202 | 5.306e-16 |
| 3 | External | external | 24,156 | 265.92 | 5162.1 | – | 648 | 79.48% | 6 | 4.0364 | 72 | 26 | 13.3121 | 0.01095 | 0.0005836 |
| 3 | default | axial | 44,748 | 56.66 | 1713.3 | 4.69× | 648 | 99.38% | 0 | 1.2834 | 72 | 2 | 3.3203 | 0.00293 | 7.981e-16 |
| 3 | lean | axial | 35,892 | 36.19 | 1304.6 | 7.35× | 648 | 99.69% | 0 | 1.3078 | 72 | 2 | 4.9817 | 0.003951 | 7.437e-16 |
| 3 | coarse | axial | 24,744 | 18.56 | 870.1 | – | 648 | 86.73% | 4 | 3.9840 | 72 | 22 | 14.4447 | 0.007503 | 7.157e-16 |
| 4 | External | external | 35,343 | 761.04 | 10476.9 | – | 512 | 89.84% | 4 | 4.1043 | 208 | 43 | 13.2320 | 0.007741 | 0.0008894 |
| 4 | default | axial | 78,852 | 113.65 | 3245.5 | 6.70× | 512 | 100.00% | 0 | 0.7673 | 208 | 4 | 3.4091 | 0.001435 | 9.911e-16 |
| 4 | lean | axial | 57,912 | 66.02 | 2477.4 | 11.53× | 512 | 99.22% | 0 | 2.7307 | 208 | 4 | 4.7729 | 0.003046 | 1.134e-15 |
| 4 | coarse | axial | 37,488 | 32.51 | 1432.3 | 23.41× | 512 | 94.92% | 0 | 2.1937 | 208 | 36 | 5.9154 | 0.005289 | 1.321e-15 |

## Resource estimates and diagnostics

Compare memory estimates in decimal GB with process RSS above. Disk is peak scratch in decimal GB, including factors where applicable. The projected residual and sampled interior cancellation are diagnostics. Neither bounds the error at a weak look.

| GHz | Label | Estimate s | Estimate GB | Scratch GB | Max interior | Residual | Warnings |
|---:|:---|---:|---:|---:|---:|---:|:---|
| 1.5 | default | 9.8 | 1.00 | 0.000 | 0.02607 | 4.112e-12 | – |
| 3 | default | 62.7 | 3.42 | 0.000 | 0.1086 | 5.042e-06 | – |
| 4 | default | 166.4 | 6.65 | 0.000 | 0.2388 | 6.338e-06 | Exterior fields fail to cancel inside the body (maximum 0.239 times the incident field). Check mesh resolution, resonances and material interfaces |
| 1.5 | lean | 7.4 | 0.61 | 0.000 | 0.05195 | 3.423e-06 | – |
| 3 | lean | 43.8 | 2.66 | 0.000 | 0.04464 | 5.108e-06 | – |
| 4 | lean | 96.2 | 4.61 | 0.000 | 0.2294 | 6.762e-06 | Exterior fields fail to cancel inside the body (maximum 0.229 times the incident field). Check mesh resolution, resonances and material interfaces |
| 1.5 | coarse | 4.2 | 0.51 | 0.000 | 0.06069 | 2.281e-06 | Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh |
| 3 | coarse | 37.4 | 1.72 | 0.000 | 0.2049 | 4.618e-06 | Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh / Exterior fields fail to cancel inside the body (maximum 0.205 times the incident field). Check mesh resolution, resonances and material interfaces |
| 4 | coarse | 81.3 | 2.79 | 0.000 | 0.1455 | 5.209e-06 | Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh |

## Common accuracy criteria

Band requires all samples through the floor within 3 dB and at least 99% within 1 dB. All adds a 3 dB limit below the floor. The 3 dB only row requires this limit at every look with no 1 dB threshold. Fast external requires matching or beating the six errors for the fastest comparison code run even when its errors are large. Exclude the tight control from the speed search. Ratios divide external by FULL_WAVE. A dash means there was no qualifying run.

Include the additional external resolution settings in [EQUAL](EQUAL.md) when searching for the fastest case on this CPU.

| GHz | Control | Test | External | FULL_WAVE | Time ratio | RAM ratio |
|---:|:---|:---|:---|:---|---:|---:|
| 1.5 | original | Band | – | default (10.31 s, 678.9 MiB) | – | – |
| 1.5 | original | All | – | default (10.31 s, 678.9 MiB) | – | – |
| 1.5 | original | 3 dB only | ×0.65 (346.68 s, 6157.3 MiB) | default (10.31 s, 678.9 MiB) | 33.64× | 9.07× |
| 1.5 | original | Fast external | ×1.3 (15.41 s, 686.5 MiB) | coarse (3.80 s, 263.4 MiB) | 4.05× | 2.61× |
| 3 | original | Band | – | lean (36.19 s, 1304.6 MiB) | – | – |
| 3 | original | All | – | – | – | – |
| 3 | original | 3 dB only | – | – | – | – |
| 3 | original | Fast external | ×1.4 (52.64 s, 1601.0 MiB) | coarse (18.56 s, 870.1 MiB) | 2.84× | 1.84× |
| 4 | original | Band | – | lean (66.02 s, 2477.4 MiB) | – | – |
| 4 | original | All | – | – | – | – |
| 4 | original | 3 dB only | – | – | – | – |
| 4 | original | Fast external | ×1.3 (356.53 s, 6025.9 MiB) | coarse (32.51 s, 1432.3 MiB) | 10.97× | 4.21× |

## Match every measured baseline setting

External without a multiplier uses the original edge target. Scale factors multiply its target length. Show the co-polar percentage within 1 dB through the floor and both worst changes in dB for each external setting. For each one search for the fastest FULL_WAVE run at least as accurate on **all six** metrics. Even this stronger comparison depends on the chosen control.

| GHz | Control | External | Within 1 dB | Worst dB | Weak dB | FULL_WAVE | Time ratio | RAM ratio |
|---:|:---|:---|---:|---:|---:|:---|---:|---:|
| 1.5 | original | ×1.3 (15.41 s, 686.5 MiB) | 82.96% | 14.6651 | 8.3919 | coarse (3.80 s, 263.4 MiB) | 4.05× | 2.61× |
| 1.5 | original | External (42.25 s, 1333.8 MiB) | 92.18% | 12.2510 | 2.9503 | default (10.31 s, 678.9 MiB) | 4.10× | 1.96× |
| 1.5 | original | ×0.8 (88.86 s, 2312.3 MiB) | 96.65% | 5.1064 | 3.4832 | default (10.31 s, 678.9 MiB) | 8.62× | 3.41× |
| 1.5 | original | ×0.65 (346.68 s, 6157.3 MiB) | 98.88% | 2.4719 | 1.9968 | default (10.31 s, 678.9 MiB) | 33.64× | 9.07× |
| 1.5 | original | ×0.55 (558.78 s, 8639.5 MiB) | 98.46% | 2.0207 | 2.0665 | default (10.31 s, 678.9 MiB) | 54.21× | 12.73× |
| 3 | original | ×1.4 (52.64 s, 1601.0 MiB) | 54.78% | 8.9979 | 22.4937 | coarse (18.56 s, 870.1 MiB) | 2.84× | 1.84× |
| 3 | original | External (265.92 s, 5162.1 MiB) | 79.48% | 4.0364 | 13.3121 | lean (36.19 s, 1304.6 MiB) | 7.35× | 3.96× |
| 3 | original | ×0.87 (483.96 s, 7630.3 MiB) | 85.80% | 5.1884 | 12.7298 | lean (36.19 s, 1304.6 MiB) | 13.37× | 5.85× |
| 3 | original | ×0.78 (704.61 s, 9476.0 MiB) | 89.66% | 2.9556 | 18.5925 | lean (36.19 s, 1304.6 MiB) | 19.47× | 7.26× |
| 4 | original | ×1.3 (356.53 s, 6025.9 MiB) | 75.59% | 8.3587 | 15.1409 | coarse (32.51 s, 1432.3 MiB) | 10.97× | 4.21× |
| 4 | original | External (761.04 s, 10476.9 MiB) | 89.84% | 4.1043 | 13.2320 | coarse (32.51 s, 1432.3 MiB) | 23.41× | 7.31× |

## Reproduce in tools/FULL_WAVE

Use the controls from MATCHED and the external trials where applicable. The plan file includes additional verification estimates. Rebuild from the committed records alone by omitting `--collect` in the last command.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
for tag in default lean tight checked; do python -m checks.current "$tag" --plan || exit; done >results/current_plans.jsonl
(
  python -m checks.current default --ghz 1.5 --options '{"threads":4}' || exit
  python -m checks.current default --ghz 3 --options '{"threads":4}' || exit
  python -m checks.current default --ghz 4 --options '{"threads":4}' || exit
  python -m checks.current lean --ghz 1.5 --options '{"algorithm":"axial","spacing":0.183,"grading":0.69,"fin_refine":true,"threads":4}' || exit
  python -m checks.current lean --ghz 3 --options '{"algorithm":"axial","spacing":0.183,"grading":0.69,"fin_refine":true,"threads":4}' || exit
  python -m checks.current lean --ghz 4 --options '{"algorithm":"axial","spacing":0.183,"grading":0.69,"fin_refine":true,"threads":4}' || exit
  python -m checks.current coarse --ghz 1.5 --options '{"algorithm":"axial","quality":"survey","threads":4}' || exit
  python -m checks.current coarse --ghz 3 --options '{"algorithm":"axial","quality":"survey","threads":4}' || exit
  python -m checks.current coarse --ghz 4 --options '{"algorithm":"axial","quality":"survey","threads":4}' || exit
) >results/current_runs.jsonl
python -m checks.current_report --collect results/current_runs.jsonl --external results/equal.jsonl
~~~
