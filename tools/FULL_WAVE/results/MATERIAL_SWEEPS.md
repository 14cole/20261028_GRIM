# Material sweeps over complete grids

Linux x64, AMD EPYC 9V74 80-Core Processor with a four-core quota, four native and BLAS threads. Use a fresh process for each sweep. Measure elapsed and CPU seconds from entry to return of the public solve, including geometry processing and all direct fallbacks. MiB is the peak resident memory through the comparisons. Brief one-thread report and geometry checks shared the host during the series. The numeric suffix is the requested minimum resolution. These deliberately small meshes stress the interpolator. Treat physical error separately.

Use evenly spaced frequencies from 0.60 to 0.64 GHz, shuffled before the solve. Use a complete azimuth circle at 23° elevation except for wall-csv at 16°. Direct evaluates all samples up to symmetry on the shared band mesh. Joint-api enables checked frequency and angle interpolation. Frequency uses only the former. A diagnostic or a failed check can force direct evaluation. A mesh coarser than survey retains a warning even where the interpolation passes.

## Models

See [the geometry and tables](../checks/band_models.py) and [the scalar laws](../checks/band_poles.py). The simple sphere radius is 0.1 m. Wall uses 100 + 15j Ω. Hard uses 1 + 320j Ω. Resin, magnetic and lossless use uniform bulk media. Shell applies a 10 mm magnetic layer to a 90 mm radius metal core. Bulk-csv is a dielectric and magnetic sphere with a tabulated law. Wall-csv uses a tabulated impedance on a rotated, translated, asymmetric body. Film is bistatic on a rotated open rectangle with 72 + 9j Ω sheet impedance. The transmitter is at 25° azimuth and 42° elevation. Both tables change slope at 0.62 GHz.

## Work and changes from the direct calculation

The grid counts azimuths and frequencies. Compare all four complex channels. Normalize the largest complex change ΔF separately at every frequency. Use the same peak to classify reference amplitudes through −40 dB, below it and under 10⁻¹² of peak. Report the last group as absolute leakage in meters. Holdout and order tests are described in [METHOD.md](../METHOD.md). The direct row is the control in these two tables.

| Model | Method | Grid | Currents | Meshes | Bands | Direct frequencies | s | CPU s | MiB | Speed | ΔF / peak | Worst dB | Weak dB | Leak m |
|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| wall 165 | direct | 360 × 56 | 456 | 1 | 0 | 56 | 29.353 | 110.915 | 74.3 | 1.00× | 0 | 0 | 0 | 2.33e-18 |
| wall 165 | joint-api | 360 × 56 | 456 | 1 | 1 | 19 | 7.806 | 28.851 | 76.2 | 3.76× | 6.54e-15 | 5.69e-14 | 3.026e-11 | 2.41e-18 |
| film 165 | direct | 360 × 56 | 228 | 1 | 0 | 56 | 3.405 | 12.479 | 73.4 | 1.00× | 0 | 0 | 0 | 0 |
| film 165 | joint-api | 360 × 56 | 228 | 1 | 1 | 19 | 0.798 | 2.014 | 75.9 | 4.27× | 4.43e-14 | 1.929e-13 | 1.263e-13 | 0 |
| resin 165 | direct | 360 × 56 | 456 | 1 | 0 | 56 | 29.794 | 114.335 | 74.9 | 1.00× | 0 | 0 | 0 | 2.12e-18 |
| resin 165 | joint-api | 360 × 56 | 456 | 1 | 1 | 19 | 6.333 | 23.417 | 76.1 | 4.70× | 1.03e-13 | 9.007e-13 | 8.264e-10 | 2.13e-18 |
| magnetic 165 | direct | 360 × 56 | 456 | 1 | 0 | 56 | 31.373 | 117.952 | 75.2 | 1.00× | 0 | 0 | 0 | 1.88e-18 |
| magnetic 165 | joint-api | 360 × 56 | 456 | 1 | 1 | 19 | 9.166 | 34.574 | 76.1 | 3.42× | 2.13e-13 | 8.438e-13 | 2.454e-09 | 1.89e-18 |
| bulk-csv 165 | direct | 540 × 97 | 456 | 1 | 0 | 97 | 50.441 | 174.742 | 86.9 | 1.00× | 0 | 0 | 0 | 1.93e-18 |
| bulk-csv 165 | joint-api | 540 × 97 | 456 | 1 | 2 | 38 | 14.605 | 44.881 | 90.0 | 3.45× | 9.31e-14 | 6.249e-13 | 1.099e-09 | 2.14e-18 |
| wall-csv 165 | direct | 540 × 97 | 462 | 1 | 0 | 97 | 65.138 | 232.723 | 124.6 | 1.00× | 0 | 0 | 0 | 0 |
| wall-csv 165 | joint-api | 540 × 97 | 462 | 1 | 2 | 38 | 21.388 | 79.427 | 91.4 | 3.05× | 5.1e-14 | 7.894e-12 | 1.049e-10 | 0 |
| shell 165 | direct | 360 × 56 | 468 | 1 | 0 | 56 | 35.222 | 132.893 | 75.3 | 1.00× | 0 | 0 | 0 | 3.71e-18 |
| shell 165 | joint-api | 360 × 56 | 468 | 1 | 1 | 19 | 10.788 | 39.251 | 77.0 | 3.27× | 1.11e-13 | 6.731e-13 | 1.16e-10 | 3.36e-18 |
| hard 165 | direct | 180 × 32 | 456 | 1 | 0 | 32 | 13.956 | 54.946 | 71.1 | 1.00× | 0 | 0 | 0 | 6.66e-18 |
| hard 165 | joint-api | 180 × 32 | 456 | 1 | 0 | 32 | 12.329 | 48.712 | 71.1 | 1.13× | 0 | 0 | 0 | 6.66e-18 |
| lossless 165 | direct | 180 × 32 | 696–792 | 32 | 0 | 32 | 15.079 | 53.462 | 74.7 | 1.00× | 0 | 0 | 0 | 3.5e-18 |
| lossless 165 | joint-api | 180 × 32 | 696–792 | 32 | 0 | 32 | 12.406 | 44.712 | 74.7 | 1.22× | 0 | 0 | 0 | 3.5e-18 |

