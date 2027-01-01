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

## Warnings and refusals

* GHOST refused the annulus after 1.48 s, 88.8 MiB. The body generatrix endpoints must lie ON the rotation axis (x = 0) to close the body of revolution; got start rho = 0.024, end rho = 0.024. Open bodies are not supported.

## Reproduce

Control generation needs GHOST in the parent checkout. The report checks the raw records in [blind_control](blind_control.jsonl).

~~~bash
for_tests="recess flare slope annulus perfect-mono perfect-bi resins-mono resins-bi walls-mono walls-bi"
python -m checks.annulus_report --install --coarse graded --fine check results/annulus_base.jsonl results/annulus_extra.jsonl results/annulus_trace.jsonl
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for q in $for_tests; do python -m checks.blind "$q" control || exit; done >results/blind_control.jsonl
python -m checks.blind_report --controls
~~~
