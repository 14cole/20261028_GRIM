# Four-channel holdouts

The targets, directions and solver settings were fixed in [the driver](../checks/blind.py) before running the comparison. They were excluded from parameter selection. No interpolation between angular samples. Every receiver direction uses VV, HH, VH, HV in that order. The Cartesian grid has 19 azimuths and five elevations. Use 380 complex values per run. Each sample counts, including every cross-polarized null.

Linux x64 on AMD EPYC 9V74 80-Core Processor under a four-core quota. Fresh processes with the thread counts given below. Low-priority volume sweeps and development tests shared the host. MiB gives peak RSS. Use one joint reference peak per frequency. Band extends through −40 dB. ΔF is maximum absolute complex difference divided by that reference peak.

## Independent controls

One thread. Wall time covers both control resolutions. For the annulus it sums the two separate runs and excludes grid export. Use the finer control for scoring. Changes from the lower order indicate sensitivity. They do not bound the true error.

* Tilt the open recess, impedance flare, resistive sloping sheet and dielectric annulus and displace the origin. GHOST uses 16 then 32 meridian panels per requested segment. Rotate its diagonal monostatic matrix on both electric polarization indices. Multiply by the two-way translation phase. The CAD input has 80 polygon sides.
* Form an oblique cluster of three unequal spheres. Perfect uses PEC throughout. Resins combines two lossy magnetic dielectrics with one PEC. Walls combines two impedances with one PEC. Use independent vector spherical waves, degrees 8 then 11. Increase the translation quadrature and reverse the ordering. Bi uses a fixed transmitter at 133.625° azimuth and −33.25° elevation. Mono changes the transmitter with the receiver. The analytical control uses round spheres. The CAD input is faceted.
* Keep the annulus hole. Use the [independent Müller reference](ANNULUS.md) after the GHOST refusal. The fitted rings are a separate test of that reference.

| Test | GHz | Method | s | MiB | Band | ≤1 dB | >3 | Max dB | Weak | >3 | Weak dB | ΔF |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| recess | 1.627 | meridian | 36.20 | 248.3 | 376 | 100.00% | 0 | 0.0286 | 4 | 0 | 0.0124 | 0.0011702 |
| flare | 1.273 | meridian | 32.79 | 146.4 | 365 | 100.00% | 0 | 0.3752 | 15 | 0 | 0.7988 | 0.0026533 |
| slope | 1.685 | meridian | 6.07 | 107.9 | 370 | 100.00% | 0 | 0.0237 | 10 | 0 | 0.0231 | 0.0013871 |
| annulus | 1.445 | Müller | 308.04 | 670.8 | 370 | 100.00% | 0 | 0.0021 | 10 | 0 | 0.0003 | 8.9774e-06 |
| perfect-mono | 1.733 | multipole | 4.53 | 206.1 | 375 | 100.00% | 0 | 0.0000 | 5 | 0 | 0.0000 | 1.3549e-10 |
| perfect-bi | 1.733 | multipole | 3.22 | 206.0 | 380 | 100.00% | 0 | 0.0000 | 0 | 0 | 0.0000 | 9.8397e-11 |
| resins-mono | 1.122 | multipole | 4.06 | 206.1 | 336 | 100.00% | 0 | 0.0000 | 44 | 0 | 0.0000 | 1.7422e-11 |
| resins-bi | 1.122 | multipole | 3.99 | 206.1 | 378 | 100.00% | 0 | 0.0000 | 2 | 0 | 0.0000 | 1.4707e-11 |
| walls-mono | 1.31 | multipole | 5.36 | 205.8 | 366 | 100.00% | 0 | 0.0000 | 14 | 0 | 0.0000 | 7.6589e-11 |
| walls-bi | 1.31 | multipole | 4.01 | 206.2 | 380 | 100.00% | 0 | 0.0000 | 0 | 0 | 0.0000 | 5.3289e-11 |

## Complete verification runs

Four native and BLAS threads. Standard resolution with verification. Time includes remeshing, solving both grids, diagnostics and control comparison. The relative residual applies to the finer linear solve.

| Case | Coarse | Fine | s | MiB | Residual | Alerts |
|:---|---:|---:|---:|---:|---:|---:|
| recess | 12,960 | 16,800 | 25.71 | 340.0 | 3.085e-14 | 0 |
| flare | 20,640 | 26,880 | 26.57 | 449.8 | 9.89e-15 | 0 |
| slope | 10,880 | 13,760 | 8.71 | 222.0 | 7.384e-15 | 0 |
| annulus | 15,840 | 39,360 | 52.19 | 666.5 | 9.938e-14 | 1 |
| perfect-mono | 3,285 | 4,635 | 33.60 | 664.8 | 1.538e-11 | 1 |
| perfect-bi | 3,285 | 4,635 | 32.17 | 597.4 | 1.17e-11 | 1 |
| resins-mono | 5,985 | 8,403 | 119.30 | 2308.6 | 4.875e-11 | 0 |
| resins-bi | 5,985 | 8,403 | 141.91 | 2297.8 | 4.617e-11 | 1 |
| walls-mono | 5,985 | 8,403 | 123.27 | 1839.5 | 1.407e-11 | 1 |
| walls-bi | 5,985 | 8,403 | 96.49 | 1746.1 | 1.136e-11 | 1 |

## Magnitudes against controls

