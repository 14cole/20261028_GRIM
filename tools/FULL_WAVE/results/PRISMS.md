# Physical coatings with a prism interior

Compare a conforming Maxwell edge discretization in each material to the homogeneous surface formulations on the same physical interfaces. The exterior uses the same high-order integration. No impedance reduction. All surfaces use ordinary flat triangles. Both methods solve directly without symmetry. The prism method eliminates interior edges by sparse LU before the final dense boundary solve. This is an experiment. It has no general layer generator or guaranteed memory bound.

Linux x64, AMD EPYC 9V74 80-Core Processor. Four native and BLAS workers on a four-core quota, fresh process per job. Wall time covers the interior and boundary matrix, all incident and receive waves, solution and residual evaluation. It excludes preparing matched geometries and controls. MiB is process peak RSS. Other low-priority calculations, tests and builds shared the host. Compare wall times with that qualification. [Controls and fields](prisms.jsonl).

## Targets and meshes

Core radius 0.1 m on the spheres. Give each layer by outer radius in meters, relative permittivity and relative permeability. Each shell continues all the way around the core.

* dip, 0.75 GHz. (0.11, (2.8-0.04j), 1.1).
* thin, 1.5 GHz. (0.102, (2.72-0.08j), (1.15-0.02j)).
* strong, 1.1 GHz. (0.109, (5.6-0.04j), (1.5-0.02j)).
* double, 0.9 GHz. (0.104, (2.72-0.08j), (1.15-0.02j)), (0.107, (1.95-0.09j), 1.0).
* can, 1.2 GHz. The 5 mm magnetic dielectric on the [GHOST can](MERIDIANS.md). Keep the end-wall corners.

The number after the case name is the icosahedral subdivision level or cylinder mesh level. The suffix **v** scales the polyhedral volume to the smooth target for each interface, using only radial scaling on cylinders. **i** places sphere vertices on the smooth boundary. **w** and a number give the count of prism intervals through each physical layer. **s** is the surface equation. Levels and materials are in [the case generator](../checks/prism_cases.py). Use both VV and HH at all elevations and azimuths. Preserve cross channels in the raw file.

## Fastest qualifying runs

Require the limit at **every** co-polar sample. Test the worst cases, including weak ones. Keep the fastest passing trial per method. All comparisons here are to a smooth analytical sphere or a GHOST cylinder. A passing magnitude test does not imply a passing phase test.

