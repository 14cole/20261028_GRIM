# Current sheet inside one dielectric

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, one native worker and one BLAS thread. Wall seconds include interference from simultaneous jobs. MiB is the process peak RSS so far within each batch. Compare complex monostatic returns against the independent radial matching calculation in `checks/embedded.py`. The host sphere has radius 0.1 m, relative permittivity 2.35 − 0.08j and relative permeability 1.15 − 0.04j. The sheet at radius 0.06 m has the same medium on both sides. Each row includes VV and HH for 36 azimuths at three elevations. The analytic magnitude is constant over those directions so there are no co-polar returns below the 40 dB floor within a row. The exact cross-polar field vanishes. Report the largest absolute spurious field in meters.

Initial sets the resolution minimum to 320. Air scale uses 600 and interprets the sheet impedance relative to air in the plane-wave mesh estimate. Host scale keeps that minimum and uses the impedance of the host. Base sets 2,600. Raised sets 4,800 at the same standard integration order for the two highly reactive laws. Fine uses 4,800 and the higher order. These minimum targets can differ from the current counts. All runs use the physical sheet law in ohms. The initial and air-scale rows predate recording the alerts in this harness. `--air-scale` reproduces that older meshing rule.

The new standard choice takes the Raised rows for +270j and −135j and the Base rows for the other four laws. All 2,592 co-polar samples were within 0.7523 dB. The worst peak-normalized complex error was 0.0995. This choice was tuned on these cases. The test suite checks that the automatic and explicit minimum produce the same mesh size and that verification refines it further.

## Magnitude and complex errors