Bands count attempted fits. Holdout and order are zero when no fit was tried. Counts include every value, with the same weak and zero exclusions as above.

| Model | Method | Through | Within 1 dB | >3 | Weak | Weak >3 | Nulls | Residual | Holdout | Order | Direct reason or failed check |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| wall 165 | direct | 40,320 | 100.0000% | 0 | 39,872 | 0 | 448 | 1.89e-15 | 0 | 0 | – |
| wall 165 | joint-api | 40,320 | 100.0000% | 0 | 39,872 | 0 | 448 | 1.82e-15 | 2.64e-12 | 2.38e-12 | – |
| film 165 | direct | 80,629 | 100.0000% | 0 | 11 | 0 | 0 | 3.22e-15 | 0 | 0 | – |
| film 165 | joint-api | 80,629 | 100.0000% | 0 | 11 | 0 | 0 | 3.22e-15 | 4.83e-14 | 8.62e-13 | – |
| resin 165 | direct | 40,320 | 100.0000% | 0 | 39,872 | 0 | 448 | 2.92e-15 | 0 | 0 | – |
| resin 165 | joint-api | 40,320 | 100.0000% | 0 | 39,872 | 0 | 448 | 2.59e-15 | 7.09e-11 | 1.93e-10 | – |
| magnetic 165 | direct | 40,320 | 100.0000% | 0 | 39,872 | 0 | 448 | 3.42e-15 | 0 | 0 | – |
| magnetic 165 | joint-api | 40,320 | 100.0000% | 0 | 39,872 | 0 | 448 | 3e-15 | 2.76e-10 | 3.84e-10 | – |
| bulk-csv 165 | direct | 104,760 | 100.0000% | 0 | 103,984 | 0 | 776 | 3.1e-15 | 0 | 0 | – |
| bulk-csv 165 | joint-api | 104,760 | 100.0000% | 0 | 103,984 | 0 | 776 | 2.43e-15 | 1.31e-10 | 1.83e-10 | – |
| wall-csv 165 | direct | 209,206 | 100.0000% | 0 | 314 | 0 | 0 | 1.36e-15 | 0 | 0 | – |
| wall-csv 165 | joint-api | 209,206 | 100.0000% | 0 | 314 | 0 | 0 | 1.23e-15 | 7.48e-12 | 3.8e-12 | – |
| shell 165 | direct | 40,320 | 100.0000% | 0 | 39,872 | 0 | 448 | 3.56e-15 | 0 | 0 | – |
| shell 165 | joint-api | 40,320 | 100.0000% | 0 | 39,872 | 0 | 448 | 3.4e-15 | 1.27e-11 | 1.27e-11 | – |
| hard 165 | direct | 12,792 | 100.0000% | 0 | 9,992 | 0 | 256 | 7.26e-15 | 0 | 0 | A surface has low resistance or strong reactance |
| hard 165 | joint-api | 12,792 | 100.0000% | 0 | 9,992 | 0 | 256 | 7.26e-15 | 0 | 0 | A surface has low resistance or strong reactance |
| lossless 165 | direct | 11,520 | 100.0000% | 0 | 11,264 | 0 | 256 | 3.8e-15 | 0 | 0 | A lossless material can have narrow resonances |
| lossless 165 | joint-api | 11,520 | 100.0000% | 0 | 11,264 | 0 | 256 | 3.8e-15 | 0 | 0 | A lossless material can have narrow resonances |