| Case | Limit dB | Method | Job | s | MiB | Worst dB | ΔF / peak |
|:---|---:|:---|:---|---:|---:|---:|---:|
| dip | 3 | prism | dip-1v-w2 | 1.733 | 70.6 | 0.7434 | 0.09387 |
| dip | 3 | surfaces | dip-1v-s | 7.660 | 73.7 | 0.3188 | 0.03771 |
| dip | 1 | prism | dip-1v-w2 | 1.733 | 70.6 | 0.7434 | 0.09387 |
| dip | 1 | surfaces | dip-1v-s | 7.660 | 73.7 | 0.3188 | 0.03771 |
| dip | 0.25 | prism | dip-2v-w1 | 4.708 | 115.6 | 0.1532 | 0.01928 |
| dip | 0.25 | surfaces | dip-2v-s | 26.206 | 168.9 | 0.04368 | 0.005195 |
| thin | 3 | prism | thin-1v-w1 | 2.734 | 69.9 | 0.6329 | 0.09452 |
| thin | 3 | surfaces | thin-2v-s | 39.307 | 168.9 | 0.02708 | 0.01376 |
| thin | 1 | prism | thin-1v-w1 | 2.734 | 69.9 | 0.6329 | 0.09452 |
| thin | 1 | surfaces | thin-2v-s | 39.307 | 168.9 | 0.02708 | 0.01376 |
| thin | 0.25 | prism | thin-2v-w2 | 6.626 | 118.4 | 0.1248 | 0.01827 |
| thin | 0.25 | surfaces | thin-2v-s | 39.307 | 168.9 | 0.02708 | 0.01376 |
| strong | 3 | prism | strong-1v-w2 | 2.013 | 70.7 | 0.1682 | 0.2088 |
| strong | 3 | surfaces | strong-2v-s | 29.655 | 168.9 | 0.03493 | 0.01306 |
| strong | 1 | prism | strong-1v-w2 | 2.013 | 70.7 | 0.1682 | 0.2088 |
| strong | 1 | surfaces | strong-2v-s | 29.655 | 168.9 | 0.03493 | 0.01306 |
| strong | 0.25 | prism | strong-1v-w2 | 2.013 | 70.7 | 0.1682 | 0.2088 |
| strong | 0.25 | surfaces | strong-2v-s | 29.655 | 168.9 | 0.03493 | 0.01306 |
| double | 3 | prism | double-1v-w2 | 1.921 | 76.2 | 0.4727 | 0.05551 |
| double | 3 | surfaces | double-1v-s | 27.749 | 85.8 | 0.06131 | 0.01803 |
| double | 1 | prism | double-1v-w2 | 1.921 | 76.2 | 0.4727 | 0.05551 |
| double | 1 | surfaces | double-1v-s | 27.749 | 85.8 | 0.06131 | 0.01803 |
| double | 0.25 | prism | double-2v-w1 | 6.639 | 117.1 | 0.1095 | 0.01285 |
| double | 0.25 | surfaces | double-1v-s | 27.749 | 85.8 | 0.06131 | 0.01803 |
| can | 3 | prism | can-1v-w2 | 9.274 | 86.5 | 0.3816 | 0.05339 |
| can | 3 | surfaces | can-1v-s | 37.269 | 97.6 | 0.3224 | 0.02998 |
| can | 1 | prism | can-1v-w2 | 9.274 | 86.5 | 0.3816 | 0.05339 |
| can | 1 | surfaces | can-1v-s | 37.269 | 97.6 | 0.3224 | 0.02998 |
| can | 0.25 | prism | can-2v-w2 | 16.918 | 200.4 | 0.1566 | 0.0141 |
| can | 0.25 | surfaces | can-2v-s | 103.840 | 326.7 | 0.1365 | 0.011 |

## Joint magnitude and complex limits

Keep every co-polar magnitude within 1 dB, including weak samples. Also limit the maximum absolute field error in any of the four channels, normalized by the control peak. The two cross channels vanish by symmetry in the smooth controls. The complex limits are additional experiment criteria. For each limit use the measured fastest passing case of each method.