| Run | GHz | Sheet Ω | Currents | Wall s | MiB | Within 1 dB | >3 dB | Worst dB | Max field error / peak | Cross-pol m | Interior max |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Initial | 0.68 | 170+55j | 936 | 15.00 | 72.2 | 100.00% | 0 | 0.1605 | 0.02152 | 3.022e-05 | 0.0006133 |
| Initial | 0.68 | 0 | 936 | 12.64 | 74.1 | 100.00% | 0 | 0.0610 | 0.01294 | 0.0001296 | 0.0008858 |
| Air scale | 0.68 | 0 | 1524 | 6.25 | 79.4 | 100.00% | 0 | 0.0379 | 0.01452 | 8.949e-05 | 0.0007962 |
| Air scale | 0.68 | 40 | 1524 | 8.91 | 84.7 | 100.00% | 0 | 0.0283 | 0.01411 | 6.225e-05 | 0.0007187 |
| Air scale | 0.68 | 170+55j | 1524 | 5.50 | 85.0 | 100.00% | 0 | 0.0982 | 0.0122 | 3.291e-05 | 0.0005901 |
| Air scale | 0.68 | 800 | 1524 | 6.29 | 85.0 | 100.00% | 0 | 0.1971 | 0.02358 | 1.259e-05 | 0.0005806 |
| Air scale | 0.68 | 0-135j | 1956 | 15.93 | 90.2 | 100.00% | 0 | 0.0795 | 0.01848 | 2.563e-05 | 0.0005686 |
| Air scale | 0.68 | 0+270j | 1980 | 19.73 | 101.4 | 16.20% | 65 | 4.1169 | 0.7498 | 6.928e-05 | 0.0004247 |
| Air scale | 1.12 | 0 | 1740 | 15.47 | 101.4 | 97.69% | 0 | 1.0354 | 0.1711 | 0.0006389 | 0.001426 |
| Air scale | 1.12 | 40 | 1740 | 8.31 | 101.4 | 83.80% | 0 | 1.2801 | 0.1601 | 0.0004103 | 0.001323 |
| Air scale | 1.12 | 170+55j | 1740 | 23.31 | 101.4 | 69.91% | 0 | 1.2811 | 0.1396 | 0.0002388 | 0.001206 |
| Air scale | 1.12 | 800 | 1740 | 23.63 | 101.4 | 100.00% | 0 | 0.6914 | 0.09332 | 9.387e-05 | 0.001181 |
| Air scale | 1.12 | 0-135j | 4680 | 5.18 | 169.4 | 69.91% | 0 | 1.0329 | 0.1543 | 7.648e-05 | 0.0002938 |
| Air scale | 1.12 | 0+270j | 4704 | 10.59 | 171.5 | 100.00% | 0 | 0.4423 | 0.05306 | 3.665e-05 | 0.0002489 |
| Host scale | 0.68 | 0 | 1524 | 2.71 | 79.3 | 100.00% | 0 | 0.0379 | 0.01452 | 8.949e-05 | 0.0007962 |
| Host scale | 0.68 | 40 | 1524 | 2.32 | 84.7 | 100.00% | 0 | 0.0283 | 0.01411 | 6.225e-05 | 0.0007187 |
| Host scale | 0.68 | 170+55j | 1524 | 9.99 | 84.8 | 100.00% | 0 | 0.0982 | 0.0122 | 3.291e-05 | 0.0005901 |
| Host scale | 0.68 | 800 | 1524 | 10.84 | 84.8 | 100.00% | 0 | 0.1971 | 0.02358 | 1.259e-05 | 0.0005806 |
| Host scale | 0.68 | 0-135j | 1524 | 12.50 | 84.9 | 100.00% | 0 | 0.1046 | 0.02584 | 5.887e-05 | 0.0006943 |
| Host scale | 0.68 | 0+270j | 3168 | 40.24 | 117.6 | 7.41% | 0 | 2.9933 | 0.3568 | 2.589e-05 | 0.0002193 |
| Host scale | 1.12 | 0 | 1740 | 46.66 | 117.6 | 97.69% | 0 | 1.0354 | 0.1711 | 0.0006389 | 0.001426 |
| Host scale | 1.12 | 40 | 1740 | 17.57 | 117.6 | 83.80% | 0 | 1.2801 | 0.1601 | 0.0004103 | 0.001323 |
| Host scale | 1.12 | 170+55j | 1740 | 39.28 | 117.6 | 69.91% | 0 | 1.2811 | 0.1396 | 0.0002388 | 0.001206 |
| Host scale | 1.12 | 800 | 1740 | 27.61 | 117.6 | 100.00% | 0 | 0.6914 | 0.09332 | 9.387e-05 | 0.001181 |
| Host scale | 1.12 | 0-135j | 3240 | 28.72 | 148.6 | 0.00% | 0 | 1.3634 | 0.2015 | 0.0002992 | 0.0005731 |
| Host scale | 1.12 | 0+270j | 7464 | 64.54 | 346.8 | 100.00% | 0 | 0.4156 | 0.04775 | 3.319e-05 | 0.0001913 |
| Base | 0.68 | 0 | 5376 | 56.58 | 201.0 | 100.00% | 0 | 0.0132 | 0.00704 | 1.443e-05 | 0.0001891 |
| Base | 0.68 | 40 | 5376 | 47.50 | 213.1 | 100.00% | 0 | 0.0066 | 0.006775 | 1.073e-05 | 0.0001735 |
| Base | 0.68 | 170+55j | 5376 | 25.83 | 213.1 | 100.00% | 0 | 0.0353 | 0.005886 | 8.561e-06 | 0.0001427 |
| Base | 0.68 | 800 | 5376 | 31.10 | 213.1 | 100.00% | 0 | 0.0913 | 0.01061 | 3.099e-06 | 0.0001333 |
| Base | 0.68 | 0-135j | 5376 | 89.24 | 213.1 | 100.00% | 0 | 0.0442 | 0.01128 | 1.255e-05 | 0.0001536 |
| Base | 0.68 | 0+270j | 5376 | 30.90 | 213.1 | 0.00% | 0 | 1.8386 | 0.2291 | 1.713e-05 | 0.0001367 |
| Base | 1.12 | 0 | 5376 | 56.51 | 213.1 | 100.00% | 0 | 0.3449 | 0.06961 | 0.0001542 | 0.0003226 |
| Base | 1.12 | 40 | 5376 | 36.79 | 213.1 | 100.00% | 0 | 0.4373 | 0.06418 | 9.413e-05 | 0.0002971 |
| Base | 1.12 | 170+55j | 5376 | 24.42 | 213.1 | 100.00% | 0 | 0.4600 | 0.05329 | 6.458e-05 | 0.0002631 |
| Base | 1.12 | 800 | 5376 | 44.39 | 213.1 | 100.00% | 0 | 0.3240 | 0.04722 | 2.351e-05 | 0.0002501 |
| Base | 1.12 | 0-135j | 5376 | 55.17 | 213.1 | 8.80% | 0 | 1.1107 | 0.1666 | 0.00027 | 0.0002719 |
| Base | 1.12 | 0+270j | 7464 | 49.62 | 321.5 | 100.00% | 0 | 0.4156 | 0.04775 | 3.319e-05 | 0.0001913 |
| Raised | 0.68 | 0-135j | 10440 | 15.25 | 476.9 | 100.00% | 0 | 0.0231 | 0.008197 | 3.834e-07 | 7.276e-05 |
| Raised | 1.12 | 0-135j | 10440 | 28.51 | 480.9 | 100.00% | 0 | 0.6327 | 0.09945 | 5.034e-05 | 0.0001616 |
| Raised | 0.68 | 0+270j | 10440 | 25.67 | 476.4 | 100.00% | 0 | 0.7523 | 0.08868 | 3.889e-06 | 7.042e-05 |
| Raised | 1.12 | 0+270j | 10440 | 37.81 | 480.8 | 100.00% | 0 | 0.3663 | 0.04217 | 9.374e-06 | 0.0001322 |
| Fine | 0.68 | 0+270j | 11928 | 250.65 | 600.1 | 100.00% | 0 | 0.6520 | 0.07474 | 2.663e-06 | 6.301e-05 |

