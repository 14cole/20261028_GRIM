# Isolated points before a symmetry cut

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. GHOST uses one worker and one BLAS thread. Other cases use four of each. Compare GHOST 16 and 32 panels per wavelength, then compare every 3-D field to the finer GHOST result. Control time covers both resolutions. MiB is peak process RSS for each fresh process. No timing is a guarantee on another machine.

Revolve each [piecewise linear profile](../checks/point_cases.py) with 96 sides for the 3-D runs. The reference is circular. Sample VV and HH from 0° to 180° by 1° in a meridian. Cross gives the largest nominal null in meters. A single −40 dB cutoff uses the reference peak of both co-polarizations. [Every field](point_fields.csv) and [all differences over 1 dB](point_misses.csv) retain the weaker returns. ΔF is the maximum complex difference relative to peak.

The first two shapes informed the [choice of grading](TIPS.md). The other cases check those settings on other frequencies, shapes and materials. Auto keeps the public solver defaults. Triangles and graded use identical explicit size and factor choices on flat panels. Graded additionally sets `tip_refine=true`, including the surface fit limit at the tip. The angles are solved directly in these two cases. Tips counts isolated points, including a concave tip if it has the required angular deficit.

| Shape | GHz | Ω | Mode | Tips | Currents | s | MiB | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF | Cross m |
|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cone | 2.4 | PEC | ghost | – | – | 62.34 | 646.4 | 360 | 100.00% | 0 | 0.0482 | 2 | 0 | 0.0843 | 0.001239 | – |
| cone | 2.4 | PEC | auto | – | 17,280 | 13.03 | 327.7 | 360 | 100.00% | 0 | 0.8416 | 2 | 1 | 4.8749 | 0.02266 | 2.03e-05 |
| cone | 2.4 | PEC | triangles | – | 2,952 | 6.64 | 160.0 | 360 | 100.00% | 0 | 0.7801 | 2 | 1 | 10.2824 | 0.02696 | 2.74e-17 |
| cone | 2.4 | PEC | graded | 1 | 3,528 | 7.94 | 178.1 | 360 | 100.00% | 0 | 0.6603 | 2 | 0 | 0.8627 | 0.008145 | 2.87e-17 |
| ogive | 2.4 | PEC | ghost | – | – | 57.79 | 839.3 | 361 | 100.00% | 0 | 0.0758 | 1 | 0 | 0.0803 | 0.0005941 | – |
| ogive | 2.4 | PEC | auto | – | 21,024 | 19.76 | 376.5 | 361 | 99.72% | 0 | 1.1280 | 1 | 0 | 0.0398 | 0.006999 | 2.1e-05 |
| ogive | 2.4 | PEC | triangles | – | 2,832 | 4.16 | 160.7 | 361 | 97.78% | 1 | 3.2145 | 1 | 0 | 0.8771 | 0.01719 | 3.97e-17 |
| ogive | 2.4 | PEC | graded | 1 | 4,032 | 9.80 | 198.6 | 361 | 100.00% | 0 | 0.5526 | 1 | 0 | 0.7342 | 0.006046 | 3.13e-17 |
| short | 1.31 | PEC | ghost | – | – | 44.09 | 361.4 | 362 | 100.00% | 0 | 0.0307 | 0 | 0 | 0.0000 | 0.0008015 | – |
| short | 1.31 | PEC | auto | – | 21,024 | 9.62 | 349.1 | 362 | 100.00% | 0 | 0.1623 | 0 | 0 | 0.0000 | 0.004446 | 3.12e-06 |
| short | 1.31 | PEC | triangles | – | 2,160 | 3.42 | 136.3 | 362 | 100.00% | 0 | 0.4263 | 0 | 0 | 0.0000 | 0.01404 | 1.16e-17 |
| short | 1.31 | PEC | graded | 1 | 3,276 | 7.75 | 174.4 | 362 | 100.00% | 0 | 0.3440 | 0 | 0 | 0.0000 | 0.004318 | 1.09e-17 |
| tall | 3.11 | PEC | ghost | – | – | 39.78 | 934.6 | 361 | 100.00% | 0 | 0.0567 | 1 | 0 | 0.0214 | 0.000972 | – |
| tall | 3.11 | PEC | auto | – | 17,280 | 11.32 | 335.1 | 361 | 99.17% | 0 | 1.4207 | 1 | 0 | 2.1453 | 0.02687 | 3.39e-05 |
| tall | 3.11 | PEC | triangles | – | 4,128 | 8.86 | 198.2 | 361 | 99.45% | 0 | 2.0979 | 1 | 0 | 2.3101 | 0.03224 | 3.91e-17 |
| tall | 3.11 | PEC | graded | 1 | 4,752 | 6.70 | 220.2 | 361 | 99.72% | 0 | 1.4383 | 1 | 0 | 0.0612 | 0.006963 | 3.68e-17 |
| twin | 2.9 | PEC | ghost | – | – | 33.54 | 398.4 | 361 | 100.00% | 0 | 0.0525 | 1 | 0 | 0.0285 | 0.0008862 | – |
| twin | 2.9 | PEC | auto | – | 16,992 | 8.39 | 302.0 | 361 | 100.00% | 0 | 0.5987 | 1 | 0 | 0.3565 | 0.01285 | 8.62e-07 |
| twin | 2.9 | PEC | triangles | – | 2,040 | 4.62 | 127.6 | 361 | 99.45% | 0 | 2.0917 | 1 | 0 | 1.5618 | 0.05156 | 7.11e-18 |
| twin | 2.9 | PEC | graded | 2 | 4,248 | 3.64 | 202.2 | 361 | 100.00% | 0 | 0.5051 | 1 | 0 | 0.9871 | 0.006124 | 5.78e-18 |
| pocket | 2.22 | PEC | ghost | – | – | 20.20 | 527.0 | 359 | 100.00% | 0 | 0.1007 | 3 | 0 | 0.1009 | 0.000864 | – |
| pocket | 2.22 | PEC | auto | – | 14,688 | 6.67 | 284.1 | 359 | 100.00% | 0 | 0.4250 | 3 | 0 | 1.0558 | 0.004256 | 2.84e-05 |
| pocket | 2.22 | PEC | triangles | – | 2,592 | 3.21 | 146.2 | 359 | 100.00% | 0 | 0.8985 | 3 | 0 | 0.8481 | 0.008601 | 1.75e-17 |
| pocket | 2.22 | PEC | graded | 1 | 8,172 | 10.31 | 361.2 | 359 | 100.00% | 0 | 0.8451 | 3 | 0 | 1.0987 | 0.0074 | 8.25e-18 |
| flared | 2.53 | PEC | ghost | – | – | 18.75 | 354.9 | 361 | 100.00% | 0 | 0.0951 | 1 | 0 | 0.4498 | 0.0005595 | – |
| flared | 2.53 | PEC | auto | – | 11,520 | 3.29 | 292.0 | 361 | 100.00% | 0 | 0.4850 | 1 | 0 | 0.5243 | 0.004482 | 4.42e-05 |
| flared | 2.53 | PEC | triangles | – | 2,472 | 3.13 | 142.2 | 361 | 99.72% | 0 | 1.3352 | 1 | 0 | 2.7788 | 0.01212 | 1.86e-17 |
| flared | 2.53 | PEC | graded | 1 | 5,472 | 3.77 | 248.6 | 361 | 99.72% | 0 | 1.7821 | 1 | 0 | 0.5647 | 0.009825 | 1.05e-17 |
| truncated | 2.02 | PEC | ghost | – | – | 16.03 | 371.3 | 362 | 100.00% | 0 | 0.0761 | 0 | 0 | 0.0000 | 0.001645 | – |
| truncated | 2.02 | PEC | auto | – | 14,976 | 5.73 | 287.2 | 362 | 100.00% | 0 | 0.1656 | 0 | 0 | 0.0000 | 0.003174 | 6.73e-06 |
| truncated | 2.02 | PEC | triangles | – | 1,944 | 1.85 | 125.3 | 362 | 100.00% | 0 | 0.7622 | 0 | 0 | 0.0000 | 0.007493 | 1.23e-17 |
| truncated | 2.02 | PEC | graded | 0 | 1,944 | 2.15 | 125.0 | 362 | 100.00% | 0 | 0.7622 | 0 | 0 | 0.0000 | 0.007493 | 1.23e-17 |
| lossy | 2.19 | (85+48j) | ghost | – | – | 28.16 | 265.4 | 362 | 100.00% | 0 | 0.0321 | 0 | 0 | 0.0000 | 0.0006993 | – |
| lossy | 2.19 | (85+48j) | auto | – | 29,952 | 16.27 | 454.5 | 362 | 100.00% | 0 | 0.1787 | 0 | 0 | 0.0000 | 0.003624 | 3.86e-06 |
| lossy | 2.19 | (85+48j) | triangles | – | 3,792 | 5.65 | 165.4 | 362 | 100.00% | 0 | 0.5402 | 0 | 0 | 0.0000 | 0.01411 | 6.76e-18 |
| lossy | 2.19 | (85+48j) | graded | 1 | 5,664 | 5.69 | 213.2 | 362 | 100.00% | 0 | 0.2374 | 0 | 0 | 0.0000 | 0.004951 | 4.48e-18 |
| rim | 1.81 | (12-78j) | ghost | – | – | 81.82 | 1385.7 | 362 | 100.00% | 0 | 0.0029 | 0 | 0 | 0.0000 | 2.705e-05 | – |
| rim | 1.81 | (12-78j) | auto | – | 47,808 | 17.09 | 757.7 | 362 | 100.00% | 0 | 0.0601 | 0 | 0 | 0.0000 | 0.001531 | 2.38e-06 |
| rim | 1.81 | (12-78j) | triangles | – | 22,512 | 33.42 | 1304.5 | 362 | 100.00% | 0 | 0.1258 | 0 | 0 | 0.0000 | 0.001884 | 1.45e-18 |
| rim | 1.81 | (12-78j) | graded | 1 | 25,440 | 57.41 | 1601.2 | 362 | 100.00% | 0 | 0.0851 | 0 | 0 | 0.0000 | 0.001615 | 1.75e-18 |