| Case | Complex limit | Method | Job | s | MiB | Worst dB | ΔF / peak |
|:---|---:|:---|:---|---:|---:|---:|---:|
| dip | 2.0% | prism | dip-2v-w1 | 4.708 | 115.6 | 0.15325 | 0.019277 |
| dip | 2.0% | surfaces | dip-2v-s | 26.206 | 168.9 | 0.043681 | 0.005195 |
| dip | 1.0% | prism | dip-3v-w1 | 33.882 | 836.6 | 0.024847 | 0.00328 |
| dip | 1.0% | surfaces | dip-2v-s | 26.206 | 168.9 | 0.043681 | 0.005195 |
| dip | 0.5% | prism | dip-3v-w1 | 33.882 | 836.6 | 0.024847 | 0.00328 |
| dip | 0.5% | surfaces | no pass | — | — | — | — |
| thin | 2.0% | prism | thin-2v-w2 | 6.626 | 118.4 | 0.12481 | 0.018267 |
| thin | 2.0% | surfaces | thin-2v-s | 39.307 | 168.9 | 0.02708 | 0.013758 |
| thin | 1.0% | prism | thin-3v-w1 | 33.689 | 836.7 | 0.029515 | 0.004373 |
| thin | 1.0% | surfaces | no pass | — | — | — | — |
| thin | 0.5% | prism | thin-3v-w1 | 33.689 | 836.7 | 0.029515 | 0.004373 |
| thin | 0.5% | surfaces | no pass | — | — | — | — |
| strong | 2.0% | prism | strong-3v-w1 | 31.711 | 836.5 | 0.010053 | 0.014539 |
| strong | 2.0% | surfaces | strong-2v-s | 29.655 | 168.9 | 0.034928 | 0.013064 |
| strong | 1.0% | prism | no pass | — | — | — | — |
| strong | 1.0% | surfaces | no pass | — | — | — | — |
| strong | 0.5% | prism | no pass | — | — | — | — |
| strong | 0.5% | surfaces | no pass | — | — | — | — |
| double | 2.0% | prism | double-2v-w1 | 6.639 | 117.1 | 0.10954 | 0.012853 |
| double | 2.0% | surfaces | double-1v-s | 27.749 | 85.8 | 0.061314 | 0.018025 |
| double | 1.0% | prism | no pass | — | — | — | — |
| double | 1.0% | surfaces | double-2v-s | 81.469 | 340.5 | 0.016046 | 0.0028434 |
| double | 0.5% | prism | no pass | — | — | — | — |
| double | 0.5% | surfaces | double-2v-s | 81.469 | 340.5 | 0.016046 | 0.0028434 |
| can | 2.0% | prism | can-2v-w2 | 16.918 | 200.4 | 0.15661 | 0.014098 |
| can | 2.0% | surfaces | can-2v-s | 103.840 | 326.7 | 0.13653 | 0.011004 |
| can | 1.0% | prism | no pass | — | — | — | — |
| can | 1.0% | surfaces | no pass | — | — | — | — |
| can | 0.5% | prism | no pass | — | — | — | — |
| can | 0.5% | surfaces | no pass | — | — | — | — |

## Full solves

Dense counts the final boundary unknowns. Total includes the eliminated field coefficients. Boundary, condensation, solution and total costs are wall seconds. Residual uses the entire uncondensed system, worst column. The [exception list](prism_misses.csv) includes all co-polar errors over 1 dB.

