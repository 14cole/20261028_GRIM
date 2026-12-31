# Redundant CAD rings and spurious cross-polar fields

Linux x64 on AMD EPYC 9V74 80-Core Processor, 4 native and BLAS threads, four-core quota. One process per case. Use the same standard targets, material laws and circular GHOST controls as [COMPETE](COMPETE.md). These are full 3-D solves on polygonal wedges with 80 input sides. Azimuth zero is a mirror plane. Take 145 directions through the poles. The angular error refers to the circular control and includes the difference between polygon and circle. The copolar floor is −40 dB relative to the joint reference peak. Keep [all amplitudes](straight_fields.csv) and [every copolar change over 1 dB](straight_misses.csv).

## Overresolved straight edges

Subdivide each original meridian segment uniformly at a specified maximum edge length. Each sample makes another circumferential strip in the input. Raw preserves this sampling. Trial first replaces a path by one straight segment when successive displacements have positive dot product, every interior vertex has degree two away from the axis and both incident labels agree. Keep poles, material changes, corners and junctions. Require local and whole-path deviations at most 256 times double precision machine epsilon times the largest meridian extent. Also require a monotone projection over at least three original strips with at least 1.5 times the needed segment count. The normal wavelength and grading rules then apply.

| Shape | Method | GHz | Input mm | CAD faces | Strips in | Strips out | Chains | Largest deviation m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| fin | raw | 1.7 | 3.8 | 8,480 | 54 | 54 | 0 | 0 |
| fin | trial | 1.7 | 3.8 | 8,480 | 54 | 4 | 2 | 1.251e-18 |
| washer | raw | 1.8 | 5 | 11,360 | 72 | 72 | 0 | 0 |
| washer | trial | 1.8 | 5 | 11,360 | 72 | 7 | 6 | 7.286e-17 |
| skirt | raw | 2.15 | 5 | 10,720 | 68 | 68 | 0 | 0 |
| skirt | trial | 2.15 | 5 | 10,720 | 68 | 39 | 5 | 4.142e-15 |
| channel | raw | 1.63 | 7 | 16,000 | 101 | 101 | 0 | 0 |
| channel | trial | 1.63 | 7 | 16,000 | 101 | 7 | 6 | 1.499e-16 |
| disk-loaded | raw | 1.7 | 3.8 | 8,480 | 54 | 54 | 0 | 0 |
| disk-loaded | trial | 1.7 | 3.8 | 8,480 | 54 | 4 | 2 | 1.251e-18 |

## Cost and leakage

Wall s covers mesh preparation and all field evaluations. MiB is peak process RSS. Rows per mode gives the width of each factor. Count sectors before discarding unexcited modes. Cross is the largest VH or HV in meters, with its fraction of the co-polar GHOST peak. A small linear residual can coexist with symmetry leakage.

| Run | Currents | Sectors | Rows per mode | s | CPU s | MiB | Residual | Cross m | Cross / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fin-line-raw-0.0038 | 25,440 | 80 | 318 | 5.010 | 11.730 | 424.9 | 7.44e-14 | 7.344e-06 | 4.136e-05 |
| fin-line-trial-0.0038 | 15,840 | 80 | 198 | 2.621 | 4.915 | 304.5 | 4.55e-14 | 7.701e-06 | 4.337e-05 |
| washer-line-raw-0.005 | 17,040 | 80 | 213 | 2.647 | 5.317 | 313.2 | 3.01e-14 | 1.033e-05 | 4.882e-05 |
| washer-line-trial-0.005 | 11,520 | 80 | 144 | 1.863 | 3.499 | 240.8 | 1.92e-14 | 1.055e-05 | 4.986e-05 |
| skirt-line-raw-0.005 | 16,080 | 80 | 201 | 2.246 | 4.901 | 304.8 | 4.58e-14 | 1.877e-05 | 0.0001099 |
| skirt-line-trial-0.005 | 14,160 | 80 | 177 | 2.326 | 4.816 | 287.9 | 3.84e-14 | 1.896e-05 | 0.000111 |
| channel-line-raw-0.007 | 24,000 | 80 | 300 | 4.243 | 9.467 | 398.7 | 1.97e-14 | 1.343e-05 | 0.0001134 |
| channel-line-trial-0.007 | 14,400 | 80 | 180 | 2.474 | 4.802 | 286.7 | 1.16e-14 | 1.59e-05 | 0.0001342 |
| disk-loaded-line-raw-0.0038 | 50,880 | 80 | 636 | 6.897 | 19.540 | 1020.1 | 4.54e-15 | 1.705e-05 | 0.0001702 |
| disk-loaded-line-trial-0.0038 | 31,680 | 80 | 396 | 5.881 | 13.018 | 525.0 | 5.03e-15 | 1.36e-05 | 0.0001357 |

## Accuracy against GHOST

| Run | Through floor | Within 1 dB | >3 | Worst dB | Weak >3 | Weak dB | ΔF / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|
| fin-line-raw-0.0038 | 267 | 100.00% | 0 | 0.6074 | 0 | 2.133 | 0.001941 |
| fin-line-trial-0.0038 | 267 | 100.00% | 0 | 0.6156 | 0 | 2.212 | 0.002022 |
| washer-line-raw-0.005 | 290 | 100.00% | 0 | 0.1146 | 0 | 0 | 0.002317 |
| washer-line-trial-0.005 | 290 | 100.00% | 0 | 0.1235 | 0 | 0 | 0.002371 |
| skirt-line-raw-0.005 | 290 | 100.00% | 0 | 0.4555 | 0 | 0 | 0.003888 |
| skirt-line-trial-0.005 | 290 | 100.00% | 0 | 0.4564 | 0 | 0 | 0.003908 |
| channel-line-raw-0.007 | 290 | 100.00% | 0 | 0.1711 | 0 | 0 | 0.01939 |
| channel-line-trial-0.007 | 290 | 100.00% | 0 | 0.2088 | 0 | 0 | 0.02161 |
| disk-loaded-line-raw-0.0038 | 290 | 100.00% | 0 | 0.1414 | 0 | 0 | 0.001128 |
| disk-loaded-line-trial-0.0038 | 290 | 100.00% | 0 | 0.1665 | 0 | 0 | 0.001196 |

## Alerts and refusals

No alerts recorded.

## Reproduce

Use Bash from tools/FULL_WAVE. Restore the GHOST controls from the stored complex fields. For the independent calculations see [COMPETE](COMPETE.md). To rebuild the comparison using stored fields only, run the final command without `--collect`.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.restore_rings
(
  python -m checks.straight fin 0.0038 raw || exit
  python -m checks.straight fin 0.0038 trial || exit
  python -m checks.straight washer 0.005 raw || exit
  python -m checks.straight washer 0.005 trial || exit
  python -m checks.straight skirt 0.005 raw || exit
  python -m checks.straight skirt 0.005 trial || exit
  python -m checks.straight channel 0.007 raw || exit
  python -m checks.straight channel 0.007 trial || exit
  python -m checks.straight disk-loaded 0.0038 raw || exit
  python -m checks.straight disk-loaded 0.0038 trial || exit
) >results/straight.jsonl
python -m checks.ring_geometry_report --collect results/straight.jsonl
~~~
