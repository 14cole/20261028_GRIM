# Tetrahedral fields with an exterior boundary integral

Linux x64 on AMD EPYC 9V74 80-Core Processor. Four-core quota with four native and BLAS workers. Brief lower-priority unit tests, a small assembly experiment and report generation shared the host during parts of the benchmarks. Compare the [tetrahedral driver](../checks/edge_fem.py) and the released FFT volume solver on the [same spatial tensor laws](TENSORS.md), spherical radius 0.1 m and center (0.037, −0.083, 0.024) m. Integrate a separate pair of radial equations to order 22 in the virtual sphere. The coordinate maps are the identity on its boundary. Each approach discretizes its own geometry so these differences include geometry errors.

**B** is a fixed transmitter at azimuth 23° and elevation 17°, 168 receivers and all four channels at ka = 1.32. **M** is a four-direction monostatic test at ka = 1.71. The contrast profile changes mapping and size between them. Smooth air has spatially varying tensors in physical coordinates but zero external scattering. Unmapped air is uniform.

Level L starts with projected icosahedral refinements and the corresponding tetrahedral volume. Suffix V rescales that polyhedron to the exact spherical volume. Trace excites and reads surface currents using total fields. Volume reads the same solution with a polarization integral. Scattered uses the material contrast as the source and reads boundary currents. Polarization uses the contrast source and the induced volume polarization. Suffix R adds one third of the difference from the preceding level, a test of second-order extrapolation. FFT grid labels indicate requested cells across the diameter, or a public accuracy setting.

Each timed FEM run includes mesh generation, local and surface matrices, interior condensation, factors, solves for both sources, the residual on all original unknowns and all four field recoveries. A single recovery could cost less. Charge both levels for R. The FFT time covers the public call including its own extrapolation where applicable. MiB is process peak RSS including the common control and preceding levels in each process. Exclude reference computation time, disks for test output and error scoring from the solver timings.

## Fastest measured at shared thresholds

Band requires every nonzero channel through 40 dB below the joint control peak within 3 dB and at least 99% within 1 dB. All adds a 3 dB limit for weaker channels. The third column tests a maximum complex error over peak of 1%. A dash means no qualifying calculation. These are retrospective comparisons across all tested variants.

| Problem | Solver | Band | All | Complex |
|:---|:---|:---|:---|:---|
| constant-none-B | FEM | L2V-polarization_R (7.495 s, 131.2 MiB) | L2V-polarization_R (7.495 s, 131.2 MiB) | L2V-polarization (5.970 s, 131.2 MiB) |
| constant-none-B | FFT | FFT-standard (7.313 s, 173.0 MiB) | FFT-standard (7.313 s, 173.0 MiB) | FFT-standard (7.313 s, 173.0 MiB) |
| radial-linear-B | FEM | L2V-polarization_R (9.092 s, 130.9 MiB) | L2V-polarization_R (9.092 s, 130.9 MiB) | L2V-polarization_R (9.092 s, 130.9 MiB) |
| radial-linear-B | FFT | FFT-standard (3.947 s, 173.2 MiB) | FFT-standard (3.947 s, 173.2 MiB) | FFT-standard (3.947 s, 173.2 MiB) |
| contrast-smooth-B | FEM | L2V-polarization_R (7.953 s, 131.2 MiB) | L3V-polarization_R (127.742 s, 1343.3 MiB) | L2V-polarization_R (7.953 s, 131.2 MiB) |
| contrast-smooth-B | FFT | FFT-standard (6.039 s, 173.2 MiB) | FFT-standard (6.039 s, 173.2 MiB) | FFT-standard (6.039 s, 173.2 MiB) |
| contrast-linear-M | FEM | L2-polarization_R (7.613 s, 123.6 MiB) | L2-polarization_R (7.613 s, 123.6 MiB) | – |
| contrast-linear-M | FFT | FFT-16 (3.647 s, 93.6 MiB) | FFT-16 (3.647 s, 93.6 MiB) | – |

## Finite-element sizes and profile

The dense factor acts on twice the number of boundary edges. DOF counts all tetrahedral edges plus one exterior electric current per boundary edge. Fill is the nonzero count from the sparse interior LU. The last column is the norm of the full residual relative to the incident surface excitation, maximized over all right-hand sides. Times are seconds.

