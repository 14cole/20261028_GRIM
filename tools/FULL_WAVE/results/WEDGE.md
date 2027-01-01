# Resolving the coating near a buried ridge

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS workers. A fresh process per case with low-priority one-thread validation runs on the same host. Wall time from the 3-D solve through scoring and saving fields, process peak RSS in MiB.

Use the explicitly drawn two-interface [coated bicone](BEVEL.md) at 1.7 GHz. Keep the piecewise planar surfaces, mirror-plane subdivision and ordinary two-current transmission law. Supply 72 or 144 input sides. The plain variant uses ordinary ring meshing. Project adds a break where a vertex on a second material boundary is less than 0.85 target spacings from the middle of the strip, at least a quarter spacing from either end. Flanks tries two more rings at the distance to that vertex on either side, clamped to 0.12–0.5 spacing. Both skip new rings when closer than 0.1 spacing to a preserved ring. This [experimental mesher](../checks/wedge.py) runs inside the normal solve. In a label, g gives the optional grading and q the optional near tolerance. None selects the ordinary profile.

| Run | Added breaks | Currents | Wall s | MiB | Residual | Interior maximum | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|
| point-plain-72-standard-gNone-qNone | 0 | 30,024 | 14.805 | 547.9 | 4.195e-14 | 0.004258 | 3.92e-16 |
| point-plain-144-standard-gNone-qNone | 0 | 60,048 | 30.309 | 809.6 | 6.299e-14 | 0.005467 | 5.54e-16 |
| point-plain-144-standard-g0.24-qNone | 0 | 75,600 | 41.771 | 1128.7 | 6.107e-14 | 0.01524 | 5.67e-16 |
| point-plain-144-fine-gNone-qNone | 0 | 80,784 | 100.216 | 1255.0 | 8.645e-14 | 0.1777 | 6.9e-16 |
| flat-plain-144-standard-gNone-qNone | 0 | 58,320 | 34.420 | 772.2 | 3.307e-14 | 0.002806 | 7.96e-16 |
| point-project-72-standard-gNone-qNone | 2 | 31,752 | 23.965 | 588.7 | 2.174e-14 | 0.003191 | 3.17e-16 |
| point-project-144-standard-gNone-qNone | 2 | 63,504 | 35.157 | 876.3 | 9.664e-14 | 0.002112 | 6.95e-16 |
| point-project-144-standard-g0.24-qNone | 2 | 89,424 | 49.104 | 1468.3 | 1.622e-12 | 0.002865 | 5.5e-16 |
| point-project-144-fine-gNone-qNone | 2 | 91,152 | 112.091 | 1515.7 | 2.239e-12 | 0.006559 | 6.25e-16 |
| flat-project-144-standard-gNone-qNone | 0 | 58,320 | 31.300 | 773.2 | 3.307e-14 | 0.002806 | 7.96e-16 |
| point-flanks-72-standard-gNone-qNone | 6 | 33,480 | 29.046 | 630.5 | 2.434e-14 | 0.009265 | 5.02e-16 |
| point-flanks-144-standard-gNone-qNone | 6 | 66,960 | 40.489 | 945.8 | 1.214e-13 | 0.006746 | 6.78e-16 |
| point-flanks-144-standard-g0.24-qNone | 6 | 92,880 | 49.782 | 1562.1 | 4.514e-13 | 0.001969 | 1.34e-15 |
| point-flanks-144-fine-gNone-qNone | 6 | 91,152 | 97.554 | 1513.6 | 5.753e-13 | 0.005011 | 4.96e-16 |
| flat-flanks-144-standard-gNone-qNone | 0 | 58,320 | 31.169 | 772.8 | 3.307e-14 | 0.002806 | 7.96e-16 |
| point-plain-72-standard-gNone-q0.001 | 0 | 30,024 | 44.856 | 548.2 | 3.815e-14 | 0.004322 | 4.2e-16 |
| point-project-72-standard-gNone-q0.001 | 2 | 31,752 | 67.224 | 587.3 | 2.235e-14 | 0.003207 | 3.34e-16 |

## Every look

Polar angles from 0° through 180° in 1° steps. Compare each VV and HH sample with the finer meridian reference. The floor is −40 dB relative to the joint reference peak. ΔF is the largest complex error divided by peak. Cross gives the largest nominally zero amplitude. Inspect the [full fields](wedge_fields.csv) and [each difference above 1 dB](wedge_misses.csv).

