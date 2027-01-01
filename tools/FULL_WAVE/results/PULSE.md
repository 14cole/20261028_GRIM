# Volume pulse integration and energy balance

Linux x64 on AMD EPYC 9V74 80-Core Processor. Four-core quota. Each run used one low-priority worker with one BLAS thread, concurrent with other work. Wall and CPU seconds for field tests cover the solver. Peak process MiB includes the reference. A new process runs each field calculation.

* Center uses the shipping collocation rule, integrating over nearby source cells and using points at larger offsets.
* Scaled multiplies the distant interactions by 1 − (kd)²/12 + 11(kd)⁴/3600, the spherical mean of the squared cell form factor through fourth order.
* Radiation replaces only the imaginary dyad and real curl at all offsets by this factor times the point kernel. At the origin take the regular limit of these parts. This tests the radiation identity independently of the near reactive field.
* Cell integrates both source and receiver cubes at near offsets with order eight and uses the scaled point kernel farther away.

## Quadrature of a pair of cubes

In cell units integrate the scalar Green function against the product of three triangular weights. Move one or two derivatives to the weights. Differentiate each once for a mixed derivative. Differentiate twice for a diagonal derivative, giving planes at offsets −1, 0 and 1 with weights 1, −2 and 1. Split each interval at its middle. Use Duffy maps for subdomains touching the origin. See [the prototype](../checks/galerkin.py).

Test every nonnegative ordered offset with maximum coordinate through seven cells, 120 pairs. Use order 16 per axis as the numerical reference. Traces must equal twice the squared wavenumber times the averaged scalar potential minus the unit self contribution. Report the largest absolute discrepancy including all entries. Axis tests vanishing first derivatives by reflection. The wall, CPU and peak columns cover all methods in one process at each wavenumber.

| kd | Order | Dyad | Curl | Trace | Axis | Wall s | CPU s | MiB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.0 | 4 | 4.29e-07 | 0 | 1.287e-06 | 6.939e-18 | 5.62 | 1.91 | 105.7 |
| 0.0 | 6 | 9.57e-10 | 0 | 2.588e-09 | 3.469e-18 | 5.62 | 1.91 | 105.7 |
| 0.0 | 8 | 1.594e-12 | 0 | 4.782e-12 | 8.674e-18 | 5.62 | 1.91 | 105.7 |
| 0.0 | 10 | 3.081e-15 | 0 | 7.688e-15 | 6.939e-18 | 5.62 | 1.91 | 105.7 |
| 0.0 | 12 | 1.665e-16 | 0 | 4.441e-16 | 6.939e-18 | 5.62 | 1.91 | 105.7 |
| 0.21 | 4 | 4.094e-07 | 5.231e-08 | 1.261e-06 | 5.276e-18 | 6.34 | 2.05 | 106.2 |
| 0.21 | 6 | 9.595e-10 | 1.08e-10 | 2.58e-09 | 3.576e-18 | 6.34 | 2.05 | 106.2 |
| 0.21 | 8 | 1.561e-12 | 1.09e-13 | 4.744e-12 | 1.041e-17 | 6.34 | 2.05 | 106.2 |
| 0.21 | 10 | 3.109e-15 | 4.788e-16 | 7.779e-15 | 8.674e-18 | 6.34 | 2.05 | 106.2 |
| 0.21 | 12 | 2.796e-16 | 3.473e-17 | 6.706e-16 | 3.127e-18 | 6.34 | 2.05 | 106.2 |
| 0.524 | 4 | 2.8e-07 | 1.322e-07 | 1.101e-06 | 7.758e-18 | 3.26 | 1.92 | 105.8 |
| 0.524 | 6 | 9.724e-10 | 2.705e-10 | 2.541e-09 | 6.939e-18 | 3.26 | 1.92 | 105.8 |
| 0.524 | 8 | 1.385e-12 | 2.732e-13 | 4.542e-12 | 3.879e-18 | 3.26 | 1.92 | 105.8 |
| 0.524 | 10 | 3.126e-15 | 1.187e-15 | 7.702e-15 | 6.939e-18 | 3.26 | 1.92 | 105.8 |
| 0.524 | 12 | 8.356e-17 | 9.822e-17 | 5.2e-16 | 5.222e-18 | 3.26 | 1.92 | 105.8 |

