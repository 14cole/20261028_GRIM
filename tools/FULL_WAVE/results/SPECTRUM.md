# Many frequencies and directions in one call

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota with four native and BLAS threads. Each call starts in a separate process and uses dense factors. Elapsed and CPU seconds cover the solve including mesh preparation. Process peak RSS includes scoring against the saved direct fields. Measurements on this shared host fluctuate. The examples measure interpolation on relatively small metal bodies. A faster field calculation need not save much time when matrix assembly dominates.

Use a full azimuth circle and the four complex channels. Shuffle the input frequencies to test order restoration. The asymmetric shape has a displaced vertex, a rigid rotation and a translation. Varying uses that shape at higher frequencies. The bistatic test has a fixed transmitter. See [the construction](../checks/surface_angles.py). Pole and wide sweep the same 0.1 m radius sphere through the vicinity of the [spurious electric-equation pole](PROBES.md). Use a magnetic share of 0.03 for the combined equation. Numerical suffixes after the sphere band names give the requested minimum mesh resolution. Runs at 110 use survey settings. Runs at 700 and above use standard settings. The nonspherical examples use survey and 110. These intentionally small meshes exercise interpolation and fallback. These runs predate the warning for a custom target coarser than survey. See [the two worst disagreements](BAND_DETAIL.md) for the effect on actual fields.

## Methods

* Direct solves every frequency and direction up to symmetry, using a common mesh sized at the highest frequency of each eligible band.
* Angular and frequency each enable one checked reduction on that same mesh.
* Joint is the trial with both reductions and the ordinary angular thresholds. Joint-api uses the public path with extra angular checks.
* Native uses separate frequency sizing and angular checks. Separate uses separate sizing and frequency checks. Their changes may include a different current discretization.

## Resource use and accuracy

The directions column counts independent grid points passed to the field evaluator across directly solved frequencies. Meshes counts actual builds. Check the speed ratio against the direct row, including the extra work of any fallback. ΔF is the largest complex change normalized by that frequency’s peak. Worst and weak compare magnitudes through and below the −40 dB control floor. Split numerical zeros below 10⁻¹² of the control peak into their own leakage statistic. Direct rows are controls and have no physical error estimate except on the sphere.