## Spheres against exact series

Use two copies of the backscatter amplitude and two exact cross-polar zeros. Evaluate the smooth sphere independently at every frequency, including those omitted by the solver. Errors include modeling a smooth surface with flat facets, discretization and algebraic errors. No external field is used for the two nonspherical bodies.

| Model | Method | Through | Within 1 dB | >3 | Worst dB | MHz | Azimuth | Channel | ΔF / peak | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| wall 165 | direct | 40,320 | 100.000% | 0 | 0.28038 | 640 | 90° | HH | 0.03335 | 8.62e-05 |
| wall 165 | joint-api | 40,320 | 100.000% | 0 | 0.28038 | 640 | 90° | HH | 0.03335 | 8.62e-05 |
| resin 165 | direct | 40,320 | 100.000% | 0 | 0.23438 | 640 | 90° | HH | 0.04774 | 2.51e-05 |
| resin 165 | joint-api | 40,320 | 100.000% | 0 | 0.23438 | 640 | 90° | HH | 0.04774 | 2.51e-05 |
| magnetic 165 | direct | 40,320 | 100.000% | 0 | 0.11476 | 640 | 90° | HH | 0.03129 | 1.53e-05 |
| magnetic 165 | joint-api | 40,320 | 100.000% | 0 | 0.11476 | 640 | 90° | HH | 0.03129 | 1.53e-05 |
| bulk-csv 165 | direct | 104,760 | 100.000% | 0 | 0.16069 | 640 | 90° | HH | 0.03113 | 2.06e-05 |
| bulk-csv 165 | joint-api | 104,760 | 100.000% | 0 | 0.16069 | 640 | 90° | HH | 0.03113 | 2.06e-05 |
| shell 165 | direct | 40,320 | 100.000% | 0 | 0.21141 | 640 | 0° | HH | 0.02698 | 0.000325 |
| shell 165 | joint-api | 40,320 | 100.000% | 0 | 0.21141 | 640 | 0° | HH | 0.02698 | 0.000325 |
| hard 165 | direct | 11,520 | 100.000% | 0 | 0.17055 | 603.871 | 0° | VV | 0.1659 | 0.00177 |
| hard 165 | joint-api | 11,520 | 100.000% | 0 | 0.17055 | 603.871 | 0° | VV | 0.1659 | 0.00177 |
| lossless 165 | direct | 11,520 | 100.000% | 0 | 0.090629 | 640 | 0° | HH | 0.05576 | 0.000554 |
| lossless 165 | joint-api | 11,520 | 100.000% | 0 | 0.090629 | 640 | 0° | HH | 0.05576 | 0.000554 |

## Diagnostics

* wall 165 direct — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* wall 165 joint-api — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* film 165 direct — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* film 165 joint-api — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* resin 165 direct — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* resin 165 joint-api — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* magnetic 165 direct — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* magnetic 165 joint-api — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* bulk-csv 165 direct — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* bulk-csv 165 joint-api — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* wall-csv 165 direct — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* wall-csv 165 joint-api — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* shell 165 direct — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* shell 165 joint-api — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* hard 165 direct — Surface waves may return from the rims. Check a finer mesh
* hard 165 direct — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* hard 165 joint-api — Surface waves may return from the rims. Check a finer mesh
* hard 165 joint-api — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* lossless 165 direct — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* lossless 165 joint-api — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes

## Reproduce in tools/FULL_WAVE

Run direct before the other methods. The last command regenerates the tables from the records alone. They include all direct frequencies in MHz, original indices of skipped frequencies and the worst coordinates.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.spectrum wall direct --count 360 --nfreq 56 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum wall joint-api --count 360 --nfreq 56 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum film direct --count 360 --nfreq 56 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum film joint-api --count 360 --nfreq 56 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum resin direct --count 360 --nfreq 56 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum resin joint-api --count 360 --nfreq 56 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum magnetic direct --count 360 --nfreq 56 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum magnetic joint-api --count 360 --nfreq 56 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum bulk-csv direct --count 540 --nfreq 97 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum bulk-csv joint-api --count 540 --nfreq 97 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum wall-csv direct --count 540 --nfreq 97 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum wall-csv joint-api --count 540 --nfreq 97 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum shell direct --count 360 --nfreq 56 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum shell joint-api --count 360 --nfreq 56 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum hard direct --count 180 --nfreq 32 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum hard joint-api --count 180 --nfreq 32 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum lossless direct --count 180 --nfreq 32 --minimum 165 --quality survey --tolerance 0.0002 || exit
  python -m checks.spectrum lossless joint-api --count 180 --nfreq 32 --minimum 165 --quality survey --tolerance 0.0002 || exit
) >results/material_sweep.jsonl
python -m checks.material_sweep_report results/material_sweep.jsonl
~~~