Each entry below compares an implementation to the same doubly averaged reference. Near means maximum coordinate at most three. The other formulations aim to approximate the physical field and need not equal this particular testing functional.

| kd | Method | Near dyad | Near curl | Far dyad | Far curl |
|:---|:---|---:|---:|---:|---:|
| 0.0 | center | 0.002642 | 0 | 4.172e-06 | 0 |
| 0.0 | scaled | 0.002642 | 0 | 4.172e-06 | 0 |
| 0.0 | radiation | 0.002642 | 0 | 4.172e-06 | 0 |
| 0.0 | cell | 1.594e-12 | 0 | 4.172e-06 | 0 |
| 0.21 | center | 0.002566 | 0.0003022 | 1.623e-05 | 5.603e-06 |
| 0.21 | scaled | 0.002566 | 0.0003022 | 4.349e-06 | 6.037e-07 |
| 0.21 | radiation | 0.002566 | 0.0003022 | 1.615e-05 | 5.559e-06 |
| 0.21 | cell | 1.561e-12 | 1.09e-13 | 4.349e-06 | 6.037e-07 |
| 0.524 | center | 0.006038 | 0.001178 | 0.000134 | 0.0001381 |
| 0.524 | scaled | 0.006038 | 0.001178 | 5.494e-06 | 1.73e-06 |
| 0.524 | radiation | 0.006037 | 0.001178 | 0.0001009 | 7.919e-05 |
| 0.524 | cell | 1.385e-12 | 2.732e-13 | 5.494e-06 | 1.73e-06 |

## Physical controls

All targets are dielectric spheres of radius 0.1 m at (0.037, −0.083, 0.024) m. The electric, magnetic and dense cases are lossless with (ε, μ) equal to (2.25, 1), (2.25, 1.18) and (3.75, 1). Mapped and radial use the lossy [tensor controls](TENSORS.md) with a linear shift of the uniform profile or a smooth shift of the radial profile. Compare with the Bessel series or the independent radial integration. The largest change between the two reference evaluations was 1.0097e-13 m.

Compare the same bistatic grid of 24 azimuths and seven elevations in all four polarizations. The transmitter is at 23° azimuth and 17° elevation. Separate returns through 40 dB below the exact peak from weaker responses. Ignore exact symmetry zeros for dB, retaining all channels in the complex maximum relative to peak. See [every discrepancy above 1 dB](pulse_misses.csv).

For the two-grid methods, score the delivered field after any accepted extrapolation. DOF and residual describe the finer direct grid. The alert count includes both grids. Balance is the larger relative optical-theorem violation before extrapolation. For a lossy case this tests only negative apparent absorption. Small balance errors alone say little about the angular pattern.

## A single grid

