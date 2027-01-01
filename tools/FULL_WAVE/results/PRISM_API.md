# Public prism option on physical spherical layers

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. Each call ran in a fresh process on one low-priority worker during a larger coating job. Use these timings as observations under contention. They include remeshing and setup through production of the four complex channels. Peak process MiB includes the input and the exact comparison.

Use a sphere with a 100 mm PEC core. Start with the same level-three faceted core in all runs. Enter the materials below as a uniform automatic stack. List the outside radius of each material region in meters. The control is the [layered sphere series](../orchestration/reviews/UPD-264/exact.py) on the ideal smooth sphere.

| Name | GHz | Radius m | εᵣ | μᵣ |
|:---|---:|---:|---:|---:|
| dip | 0.75 | 0.11 | 2.8-0.04j | 1.1 |
| thin | 1.5 | 0.102 | 2.72-0.08j | 1.15-0.02j |
| strong | 1.1 | 0.109 | 5.6-0.04j | 1.5-0.02j |
| double | 0.9 | 0.104 | 2.72-0.08j | 1.15-0.02j |
| double | 0.9 | 0.107 | 1.95-0.09j | 1 |

All calls use survey settings. Surface denotes coupled surface equations. Integers give the number of prism intervals per material. Evaluate 87 directions in each run. Both co-polar channels have the same nonzero exact amplitude, so all are above the scoring floor. Report cross-polar leakage in meters because both exact cross channels vanish. Depth is the maximum absolute complex reflection discrepancy in the [flat-stack test](PLANE.md). The complex column gives the largest co-polar field discrepancy divided by the magnitude of the exact field. The last column counts solver alerts.

| Case | Model | DOF | s | MiB | Residual | Depth | Worst dB | Within 1 dB | Complex | Cross m | Alerts |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dip | Surface | 1,584 | 3.204 | 83.2 | 6.22e-15 | – | 0.5922 | 100.00% | 0.0863 | 0.0001057 | 0 |
| dip | 1 | 1,234 | 0.988 | 75.9 | 6.68e-15 | 6.05e-05 | 0.7188 | 100.00% | 0.1033 | 9.751e-05 | 0 |
| dip | 2 | 1,940 | 1.844 | 85.9 | 9.69e-15 | 1.8e-05 | 0.7288 | 100.00% | 0.1044 | 9.721e-05 | 0 |
| thin | Surface | 2,952 | 6.460 | 111.4 | 5.15e-15 | – | 0.179 | 100.00% | 0.02757 | 8.628e-05 | 0 |
| thin | 1 | 2,298 | 2.421 | 93.2 | 1.2e-14 | 1.33e-06 | 0.2545 | 100.00% | 0.03567 | 0.0001053 | 0 |
| thin | 2 | 3,612 | 2.322 | 127.7 | 2.09e-14 | 3.94e-07 | 0.2545 | 100.00% | 0.03568 | 0.0001053 | 0 |
| strong | Surface | 4,896 | 5.937 | 177.8 | 2.87e-14 | – | 0.07006 | 100.00% | 0.01124 | 0.0001372 | 0 |
| strong | 1 | 3,810 | 4.081 | 134.5 | 1.33e-14 | 0.00264 | 0.07507 | 100.00% | 0.02697 | 0.0001459 | 0 |
| strong | 2 | 5,988 | 4.262 | 225.4 | 1.85e-14 | 0.000791 | 0.07864 | 100.00% | 0.02643 | 0.000145 | 0 |
| double | Surface | 1,980 | 6.920 | 95.7 | 5.75e-15 | – | 0.3283 | 100.00% | 0.04121 | 0.0002654 | 0 |
| double | 1 | 1,456 | 1.764 | 79.3 | 1.28e-14 | 3.88e-06 | 0.5192 | 100.00% | 0.06279 | 0.0003411 | 0 |
| double | 2 | 2,516 | 2.458 | 100.5 | 2e-14 | 1.08e-06 | 0.52 | 100.00% | 0.06287 | 0.000341 | 0 |

The default surface equations gave the smaller worst magnitude error and the smaller complex discrepancy on all four shapes. Doubling the intervals through each material did little for these cases. Look at the angular mesh and the underlying shape as well. These are checks of the complete solver with independent physical controls. The surface and prism options can produce different discretizations.

## Repeat in tools/FULL_WAVE

[Individual complex fields, controls, warnings and timing](prism_public.jsonl).

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
for name in thin dip strong double; do
  for n in 1 2 0; do
    nice -n 19 python -m checks.prism_public "$name" "$n" || exit
  done
done
) >results/prism_public.jsonl
python -m checks.prism_public_report
python -m unittest checks.test_prism_api
~~~