| Job | Faces | Total | Dense | Boundary s | Condense s | Solve s | All s | MiB | Relative residual | Within 1 dB | >3 dB | Worst dB | Weak worst dB | ΔF / peak | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dip-1v-w1 | 80 | 282 | 240 | 1.806 | 0.032 | 0.010 | 1.876 | 69.5 | 4.4e-15 | 100.00% | 0 | 0.73272 | 0 | 0.092556 | 0.000202 |
| dip-1v-s | 80 | 360 | 360 | 7.021 | 0.000 | 0.623 | 7.660 | 73.7 | 1.45e-14 | 100.00% | 0 | 0.31884 | 0 | 0.037713 | 0.00022 |
| dip-1v-w2 | 80 | 444 | 240 | 1.576 | 0.071 | 0.023 | 1.733 | 70.6 | 6.09e-15 | 100.00% | 0 | 0.74337 | 0 | 0.093867 | 0.000202 |
| dip-1v-w4 | 80 | 768 | 240 | 1.746 | 0.202 | 0.031 | 2.146 | 75.9 | 1.7e-14 | 100.00% | 0 | 0.74603 | 0 | 0.094195 | 0.000202 |
| dip-2v-w1 | 320 | 1122 | 960 | 4.104 | 0.167 | 0.314 | 4.708 | 115.6 | 1.03e-14 | 100.00% | 0 | 0.15325 | 0 | 0.019277 | 3.59e-05 |
| dip-2v-s | 320 | 1440 | 1440 | 25.979 | 0.000 | 0.174 | 26.206 | 168.9 | 3.14e-15 | 100.00% | 0 | 0.043681 | 0 | 0.005195 | 3.87e-05 |
| dip-2v-w2 | 320 | 1764 | 960 | 6.513 | 0.427 | 0.086 | 7.207 | 117.1 | 1.1e-14 | 100.00% | 0 | 0.16457 | 0 | 0.020593 | 3.58e-05 |
| dip-2v-w4 | 320 | 3048 | 960 | 7.826 | 2.683 | 0.075 | 10.931 | 127.3 | 1.45e-14 | 100.00% | 0 | 0.16739 | 0 | 0.020923 | 3.58e-05 |
| thin-1v-w1 | 80 | 282 | 240 | 2.624 | 0.012 | 0.012 | 2.734 | 69.9 | 4.41e-15 | 100.00% | 0 | 0.63291 | 0 | 0.094522 | 0.00174 |
| thin-1v-w2 | 80 | 444 | 240 | 2.333 | 0.084 | 0.208 | 2.840 | 71.0 | 5.57e-15 | 100.00% | 0 | 0.63298 | 0 | 0.094528 | 0.00174 |
| thin-1v-w4 | 80 | 768 | 240 | 1.881 | 0.922 | 0.019 | 2.962 | 76.0 | 2.69e-14 | 100.00% | 0 | 0.633 | 0 | 0.09453 | 0.00174 |
| thin-2v-w1 | 320 | 1122 | 960 | 6.367 | 0.152 | 0.956 | 7.722 | 115.9 | 1.14e-14 | 100.00% | 0 | 0.12474 | 0 | 0.018259 | 0.000325 |
| thin-2v-s | 320 | 1440 | 1440 | 37.774 | 0.000 | 1.425 | 39.307 | 168.9 | 5.33e-14 | 100.00% | 0 | 0.02708 | 0 | 0.013758 | 0.000328 |
| thin-2v-w2 | 320 | 1764 | 960 | 5.568 | 0.380 | 0.321 | 6.626 | 118.4 | 1.16e-14 | 100.00% | 0 | 0.12481 | 0 | 0.018267 | 0.000325 |
| thin-2v-w4 | 320 | 3048 | 960 | 6.933 | 3.174 | 0.086 | 10.706 | 137.2 | 3.78e-14 | 100.00% | 0 | 0.12483 | 0 | 0.018269 | 0.000325 |
| strong-1v-w1 | 80 | 282 | 240 | 1.859 | 0.036 | 0.201 | 2.199 | 69.5 | 7.49e-15 | 100.00% | 0 | 0.1672 | 0 | 0.20915 | 0.00217 |
| strong-1v-w2 | 80 | 444 | 240 | 1.774 | 0.115 | 0.015 | 2.013 | 70.7 | 8.03e-15 | 100.00% | 0 | 0.16823 | 0 | 0.20876 | 0.00217 |
| strong-1v-w4 | 80 | 768 | 240 | 3.244 | 3.532 | 0.763 | 8.476 | 75.9 | 1.87e-14 | 100.00% | 0 | 0.16869 | 0 | 0.20857 | 0.00216 |
| strong-2v-w1 | 320 | 1122 | 960 | 6.890 | 0.137 | 0.058 | 7.239 | 115.8 | 2.03e-14 | 100.00% | 0 | 0.054916 | 0 | 0.054665 | 0.00043 |
| strong-2v-s | 320 | 1440 | 1440 | 28.430 | 0.000 | 1.063 | 29.655 | 168.9 | 7.64e-14 | 100.00% | 0 | 0.034928 | 0 | 0.013064 | 0.000504 |
| strong-2v-w2 | 320 | 1764 | 960 | 4.970 | 0.661 | 0.057 | 5.866 | 117.8 | 2.86e-14 | 100.00% | 0 | 0.058301 | 0 | 0.054073 | 0.000429 |
| strong-2v-w4 | 320 | 3048 | 960 | 5.305 | 1.100 | 0.167 | 7.006 | 135.1 | 4.78e-14 | 100.00% | 0 | 0.059388 | 0 | 0.053812 | 0.000429 |
| double-1v-w1 | 80 | 444 | 240 | 2.505 | 0.029 | 0.090 | 2.833 | 70.7 | 4.36e-15 | 100.00% | 0 | 0.47196 | 0 | 0.055423 | 0.000463 |
| double-1v-s | 80 | 600 | 600 | 27.001 | 0.000 | 0.706 | 27.749 | 85.8 | 1.02e-14 | 100.00% | 0 | 0.061314 | 0 | 0.018025 | 0.000506 |
| double-1v-w2 | 80 | 768 | 240 | 1.417 | 0.277 | 0.015 | 1.921 | 76.2 | 2.82e-14 | 100.00% | 0 | 0.47272 | 0 | 0.05551 | 0.000463 |
| double-1v-w4 | 80 | 1416 | 240 | 1.421 | 7.131 | 0.011 | 8.806 | 86.6 | 7.51e-14 | 100.00% | 0 | 0.47291 | 0 | 0.055532 | 0.000463 |
| double-2v-w1 | 320 | 1764 | 960 | 5.422 | 0.716 | 0.153 | 6.639 | 117.1 | 8.33e-15 | 100.00% | 0 | 0.10954 | 0 | 0.012853 | 8.19e-05 |
| double-2v-s | 320 | 2400 | 2400 | 80.070 | 0.000 | 1.139 | 81.469 | 340.5 | 3.4e-15 | 100.00% | 0 | 0.016046 | 0 | 0.0028434 | 8.75e-05 |
| double-2v-w2 | 320 | 3048 | 960 | 6.996 | 6.364 | 0.186 | 14.103 | 131.2 | 1.44e-14 | 100.00% | 0 | 0.11028 | 0 | 0.012939 | 8.19e-05 |
| double-2v-w4 | 320 | 5616 | 960 | 7.986 | 12.323 | 0.439 | 22.472 | 210.4 | 8.76e-14 | 100.00% | 0 | 0.11047 | 0 | 0.012961 | 8.19e-05 |
| can-1v-w1 | 168 | 590 | 504 | 9.987 | 0.130 | 0.241 | 10.480 | 82.0 | 1.35e-14 | 100.00% | 0 | 0.37648 | 0 | 0.05346 | 0.000554 |
| can-1v-s | 168 | 756 | 756 | 36.109 | 0.000 | 1.071 | 37.269 | 97.6 | 1.97e-14 | 100.00% | 0 | 0.32242 | 0 | 0.029976 | 0.000346 |
| can-1v-w2 | 168 | 928 | 504 | 8.152 | 0.513 | 0.236 | 9.274 | 86.5 | 1.21e-14 | 100.00% | 0 | 0.3816 | 0 | 0.053393 | 0.000557 |
| can-1v-w4 | 168 | 1604 | 504 | 8.772 | 4.194 | 0.104 | 13.452 | 99.1 | 5.29e-14 | 100.00% | 0 | 0.38288 | 0 | 0.053374 | 0.000558 |
| can-2v-w1 | 520 | 1822 | 1560 | 20.709 | 0.598 | 1.287 | 23.311 | 195.4 | 1.35e-14 | 100.00% | 0 | 0.16648 | 0 | 0.014702 | 0.00019 |
| can-2v-s | 520 | 2340 | 2340 | 101.845 | 0.000 | 1.824 | 103.840 | 326.7 | 3.07e-15 | 100.00% | 0 | 0.13653 | 0 | 0.011004 | 7.15e-05 |
| can-2v-w2 | 520 | 2864 | 1560 | 15.243 | 0.993 | 0.203 | 16.918 | 200.4 | 1.44e-14 | 100.00% | 0 | 0.15661 | 0 | 0.014098 | 0.00019 |
| can-2v-w4 | 520 | 4948 | 1560 | 14.666 | 6.553 | 0.223 | 22.716 | 230.0 | 1.74e-14 | 100.00% | 0 | 0.15378 | 0 | 0.013917 | 0.00019 |
| dip-1i-w1 | 80 | 282 | 240 | 1.319 | 0.034 | 0.168 | 1.752 | 69.6 | 6.45e-15 | 0.00% | 76 | 3.8314 | 0 | 0.65137 | 0.000148 |
| dip-1i-s | 80 | 360 | 360 | 7.991 | 0.000 | 0.125 | 8.121 | 73.7 | 1.76e-14 | 0.00% | 76 | 3.6155 | 0 | 0.61508 | 0.00016 |
| dip-2i-w1 | 320 | 1122 | 960 | 4.689 | 0.205 | 0.325 | 5.346 | 115.7 | 1.07e-14 | 0.00% | 0 | 1.1068 | 0 | 0.1791 | 3.32e-05 |
| dip-2i-s | 320 | 1440 | 1440 | 23.630 | 0.000 | 0.261 | 23.943 | 168.7 | 3.18e-15 | 65.79% | 0 | 1.0098 | 0 | 0.16558 | 3.58e-05 |
| dip-3v-w1 | 1280 | 4482 | 3840 | 28.685 | 0.392 | 4.240 | 33.882 | 836.6 | 5.91e-14 | 100.00% | 0 | 0.024847 | 0 | 0.00328 | 8.43e-06 |
| thin-3v-w1 | 1280 | 4482 | 3840 | 26.484 | 2.511 | 3.935 | 33.689 | 836.7 | 7.55e-15 | 100.00% | 0 | 0.029515 | 0 | 0.004373 | 7.75e-05 |
| strong-3v-w1 | 1280 | 4482 | 3840 | 25.310 | 1.704 | 3.841 | 31.711 | 836.5 | 1.34e-14 | 100.00% | 0 | 0.010053 | 0 | 0.014539 | 0.000104 |
| can-3v-w1 | 1064 | 3726 | 3192 | 28.295 | 0.335 | 2.665 | 32.421 | 599.8 | 1.47e-14 | 100.00% | 0 | 0.13428 | 0 | 0.01068 | 9.24e-05 |