## Worst direction in each run that missed 1 dB

| Run | GHz | Sheet Ω | Channel | Azimuth | Elevation | Reference m | Signed error dB |
|:---|---:|:---|:---|---:|---:|---:|---:|
| Air scale | 0.68 | 270j | HH | 45 | 25 | 0.00179696 | -4.1169 |
| Air scale | 1.12 | 0.0 | VV | 90 | 0 | 0.0278565 | -1.0354 |
| Air scale | 1.12 | 40.0 | VV | 90 | 0 | 0.0217402 | -1.2801 |
| Air scale | 1.12 | (170+55j) | VV | 70 | 0 | 0.00975108 | -1.2811 |
| Air scale | 1.12 | (-0-135j) | VV | 35 | 0 | 0.0432611 | -1.0329 |
| Host scale | 0.68 | 270j | HH | 90 | 25 | 0.00179696 | -2.9933 |
| Host scale | 1.12 | 0.0 | VV | 90 | 0 | 0.0278565 | -1.0354 |
| Host scale | 1.12 | 40.0 | VV | 90 | 0 | 0.0217402 | -1.2801 |
| Host scale | 1.12 | (170+55j) | VV | 70 | 0 | 0.00975108 | -1.2811 |
| Host scale | 1.12 | (-0-135j) | VV | 35 | 0 | 0.0432611 | -1.3634 |
| Base | 0.68 | 270j | VV | 45 | 0 | 0.00179696 | -1.8386 |
| Base | 1.12 | (-0-135j) | VV | 40 | 0 | 0.0432611 | -1.1107 |

At 0.68 GHz the +270j ohm sheet gave worst errors of 4.117, 2.993, 1.839, 0.752, 0.652 dB in order of increasing resolution. A small interior residual persisted even on the inaccurate meshes. The host correction alone fell short of the 1 dB goal. Check sensitivity to surface discretization even on smooth shapes. The reactive sheet causes a warning in the solver.

## Reproduce in tools/FULL_WAVE

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m checks.embedded --air-scale --minimum 320 --z 170+55j 0 >results/embedded_pilot.jsonl
python -m checks.embedded --air-scale --minimum 600 --ghz .68 1.12 >results/embedded_standard.jsonl
python -m checks.embedded --minimum 600 --ghz .68 1.12 >results/embedded_host.jsonl
python -m checks.embedded --minimum 2600 --ghz .68 1.12 >results/embedded_default.jsonl
python -m checks.embedded --minimum 4800 --ghz .68 1.12 --z=-135j >results/embedded_strong.jsonl
python -m checks.embedded --minimum 4800 --ghz .68 1.12 --z 270j >>results/embedded_strong.jsonl
python -m checks.embedded --minimum 4800 --ghz .68 --z 270j --quality fine >results/embedded_fine.jsonl
python -m checks.embedded_report
python -m unittest checks.test_screens checks.test_embedded
```