| Problem | Level | Tets | DOF | Boundary | Fill | Local | Exterior | Condense | Dense LU and waves | Solve and check | Volume fields | Total | MiB | Residual |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| constant-none-B | L1 | 160 | 374 | 120 | 9,276 | 0.005 | 1.599 | 0.011 | 0.028 | 0.017 | 0.026 | 1.693 | 72.7 | 4.299e-15 |
| constant-none-B | L2 | 1,280 | 2,228 | 480 | 329,762 | 0.026 | 5.801 | 0.465 | 0.294 | 0.043 | 0.156 | 6.825 | 132.8 | 1.485e-14 |
| constant-none-B | L3 | 10,240 | 14,856 | 1,920 | 26,917,614 | 0.140 | 21.942 | 92.288 | 2.244 | 0.838 | 0.944 | 118.556 | 1343.2 | 1.234e-13 |
| radial-linear-B | L1 | 160 | 374 | 120 | 9,276 | 0.006 | 1.306 | 0.008 | 0.025 | 0.007 | 0.031 | 1.391 | 72.6 | 3.943e-15 |
| radial-linear-B | L2 | 1,280 | 2,228 | 480 | 329,762 | 0.044 | 5.785 | 0.491 | 0.164 | 0.035 | 0.262 | 6.798 | 131.5 | 1.489e-14 |
| radial-linear-B | L3 | 10,240 | 14,856 | 1,920 | 26,917,614 | 0.139 | 27.195 | 98.316 | 2.127 | 0.538 | 0.742 | 129.278 | 1353.6 | 1.326e-13 |
| contrast-smooth-B | L1 | 160 | 374 | 120 | 9,276 | 0.004 | 1.497 | 0.022 | 0.034 | 0.031 | 0.032 | 1.627 | 72.6 | 1.985e-14 |
| contrast-smooth-B | L2 | 1,280 | 2,228 | 480 | 329,762 | 0.032 | 5.680 | 0.369 | 0.166 | 0.119 | 0.156 | 6.562 | 131.1 | 6.048e-14 |
| contrast-smooth-B | L3 | 10,240 | 14,856 | 1,920 | 26,917,614 | 0.116 | 22.363 | 112.148 | 3.678 | 0.467 | 0.739 | 139.643 | 1353.7 | 2.822e-13 |
| contrast-linear-M | L1 | 160 | 374 | 120 | 9,276 | 0.004 | 1.437 | 0.018 | 0.025 | 0.015 | 0.009 | 1.513 | 70.4 | 1.2e-14 |
| contrast-linear-M | L2 | 1,280 | 2,228 | 480 | 329,762 | 0.024 | 5.428 | 0.243 | 0.186 | 0.044 | 0.152 | 6.100 | 123.6 | 4.807e-14 |
| contrast-linear-M | L3 | 10,240 | 14,856 | 1,920 | 26,917,614 | 0.121 | 23.309 | 99.103 | 2.214 | 1.097 | 0.340 | 126.328 | 1352.8 | 2.748e-13 |
| air-smooth-B | L1 | 160 | 374 | 120 | 9,276 | 0.003 | 1.690 | 0.008 | 0.142 | 0.036 | 0.075 | 1.960 | 72.7 | 4.282e-15 |
| air-smooth-B | L2 | 1,280 | 2,228 | 480 | 329,762 | 0.023 | 5.823 | 0.378 | 0.192 | 0.241 | 0.223 | 6.908 | 130.9 | 1.569e-14 |
| air-smooth-B | L3 | 10,240 | 14,856 | 1,920 | 26,917,614 | 0.082 | 23.613 | 97.268 | 2.507 | 0.833 | 0.825 | 125.269 | 1353.5 | 1.429e-13 |
| air-none-B | L1 | 160 | 374 | 120 | 9,276 | 0.004 | 1.533 | 0.031 | 0.030 | 0.012 | 0.026 | 1.642 | 72.6 | 4.053e-15 |
| air-none-B | L2 | 1,280 | 2,228 | 480 | 329,762 | 0.018 | 5.114 | 0.234 | 0.091 | 0.051 | 0.123 | 5.663 | 130.9 | 1.335e-14 |
| constant-none-B | L1V | 160 | 374 | 120 | 9,276 | 0.006 | 1.431 | 0.005 | 0.027 | 0.008 | 0.042 | 1.525 | 72.6 | 4.322e-15 |
| constant-none-B | L2V | 1,280 | 2,228 | 480 | 329,762 | 0.019 | 5.070 | 0.252 | 0.195 | 0.217 | 0.180 | 5.970 | 131.2 | 1.383e-14 |
| constant-none-B | L3V | 10,240 | 14,856 | 1,920 | 26,917,614 | 0.123 | 23.549 | 88.675 | 3.557 | 0.534 | 0.739 | 117.479 | 1342.9 | 1.475e-13 |
| radial-linear-B | L1V | 160 | 374 | 120 | 9,276 | 0.005 | 1.442 | 0.036 | 0.137 | 0.031 | 0.086 | 1.743 | 72.8 | 3.722e-15 |
| radial-linear-B | L2V | 1,280 | 2,228 | 480 | 329,762 | 0.039 | 6.027 | 0.600 | 0.228 | 0.196 | 0.237 | 7.350 | 130.9 | 1.455e-14 |
| radial-linear-B | L3V | 10,240 | 14,856 | 1,920 | 26,917,614 | 0.120 | 22.870 | 96.716 | 3.153 | 0.620 | 0.757 | 124.395 | 1354.9 | 1.241e-13 |
| contrast-smooth-B | L1V | 160 | 374 | 120 | 9,276 | 0.003 | 1.449 | 0.036 | 0.101 | 0.047 | 0.089 | 1.743 | 72.9 | 1.417e-14 |
| contrast-smooth-B | L2V | 1,280 | 2,228 | 480 | 329,762 | 0.024 | 5.290 | 0.243 | 0.316 | 0.170 | 0.147 | 6.211 | 131.2 | 5.247e-14 |
| contrast-smooth-B | L3V | 10,240 | 14,856 | 1,920 | 26,917,614 | 0.131 | 23.855 | 93.614 | 2.361 | 0.636 | 0.773 | 121.531 | 1343.3 | 2.727e-13 |

## Error by field recovery

Each co-polar and cross-polar sample counts independently. Magnitudes at or below 10⁻¹² of peak count as zeros, with absolute leakage in meters. ΔF is the maximum complex error divided by peak including zeros. For transparent controls the full field goes in the leakage column. See [all errors above 1 dB](fem_misses.csv) outside numerical zeros.