| Shape | Method | GHz | Grid | Solved | Meshes | Currents | Directions | Wall s | CPU s | MiB | Ratio | ΔF | Worst dB | Weak worst dB | Leak m |
|:---|:---|:---|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| asymmetric | direct | 0.46–0.52 | 720 × 48 | 48 | 1 | 168 | 34,560 | 22.030 | 78.410 | 100.4 | 1.00× | 0 | 0 | 0 | 0 |
| asymmetric | angular | 0.46–0.52 | 720 × 48 | 48 | 1 | 168 | 3,120 | 17.396 | 62.645 | 82.0 | 1.27× | 2.43e-15 | 5.5738e-13 | 0 | 0 |
| asymmetric | frequency | 0.46–0.52 | 720 × 48 | 19 | 1 | 168 | 13,680 | 6.707 | 24.260 | 100.5 | 3.28× | 4.1e-12 | 4.897e-10 | 0 | 0 |
| asymmetric | joint | 0.46–0.52 | 720 × 48 | 19 | 1 | 168 | 1,235 | 4.051 | 14.882 | 82.3 | 5.44× | 4.1e-12 | 4.8968e-10 | 0 | 0 |
| asymmetric | separate | 0.46–0.52 | 720 × 48 | 19 | 1 | 168 | 13,680 | 4.753 | 17.567 | 100.4 | 4.63× | 4.1e-12 | 4.897e-10 | 0 | 0 |
| asymmetric | native | 0.46–0.52 | 720 × 48 | 48 | 1 | 168 | 3,120 | 10.468 | 39.385 | 82.2 | 2.10× | 2.43e-15 | 5.5738e-13 | 0 | 0 |
| bistatic | direct | 0.56–0.62 | 1,440 × 49 | 49 | 1 | 192 | 70,560 | 8.250 | 32.074 | 88.3 | 1.00× | 0 | 0 | 0 | 0 |
| bistatic | joint | 0.56–0.62 | 1,440 × 49 | 19 | 1 | 192 | 1,099 | 1.816 | 4.761 | 94.5 | 4.54× | 1.36e-11 | 6.1375e-09 | 8.4257e-08 | 0 |
| bistatic | frequency | 0.56–0.62 | 1,440 × 49 | 19 | 1 | 192 | 27,360 | 3.840 | 14.595 | 92.6 | 2.15× | 1.36e-11 | 6.1375e-09 | 8.4256e-08 | 0 |
| bistatic | angular | 0.56–0.62 | 1,440 × 49 | 49 | 1 | 192 | 2,817 | 3.506 | 9.181 | 92.4 | 2.35× | 1.34e-15 | 3.2209e-13 | 1.8322e-12 | 0 |
| varying | direct | 0.87–0.93 | 1,080 × 48 | 48 | 1 | 219 | 51,840 | 27.913 | 99.416 | 126.7 | 1.00× | 0 | 0 | 0 | 0 |
| varying | angular | 0.87–0.93 | 1,080 × 48 | 48 | 1 | 219 | 3,504 | 14.478 | 53.308 | 88.3 | 1.93× | 4.98e-15 | 8.9875e-13 | 4.001e-12 | 0 |
| varying | frequency | 0.87–0.93 | 1,080 × 48 | 19 | 1 | 219 | 20,520 | 10.363 | 36.806 | 126.8 | 2.69× | 2.38e-10 | 1.4184e-07 | 5.8552e-07 | 0 |
| varying | joint | 0.87–0.93 | 1,080 × 48 | 19 | 1 | 219 | 1,387 | 5.039 | 18.461 | 89.9 | 5.54× | 2.38e-10 | 1.4184e-07 | 5.8551e-07 | 0 |
| varying | separate | 0.87–0.93 | 1,080 × 48 | 48 | 48 | 174–219 | 51,840 | 19.315 | 68.473 | 126.7 | 1.45× | 0.0372 | 12.098 | 12.192 | 0 |
| varying | native | 0.87–0.93 | 1,080 × 48 | 48 | 48 | 174–219 | 3,504 | 11.832 | 43.663 | 88.5 | 2.36× | 0.0372 | 12.098 | 12.192 | 0 |
| pole 110 | direct | 1.306–1.326 | 360 × 48 | 48 | 1 | 228 | 4,368 | 19.555 | 75.649 | 73.6 | 1.00× | 0 | 0 | 0 | 6.75e-18 |
| pole 110 | joint | 1.306–1.326 | 360 × 48 | 48 | 1 | 228 | 1,392 | 8.281 | 32.006 | 74.9 | 2.36× | 3.26e-15 | 4.1273e-13 | 2.2045e-12 | 6.75e-18 |
| pole 110 | frequency | 1.306–1.326 | 360 × 48 | 48 | 1 | 228 | 4,368 | 19.278 | 75.619 | 74.3 | 1.01× | 0 | 0 | 0 | 6.75e-18 |
| wide 110 | direct | 1.21–1.43 | 360 × 48 | 48 | 1 | 276 | 4,368 | 22.922 | 90.715 | 73.5 | 1.00× | 0 | 0 | 0 | 6.28e-18 |
| wide 110 | joint | 1.21–1.43 | 360 × 48 | 48 | 1 | 276 | 1,230 | 8.759 | 34.116 | 74.5 | 2.62× | 4.43e-15 | 6.1042e-13 | 7.271e-12 | 6.28e-18 |
| wide 110 | frequency | 1.21–1.43 | 360 × 48 | 48 | 1 | 276 | 4,368 | 23.505 | 92.514 | 74.4 | 0.98× | 0 | 0 | 0 | 6.28e-18 |
| asymmetric | joint-api | 0.46–0.52 | 720 × 48 | 19 | 1 | 168 | 1,235 | 9.687 | 35.326 | 81.9 | 2.27× | 4.1e-12 | 4.8968e-10 | 0 | 0 |
| bistatic | joint-api | 0.56–0.62 | 1,440 × 49 | 19 | 1 | 192 | 1,099 | 2.423 | 6.784 | 94.7 | 3.40× | 1.36e-11 | 6.1375e-09 | 8.4257e-08 | 0 |
| varying | joint-api | 0.87–0.93 | 1,080 × 48 | 19 | 1 | 219 | 1,387 | 6.306 | 22.672 | 88.5 | 4.43× | 2.38e-10 | 1.4184e-07 | 5.8551e-07 | 0 |
| pole 110 | joint-api | 1.306–1.326 | 360 × 48 | 48 | 1 | 228 | 1,392 | 9.305 | 34.933 | 74.9 | 2.10× | 3.26e-15 | 4.1273e-13 | 2.2045e-12 | 6.75e-18 |
| wide 110 | joint-api | 1.21–1.43 | 360 × 48 | 48 | 1 | 276 | 1,230 | 11.553 | 43.883 | 74.4 | 1.98× | 4.43e-15 | 6.1042e-13 | 7.271e-12 | 6.28e-18 |
| pole 700 | direct | 1.306–1.326 | 360 × 48 | 48 | 1 | 936 | 4,368 | 34.893 | 131.952 | 81.4 | 1.00× | 0 | 0 | 0 | 3.72e-18 |
| pole 700 | joint-api | 1.306–1.326 | 360 × 48 | 19 | 1 | 936 | 551 | 13.359 | 47.106 | 76.2 | 2.61× | 1.12e-10 | 5.8326e-10 | 1.1888e-07 | 3.72e-18 |
| wide 700 | direct | 1.21–1.43 | 360 × 48 | 48 | 1 | 936 | 4,368 | 31.548 | 119.340 | 81.3 | 1.00× | 0 | 0 | 0 | 3.77e-18 |
| wide 700 | joint-api | 1.21–1.43 | 360 × 48 | 48 | 1 | 936 | 1,203 | 28.920 | 108.994 | 75.9 | 1.09× | 7.46e-15 | 1.1688e-12 | 1.4905e-11 | 3.77e-18 |