| Medium | ka | Grid | Form | DOF | Wall s | CPU s | MiB | Residual | Balance | Worst dB | % ≤1 dB | >3 | Weak dB | Weak >3 | ΔF / peak | Alerts |
|:---|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | 1.48 | 10 | center | 2,160 | 0.915 | 0.691 | 79.6 | 9.29e-08 | 0.00496 | 2.5203 | 96.250 | 0 | 0.87271 | 0 | 0.024246 | 1 |
| electric | 1.48 | 10 | scaled | 2,160 | 1.000 | 0.844 | 80.0 | 9.09e-08 | 0.00233 | 2.779 | 96.094 | 0 | 0.92937 | 0 | 0.024736 | 1 |
| electric | 1.48 | 10 | radiation | 2,160 | 1.210 | 0.807 | 79.6 | 9.29e-08 | 4e-08 | 2.5884 | 96.250 | 0 | 0.87263 | 0 | 0.023842 | 1 |
| electric | 1.48 | 10 | cell | 2,160 | 3.067 | 1.189 | 79.6 | 9.04e-08 | 1.24e-08 | 2.8274 | 96.094 | 0 | 0.95221 | 0 | 0.027002 | 1 |
| magnetic | 1.48 | 10 | cell | 4,320 | 2.598 | 1.036 | 79.7 | 8.68e-08 | 3.42e-08 | 5.5603 | 88.522 | 6 | 11.214 | 4 | 0.037894 | 1 |
| magnetic | 1.48 | 10 | radiation | 4,320 | 1.084 | 1.058 | 79.2 | 8.98e-08 | 5.91e-08 | 5.1271 | 89.308 | 5 | 10.703 | 4 | 0.033342 | 1 |
| magnetic | 1.48 | 10 | scaled | 4,320 | 0.755 | 0.752 | 80.3 | 8.79e-08 | 0.00206 | 5.5354 | 88.836 | 6 | 11.491 | 4 | 0.035002 | 1 |
| magnetic | 1.48 | 10 | center | 4,320 | 2.304 | 1.020 | 79.7 | 8.97e-08 | 0.00523 | 5.0485 | 89.465 | 4 | 10.543 | 4 | 0.033651 | 1 |
| dense | 1.48 | 10 | center | 2,160 | 0.706 | 0.705 | 79.6 | 1.41e-07 | 0.00408 | 27.716 | 61.250 | 81 | 3.4504 | 2 | 0.082758 | 2 |
| dense | 1.48 | 10 | scaled | 2,160 | 1.856 | 1.562 | 79.3 | 1.36e-07 | 0.0032 | 26.545 | 60.000 | 101 | 3.7801 | 2 | 0.08796 | 2 |
| dense | 1.48 | 10 | radiation | 2,160 | 0.529 | 0.471 | 81.2 | 1.42e-07 | 5.47e-08 | 25.963 | 61.406 | 81 | 3.4804 | 2 | 0.083111 | 2 |
| dense | 1.48 | 10 | cell | 2,160 | 0.884 | 0.883 | 79.7 | 1.27e-07 | 1.7e-08 | 22.624 | 58.281 | 106 | 3.7875 | 4 | 0.095359 | 2 |
| radial | 1.32 | 10 | cell | 4,320 | 1.720 | 1.324 | 79.6 | 8.57e-08 | 0 | 3.9674 | 84.591 | 9 | 5.8984 | 4 | 0.028807 | 3 |
| radial | 1.32 | 10 | radiation | 4,320 | 0.992 | 0.782 | 79.9 | 8.75e-08 | 0 | 3.7572 | 87.421 | 6 | 5.9162 | 6 | 0.026036 | 3 |
| radial | 1.32 | 10 | scaled | 4,320 | 1.188 | 1.171 | 79.5 | 8.65e-08 | 0 | 3.8351 | 85.220 | 8 | 6.0983 | 6 | 0.026881 | 3 |
| radial | 1.32 | 10 | center | 4,320 | 0.856 | 0.789 | 79.7 | 8.78e-08 | 0 | 3.8613 | 87.264 | 6 | 5.916 | 6 | 0.026056 | 3 |
| mapped | 1.32 | 10 | center | 4,320 | 0.628 | 0.628 | 79.5 | 1.11e-07 | 0 | 3.2884 | 91.772 | 1 | 8.1526 | 3 | 0.026346 | 3 |
| mapped | 1.32 | 10 | scaled | 4,320 | 0.623 | 0.509 | 79.1 | 1.09e-07 | 0 | 3.4148 | 91.772 | 1 | 8.9023 | 3 | 0.027118 | 3 |
| mapped | 1.32 | 10 | radiation | 4,320 | 1.285 | 1.275 | 79.6 | 1.1e-07 | 0 | 3.2965 | 91.772 | 1 | 8.3139 | 3 | 0.026181 | 3 |
| mapped | 1.32 | 10 | cell | 4,320 | 1.102 | 0.868 | 79.5 | 1.07e-07 | 0 | 3.3319 | 91.772 | 1 | 9.1555 | 3 | 0.029218 | 3 |
| electric | 2.73 | 14 | cell | 5,520 | 2.000 | 1.487 | 86.9 | 1.94e-07 | 1.63e-07 | 4.383 | 88.730 | 2 | 3.5296 | 2 | 0.053674 | 2 |
| electric | 2.73 | 14 | radiation | 5,520 | 1.508 | 1.210 | 86.9 | 7.9e-08 | 3.09e-07 | 3.4604 | 93.333 | 1 | 3.0526 | 1 | 0.040677 | 2 |
| electric | 2.73 | 14 | scaled | 5,520 | 1.107 | 1.046 | 86.8 | 6.96e-08 | 0.00461 | 4.1262 | 90.159 | 2 | 3.3304 | 2 | 0.04741 | 2 |
| electric | 2.73 | 14 | center | 5,520 | 1.496 | 1.185 | 86.8 | 7.86e-08 | 0.00802 | 3.5962 | 92.540 | 1 | 3.052 | 1 | 0.042603 | 2 |
| magnetic | 2.73 | 14 | center | 11,040 | 4.488 | 1.941 | 86.5 | 1.59e-07 | 0.00793 | 5.7027 | 91.961 | 7 | 3.2348 | 1 | 0.048385 | 2 |
| magnetic | 2.73 | 14 | scaled | 11,040 | 1.369 | 0.985 | 86.5 | 1.39e-07 | 0.00469 | 6.5924 | 89.389 | 9 | 4.5134 | 4 | 0.05581 | 2 |
| magnetic | 2.73 | 14 | radiation | 11,040 | 2.010 | 1.513 | 86.6 | 1.63e-07 | 3.34e-07 | 5.3346 | 92.765 | 7 | 3.4812 | 3 | 0.046681 | 2 |
| magnetic | 2.73 | 14 | cell | 11,040 | 1.460 | 1.163 | 87.1 | 1.18e-07 | 1.6e-07 | 7.5069 | 88.103 | 11 | 4.937 | 5 | 0.063925 | 2 |
| dense | 2.73 | 14 | cell | 5,520 | 3.205 | 2.546 | 86.9 | 1.63e-07 | 2.3e-07 | 11.45 | 50.629 | 72 | 20.859 | 8 | 0.181 | 2 |
| dense | 2.73 | 14 | radiation | 5,520 | 1.155 | 1.154 | 87.0 | 1.79e-07 | 2.76e-07 | 23.474 | 54.717 | 60 | 20.21 | 8 | 0.1545 | 2 |
| dense | 2.73 | 14 | scaled | 5,520 | 1.748 | 1.724 | 86.4 | 1.8e-07 | 0.0118 | 18.707 | 52.516 | 70 | 20.365 | 8 | 0.1659 | 3 |
| dense | 2.73 | 14 | center | 5,520 | 1.235 | 1.180 | 86.6 | 1.76e-07 | 0.000678 | 22.043 | 54.874 | 59 | 20.175 | 8 | 0.1575 | 2 |
| mapped | 2.2 | 16 | center | 16,368 | 1.152 | 1.116 | 93.7 | 1.83e-07 | 0 | 1.0388 | 99.843 | 0 | 3.367 | 1 | 0.023578 | 3 |
| mapped | 2.2 | 16 | scaled | 16,368 | 1.184 | 1.184 | 94.0 | 1.7e-07 | 0 | 1.1362 | 99.687 | 0 | 3.7361 | 1 | 0.02477 | 3 |
| mapped | 2.2 | 16 | radiation | 16,368 | 0.978 | 0.978 | 94.7 | 1.81e-07 | 0 | 1.1321 | 99.687 | 0 | 3.7573 | 1 | 0.02206 | 3 |
| mapped | 2.2 | 16 | cell | 16,368 | 1.393 | 1.393 | 95.2 | 1.56e-07 | 0 | 1.187 | 99.687 | 0 | 3.9597 | 1 | 0.027156 | 3 |
| radial | 2.2 | 16 | cell | 16,368 | 1.730 | 1.730 | 95.1 | 1.69e-07 | 0 | 3.3281 | 91.406 | 1 | 5.0952 | 3 | 0.030122 | 3 |
| radial | 2.2 | 16 | radiation | 16,368 | 1.731 | 1.731 | 94.6 | 1.95e-07 | 0 | 2.7934 | 94.375 | 0 | 4.2638 | 2 | 0.025089 | 3 |
| radial | 2.2 | 16 | scaled | 16,368 | 1.556 | 1.492 | 93.2 | 1.8e-07 | 0 | 3.1743 | 92.969 | 1 | 4.7688 | 2 | 0.027759 | 3 |
| radial | 2.2 | 16 | center | 16,368 | 1.819 | 1.817 | 93.6 | 1.97e-07 | 0 | 2.6751 | 94.375 | 0 | 4.1858 | 2 | 0.026291 | 3 |