* thin-1v-s refused after 0.01 s at 62.8 MiB. A panel is too long for near quadrature. Reduce the mesh spacing
* strong-1v-s refused after 0.01 s at 62.8 MiB. A panel is too long for near quadrature. Reduce the mesh spacing

## Agreement on the same polyhedron

Use the surface solution as the comparison for each wedge run with a matching grid. The mathematical reference on that polyhedron is unknown.

| Job | Surface control | Worst dB | Weak worst dB | ΔF / peak |
|:---|:---|---:|---:|---:|
| dip-1v-w1 | dip-1v-s | 0.45018 | 0 | 0.061483 |
| dip-1v-w2 | dip-1v-s | 0.46121 | 0 | 0.06266 |
| dip-1v-w4 | dip-1v-s | 0.46397 | 0 | 0.062957 |
| dip-2v-w1 | dip-2v-s | 0.11241 | 0 | 0.015589 |
| dip-2v-w2 | dip-2v-s | 0.12383 | 0 | 0.016829 |
| dip-2v-w4 | dip-2v-s | 0.12667 | 0 | 0.017143 |
| thin-2v-w1 | thin-2v-s | 0.12856 | 0 | 0.016044 |
| thin-2v-w2 | thin-2v-s | 0.12862 | 0 | 0.016053 |
| thin-2v-w4 | thin-2v-s | 0.12864 | 0 | 0.016055 |
| strong-2v-w1 | strong-2v-s | 0.029258 | 0 | 0.055993 |
| strong-2v-w2 | strong-2v-s | 0.032848 | 0 | 0.055423 |
| strong-2v-w4 | strong-2v-s | 0.033994 | 0 | 0.055166 |
| double-1v-w1 | double-1v-s | 0.4705 | 0 | 0.053397 |
| double-1v-w2 | double-1v-s | 0.47128 | 0 | 0.053485 |
| double-1v-w4 | double-1v-s | 0.47147 | 0 | 0.053508 |
| double-2v-w1 | double-2v-s | 0.11527 | 0 | 0.013231 |
| double-2v-w2 | double-2v-s | 0.11601 | 0 | 0.013316 |
| double-2v-w4 | double-2v-s | 0.1162 | 0 | 0.013338 |
| can-1v-w1 | can-1v-s | 0.66721 | 0 | 0.072061 |
| can-1v-w2 | can-1v-s | 0.66178 | 0 | 0.071882 |
| can-1v-w4 | can-1v-s | 0.66041 | 0 | 0.071835 |
| can-2v-w1 | can-2v-s | 0.30256 | 0 | 0.025676 |
| can-2v-w2 | can-2v-s | 0.2927 | 0 | 0.025082 |
| can-2v-w4 | can-2v-s | 0.28987 | 0 | 0.024903 |
| dip-1i-w1 | dip-1i-s | 0.22991 | 0 | 0.026629 |
| dip-2i-w1 | dip-2i-s | 0.099273 | 0 | 0.012574 |