## Checks and exceptions

Holdout and order change are maxima relative to the larger of the local amplitude and 0.0001 times the sampled peak. For magnitude error counts use the direct reference in every bin. The last columns show whether a check triggered a direct fallback. If the mesh changes or a solve warns, the frequency checks are skipped and show zero.

| Shape | Method | Main | Within 1 dB | Main >3 | Weak | Weak >3 | Zeros | Frequency holdout | Order change | Angle holdout | Angle retries | Frequency fallback |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| asymmetric | direct | 138,240 | 100.0000% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/0 | – |
| asymmetric | angular | 138,240 | 100.0000% | 0 | 0 | 0 | 0 | 0 | 0 | 5.33e-14 | 0/48 | – |
| asymmetric | frequency | 138,240 | 100.0000% | 0 | 0 | 0 | 0 | 8.77e-11 | 2.22e-08 | 0 | 0/0 | – |
| asymmetric | joint | 138,240 | 100.0000% | 0 | 0 | 0 | 0 | 8.77e-11 | 2.22e-08 | 5.33e-14 | 0/19 | – |
| asymmetric | separate | 138,240 | 100.0000% | 0 | 0 | 0 | 0 | 8.77e-11 | 2.22e-08 | 0 | 0/0 | – |
| asymmetric | native | 138,240 | 100.0000% | 0 | 0 | 0 | 0 | 0 | 0 | 5.33e-14 | 0/48 | – |
| bistatic | direct | 282,001 | 100.0000% | 0 | 239 | 0 | 0 | 0 | 0 | 0 | 0/0 | – |
| bistatic | joint | 282,001 | 100.0000% | 0 | 239 | 0 | 0 | 8.78e-09 | 4.35e-07 | 9.75e-15 | 0/19 | – |
| bistatic | frequency | 282,001 | 100.0000% | 0 | 239 | 0 | 0 | 8.78e-09 | 4.35e-07 | 0 | 0/0 | – |
| bistatic | angular | 282,001 | 100.0000% | 0 | 239 | 0 | 0 | 0 | 0 | 3.28e-14 | 0/49 | – |
| varying | direct | 207,306 | 100.0000% | 0 | 54 | 0 | 0 | 0 | 0 | 0 | 0/0 | – |
| varying | angular | 207,306 | 100.0000% | 0 | 54 | 0 | 0 | 0 | 0 | 9.58e-14 | 0/48 | – |
| varying | frequency | 207,306 | 100.0000% | 0 | 54 | 0 | 0 | 3.96e-08 | 4.27e-06 | 0 | 0/0 | – |
| varying | joint | 207,306 | 100.0000% | 0 | 54 | 0 | 0 | 3.96e-08 | 4.27e-06 | 9.58e-14 | 0/19 | – |
| varying | separate | 207,306 | 99.4375% | 59 | 54 | 36 | 0 | 0 | 0 | 0 | 0/0 | A directly solved frequency raised a diagnostic |
| varying | native | 207,306 | 99.4375% | 59 | 54 | 36 | 0 | 0 | 0 | 1.82e-13 | 0/48 | – |
| pole 110 | direct | 62,980 | 100.0000% | 0 | 5,756 | 0 | 384 | 0 | 0 | 0 | 0/0 | – |
| pole 110 | joint | 62,980 | 100.0000% | 0 | 5,756 | 0 | 384 | 0 | 0 | 9.19e-14 | 0/48 | A directly solved frequency raised a diagnostic |
| pole 110 | frequency | 62,980 | 100.0000% | 0 | 5,756 | 0 | 384 | 0 | 0 | 0 | 0/0 | A directly solved frequency raised a diagnostic |
| wide 110 | direct | 55,284 | 100.0000% | 0 | 13,452 | 0 | 384 | 0 | 0 | 0 | 0/0 | – |
| wide 110 | joint | 55,284 | 100.0000% | 0 | 13,452 | 0 | 384 | 0 | 0 | 3.56e-13 | 0/48 | A directly solved frequency raised a diagnostic |
| wide 110 | frequency | 55,284 | 100.0000% | 0 | 13,452 | 0 | 384 | 0 | 0 | 0 | 0/0 | A directly solved frequency raised a diagnostic |
| asymmetric | joint-api | 138,240 | 100.0000% | 0 | 0 | 0 | 0 | 8.77e-11 | 2.22e-08 | 5.33e-14 | 0/19 | – |
| bistatic | joint-api | 282,001 | 100.0000% | 0 | 239 | 0 | 0 | 8.78e-09 | 4.35e-07 | 9.75e-15 | 0/19 | – |
| varying | joint-api | 207,306 | 100.0000% | 0 | 54 | 0 | 0 | 3.96e-08 | 4.27e-06 | 9.58e-14 | 0/19 | – |
| pole 110 | joint-api | 62,980 | 100.0000% | 0 | 5,756 | 0 | 384 | 0 | 0 | 9.19e-14 | 0/48 | A directly solved frequency raised a diagnostic |
| wide 110 | joint-api | 55,284 | 100.0000% | 0 | 13,452 | 0 | 384 | 0 | 0 | 3.56e-13 | 0/48 | A directly solved frequency raised a diagnostic |
| pole 700 | direct | 34,560 | 100.0000% | 0 | 34,176 | 0 | 384 | 0 | 0 | 0 | 0/0 | – |
| pole 700 | joint-api | 34,560 | 100.0000% | 0 | 34,176 | 0 | 384 | 1.8e-08 | 4.73e-07 | 1.63e-12 | 0/19 | – |
| wide 700 | direct | 35,684 | 100.0000% | 0 | 33,052 | 0 | 384 | 0 | 0 | 0 | 0/0 | – |
| wide 700 | joint-api | 35,684 | 100.0000% | 0 | 33,052 | 0 | 384 | 0.00918 | 0.0221 | 1.57e-12 | 0/48 | The independent frequency or order check failed |