Gate is the result of `Result.require_agreement`, independently checked from the [archived fields and sample scores](blind_fields.csv). It tests all magnitudes against the 3 dB limit and requires 99% within 1 dB through the floor.

| Test | Band | ≤1 dB | >3 | Max dB | Weak | >3 | Weak dB | ΔF | Gate |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| recess | 376 | 100.00% | 0 | 0.0950 | 4 | 0 | 0.4826 | 0.0048083 | Pass |
| flare | 365 | 100.00% | 0 | 0.7588 | 15 | 0 | 2.1333 | 0.0064066 | Pass |
| slope | 370 | 100.00% | 0 | 0.1398 | 10 | 0 | 0.1038 | 0.0035336 | Pass |
| annulus | 370 | 100.00% | 0 | 0.2487 | 10 | 0 | 0.0307 | 0.0016798 | Pass |
| perfect-mono | 375 | 99.73% | 0 | 1.6824 | 5 | 0 | 0.8309 | 0.0083662 | Pass |
| perfect-bi | 380 | 100.00% | 0 | 0.3091 | 0 | 0 | 0.0000 | 0.0055188 | Pass |
| resins-mono | 336 | 100.00% | 0 | 0.1777 | 44 | 0 | 0.3603 | 0.0083221 | Pass |
| resins-bi | 378 | 100.00% | 0 | 0.1669 | 2 | 0 | 0.0997 | 0.0094206 | Pass |
| walls-mono | 366 | 100.00% | 0 | 0.4705 | 14 | 0 | 0.1890 | 0.0048473 | Pass |
| walls-bi | 380 | 100.00% | 0 | 0.4717 | 0 | 0 | 0.0000 | 0.0057657 | Pass |

## Phase and sensitivity

Cross m is maximum reference cross-polarized amplitude. Phase is the largest absolute circular difference. Quiet >3 counts misses without the original local pointwise magnitude or complex warning. Sensitive counts misses where the control itself varied by over 1 dB.

| Test | Cross m | Phase ° | Weak phase ° | Quiet >3 | Weak quiet >3 | Sensitive |
|:---|---:|---:|---:|---:|---:|---:|
| recess | 0.019771 | 0.5946 | 3.8863 | 0 | 0 | 0 |
| flare | 0.022502 | 5.2130 | 17.5950 | 0 | 0 | 0 |
| slope | 0.0087307 | 0.6871 | 0.4483 | 0 | 0 | 0 |
| annulus | 0.0020704 | 2.4754 | 0.0717 | 0 | 0 | 0 |
| perfect-mono | 0.012023 | 9.6422 | 40.8388 | 0 | 0 | 0 |
| perfect-bi | 0.08672 | 5.0275 | 0.0000 | 0 | 0 | 0 |
| resins-mono | 0.001535 | 0.5450 | 2.0858 | 0 | 0 | 0 |
| resins-bi | 0.02291 | 0.4902 | 0.6332 | 0 | 0 | 0 |
| walls-mono | 0.0065865 | 5.3174 | 3.7054 | 0 | 0 | 0 |
| walls-bi | 0.057003 | 2.6482 | 0.0000 | 0 | 0 | 0 |

| Band | Samples | ≤1 dB | >3 | Flags | Flags ≤1 dB | Quiet >3 | Max quiet dB | Max dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| main | 3696 | 3695 | 0 | 0 | 0 | 0 | 1.6824 | 1.6824 |
| weak | 104 | 103 | 0 | 0 | 0 | 0 | 2.1333 | 2.1333 |

## Warnings and refusals

* GHOST refused the annulus after 1.48 s, 88.8 MiB. The body generatrix endpoints must lie ON the rotation axis (x = 0) to close the body of revolution; got start rho = 0.024, end rho = 0.024. Open bodies are not supported.
* annulus. Geometry sensitivity at 4 samples near larger returns. Check VH at az 271.388, el 26 degrees and inspect fullwave.review --motion
* perfect-mono. Geometry sensitivity at 5 samples near larger returns. Check VV at az 62.9671, el 3.25 degrees and inspect fullwave.review --motion
* perfect-bi. Geometry sensitivity at 3 samples near larger returns. Check VH at az 176.651, el 3.25 degrees and inspect fullwave.review --motion
* resins-bi. Geometry sensitivity at 5 samples near larger returns. Check VV at az 214.546, el 52.5 degrees and inspect fullwave.review --motion
* walls-mono. Geometry sensitivity at 1 sample near larger returns. Check HH at az 347.178, el 26 degrees and inspect fullwave.review --motion
* walls-bi. Geometry sensitivity at 7 samples near larger returns. Check HH at az 44.0197, el 52.5 degrees and inspect fullwave.review --motion

## Reproduce

Control generation needs GHOST in the parent checkout. The report checks the raw records in [blind_control](blind_control.jsonl), [blind_test](blind_test.jsonl).

~~~bash
for_tests="recess flare slope annulus perfect-mono perfect-bi resins-mono resins-bi walls-mono walls-bi"
python -m checks.annulus_report --install --coarse graded --fine check results/annulus_base.jsonl results/annulus_extra.jsonl results/annulus_trace.jsonl
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for q in $for_tests; do python -m checks.blind "$q" control || exit; done >results/blind_control.jsonl
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
for q in $for_tests; do python -m checks.blind "$q" test || exit; done >results/blind_test.jsonl
python -m checks.blind_report
~~~