## Standard grids

| Medium | ka | Grid | Form | DOF | Wall s | CPU s | MiB | Residual | Balance | Worst dB | % ≤1 dB | >3 | Weak dB | Weak >3 | ΔF / peak | Alerts |
|:---|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | 1.48 | 16 / 26 | center | 32,160 | 4.142 | 4.092 | 133.8 | 1.43e-07 | 0.00247 | 0.18772 | 100.000 | 0 | 0.12511 | 0 | 0.0027039 | 1 |
| electric | 1.48 | 16 / 26 | radiation | 32,160 | 2.521 | 2.513 | 134.2 | 1.43e-07 | 7.27e-09 | 0.1961 | 100.000 | 0 | 0.13962 | 0 | 0.0026839 | 1 |
| electric | 1.48 | 16 / 26 | cell | 32,160 | 3.203 | 3.183 | 133.9 | 1.41e-07 | 7.64e-09 | 0.168 | 100.000 | 0 | 0.14257 | 0 | 0.0033804 | 2 |
| magnetic | 1.48 | 16 / 26 | cell | 64,320 | 4.186 | 4.171 | 168.1 | 1.53e-07 | 1.85e-08 | 0.29008 | 100.000 | 0 | 0.50997 | 0 | 0.0055279 | 3 |
| magnetic | 1.48 | 16 / 26 | radiation | 64,320 | 4.815 | 4.780 | 168.0 | 1.55e-07 | 1.93e-08 | 0.16635 | 100.000 | 0 | 0.34577 | 0 | 0.0044388 | 2 |
| magnetic | 1.48 | 16 / 26 | center | 64,320 | 22.438 | 7.588 | 167.7 | 1.55e-07 | 0.00253 | 0.15178 | 100.000 | 0 | 0.32506 | 0 | 0.0044765 | 2 |
| dense | 1.48 | 16 / 26 | center | 32,160 | 15.933 | 6.074 | 133.4 | 1.63e-07 | 0.00225 | 0.959 | 100.000 | 0 | 0.36742 | 0 | 0.011649 | 3 |
| dense | 1.48 | 16 / 26 | radiation | 32,160 | 8.709 | 5.810 | 134.6 | 1.63e-07 | 6.85e-09 | 0.93766 | 100.000 | 0 | 0.37195 | 0 | 0.011663 | 3 |
| dense | 1.48 | 16 / 26 | cell | 32,160 | 24.313 | 4.509 | 134.0 | 1.6e-07 | 5.85e-09 | 1.3612 | 99.219 | 0 | 0.50667 | 0 | 0.01501 | 3 |
| radial | 1.32 | 16 / 26 | cell | 64,320 | 21.176 | 8.776 | 167.0 | 5.83e-08 | 0 | 0.41581 | 100.000 | 0 | 1.3209 | 0 | 0.0021151 | 4 |
| radial | 1.32 | 16 / 26 | radiation | 64,320 | 15.004 | 8.982 | 167.3 | 5.77e-08 | 0 | 0.37504 | 100.000 | 0 | 1.273 | 0 | 0.001667 | 4 |
| radial | 1.32 | 16 / 26 | center | 64,320 | 16.174 | 7.968 | 166.7 | 5.77e-08 | 0 | 0.37324 | 100.000 | 0 | 1.2642 | 0 | 0.0016254 | 4 |
| mapped | 1.32 | 16 / 26 | center | 64,320 | 17.052 | 8.684 | 167.1 | 9.6e-08 | 0 | 0.20742 | 100.000 | 0 | 0.30343 | 0 | 0.0032242 | 4 |
| mapped | 1.32 | 16 / 26 | radiation | 64,320 | 23.594 | 9.160 | 167.9 | 9.59e-08 | 0 | 0.20803 | 100.000 | 0 | 0.32657 | 0 | 0.0032552 | 4 |
| mapped | 1.32 | 16 / 26 | cell | 64,320 | 16.818 | 6.717 | 167.1 | 9.7e-08 | 0 | 0.12881 | 100.000 | 0 | 0.35306 | 0 | 0.0039274 | 4 |
| electric | 2.73 | 16 / 26 | cell | 32,160 | 7.241 | 5.686 | 133.9 | 1.25e-07 | 1.25e-07 | 0.74345 | 100.000 | 0 | 0.5311 | 0 | 0.019022 | 3 |
| electric | 2.73 | 16 / 26 | radiation | 32,160 | 22.410 | 5.472 | 133.9 | 1.36e-07 | 1.43e-07 | 0.50524 | 100.000 | 0 | 0.46977 | 0 | 0.013834 | 3 |
| electric | 2.73 | 16 / 26 | center | 32,160 | 4.259 | 3.960 | 134.1 | 1.36e-07 | 0.00665 | 0.52985 | 100.000 | 0 | 0.55676 | 0 | 0.014442 | 3 |
| magnetic | 2.73 | 16 / 26 | center | 64,320 | 12.278 | 8.426 | 166.9 | 9.58e-08 | 0.00667 | 1.1011 | 99.518 | 0 | 1.3431 | 0 | 0.019898 | 4 |
| magnetic | 2.73 | 16 / 26 | radiation | 64,320 | 10.185 | 8.878 | 167.8 | 9.69e-08 | 1.73e-07 | 1.2179 | 99.839 | 0 | 1.5089 | 0 | 0.019529 | 4 |
| magnetic | 2.73 | 16 / 26 | cell | 64,320 | 14.915 | 9.066 | 166.8 | 8.39e-08 | 1.04e-07 | 1.5488 | 98.553 | 0 | 1.9748 | 0 | 0.026309 | 4 |
| dense | 2.73 | 16 / 26 | cell | 32,160 | 22.439 | 10.898 | 133.9 | 1.89e-07 | 1.22e-07 | 4.5432 | 73.899 | 11 | 12.196 | 7 | 0.04762 | 5 |
| dense | 2.73 | 16 / 26 | radiation | 32,160 | 12.311 | 7.958 | 134.2 | 1.95e-07 | 1.21e-07 | 4.9848 | 84.748 | 4 | 11.338 | 6 | 0.038655 | 5 |
| dense | 2.73 | 16 / 26 | center | 32,160 | 15.348 | 10.234 | 134.7 | 1.94e-07 | 0.00175 | 4.8509 | 86.164 | 4 | 11.079 | 5 | 0.03706 | 5 |
| mapped | 2.2 | 16 / 26 | center | 64,320 | 40.046 | 9.751 | 166.9 | 1.84e-07 | 0 | 0.28402 | 100.000 | 0 | 0.29399 | 0 | 0.010243 | 5 |
| mapped | 2.2 | 16 / 26 | radiation | 64,320 | 32.716 | 9.536 | 167.7 | 1.83e-07 | 0 | 0.32289 | 100.000 | 0 | 0.26849 | 0 | 0.0096346 | 5 |
| mapped | 2.2 | 16 / 26 | cell | 64,320 | 31.200 | 10.151 | 166.8 | 1.9e-07 | 0 | 0.329 | 100.000 | 0 | 0.30984 | 0 | 0.012085 | 5 |
| radial | 2.2 | 16 / 26 | cell | 64,320 | 54.623 | 13.781 | 167.8 | 8.63e-08 | 0 | 0.93066 | 100.000 | 0 | 1.1705 | 0 | 0.010585 | 6 |
| radial | 2.2 | 16 / 26 | radiation | 64,320 | 15.785 | 9.804 | 167.5 | 9.23e-08 | 0 | 0.6218 | 100.000 | 0 | 1.0636 | 0 | 0.0080734 | 6 |
| radial | 2.2 | 16 / 26 | center | 64,320 | 35.529 | 11.305 | 166.9 | 9.23e-08 | 0 | 0.56923 | 100.000 | 0 | 1.1352 | 0 | 0.0084235 | 6 |