## Reproduce

Use the pinned meridian reference scripts in the checkout. The last command alone rescores the archive offline.

~~~bash
python -m checks.ghost_compare layer --prepare
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.prism_cases dip 1 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases dip 1 surfaces --subdivisions 1 --fit || exit
  python -m checks.prism_cases dip 1 prism --subdivisions 2 --fit || exit
  python -m checks.prism_cases dip 1 prism --subdivisions 4 --fit || exit
  python -m checks.prism_cases dip 2 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases dip 2 surfaces --subdivisions 1 --fit || exit
  python -m checks.prism_cases dip 2 prism --subdivisions 2 --fit || exit
  python -m checks.prism_cases dip 2 prism --subdivisions 4 --fit || exit
  python -m checks.prism_cases thin 1 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases thin 1 surfaces --subdivisions 1 --fit || exit
  python -m checks.prism_cases thin 1 prism --subdivisions 2 --fit || exit
  python -m checks.prism_cases thin 1 prism --subdivisions 4 --fit || exit
  python -m checks.prism_cases thin 2 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases thin 2 surfaces --subdivisions 1 --fit || exit
  python -m checks.prism_cases thin 2 prism --subdivisions 2 --fit || exit
  python -m checks.prism_cases thin 2 prism --subdivisions 4 --fit || exit
  python -m checks.prism_cases strong 1 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases strong 1 surfaces --subdivisions 1 --fit || exit
  python -m checks.prism_cases strong 1 prism --subdivisions 2 --fit || exit
  python -m checks.prism_cases strong 1 prism --subdivisions 4 --fit || exit
  python -m checks.prism_cases strong 2 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases strong 2 surfaces --subdivisions 1 --fit || exit
  python -m checks.prism_cases strong 2 prism --subdivisions 2 --fit || exit
  python -m checks.prism_cases strong 2 prism --subdivisions 4 --fit || exit
  python -m checks.prism_cases double 1 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases double 1 surfaces --subdivisions 1 --fit || exit
  python -m checks.prism_cases double 1 prism --subdivisions 2 --fit || exit
  python -m checks.prism_cases double 1 prism --subdivisions 4 --fit || exit
  python -m checks.prism_cases double 2 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases double 2 surfaces --subdivisions 1 --fit || exit
  python -m checks.prism_cases double 2 prism --subdivisions 2 --fit || exit
  python -m checks.prism_cases double 2 prism --subdivisions 4 --fit || exit
  python -m checks.prism_cases can 1 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases can 1 surfaces --subdivisions 1 --fit || exit
  python -m checks.prism_cases can 1 prism --subdivisions 2 --fit || exit
  python -m checks.prism_cases can 1 prism --subdivisions 4 --fit || exit
  python -m checks.prism_cases can 2 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases can 2 surfaces --subdivisions 1 --fit || exit
  python -m checks.prism_cases can 2 prism --subdivisions 2 --fit || exit
  python -m checks.prism_cases can 2 prism --subdivisions 4 --fit || exit
  python -m checks.prism_cases dip 1 prism --subdivisions 1 || exit
  python -m checks.prism_cases dip 1 surfaces --subdivisions 1 || exit
  python -m checks.prism_cases dip 2 prism --subdivisions 1 || exit
  python -m checks.prism_cases dip 2 surfaces --subdivisions 1 || exit
  python -m checks.prism_cases dip 3 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases thin 3 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases strong 3 prism --subdivisions 1 --fit || exit
  python -m checks.prism_cases can 3 prism --subdivisions 1 --fit || exit
) >results/prisms.jsonl
python -m checks.prism_report
~~~