| Problem | Method | DOF | s | MiB | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | Zeros | Leakage m | ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| constant-none-B | L1-trace | 374 | 1.693 | 72.7 | 632 | 39.56% | 76 | 17.17 | 12 | 12 | 9.803 | 28 | 0.0002203 | 0.1582 |
| constant-none-B | L1-volume | 374 | 1.693 | 72.7 | 632 | 40.35% | 54 | 8.017 | 12 | 8 | 8.674 | 28 | 0.0001586 | 0.1613 |
| constant-none-B | L1-scattered | 374 | 1.693 | 72.7 | 632 | 39.56% | 52 | 8.175 | 12 | 8 | 8.913 | 28 | 0.0001286 | 0.1613 |
| constant-none-B | L1-polarization | 374 | 1.693 | 72.7 | 632 | 39.56% | 55 | 10.49 | 12 | 10 | 8.566 | 28 | 0.0001139 | 0.1503 |
| constant-none-B | L2-trace | 2,228 | 6.825 | 132.8 | 632 | 90.19% | 7 | 4.391 | 12 | 8 | 15.79 | 28 | 6.84e-05 | 0.04311 |
| constant-none-B | L2-volume | 2,228 | 6.825 | 132.8 | 632 | 91.30% | 2 | 3.613 | 12 | 6 | 7.173 | 28 | 4.757e-05 | 0.04445 |
| constant-none-B | L2-scattered | 2,228 | 6.825 | 132.8 | 632 | 91.46% | 2 | 3.717 | 12 | 6 | 6.881 | 28 | 3.876e-05 | 0.04445 |
| constant-none-B | L2-polarization | 2,228 | 6.825 | 132.8 | 632 | 90.82% | 2 | 3.502 | 12 | 4 | 8.724 | 28 | 3.63e-05 | 0.04117 |
| constant-none-B | L2-trace_R | 2,228 | 8.518 | 132.8 | 632 | 97.94% | 0 | 2.05 | 12 | 1 | 3.147 | 28 | 1.862e-05 | 0.00514 |
| constant-none-B | L2-volume_R | 2,228 | 8.518 | 132.8 | 632 | 99.37% | 0 | 1.615 | 12 | 0 | 1.831 | 28 | 1.409e-05 | 0.005777 |
| constant-none-B | L2-scattered_R | 2,228 | 8.518 | 132.8 | 632 | 99.37% | 0 | 1.688 | 12 | 0 | 1.828 | 28 | 1.306e-05 | 0.005774 |
| constant-none-B | L2-polarization_R | 2,228 | 8.518 | 132.8 | 632 | 99.37% | 0 | 1.397 | 12 | 0 | 1.772 | 28 | 1.251e-05 | 0.005134 |
| constant-none-B | L3-trace | 14,856 | 118.556 | 1343.2 | 632 | 99.05% | 0 | 1.427 | 12 | 0 | 2.562 | 28 | 1.443e-05 | 0.01101 |
| constant-none-B | L3-volume | 14,856 | 118.556 | 1343.2 | 632 | 99.68% | 0 | 1.146 | 12 | 0 | 1.583 | 28 | 1.004e-05 | 0.01144 |
| constant-none-B | L3-scattered | 14,856 | 118.556 | 1343.2 | 632 | 99.68% | 0 | 1.169 | 12 | 0 | 1.551 | 28 | 8.187e-06 | 0.01144 |
| constant-none-B | L3-polarization | 14,856 | 118.556 | 1343.2 | 632 | 99.68% | 0 | 1.087 | 12 | 0 | 1.722 | 28 | 7.895e-06 | 0.01055 |
| constant-none-B | L3-trace_R | 14,856 | 125.381 | 1343.2 | 632 | 100.00% | 0 | 0.1957 | 12 | 0 | 0.2792 | 28 | 3.592e-06 | 0.0004426 |
| constant-none-B | L3-volume_R | 14,856 | 125.381 | 1343.2 | 632 | 100.00% | 0 | 0.1548 | 12 | 0 | 0.1796 | 28 | 2.729e-06 | 0.0004434 |
| constant-none-B | L3-scattered_R | 14,856 | 125.381 | 1343.2 | 632 | 100.00% | 0 | 0.147 | 12 | 0 | 0.1715 | 28 | 2.009e-06 | 0.0004437 |
| constant-none-B | L3-polarization_R | 14,856 | 125.381 | 1343.2 | 632 | 100.00% | 0 | 0.1316 | 12 | 0 | 0.1494 | 28 | 1.681e-06 | 0.0003804 |
| radial-linear-B | L1-trace | 374 | 1.391 | 72.6 | 636 | 18.55% | 205 | 16.53 | 8 | 8 | 8.509 | 28 | 0.0003713 | 0.1884 |
| radial-linear-B | L1-volume | 374 | 1.391 | 72.6 | 636 | 17.45% | 168 | 18.9 | 8 | 8 | 9.309 | 28 | 0.0003897 | 0.1934 |
| radial-linear-B | L1-scattered | 374 | 1.391 | 72.6 | 636 | 17.14% | 167 | 13.05 | 8 | 8 | 9.37 | 28 | 0.0004004 | 0.1931 |
| radial-linear-B | L1-polarization | 374 | 1.391 | 72.6 | 636 | 18.55% | 171 | 15.21 | 8 | 8 | 8.686 | 28 | 0.0003433 | 0.18 |
| radial-linear-B | L2-trace | 2,228 | 6.798 | 131.5 | 636 | 66.04% | 36 | 6.452 | 8 | 6 | 3.69 | 28 | 0.0001546 | 0.05398 |
| radial-linear-B | L2-volume | 2,228 | 6.798 | 131.5 | 636 | 72.96% | 42 | 6.752 | 8 | 8 | 4.386 | 28 | 0.0001688 | 0.05575 |
| radial-linear-B | L2-scattered | 2,228 | 6.798 | 131.5 | 636 | 73.11% | 39 | 5.287 | 8 | 8 | 4.275 | 28 | 0.0001714 | 0.05589 |
| radial-linear-B | L2-polarization | 2,228 | 6.798 | 131.5 | 636 | 72.48% | 37 | 5.698 | 8 | 7 | 3.972 | 28 | 0.0001451 | 0.052 |
| radial-linear-B | L2-trace_R | 2,228 | 8.189 | 131.5 | 636 | 93.24% | 0 | 2.65 | 8 | 0 | 1.583 | 28 | 8.335e-05 | 0.01227 |
| radial-linear-B | L2-volume_R | 2,228 | 8.189 | 131.5 | 636 | 93.24% | 0 | 2.708 | 8 | 0 | 1.838 | 28 | 9.717e-05 | 0.01118 |
| radial-linear-B | L2-scattered_R | 2,228 | 8.189 | 131.5 | 636 | 92.92% | 0 | 2.17 | 8 | 0 | 1.842 | 28 | 9.509e-05 | 0.01175 |
| radial-linear-B | L2-polarization_R | 2,228 | 8.189 | 131.5 | 636 | 93.40% | 0 | 2.282 | 8 | 0 | 1.627 | 28 | 8.229e-05 | 0.01064 |
| radial-linear-B | L3-trace | 14,856 | 129.278 | 1353.6 | 636 | 96.54% | 0 | 1.443 | 8 | 0 | 1.073 | 28 | 4.212e-05 | 0.01399 |
| radial-linear-B | L3-volume | 14,856 | 129.278 | 1353.6 | 636 | 95.60% | 0 | 1.492 | 8 | 0 | 1.353 | 28 | 4.907e-05 | 0.01444 |
| radial-linear-B | L3-scattered | 14,856 | 129.278 | 1353.6 | 636 | 95.75% | 0 | 1.467 | 8 | 0 | 1.32 | 28 | 4.863e-05 | 0.01449 |
| radial-linear-B | L3-polarization | 14,856 | 129.278 | 1353.6 | 636 | 96.23% | 0 | 1.368 | 8 | 0 | 1.217 | 28 | 4.152e-05 | 0.01347 |
| radial-linear-B | L3-trace_R | 14,856 | 136.075 | 1353.6 | 636 | 100.00% | 0 | 0.2348 | 8 | 0 | 0.1665 | 28 | 1.005e-05 | 0.0009108 |
| radial-linear-B | L3-volume_R | 14,856 | 136.075 | 1353.6 | 636 | 100.00% | 0 | 0.2289 | 8 | 0 | 0.1312 | 28 | 9.261e-06 | 0.00085 |
| radial-linear-B | L3-scattered_R | 14,856 | 136.075 | 1353.6 | 636 | 100.00% | 0 | 0.1995 | 8 | 0 | 0.1431 | 28 | 9.471e-06 | 0.0008652 |
| radial-linear-B | L3-polarization_R | 14,856 | 136.075 | 1353.6 | 636 | 100.00% | 0 | 0.196 | 8 | 0 | 0.1166 | 28 | 7.539e-06 | 0.0007814 |
| contrast-smooth-B | L1-trace | 374 | 1.627 | 72.6 | 634 | 35.02% | 109 | 13.13 | 10 | 10 | 15.7 | 28 | 0.002147 | 0.1439 |
| contrast-smooth-B | L1-volume | 374 | 1.627 | 72.6 | 634 | 35.65% | 95 | 12.44 | 10 | 9 | 15.55 | 28 | 0.002173 | 0.1471 |
| contrast-smooth-B | L1-scattered | 374 | 1.627 | 72.6 | 634 | 35.96% | 97 | 12.4 | 10 | 9 | 15.06 | 28 | 0.002216 | 0.1474 |
| contrast-smooth-B | L1-polarization | 374 | 1.627 | 72.6 | 634 | 37.22% | 98 | 11.87 | 10 | 9 | 15.59 | 28 | 0.002182 | 0.143 |
| contrast-smooth-B | L2-trace | 2,228 | 6.562 | 131.1 | 634 | 82.65% | 15 | 9.083 | 10 | 5 | 17.22 | 28 | 0.0008218 | 0.03518 |
| contrast-smooth-B | L2-volume | 2,228 | 6.562 | 131.1 | 634 | 85.96% | 11 | 5.741 | 10 | 4 | 12.67 | 28 | 0.0008727 | 0.0365 |
| contrast-smooth-B | L2-scattered | 2,228 | 6.562 | 131.1 | 634 | 85.02% | 12 | 5.609 | 10 | 4 | 13.94 | 28 | 0.0008539 | 0.03665 |
| contrast-smooth-B | L2-polarization | 2,228 | 6.562 | 131.1 | 634 | 85.96% | 10 | 6.142 | 10 | 6 | 27.97 | 28 | 0.0008838 | 0.03577 |
| contrast-smooth-B | L2-trace_R | 2,228 | 8.189 | 131.1 | 634 | 97.79% | 1 | 3.204 | 10 | 4 | 12.92 | 28 | 0.0005579 | 0.008567 |
| contrast-smooth-B | L2-volume_R | 2,228 | 8.189 | 131.1 | 634 | 97.79% | 0 | 2.673 | 10 | 4 | 14.69 | 28 | 0.0005686 | 0.008326 |
| contrast-smooth-B | L2-scattered_R | 2,228 | 8.189 | 131.1 | 634 | 98.11% | 1 | 3.217 | 10 | 4 | 10.25 | 28 | 0.0005366 | 0.007756 |
| contrast-smooth-B | L2-polarization_R | 2,228 | 8.189 | 131.1 | 634 | 98.11% | 0 | 2.551 | 10 | 4 | 10.43 | 28 | 0.000553 | 0.008219 |
| contrast-smooth-B | L3-trace | 14,856 | 139.643 | 1353.7 | 634 | 98.42% | 0 | 2.239 | 10 | 3 | 6.076 | 28 | 0.0002481 | 0.008542 |
| contrast-smooth-B | L3-volume | 14,856 | 139.643 | 1353.7 | 634 | 98.90% | 0 | 1.735 | 10 | 4 | 6.796 | 28 | 0.0002583 | 0.008918 |
| contrast-smooth-B | L3-scattered | 14,856 | 139.643 | 1353.7 | 634 | 98.74% | 0 | 1.881 | 10 | 4 | 6.042 | 28 | 0.0002464 | 0.00896 |
| contrast-smooth-B | L3-polarization | 14,856 | 139.643 | 1353.7 | 634 | 99.05% | 0 | 1.941 | 10 | 3 | 5.686 | 28 | 0.0002575 | 0.008777 |
| contrast-smooth-B | L3-trace_R | 14,856 | 146.205 | 1353.7 | 634 | 100.00% | 0 | 0.239 | 10 | 0 | 1.342 | 28 | 6.795e-05 | 0.0006251 |
| contrast-smooth-B | L3-volume_R | 14,856 | 146.205 | 1353.7 | 634 | 100.00% | 0 | 0.2106 | 10 | 0 | 1.251 | 28 | 6.692e-05 | 0.0006306 |
| contrast-smooth-B | L3-scattered_R | 14,856 | 146.205 | 1353.7 | 634 | 100.00% | 0 | 0.2123 | 10 | 0 | 1.145 | 28 | 6.859e-05 | 0.0006158 |
| contrast-smooth-B | L3-polarization_R | 14,856 | 146.205 | 1353.7 | 634 | 100.00% | 0 | 0.2072 | 10 | 0 | 0.9813 | 28 | 6.721e-05 | 0.000688 |
| contrast-linear-M | L1-trace | 374 | 1.513 | 70.4 | 8 | 0.00% | 8 | 6.613 | 0 | 0 | 0 | 8 | 0.004872 | 1.771 |
| contrast-linear-M | L1-volume | 374 | 1.513 | 70.4 | 8 | 0.00% | 7 | 6.337 | 0 | 0 | 0 | 8 | 0.004248 | 1.547 |
| contrast-linear-M | L1-scattered | 374 | 1.513 | 70.4 | 8 | 0.00% | 7 | 6.337 | 0 | 0 | 0 | 8 | 0.004248 | 1.547 |
| contrast-linear-M | L1-polarization | 374 | 1.513 | 70.4 | 8 | 0.00% | 8 | 7.423 | 0 | 0 | 0 | 8 | 0.003833 | 1.62 |
| contrast-linear-M | L2-trace | 2,228 | 6.100 | 123.6 | 8 | 87.50% | 0 | 1.074 | 0 | 0 | 0 | 8 | 0.0009766 | 0.4665 |
| contrast-linear-M | L2-volume | 2,228 | 6.100 | 123.6 | 8 | 37.50% | 0 | 1.317 | 0 | 0 | 0 | 8 | 0.0008453 | 0.3858 |
| contrast-linear-M | L2-scattered | 2,228 | 6.100 | 123.6 | 8 | 37.50% | 0 | 1.317 | 0 | 0 | 0 | 8 | 0.0008453 | 0.3858 |
| contrast-linear-M | L2-polarization | 2,228 | 6.100 | 123.6 | 8 | 0.00% | 0 | 2.16 | 0 | 0 | 0 | 8 | 0.0008191 | 0.3914 |
| contrast-linear-M | L2-trace_R | 2,228 | 7.613 | 123.6 | 8 | 100.00% | 0 | 0.9092 | 0 | 0 | 0 | 8 | 0.000431 | 0.1144 |
| contrast-linear-M | L2-volume_R | 2,228 | 7.613 | 123.6 | 8 | 100.00% | 0 | 0.6024 | 0 | 0 | 0 | 8 | 0.0004438 | 0.1355 |
| contrast-linear-M | L2-scattered_R | 2,228 | 7.613 | 123.6 | 8 | 100.00% | 0 | 0.6024 | 0 | 0 | 0 | 8 | 0.0004438 | 0.1355 |
| contrast-linear-M | L2-polarization_R | 2,228 | 7.613 | 123.6 | 8 | 100.00% | 0 | 0.7637 | 0 | 0 | 0 | 8 | 0.0004497 | 0.1621 |
| contrast-linear-M | L3-trace | 14,856 | 126.328 | 1352.8 | 8 | 100.00% | 0 | 0.1794 | 0 | 0 | 0 | 8 | 0.0001696 | 0.1068 |
| contrast-linear-M | L3-volume | 14,856 | 126.328 | 1352.8 | 8 | 100.00% | 0 | 0.2901 | 0 | 0 | 0 | 8 | 0.0001845 | 0.08588 |
| contrast-linear-M | L3-scattered | 14,856 | 126.328 | 1352.8 | 8 | 100.00% | 0 | 0.2901 | 0 | 0 | 0 | 8 | 0.0001845 | 0.08588 |
| contrast-linear-M | L3-polarization | 14,856 | 126.328 | 1352.8 | 8 | 100.00% | 0 | 0.4957 | 0 | 0 | 0 | 8 | 0.0001818 | 0.0863 |
| contrast-linear-M | L3-trace_R | 14,856 | 132.428 | 1352.8 | 8 | 100.00% | 0 | 0.1373 | 0 | 0 | 0 | 8 | 0.0001247 | 0.01645 |
| contrast-linear-M | L3-volume_R | 14,856 | 132.428 | 1352.8 | 8 | 100.00% | 0 | 0.1128 | 0 | 0 | 0 | 8 | 0.0001116 | 0.01506 |
| contrast-linear-M | L3-scattered_R | 14,856 | 132.428 | 1352.8 | 8 | 100.00% | 0 | 0.1128 | 0 | 0 | 0 | 8 | 0.0001116 | 0.01506 |
| contrast-linear-M | L3-polarization_R | 14,856 | 132.428 | 1352.8 | 8 | 100.00% | 0 | 0.09963 | 0 | 0 | 0 | 8 | 0.0001017 | 0.01539 |
| air-smooth-B | L1-trace | 374 | 1.960 | 72.7 | – | – | – | – | – | – | – | 672 | 0.001301 | – |
| air-smooth-B | L1-volume | 374 | 1.960 | 72.7 | – | – | – | – | – | – | – | 672 | 0.0005199 | – |
| air-smooth-B | L1-scattered | 374 | 1.960 | 72.7 | – | – | – | – | – | – | – | 672 | 0.0005093 | – |
| air-smooth-B | L1-polarization | 374 | 1.960 | 72.7 | – | – | – | – | – | – | – | 672 | 0.0005383 | – |
| air-smooth-B | L2-trace | 2,228 | 6.908 | 130.9 | – | – | – | – | – | – | – | 672 | 0.0004177 | – |
| air-smooth-B | L2-volume | 2,228 | 6.908 | 130.9 | – | – | – | – | – | – | – | 672 | 0.0002772 | – |
| air-smooth-B | L2-scattered | 2,228 | 6.908 | 130.9 | – | – | – | – | – | – | – | 672 | 0.0002787 | – |
| air-smooth-B | L2-polarization | 2,228 | 6.908 | 130.9 | – | – | – | – | – | – | – | 672 | 0.0002849 | – |
| air-smooth-B | L2-trace_R | 2,228 | 8.868 | 130.9 | – | – | – | – | – | – | – | 672 | 0.000244 | – |
| air-smooth-B | L2-volume_R | 2,228 | 8.868 | 130.9 | – | – | – | – | – | – | – | 672 | 0.0002072 | – |
| air-smooth-B | L2-scattered_R | 2,228 | 8.868 | 130.9 | – | – | – | – | – | – | – | 672 | 0.0002066 | – |
| air-smooth-B | L2-polarization_R | 2,228 | 8.868 | 130.9 | – | – | – | – | – | – | – | 672 | 0.000204 | – |
| air-smooth-B | L3-trace | 14,856 | 125.269 | 1353.5 | – | – | – | – | – | – | – | 672 | 0.0001214 | – |
| air-smooth-B | L3-volume | 14,856 | 125.269 | 1353.5 | – | – | – | – | – | – | – | 672 | 8.613e-05 | – |
| air-smooth-B | L3-scattered | 14,856 | 125.269 | 1353.5 | – | – | – | – | – | – | – | 672 | 8.631e-05 | – |
| air-smooth-B | L3-polarization | 14,856 | 125.269 | 1353.5 | – | – | – | – | – | – | – | 672 | 8.682e-05 | – |
| air-smooth-B | L3-trace_R | 14,856 | 132.178 | 1353.5 | – | – | – | – | – | – | – | 672 | 2.938e-05 | – |
| air-smooth-B | L3-volume_R | 14,856 | 132.178 | 1353.5 | – | – | – | – | – | – | – | 672 | 2.43e-05 | – |
| air-smooth-B | L3-scattered_R | 14,856 | 132.178 | 1353.5 | – | – | – | – | – | – | – | 672 | 2.43e-05 | – |
| air-smooth-B | L3-polarization_R | 14,856 | 132.178 | 1353.5 | – | – | – | – | – | – | – | 672 | 2.421e-05 | – |
| air-none-B | L1-trace | 374 | 1.642 | 72.6 | – | – | – | – | – | – | – | 672 | 0.001217 | – |
| air-none-B | L1-volume | 374 | 1.642 | 72.6 | – | – | – | – | – | – | – | 672 | 0 | – |
| air-none-B | L1-scattered | 374 | 1.642 | 72.6 | – | – | – | – | – | – | – | 672 | 0 | – |
| air-none-B | L1-polarization | 374 | 1.642 | 72.6 | – | – | – | – | – | – | – | 672 | 0 | – |
| air-none-B | L2-trace | 2,228 | 5.663 | 130.9 | – | – | – | – | – | – | – | 672 | 0.0003716 | – |
| air-none-B | L2-volume | 2,228 | 5.663 | 130.9 | – | – | – | – | – | – | – | 672 | 0 | – |
| air-none-B | L2-scattered | 2,228 | 5.663 | 130.9 | – | – | – | – | – | – | – | 672 | 0 | – |
| air-none-B | L2-polarization | 2,228 | 5.663 | 130.9 | – | – | – | – | – | – | – | 672 | 0 | – |
| air-none-B | L2-trace_R | 2,228 | 7.305 | 130.9 | – | – | – | – | – | – | – | 672 | 8.975e-05 | – |
| air-none-B | L2-volume_R | 2,228 | 7.305 | 130.9 | – | – | – | – | – | – | – | 672 | 0 | – |
| air-none-B | L2-scattered_R | 2,228 | 7.305 | 130.9 | – | – | – | – | – | – | – | 672 | 0 | – |
| air-none-B | L2-polarization_R | 2,228 | 7.305 | 130.9 | – | – | – | – | – | – | – | 672 | 0 | – |
| constant-none-B | L1V-trace | 374 | 1.525 | 72.6 | 632 | 78.64% | 53 | 8.504 | 12 | 9 | 8.308 | 28 | 0.0002951 | 0.03601 |
| constant-none-B | L1V-volume | 374 | 1.525 | 72.6 | 632 | 86.87% | 10 | 5.298 | 12 | 9 | 5.896 | 28 | 0.0002177 | 0.0281 |
| constant-none-B | L1V-scattered | 374 | 1.525 | 72.6 | 632 | 87.18% | 9 | 5.571 | 12 | 10 | 6.304 | 28 | 0.000177 | 0.02803 |
| constant-none-B | L1V-polarization | 374 | 1.525 | 72.6 | 632 | 88.77% | 14 | 5.109 | 12 | 11 | 10.57 | 28 | 0.0001637 | 0.01735 |
| constant-none-B | L2V-trace | 2,228 | 5.970 | 131.2 | 632 | 92.25% | 0 | 2.923 | 12 | 2 | 6.983 | 28 | 7.363e-05 | 0.01001 |
| constant-none-B | L2V-volume | 2,228 | 5.970 | 131.2 | 632 | 98.42% | 0 | 1.982 | 12 | 0 | 2.163 | 28 | 5.145e-05 | 0.00762 |
| constant-none-B | L2V-scattered | 2,228 | 5.970 | 131.2 | 632 | 98.58% | 0 | 2.094 | 12 | 0 | 2.384 | 28 | 4.197e-05 | 0.007629 |
| constant-none-B | L2V-polarization | 2,228 | 5.970 | 131.2 | 632 | 98.26% | 0 | 1.794 | 12 | 0 | 2.834 | 28 | 3.986e-05 | 0.00504 |
| constant-none-B | L2V-trace_R | 2,228 | 7.495 | 131.2 | 632 | 100.00% | 0 | 0.8366 | 12 | 0 | 1.202 | 28 | 1.67e-05 | 0.002071 |
| constant-none-B | L2V-volume_R | 2,228 | 7.495 | 131.2 | 632 | 100.00% | 0 | 0.5237 | 12 | 0 | 0.6446 | 28 | 7.523e-06 | 0.001507 |
| constant-none-B | L2V-scattered_R | 2,228 | 7.495 | 131.2 | 632 | 100.00% | 0 | 0.5852 | 12 | 0 | 0.6256 | 28 | 6.84e-06 | 0.001498 |
| constant-none-B | L2V-polarization_R | 2,228 | 7.495 | 131.2 | 632 | 100.00% | 0 | 0.3789 | 12 | 0 | 0.5239 | 28 | 5.978e-06 | 0.001035 |
| constant-none-B | L3V-trace | 14,856 | 117.479 | 1342.9 | 632 | 100.00% | 0 | 0.8784 | 12 | 0 | 1.433 | 28 | 1.47e-05 | 0.00249 |
| constant-none-B | L3V-volume | 14,856 | 117.479 | 1342.9 | 632 | 100.00% | 0 | 0.5792 | 12 | 0 | 0.6271 | 28 | 1.024e-05 | 0.001968 |
| constant-none-B | L3V-scattered | 14,856 | 117.479 | 1342.9 | 632 | 100.00% | 0 | 0.602 | 12 | 0 | 0.6848 | 28 | 8.349e-06 | 0.001969 |
| constant-none-B | L3V-polarization | 14,856 | 117.479 | 1342.9 | 632 | 100.00% | 0 | 0.5115 | 12 | 0 | 0.6814 | 28 | 8.081e-06 | 0.001276 |
| constant-none-B | L3V-trace_R | 14,856 | 123.449 | 1342.9 | 632 | 100.00% | 0 | 0.08294 | 12 | 0 | 0.1511 | 28 | 4.969e-06 | 0.0002072 |
| constant-none-B | L3V-volume_R | 14,856 | 123.449 | 1342.9 | 632 | 100.00% | 0 | 0.06145 | 12 | 0 | 0.08056 | 28 | 3.712e-06 | 0.0001696 |
| constant-none-B | L3V-scattered_R | 14,856 | 123.449 | 1342.9 | 632 | 100.00% | 0 | 0.04601 | 12 | 0 | 0.06945 | 28 | 2.864e-06 | 0.00017 |
| constant-none-B | L3V-polarization_R | 14,856 | 123.449 | 1342.9 | 632 | 100.00% | 0 | 0.0468 | 12 | 0 | 0.08216 | 28 | 2.591e-06 | 0.0001034 |
| radial-linear-B | L1V-trace | 374 | 1.743 | 72.8 | 636 | 57.70% | 86 | 10.54 | 8 | 8 | 6.76 | 28 | 0.0003623 | 0.06548 |
| radial-linear-B | L1V-volume | 374 | 1.743 | 72.8 | 636 | 69.03% | 69 | 12.13 | 8 | 8 | 6.418 | 28 | 0.0002624 | 0.04948 |
| radial-linear-B | L1V-scattered | 374 | 1.743 | 72.8 | 636 | 67.92% | 71 | 7.541 | 8 | 8 | 6.599 | 28 | 0.0002837 | 0.04986 |
| radial-linear-B | L1V-polarization | 374 | 1.743 | 72.8 | 636 | 67.45% | 60 | 7.696 | 8 | 7 | 5.264 | 28 | 0.0002429 | 0.03993 |
| radial-linear-B | L2V-trace | 2,228 | 7.350 | 130.9 | 636 | 87.89% | 0 | 2.604 | 8 | 0 | 1.693 | 28 | 0.0001145 | 0.01984 |
| radial-linear-B | L2V-volume | 2,228 | 7.350 | 130.9 | 636 | 89.94% | 0 | 2.775 | 8 | 0 | 2.585 | 28 | 9.932e-05 | 0.01454 |
| radial-linear-B | L2V-scattered | 2,228 | 7.350 | 130.9 | 636 | 89.78% | 0 | 2.381 | 8 | 0 | 2.455 | 28 | 0.0001062 | 0.01505 |
| radial-linear-B | L2V-polarization | 2,228 | 7.350 | 130.9 | 636 | 91.67% | 0 | 2.057 | 8 | 0 | 2.04 | 28 | 7.85e-05 | 0.01229 |
| radial-linear-B | L2V-trace_R | 2,228 | 9.092 | 130.9 | 636 | 100.00% | 0 | 0.8297 | 8 | 0 | 0.6294 | 28 | 5.598e-05 | 0.004873 |
| radial-linear-B | L2V-volume_R | 2,228 | 9.092 | 130.9 | 636 | 100.00% | 0 | 0.8348 | 8 | 0 | 0.8083 | 28 | 5.747e-05 | 0.003298 |
| radial-linear-B | L2V-scattered_R | 2,228 | 9.092 | 130.9 | 636 | 100.00% | 0 | 0.6903 | 8 | 0 | 0.8627 | 28 | 5.46e-05 | 0.003719 |
| radial-linear-B | L2V-polarization_R | 2,228 | 9.092 | 130.9 | 636 | 100.00% | 0 | 0.5985 | 8 | 0 | 0.6583 | 28 | 4.525e-05 | 0.003082 |
| radial-linear-B | L3V-trace | 14,856 | 124.395 | 1354.9 | 636 | 100.00% | 0 | 0.6558 | 8 | 0 | 0.3908 | 28 | 2.926e-05 | 0.005119 |
| radial-linear-B | L3V-volume | 14,856 | 124.395 | 1354.9 | 636 | 100.00% | 0 | 0.7138 | 8 | 0 | 0.6867 | 28 | 2.818e-05 | 0.003772 |
| radial-linear-B | L3V-scattered | 14,856 | 124.395 | 1354.9 | 636 | 100.00% | 0 | 0.6079 | 8 | 0 | 0.6501 | 28 | 2.864e-05 | 0.003889 |
| radial-linear-B | L3V-polarization | 14,856 | 124.395 | 1354.9 | 636 | 100.00% | 0 | 0.5116 | 8 | 0 | 0.538 | 28 | 2.162e-05 | 0.003184 |
| radial-linear-B | L3V-trace_R | 14,856 | 131.744 | 1354.9 | 636 | 100.00% | 0 | 0.07868 | 8 | 0 | 0.09906 | 28 | 8.391e-06 | 0.0004231 |
| radial-linear-B | L3V-volume_R | 14,856 | 131.744 | 1354.9 | 636 | 100.00% | 0 | 0.07116 | 8 | 0 | 0.05708 | 28 | 5.836e-06 | 0.0002351 |
| radial-linear-B | L3V-scattered_R | 14,856 | 131.744 | 1354.9 | 636 | 100.00% | 0 | 0.05534 | 8 | 0 | 0.08179 | 28 | 6.889e-06 | 0.0002376 |
| radial-linear-B | L3V-polarization_R | 14,856 | 131.744 | 1354.9 | 636 | 100.00% | 0 | 0.04757 | 8 | 0 | 0.05376 | 28 | 4.804e-06 | 0.0001941 |
| contrast-smooth-B | L1V-trace | 374 | 1.743 | 72.9 | 634 | 56.94% | 99 | 13.02 | 10 | 9 | 15.75 | 28 | 0.002737 | 0.09454 |
| contrast-smooth-B | L1V-volume | 374 | 1.743 | 72.9 | 634 | 62.93% | 68 | 12.48 | 10 | 9 | 16.39 | 28 | 0.002763 | 0.08219 |
| contrast-smooth-B | L1V-scattered | 374 | 1.743 | 72.9 | 634 | 61.51% | 64 | 12.15 | 10 | 7 | 15.23 | 28 | 0.002884 | 0.08219 |
| contrast-smooth-B | L1V-polarization | 374 | 1.743 | 72.9 | 634 | 62.30% | 65 | 11.45 | 10 | 9 | 15.49 | 28 | 0.002801 | 0.08008 |
| contrast-smooth-B | L2V-trace | 2,228 | 6.211 | 131.2 | 634 | 89.91% | 12 | 6.967 | 10 | 5 | 9.327 | 28 | 0.0008861 | 0.02381 |
| contrast-smooth-B | L2V-volume | 2,228 | 6.211 | 131.2 | 634 | 92.90% | 8 | 4.886 | 10 | 5 | 6.942 | 28 | 0.0009361 | 0.02078 |
| contrast-smooth-B | L2V-scattered | 2,228 | 6.211 | 131.2 | 634 | 92.59% | 9 | 5.057 | 10 | 5 | 8.627 | 28 | 0.0009144 | 0.02078 |
| contrast-smooth-B | L2V-polarization | 2,228 | 6.211 | 131.2 | 634 | 92.90% | 7 | 4.211 | 10 | 5 | 10.8 | 28 | 0.0009449 | 0.02057 |
| contrast-smooth-B | L2V-trace_R | 2,228 | 7.953 | 131.2 | 634 | 98.90% | 0 | 1.397 | 10 | 2 | 5.226 | 28 | 0.0005404 | 0.004474 |
| contrast-smooth-B | L2V-volume_R | 2,228 | 7.953 | 131.2 | 634 | 99.05% | 0 | 1.419 | 10 | 3 | 5.721 | 28 | 0.0005509 | 0.004284 |
| contrast-smooth-B | L2V-scattered_R | 2,228 | 7.953 | 131.2 | 634 | 99.21% | 0 | 1.442 | 10 | 2 | 4.874 | 28 | 0.0005011 | 0.003957 |
| contrast-smooth-B | L2V-polarization_R | 2,228 | 7.953 | 131.2 | 634 | 99.21% | 0 | 1.321 | 10 | 2 | 5.362 | 28 | 0.0005272 | 0.004442 |
| contrast-smooth-B | L3V-trace | 14,856 | 121.531 | 1343.3 | 634 | 99.05% | 0 | 1.581 | 10 | 3 | 4.189 | 28 | 0.0002532 | 0.005725 |
| contrast-smooth-B | L3V-volume | 14,856 | 121.531 | 1343.3 | 634 | 99.37% | 0 | 1.359 | 10 | 3 | 4.648 | 28 | 0.0002636 | 0.00499 |
| contrast-smooth-B | L3V-scattered | 14,856 | 121.531 | 1343.3 | 634 | 99.53% | 0 | 1.571 | 10 | 3 | 4.026 | 28 | 0.0002509 | 0.00499 |
| contrast-smooth-B | L3V-polarization | 14,856 | 121.531 | 1343.3 | 634 | 99.53% | 0 | 1.22 | 10 | 1 | 3.848 | 28 | 0.0002628 | 0.004951 |
| contrast-smooth-B | L3V-trace_R | 14,856 | 127.742 | 1343.3 | 634 | 100.00% | 0 | 0.1741 | 10 | 0 | 0.8248 | 28 | 6.071e-05 | 0.0004997 |
| contrast-smooth-B | L3V-volume_R | 14,856 | 127.742 | 1343.3 | 634 | 100.00% | 0 | 0.1532 | 10 | 0 | 0.6631 | 28 | 5.952e-05 | 0.0004252 |
| contrast-smooth-B | L3V-scattered_R | 14,856 | 127.742 | 1343.3 | 634 | 100.00% | 0 | 0.1651 | 10 | 0 | 0.6708 | 28 | 5.882e-05 | 0.0004267 |
| contrast-smooth-B | L3V-polarization_R | 14,856 | 127.742 | 1343.3 | 634 | 100.00% | 0 | 0.1497 | 10 | 0 | 0.5954 | 28 | 5.764e-05 | 0.0004166 |
| constant-none-B | FFT-10 | 4,176 | 1.183 | 77.8 | 632 | 92.25% | 1 | 3.121 | 12 | 3 | 7.083 | 28 | 4.375e-05 | 0.02374 |
| constant-none-B | FFT-16 | 16,080 | 1.253 | 93.1 | 632 | 97.31% | 0 | 2.163 | 12 | 2 | 3.809 | 28 | 3.765e-05 | 0.01164 |
| constant-none-B | FFT-standard | 63,312 | 7.313 | 173.0 | 632 | 100.00% | 0 | 0.1475 | 12 | 0 | 0.1742 | 28 | 1.067e-05 | 0.003335 |
| constant-none-B | FFT-fine | 204,210 | 11.231 | 333.7 | 632 | 100.00% | 0 | 0.1498 | 12 | 0 | 0.1682 | 28 | 4.83e-06 | 0.0007784 |
| radial-linear-B | FFT-10 | 4,176 | 0.770 | 77.7 | 636 | 85.22% | 2 | 3.229 | 8 | 0 | 2.597 | 28 | 0.0001893 | 0.02722 |
| radial-linear-B | FFT-16 | 16,080 | 1.141 | 93.4 | 636 | 93.87% | 0 | 1.871 | 8 | 0 | 1.756 | 28 | 0.0001439 | 0.01546 |
| radial-linear-B | FFT-standard | 63,312 | 3.947 | 173.2 | 636 | 100.00% | 0 | 0.3128 | 8 | 0 | 0.3564 | 28 | 2.632e-05 | 0.001856 |
| radial-linear-B | FFT-fine | 204,210 | 12.089 | 343.2 | 636 | 100.00% | 0 | 0.2538 | 8 | 0 | 0.2658 | 28 | 1.51e-05 | 0.001506 |
| contrast-smooth-B | FFT-10 | 4,176 | 0.999 | 77.5 | 634 | 88.49% | 5 | 6.913 | 10 | 4 | 14.94 | 28 | 0.0003667 | 0.04925 |
| contrast-smooth-B | FFT-16 | 16,080 | 1.877 | 93.4 | 634 | 96.69% | 2 | 4.804 | 10 | 4 | 12.37 | 28 | 0.0001651 | 0.02256 |
| contrast-smooth-B | FFT-standard | 63,312 | 6.039 | 173.2 | 634 | 100.00% | 0 | 0.484 | 10 | 0 | 0.3945 | 28 | 9.06e-05 | 0.009174 |
| contrast-smooth-B | FFT-fine | 204,210 | 16.096 | 367.9 | 634 | 100.00% | 0 | 0.2957 | 10 | 0 | 0.1435 | 28 | 4.502e-05 | 0.002497 |
| contrast-linear-M | FFT-16 | 16,080 | 3.647 | 93.6 | 8 | 100.00% | 0 | 0.3362 | 0 | 0 | 0 | 8 | 0.0001411 | 0.08104 |
| contrast-linear-M | FFT-standard | 63,312 | 17.300 | 173.5 | 8 | 100.00% | 0 | 0.2876 | 0 | 0 | 0 | 8 | 4.42e-05 | 0.03739 |
| contrast-linear-M | FFT-fine | 204,210 | 62.702 | 380.4 | 8 | 100.00% | 0 | 0.094 | 0 | 0 | 0 | 8 | 2.524e-05 | 0.01333 |
| air-smooth-B | FFT-10 | 4,176 | 0.798 | 77.6 | – | – | – | – | – | – | – | 672 | 0.000108 | – |
| air-smooth-B | FFT-16 | 16,080 | 1.137 | 93.5 | – | – | – | – | – | – | – | 672 | 4.27e-05 | – |
| air-smooth-B | FFT-standard | 63,312 | 3.980 | 174.2 | – | – | – | – | – | – | – | 672 | 1.624e-05 | – |
| air-smooth-B | FFT-fine | 204,210 | 7.903 | 322.2 | – | – | – | – | – | – | – | 672 | 7.243e-06 | – |