* varying separate (1) — Exterior fields fail to cancel inside the body (maximum 0.162 times the incident field). Check mesh resolution, resonances and material interfaces
* varying separate (1) — Exterior fields fail to cancel inside the body (maximum 0.152 times the incident field). Check mesh resolution, resonances and material interfaces
* varying native (1) — Exterior fields fail to cancel inside the body (maximum 0.162 times the incident field). Check mesh resolution, resonances and material interfaces
* varying native (1) — Exterior fields fail to cancel inside the body (maximum 0.152 times the incident field). Check mesh resolution, resonances and material interfaces
* pole 110 direct (48) — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* pole 110 joint (48) — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* pole 110 frequency (48) — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* wide 110 direct (48) — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* wide 110 joint (48) — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* wide 110 frequency (48) — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* pole 110 joint-api (48) — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* wide 110 joint-api (48) — Sampled geometry error exceeds 0.08 radians. Refine the mesh

## Sphere against the exact series

Compute the PEC series at each actual frequency. Both copolar amplitudes equal the backscatter amplitude. Both cross channels are true zeros. Include facet and discretization error.

| Band | Method | Copolar samples | Within 1 dB | >3 dB | Worst dB | GHz | Azimuth | Channel | ΔF / peak | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| pole 110 | direct | 34,560 | 92.2222% | 0 | 1.111 | 1.326 | 133 | HH | 0.1656 | 0.001942 |
| pole 110 | joint | 34,560 | 92.2222% | 0 | 1.111 | 1.326 | 47 | HH | 0.1656 | 0.001942 |
| pole 110 | frequency | 34,560 | 92.2222% | 0 | 1.111 | 1.326 | 133 | HH | 0.1656 | 0.001942 |
| wide 110 | direct | 34,560 | 99.9711% | 0 | 1.015 | 1.43 | 0 | HH | 0.1556 | 0.002267 |
| wide 110 | joint | 34,560 | 99.9711% | 0 | 1.015 | 1.43 | 0 | HH | 0.1556 | 0.002267 |
| wide 110 | frequency | 34,560 | 99.9711% | 0 | 1.015 | 1.43 | 0 | HH | 0.1556 | 0.002267 |
| pole 110 | joint-api | 34,560 | 92.2222% | 0 | 1.111 | 1.326 | 47 | HH | 0.1656 | 0.001942 |
| wide 110 | joint-api | 34,560 | 99.9711% | 0 | 1.015 | 1.43 | 0 | HH | 0.1556 | 0.002267 |
| pole 700 | direct | 34,560 | 100.0000% | 0 | 0.17545 | 1.326 | 122 | HH | 0.03001 | 0.0003497 |
| pole 700 | joint-api | 34,560 | 100.0000% | 0 | 0.17545 | 1.326 | 58 | HH | 0.03001 | 0.0003497 |
| wide 700 | direct | 34,560 | 100.0000% | 0 | 0.18853 | 1.43 | 90 | HH | 0.04586 | 0.0004259 |
| wide 700 | joint-api | 34,560 | 100.0000% | 0 | 0.18853 | 1.43 | 90 | HH | 0.04586 | 0.0004259 |