## Fine grids

| Medium | ka | Grid | Form | DOF | Wall s | CPU s | MiB | Residual | Balance | Worst dB | % ≤1 dB | >3 | Weak dB | Weak >3 | ΔF / peak | Alerts |
|:---|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | 2.73 | 24 / 39 | center | 103,929 | 48.322 | 21.386 | 224.4 | 1.57e-07 | 0.00366 | 0.21383 | 100.000 | 0 | 0.2453 | 0 | 0.0055572 | 2 |
| electric | 2.73 | 24 / 39 | radiation | 103,929 | 78.658 | 27.549 | 224.5 | 1.57e-07 | 1.94e-08 | 0.19404 | 100.000 | 0 | 0.22766 | 0 | 0.0051366 | 2 |
| electric | 2.73 | 24 / 39 | cell | 103,929 | 42.161 | 22.747 | 224.9 | 1.51e-07 | 1.62e-08 | 0.34196 | 100.000 | 0 | 0.33779 | 0 | 0.007943 | 1 |
| magnetic | 2.73 | 24 / 39 | cell | 207,858 | 177.762 | 41.244 | 378.7 | 9.01e-08 | 1.94e-08 | 0.66193 | 100.000 | 0 | 0.83862 | 0 | 0.011425 | 3 |
| magnetic | 2.73 | 24 / 39 | radiation | 207,858 | 83.546 | 39.144 | 375.7 | 9.67e-08 | 2.37e-08 | 0.46096 | 100.000 | 0 | 0.57262 | 0 | 0.007607 | 3 |
| magnetic | 2.73 | 24 / 39 | center | 207,858 | 161.422 | 35.220 | 378.5 | 9.62e-08 | 0.00369 | 0.45915 | 100.000 | 0 | 0.52618 | 0 | 0.0080009 | 3 |
| dense | 1.48 | 24 / 39 | center | 103,929 | 113.985 | 19.492 | 224.0 | 8.65e-08 | 0.00116 | 0.30919 | 100.000 | 0 | 0.12871 | 0 | 0.0037567 | 3 |
| dense | 1.48 | 24 / 39 | radiation | 103,929 | 36.927 | 17.880 | 222.7 | 8.65e-08 | 4.07e-08 | 0.29548 | 100.000 | 0 | 0.12588 | 0 | 0.0037307 | 3 |
| dense | 1.48 | 24 / 39 | cell | 103,929 | 39.586 | 19.537 | 224.1 | 8.56e-08 | 4e-08 | 0.56663 | 100.000 | 0 | 0.19605 | 0 | 0.0055976 | 3 |
| dense | 2.73 | 24 / 39 | cell | 103,929 | 73.184 | 44.729 | 238.4 | 2e-07 | 7.27e-08 | 2.6398 | 95.912 | 0 | 8.9502 | 5 | 0.025951 | 3 |
| dense | 2.73 | 24 / 39 | radiation | 103,929 | 68.410 | 47.466 | 236.9 | 1.99e-07 | 1.12e-07 | 2.1645 | 97.327 | 0 | 9.9242 | 3 | 0.019123 | 3 |
| dense | 2.73 | 24 / 39 | center | 103,929 | 68.933 | 46.712 | 238.5 | 1.99e-07 | 0.00171 | 2.0771 | 97.484 | 0 | 9.4766 | 3 | 0.018453 | 3 |
| mapped | 2.2 | 24 / 39 | center | 207,858 | 26.773 | 23.147 | 368.8 | 1.97e-07 | 0 | 0.11434 | 100.000 | 0 | 0.30468 | 0 | 0.0037097 | 4 |
| mapped | 2.2 | 24 / 39 | radiation | 207,858 | 23.083 | 22.631 | 366.4 | 1.97e-07 | 0 | 0.11492 | 100.000 | 0 | 0.23418 | 0 | 0.0035076 | 4 |
| mapped | 2.2 | 24 / 39 | cell | 207,858 | 40.062 | 33.057 | 369.6 | 1.92e-07 | 0 | 0.11503 | 100.000 | 0 | 0.14643 | 0 | 0.004884 | 3 |
| radial | 2.2 | 24 / 39 | cell | 207,858 | 19.842 | 19.798 | 365.1 | 1.06e-07 | 0 | 0.29593 | 100.000 | 0 | 0.62479 | 0 | 0.0042655 | 4 |
| radial | 2.2 | 24 / 39 | radiation | 207,858 | 29.016 | 22.797 | 366.8 | 1.07e-07 | 0 | 0.20653 | 100.000 | 0 | 0.54559 | 0 | 0.0028929 | 4 |
| radial | 2.2 | 24 / 39 | center | 207,858 | 20.357 | 20.052 | 367.2 | 1.07e-07 | 0 | 0.22511 | 100.000 | 0 | 0.57895 | 0 | 0.0028751 | 4 |