## FFT alerts and refusals

* constant-none-B FFT-10 — Experimental volume discretization. Check by increasing volume_cells
* constant-none-B FFT-16 — Experimental volume discretization. Check by increasing volume_cells
* constant-none-B FFT-standard — 21 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* constant-none-B FFT-fine — 13 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* radial-linear-B FFT-10 — Fewer than twelve cells per internal wavelength
* radial-linear-B FFT-10 — High-contrast volume model requires a convergence check
* radial-linear-B FFT-10 — Experimental volume discretization. Check by increasing volume_cells
* radial-linear-B FFT-16 — High-contrast volume model requires a convergence check
* radial-linear-B FFT-16 — Experimental volume discretization. Check by increasing volume_cells
* radial-linear-B FFT-standard — High-contrast volume model requires a convergence check
* radial-linear-B FFT-standard — 22 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* radial-linear-B FFT-standard — 9 additional samples passed the magnitude check but changed in phase enough to exceed the local complex tolerance
* radial-linear-B FFT-fine — High-contrast volume model requires a convergence check
* radial-linear-B FFT-fine — 24 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* contrast-smooth-B FFT-10 — Fewer than twelve cells per internal wavelength
* contrast-smooth-B FFT-10 — High-contrast volume model requires a convergence check
* contrast-smooth-B FFT-10 — Experimental volume discretization. Check by increasing volume_cells
* contrast-smooth-B FFT-16 — Fewer than twelve cells per internal wavelength
* contrast-smooth-B FFT-16 — High-contrast volume model requires a convergence check
* contrast-smooth-B FFT-16 — Experimental volume discretization. Check by increasing volume_cells
* contrast-smooth-B FFT-standard — High-contrast volume model requires a convergence check
* contrast-smooth-B FFT-standard — 1 samples differ by over 1 dB under refinement
* contrast-smooth-B FFT-standard — 29 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* contrast-smooth-B FFT-standard — 16 additional samples passed the magnitude check but changed in phase enough to exceed the local complex tolerance
* contrast-smooth-B FFT-fine — High-contrast volume model requires a convergence check
* contrast-smooth-B FFT-fine — 25 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* contrast-smooth-B FFT-fine — 1 additional samples passed the magnitude check but changed in phase enough to exceed the local complex tolerance
* contrast-linear-M FFT-10 refused after 0.649 s, 77.9 MiB. Only 5.74 cells per internal wavelength. Increase volume_cells
* contrast-linear-M FFT-16 — Fewer than twelve cells per internal wavelength
* contrast-linear-M FFT-16 — High-contrast volume model requires a convergence check
* contrast-linear-M FFT-16 — Experimental volume discretization. Check by increasing volume_cells
* contrast-linear-M FFT-standard — High-contrast volume model requires a convergence check
* contrast-linear-M FFT-standard — 8 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* contrast-linear-M FFT-fine — High-contrast volume model requires a convergence check
* contrast-linear-M FFT-fine — 8 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* air-smooth-B FFT-10 — Experimental volume discretization. Check by increasing volume_cells
* air-smooth-B FFT-16 — Experimental volume discretization. Check by increasing volume_cells
* air-smooth-B FFT-standard — 670 samples differ by over 1 dB under refinement
* air-smooth-B FFT-standard — Complex field changed by more than 5% of peak under refinement
* air-smooth-B FFT-standard — Volume extrapolation rejected. Correction exceeds half the refined peak
* air-smooth-B FFT-fine — 670 samples differ by over 1 dB under refinement
* air-smooth-B FFT-fine — Complex field changed by more than 5% of peak under refinement
* air-smooth-B FFT-fine — Volume extrapolation rejected. Correction exceeds half the refined peak