| Test | Reference | Through | Within 1 dB | >3 | Worst dB | Angle and channel | Weak >3 | Weak dB | ΔF / peak |
|:---|:---|---:|---:|---:|---:|:---|---:|---:|---:|
| point-plain-72-standard-gNone-qNone | point-G64 | 333 | 100.00% | 0 | 0.67968 | 55° HH | 2 | 5.2723 | 0.006754 |
| point-plain-144-standard-gNone-qNone | point-G64 | 333 | 95.20% | 4 | 4.519 | 55° HH | 2 | 23.263 | 0.01217 |
| point-plain-144-standard-g0.24-qNone | point-G64 | 333 | 98.80% | 0 | 1.3781 | 55° HH | 2 | 13.773 | 0.004147 |
| point-plain-144-fine-gNone-qNone | point-G64 | 333 | 98.80% | 0 | 1.6008 | 55° HH | 2 | 14.655 | 0.004791 |
| flat-plain-144-standard-gNone-qNone | flat-G64 | 337 | 100.00% | 0 | 0.35908 | 62° HH | 0 | 0.24798 | 0.005272 |
| point-project-72-standard-gNone-qNone | point-G64 | 333 | 98.20% | 0 | 2.5617 | 123° HH | 2 | 18.153 | 0.00608 |
| point-project-144-standard-gNone-qNone | point-G64 | 333 | 100.00% | 0 | 0.20054 | 27° VV | 0 | 1.6941 | 0.00548 |
| point-project-144-standard-g0.24-qNone | point-G64 | 333 | 100.00% | 0 | 0.84653 | 123° HH | 2 | 9.0687 | 0.002127 |
| point-project-144-fine-gNone-qNone | point-G64 | 333 | 100.00% | 0 | 0.91734 | 123° HH | 2 | 9.8245 | 0.003349 |
| flat-project-144-standard-gNone-qNone | flat-G64 | 337 | 100.00% | 0 | 0.35908 | 62° HH | 0 | 0.24798 | 0.005272 |
| point-flanks-72-standard-gNone-qNone | point-G64 | 333 | 97.60% | 2 | 3.0049 | 123° HH | 2 | 19.356 | 0.00625 |
| point-flanks-144-standard-gNone-qNone | point-G64 | 333 | 100.00% | 0 | 0.77907 | 123° HH | 2 | 8.595 | 0.005677 |
| point-flanks-144-standard-g0.24-qNone | point-G64 | 333 | 100.00% | 0 | 0.86356 | 123° HH | 2 | 9.2254 | 0.002129 |
| point-flanks-144-fine-gNone-qNone | point-G64 | 333 | 99.40% | 0 | 1.0296 | 123° HH | 2 | 10.722 | 0.003396 |
| flat-flanks-144-standard-gNone-qNone | flat-G64 | 337 | 100.00% | 0 | 0.35908 | 62° HH | 0 | 0.24798 | 0.005272 |
| point-plain-72-standard-gNone-q0.001 | point-G64 | 333 | 100.00% | 0 | 0.67157 | 55° HH | 2 | 5.1638 | 0.006728 |
| point-project-72-standard-gNone-q0.001 | point-G64 | 333 | 98.20% | 0 | 2.5625 | 123° HH | 2 | 18.155 | 0.00608 |

## Alerts and refusals

* point-plain-144-fine-gNone-qNone. Exterior fields fail to cancel inside the body (maximum 0.178 times the incident field). Check mesh resolution, resonances and material interfaces

## Repeat

In the GRIM checkout, omit `--collect` to rescore the saved fields.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.wedge point plain --sides 72 --threads 4 --quality standard || exit
  python -m checks.wedge point plain --sides 144 --threads 4 --quality standard || exit
  python -m checks.wedge point plain --sides 144 --threads 4 --quality standard --grading 0.24 || exit
  python -m checks.wedge point plain --sides 144 --threads 4 --quality fine || exit
  python -m checks.wedge flat plain --sides 144 --threads 4 --quality standard || exit
  python -m checks.wedge point project --sides 72 --threads 4 --quality standard || exit
  python -m checks.wedge point project --sides 144 --threads 4 --quality standard || exit
  python -m checks.wedge point project --sides 144 --threads 4 --quality standard --grading 0.24 || exit
  python -m checks.wedge point project --sides 144 --threads 4 --quality fine || exit
  python -m checks.wedge flat project --sides 144 --threads 4 --quality standard || exit
  python -m checks.wedge point flanks --sides 72 --threads 4 --quality standard || exit
  python -m checks.wedge point flanks --sides 144 --threads 4 --quality standard || exit
  python -m checks.wedge point flanks --sides 144 --threads 4 --quality standard --grading 0.24 || exit
  python -m checks.wedge point flanks --sides 144 --threads 4 --quality fine || exit
  python -m checks.wedge flat flanks --sides 144 --threads 4 --quality standard || exit
  python -m checks.wedge point plain --sides 72 --threads 4 --quality standard --near 0.001 || exit
  python -m checks.wedge point project --sides 72 --threads 4 --quality standard --near 0.001 || exit
) >results/wedge.jsonl
python -m checks.wedge_report --collect
~~~