## Reproduce in tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(for kd in 0 .21 .524; do nice -n 19 python -m checks.pulse_integral "$kd" || exit; done) >results/pulse_quadrature.jsonl
(
  nice -n 19 python -m checks.cell_pulse electric 1.48 10 center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 1.48 10 scaled --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 1.48 10 radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 1.48 10 cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 1.48 10 cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 1.48 10 radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 1.48 10 scaled --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 1.48 10 center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 1.48 10 center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 1.48 10 scaled --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 1.48 10 radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 1.48 10 cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 1.32 10 cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 1.32 10 radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 1.32 10 scaled --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 1.32 10 center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 1.32 10 center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 1.32 10 scaled --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 1.32 10 radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 1.32 10 cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 2.73 14 cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 2.73 14 radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 2.73 14 scaled --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 2.73 14 center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 2.73 14 center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 2.73 14 scaled --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 2.73 14 radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 2.73 14 cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 2.73 14 cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 2.73 14 radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 2.73 14 scaled --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 2.73 14 center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 2.2 16 center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 2.2 16 scaled --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 2.2 16 radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 2.2 16 cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 2.2 16 cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 2.2 16 radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 2.2 16 scaled --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 2.2 16 center --order 8 --subdivision 4 || exit
) >results/pulse_small.jsonl
(
  nice -n 19 python -m checks.cell_pulse electric 1.48 standard center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 1.48 standard radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 1.48 standard cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 1.48 standard cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 1.48 standard radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 1.48 standard center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 1.48 standard center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 1.48 standard radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 1.48 standard cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 1.32 standard cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 1.32 standard radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 1.32 standard center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 1.32 standard center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 1.32 standard radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 1.32 standard cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 2.73 standard cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 2.73 standard radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 2.73 standard center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 2.73 standard center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 2.73 standard radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 2.73 standard cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 2.73 standard cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 2.73 standard radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 2.73 standard center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 2.2 standard center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 2.2 standard radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 2.2 standard cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 2.2 standard cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 2.2 standard radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 2.2 standard center --order 8 --subdivision 4 || exit
) >results/pulse_normal.jsonl
(
  nice -n 19 python -m checks.cell_pulse electric 2.73 fine center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 2.73 fine radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse electric 2.73 fine cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 2.73 fine cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 2.73 fine radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse magnetic 2.73 fine center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 1.48 fine center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 1.48 fine radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 1.48 fine cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 2.73 fine cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 2.73 fine radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse dense 2.73 fine center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 2.2 fine center --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 2.2 fine radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse mapped 2.2 fine cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 2.2 fine cell --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 2.2 fine radiation --order 8 --subdivision 4 || exit
  nice -n 19 python -m checks.cell_pulse radial 2.2 fine center --order 8 --subdivision 4 || exit
) >results/pulse_fine.jsonl
python -m checks.pulse_report --normal --fine
~~~