## Reproduce in tools/FULL_WAVE

Retain the scratch grids until the first report pass. Omit `--collect` to rebuild using the archived metrics and exception records.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.fem_cases constant none --ka 1.32 --threads 4 --levels 1 2 3 || exit
  python -m checks.fem_cases radial linear --ka 1.32 --threads 4 --levels 1 2 3 || exit
  python -m checks.fem_cases contrast smooth --ka 1.32 --threads 4 --levels 1 2 3 || exit
  python -m checks.fem_cases contrast linear --ka 1.71 --mono --threads 4 --levels 1 2 3 || exit
  python -m checks.fem_cases air smooth --ka 1.32 --threads 4 --levels 1 2 3 || exit
  python -m checks.fem_cases air none --ka 1.32 --threads 4 --levels 1 2 || exit
  python -m checks.fem_cases constant none --ka 1.32 --threads 4 --rescale --levels 1 2 3 || exit
  python -m checks.fem_cases radial linear --ka 1.32 --threads 4 --rescale --levels 1 2 3 || exit
  python -m checks.fem_cases contrast smooth --ka 1.32 --threads 4 --rescale --levels 1 2 3 || exit
) >results/fem.jsonl
(
  python -m checks.tensor_cases constant none --ka 1.32 --threads 4 --tag fem --subdivision 4 --methods 10 16 standard fine || exit
  python -m checks.tensor_cases radial linear --ka 1.32 --threads 4 --tag fem --subdivision 4 --methods 10 16 standard fine || exit
  python -m checks.tensor_cases contrast smooth --ka 1.32 --threads 4 --tag fem --subdivision 4 --methods 10 16 standard fine || exit
  python -m checks.tensor_cases contrast linear --ka 1.71 --mono --threads 4 --tag fem --subdivision 4 --methods 10 16 standard fine || exit
  python -m checks.tensor_cases air smooth --ka 1.32 --threads 4 --tag fem --subdivision 4 --methods 10 16 standard fine || exit
) >results/fem_volume.jsonl
python -m checks.fem_report --collect
~~~