## Reproduce from tools/FULL_WAVE

Run the direct case first for each target. The final command regenerates this report from the committed records. Those records include the worst sample coordinates, residuals and timings by stage.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.spectrum asymmetric direct --count 720 --nfreq 48 --minimum 110 --quality survey || exit
  python -m checks.spectrum asymmetric angular --count 720 --nfreq 48 --minimum 110 --quality survey || exit
  python -m checks.spectrum asymmetric frequency --count 720 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum asymmetric joint --count 720 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum asymmetric separate --count 720 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum asymmetric native --count 720 --nfreq 48 --minimum 110 --quality survey || exit
  python -m checks.spectrum bistatic direct --count 1440 --nfreq 49 --minimum 110 --quality survey || exit
  python -m checks.spectrum bistatic joint --count 1440 --nfreq 49 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum bistatic frequency --count 1440 --nfreq 49 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum bistatic angular --count 1440 --nfreq 49 --minimum 110 --quality survey || exit
) >results/spectrum_pilot.jsonl
(
  python -m checks.spectrum varying direct --count 1080 --nfreq 48 --minimum 110 --quality survey || exit
  python -m checks.spectrum varying angular --count 1080 --nfreq 48 --minimum 110 --quality survey || exit
  python -m checks.spectrum varying frequency --count 1080 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum varying joint --count 1080 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum varying separate --count 1080 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum varying native --count 1080 --nfreq 48 --minimum 110 --quality survey || exit
) >results/spectrum_change.jsonl
(
  python -m checks.spectrum pole direct --count 360 --nfreq 48 --minimum 110 --quality survey || exit
  python -m checks.spectrum pole joint --count 360 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum pole frequency --count 360 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum wide direct --count 360 --nfreq 48 --minimum 110 --quality survey || exit
  python -m checks.spectrum wide joint --count 360 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum wide frequency --count 360 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
) >results/spectrum_pole.jsonl
(
  python -m checks.spectrum asymmetric joint-api --count 720 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum bistatic joint-api --count 1440 --nfreq 49 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum varying joint-api --count 1080 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum pole joint-api --count 360 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum wide joint-api --count 360 --nfreq 48 --minimum 110 --quality survey --tolerance 0.0002 || exit
) >results/spectrum_api.jsonl
(
  python -m checks.spectrum pole direct --count 360 --nfreq 48 --minimum 700 --quality standard || exit
  python -m checks.spectrum pole joint-api --count 360 --nfreq 48 --minimum 700 --quality standard --tolerance 0.0002 || exit
  python -m checks.spectrum wide direct --count 360 --nfreq 48 --minimum 700 --quality standard || exit
  python -m checks.spectrum wide joint-api --count 360 --nfreq 48 --minimum 700 --quality standard --tolerance 0.0002 || exit
) >results/spectrum_fine.jsonl
python -m checks.spectrum_report results/spectrum_pilot.jsonl results/spectrum_change.jsonl results/spectrum_pole.jsonl results/spectrum_api.jsonl results/spectrum_fine.jsonl
~~~