## Alerts and refusals

* cone, auto — Cross-polar leakage above −80 dB of peak at 7 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* cone, auto — Geometry sensitivity at 1 sample near larger returns. Check VV at az 0, el -12 degrees and inspect fullwave.review --motion
* cone, triangles — Geometry sensitivity at 31 samples near larger returns. Check VV at az 0, el -12 degrees and inspect fullwave.review --motion
* cone, graded — Geometry sensitivity at 16 samples near larger returns. Check VV at az 0, el -12 degrees and inspect fullwave.review --motion
* ogive, triangles — Geometry sensitivity at 33 samples near larger returns. Check HH at az 0, el -8 degrees and inspect fullwave.review --motion
* ogive, graded — Geometry sensitivity at 21 samples near larger returns. Check HH at az 0, el -8 degrees and inspect fullwave.review --motion
* short, triangles — Geometry sensitivity at 17 samples near larger returns. Check VV at az 0, el -15 degrees and inspect fullwave.review --motion
* short, graded — Geometry sensitivity at 8 samples near larger returns. Check VV at az 0, el -15 degrees and inspect fullwave.review --motion
* tall, auto — Cross-polar leakage above −80 dB of peak at 26 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* tall, triangles — Geometry sensitivity at 41 samples near larger returns. Check VV at az 0, el -8 degrees and inspect fullwave.review --motion
* tall, graded — Geometry sensitivity at 27 samples near larger returns. Check VV at az 0, el -8 degrees and inspect fullwave.review --motion
* twin, auto — Geometry sensitivity at 1 sample near larger returns. Check HH at az 0, el 27 degrees and inspect fullwave.review --motion
* twin, triangles — Geometry sensitivity at 51 samples near larger returns. Check VV at az 0, el 24 degrees and inspect fullwave.review --motion
* twin, graded — Geometry sensitivity at 17 samples near larger returns. Check VV at az 0, el 23 degrees and inspect fullwave.review --motion
* pocket, auto — Cross-polar leakage above −80 dB of peak at 49 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* pocket, auto — Geometry sensitivity at 1 sample near larger returns. Check HH at az 0, el 12 degrees and inspect fullwave.review --motion
* pocket, triangles — Geometry sensitivity at 76 samples near larger returns. Check HH at az 0, el 12 degrees and inspect fullwave.review --motion
* pocket, graded — Geometry sensitivity at 17 samples near larger returns. Check HH at az 0, el 12 degrees and inspect fullwave.review --motion
* flared, auto — Cross-polar leakage above −80 dB of peak at 23 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* flared, auto — Geometry sensitivity at 1 sample near larger returns. Check VV at az 0, el -68 degrees and inspect fullwave.review --motion
* flared, triangles — Geometry sensitivity at 72 samples near larger returns. Check VV at az 0, el -68 degrees and inspect fullwave.review --motion
* flared, graded — Geometry sensitivity at 35 samples near larger returns. Check VV at az 0, el -68 degrees and inspect fullwave.review --motion
* truncated, triangles — Geometry sensitivity at 45 samples near larger returns. Check HH at az 0, el -15 degrees and inspect fullwave.review --motion
* truncated, graded — Geometry sensitivity at 45 samples near larger returns. Check HH at az 0, el -15 degrees and inspect fullwave.review --motion
* lossy, triangles — Geometry sensitivity at 20 samples near larger returns. Check VV at az 0, el 33 degrees and inspect fullwave.review --motion
* lossy, graded — Geometry sensitivity at 9 samples near larger returns. Check VV at az 0, el 34 degrees and inspect fullwave.review --motion
* rim, auto — Surface waves may return from the rims. Check a finer mesh
* rim, triangles — Surface waves may return from the rims. Check a finer mesh
* rim, triangles — Geometry sensitivity at 4 samples near larger returns. Check HH at az 0, el -28 degrees and inspect fullwave.review --motion
* rim, graded — Surface waves may return from the rims. Check a finer mesh
* rim, graded — Geometry sensitivity at 4 samples near larger returns. Check HH at az 0, el -28 degrees and inspect fullwave.review --motion

## Repeat in tools/FULL_WAVE

Keep the checkout with GHOST. For archived fields run just the last command without `--collect`.

~~~bash
export OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4
(
for name in cone ogive short tall twin pocket flared truncated lossy rim; do
  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m checks.point_cases "$name" ghost || exit
  for method in auto triangles graded; do
    python -m checks.point_cases "$name" "$method" || exit
  done
done
) >results/point_cases.jsonl
python -m checks.point_report --collect
~~~
