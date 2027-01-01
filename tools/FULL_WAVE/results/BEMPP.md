# Cross-check with Bempp-cl

At 1.04 GHz, compare all four complex channels at 48 directions on an asymmetric skewed brick and an open folded sheet. Include monostatic scattering and a bistatic cut at fixed transmit azimuth 7° and elevation 23°. Use the same input geometry throughout. Each red split replaces every planar triangle with four children. No shape approximation changes in that sequence.

The external route in [bem_trial.py](../checks/bem_trial.py) uses [Bempp-cl 0.4.2](https://github.com/bempp/bempp-cl) (MIT license) for mesh topology, RWGs, singular and regular quadrature, traces and radiation. It imports no solver code. Dense complex double solve by SciPy. Project the incoming n × E onto SNC tests, use negative wavenumbers for exp(+jωt) and independently form the bistatic far field and the transpose reaction. The formulas for the local wall terms and the transmission block coupling are shared with FULL_WAVE. Those choices and the common linear basis can give the two programs a common bias.

* metal and fold use the electric field equation for a closed PEC and an open PEC. Film uses the fold with (123-19j) Ω across the current jump.
* wall uses the brick with an opaque impedance of (89+35j) Ω. Bulk uses εᵣ = (2.46-0.065j), μᵣ = (1.27-0.034j) inside the brick.

bem-L-Q uses L red splits, regular degree Q and singular order Q+1. fw-L-normal and fw-L-high use the same triangles and both production integration settings with double factors and one excitation per incident polarization. Standard and fine call the public API independently for each cut. These calls include automatic remeshing, all defaults for that quality and the usual combined equation on closed PEC.

The finer of two Bempp meshes supplies an independent calculation. Absolute physical errors remain unknown. Verify changes within the external calculation as well. The tables retain [every amplitude](bem_fields.csv) and [every change over 1 dB](bem_misses.csv). Use the reference peak within each cut and case, over all four polarizations. Separate weak samples below −40 dB from samples through the floor. ΔF is maximum absolute complex error divided by that peak.

## Independent mesh checks

| Case | Run | Reference | Cut | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF |
|:---|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| metal | bem-2-6 | bem-3-6 | mono | 192 | 100.00% | 0 | 0.64543 | 0 | 0 | 0 | 0.007718 |
| metal | bem-2-6 | bem-3-6 | bi | 192 | 100.00% | 0 | 0.54517 | 0 | 0 | 0 | 0.01305 |
| metal | standard | bem-3-6 | mono | 192 | 100.00% | 0 | 0.26931 | 0 | 0 | 0 | 0.003513 |
| metal | standard | bem-3-6 | bi | 192 | 100.00% | 0 | 0.21626 | 0 | 0 | 0 | 0.005575 |
| metal | fine | bem-3-6 | mono | 192 | 100.00% | 0 | 0.32896 | 0 | 0 | 0 | 0.003914 |
| metal | fine | bem-3-6 | bi | 192 | 100.00% | 0 | 0.23252 | 0 | 0 | 0 | 0.006599 |
| metal | standard | fine | mono | 192 | 100.00% | 0 | 0.06017 | 0 | 0 | 0 | 0.0005886 |
| metal | standard | fine | bi | 192 | 100.00% | 0 | 0.045906 | 0 | 0 | 0 | 0.001248 |
| fold | bem-2-6 | bem-3-6 | mono | 190 | 100.00% | 0 | 0.80567 | 2 | 0 | 0.29309 | 0.02375 |
| fold | bem-2-6 | bem-3-6 | bi | 192 | 98.96% | 1 | 4.2412 | 0 | 0 | 0 | 0.02834 |
| fold | standard | bem-3-6 | mono | 190 | 100.00% | 0 | 0.75853 | 2 | 0 | 0.19552 | 0.01622 |
| fold | standard | bem-3-6 | bi | 192 | 98.96% | 1 | 3.0941 | 0 | 0 | 0 | 0.01892 |
| fold | fine | bem-3-6 | mono | 190 | 100.00% | 0 | 0.79996 | 2 | 0 | 0.26076 | 0.01724 |
| fold | fine | bem-3-6 | bi | 192 | 98.96% | 1 | 3.2144 | 0 | 0 | 0 | 0.02145 |
| fold | standard | fine | mono | 190 | 100.00% | 0 | 0.079954 | 2 | 0 | 0.09792 | 0.001798 |
| fold | standard | fine | bi | 192 | 100.00% | 0 | 0.12025 | 0 | 0 | 0 | 0.003072 |
| film | bem-2-6 | bem-3-6 | mono | 190 | 100.00% | 0 | 0.97946 | 2 | 0 | 2.2475 | 0.02216 |
| film | bem-2-6 | bem-3-6 | bi | 192 | 98.44% | 0 | 1.1878 | 0 | 0 | 0 | 0.05482 |
| film | standard | bem-3-6 | mono | 190 | 100.00% | 0 | 0.49151 | 2 | 0 | 1.5345 | 0.01412 |
| film | standard | bem-3-6 | bi | 192 | 100.00% | 0 | 0.64469 | 0 | 0 | 0 | 0.03189 |
| film | fine | bem-3-6 | mono | 190 | 100.00% | 0 | 0.59217 | 2 | 0 | 1.7306 | 0.01727 |
| film | fine | bem-3-6 | bi | 192 | 100.00% | 0 | 0.65774 | 0 | 0 | 0 | 0.03748 |
| film | standard | fine | mono | 190 | 100.00% | 0 | 0.10066 | 2 | 0 | 0.19616 | 0.00328 |
| film | standard | fine | bi | 192 | 100.00% | 0 | 0.099081 | 0 | 0 | 0 | 0.005406 |
| wall | bem-2-6 | bem-3-6 | mono | 192 | 100.00% | 0 | 0.55765 | 0 | 0 | 0 | 0.01704 |
| wall | bem-2-6 | bem-3-6 | bi | 192 | 100.00% | 0 | 0.76246 | 0 | 0 | 0 | 0.01526 |
| wall | standard | bem-3-6 | mono | 192 | 100.00% | 0 | 0.21306 | 0 | 0 | 0 | 0.00647 |
| wall | standard | bem-3-6 | bi | 192 | 100.00% | 0 | 0.23001 | 0 | 0 | 0 | 0.006097 |
| wall | fine | bem-3-6 | mono | 192 | 100.00% | 0 | 0.24549 | 0 | 0 | 0 | 0.007655 |
| wall | fine | bem-3-6 | bi | 192 | 100.00% | 0 | 0.26587 | 0 | 0 | 0 | 0.007199 |
| wall | standard | fine | mono | 192 | 100.00% | 0 | 0.039169 | 0 | 0 | 0 | 0.001204 |
| wall | standard | fine | bi | 192 | 100.00% | 0 | 0.035858 | 0 | 0 | 0 | 0.001095 |
| bulk | bem-2-6 | bem-3-6 | mono | 178 | 100.00% | 0 | 0.56806 | 14 | 0 | 1.0741 | 0.003951 |
| bulk | bem-2-6 | bem-3-6 | bi | 190 | 100.00% | 0 | 0.43491 | 2 | 0 | 0.34624 | 0.002472 |
| bulk | standard | bem-3-6 | mono | 178 | 100.00% | 0 | 0.1005 | 14 | 0 | 0.21272 | 0.0007237 |
| bulk | standard | bem-3-6 | bi | 190 | 100.00% | 0 | 0.083313 | 2 | 0 | 0.047028 | 0.0003655 |
| bulk | fine | bem-3-6 | mono | 178 | 100.00% | 0 | 0.099332 | 14 | 0 | 0.21488 | 0.0008482 |
| bulk | fine | bem-3-6 | bi | 190 | 100.00% | 0 | 0.089308 | 2 | 0 | 0.042209 | 0.0003643 |
| bulk | standard | fine | mono | 178 | 100.00% | 0 | 0.0091649 | 14 | 0 | 0.013757 | 0.0001245 |
| bulk | standard | fine | bi | 190 | 100.00% | 0 | 0.005995 | 2 | 0 | 0.0048194 | 4.272e-05 |

## Same triangles

| Case | Run | Reference | Cut | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF |
|:---|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| metal | bem-2-4 | bem-2-6 | mono | 192 | 100.00% | 0 | 0.00086795 | 0 | 0 | 0 | 1.625e-05 |
| metal | bem-2-4 | bem-2-6 | bi | 192 | 100.00% | 0 | 0.0012189 | 0 | 0 | 0 | 1.43e-05 |
| metal | fw-2-normal | bem-2-6 | mono | 192 | 100.00% | 0 | 0.0097083 | 0 | 0 | 0 | 4.214e-05 |
| metal | fw-2-normal | bem-2-6 | bi | 192 | 100.00% | 0 | 0.010569 | 0 | 0 | 0 | 4.825e-05 |
| metal | fw-2-high | bem-2-6 | mono | 192 | 100.00% | 0 | 0.00016789 | 0 | 0 | 0 | 1.581e-06 |
| metal | fw-2-high | bem-2-6 | bi | 192 | 100.00% | 0 | 0.00023249 | 0 | 0 | 0 | 1.752e-06 |
| metal | bem-3-4 | bem-3-6 | mono | 192 | 100.00% | 0 | 0.00039051 | 0 | 0 | 0 | 8.141e-06 |
| metal | bem-3-4 | bem-3-6 | bi | 192 | 100.00% | 0 | 0.00053053 | 0 | 0 | 0 | 9.008e-06 |
| metal | fw-3-normal | bem-3-6 | mono | 192 | 100.00% | 0 | 0.0021648 | 0 | 0 | 0 | 2.075e-05 |
| metal | fw-3-normal | bem-3-6 | bi | 192 | 100.00% | 0 | 0.0019815 | 0 | 0 | 0 | 2.222e-05 |
| metal | fw-3-high | bem-3-6 | mono | 192 | 100.00% | 0 | 5.1365e-05 | 0 | 0 | 0 | 6.243e-07 |
| metal | fw-3-high | bem-3-6 | bi | 192 | 100.00% | 0 | 6.126e-05 | 0 | 0 | 0 | 7.071e-07 |
| fold | bem-2-4 | bem-2-6 | mono | 190 | 100.00% | 0 | 0.00073588 | 2 | 0 | 0.00084702 | 2.195e-05 |
| fold | bem-2-4 | bem-2-6 | bi | 192 | 100.00% | 0 | 0.0015659 | 0 | 0 | 0 | 2.846e-05 |
| fold | fw-2-normal | bem-2-6 | mono | 190 | 100.00% | 0 | 0.0057053 | 2 | 0 | 0.0001647 | 3.185e-05 |
| fold | fw-2-normal | bem-2-6 | bi | 192 | 100.00% | 0 | 0.016135 | 0 | 0 | 0 | 5.511e-05 |
| fold | fw-2-high | bem-2-6 | mono | 190 | 100.00% | 0 | 9.5547e-05 | 2 | 0 | 7.7347e-05 | 1.294e-06 |
| fold | fw-2-high | bem-2-6 | bi | 192 | 100.00% | 0 | 0.00020465 | 0 | 0 | 0 | 1.609e-06 |
| fold | bem-3-4 | bem-3-6 | mono | 190 | 100.00% | 0 | 0.00046036 | 2 | 0 | 0.00047957 | 1.323e-05 |
| fold | bem-3-4 | bem-3-6 | bi | 192 | 100.00% | 0 | 0.00075922 | 0 | 0 | 0 | 1.943e-05 |
| fold | fw-3-normal | bem-3-6 | mono | 190 | 100.00% | 0 | 0.0018814 | 2 | 0 | 0.00026537 | 1.366e-05 |
| fold | fw-3-normal | bem-3-6 | bi | 192 | 100.00% | 0 | 0.0021421 | 0 | 0 | 0 | 1.86e-05 |
| fold | fw-3-high | bem-3-6 | mono | 190 | 100.00% | 0 | 5.1307e-05 | 2 | 0 | 4.483e-05 | 7.414e-07 |
| fold | fw-3-high | bem-3-6 | bi | 192 | 100.00% | 0 | 6.5143e-05 | 0 | 0 | 0 | 1.017e-06 |
| film | bem-2-4 | bem-2-6 | mono | 190 | 100.00% | 0 | 0.0008869 | 2 | 0 | 0.0020919 | 1.848e-05 |
| film | bem-2-4 | bem-2-6 | bi | 192 | 100.00% | 0 | 0.00054704 | 0 | 0 | 0 | 3.723e-05 |
| film | fw-2-normal | bem-2-6 | mono | 190 | 100.00% | 0 | 0.0020391 | 2 | 0 | 0.014658 | 3.548e-05 |
| film | fw-2-normal | bem-2-6 | bi | 192 | 100.00% | 0 | 0.0048131 | 0 | 0 | 0 | 6.639e-05 |
| film | fw-2-high | bem-2-6 | mono | 190 | 100.00% | 0 | 8.3881e-05 | 2 | 0 | 0.00028139 | 1.672e-06 |
| film | fw-2-high | bem-2-6 | bi | 192 | 100.00% | 0 | 7.2958e-05 | 0 | 0 | 0 | 1.308e-06 |
| film | bem-3-4 | bem-3-6 | mono | 190 | 100.00% | 0 | 0.00066007 | 2 | 0 | 0.0012327 | 1.336e-05 |
| film | bem-3-4 | bem-3-6 | bi | 192 | 100.00% | 0 | 0.00034278 | 0 | 0 | 0 | 2.495e-05 |
| film | fw-3-normal | bem-3-6 | mono | 190 | 100.00% | 0 | 0.00088886 | 2 | 0 | 0.0044756 | 1.252e-05 |
| film | fw-3-normal | bem-3-6 | bi | 192 | 100.00% | 0 | 0.0011878 | 0 | 0 | 0 | 1.894e-05 |
| film | fw-3-high | bem-3-6 | mono | 190 | 100.00% | 0 | 6.5324e-05 | 2 | 0 | 0.00011041 | 1.003e-06 |
| film | fw-3-high | bem-3-6 | bi | 192 | 100.00% | 0 | 1.8759e-05 | 0 | 0 | 0 | 7.705e-07 |
| wall | bem-2-4 | bem-2-6 | mono | 192 | 100.00% | 0 | 0.0061581 | 0 | 0 | 0 | 3.654e-05 |
| wall | bem-2-4 | bem-2-6 | bi | 192 | 100.00% | 0 | 0.0035825 | 0 | 0 | 0 | 2.254e-05 |
| wall | fw-2-normal | bem-2-6 | mono | 192 | 100.00% | 0 | 0.00052931 | 0 | 0 | 0 | 9.156e-06 |
| wall | fw-2-normal | bem-2-6 | bi | 192 | 100.00% | 0 | 0.00031809 | 0 | 0 | 0 | 5.673e-06 |
| wall | fw-2-high | bem-2-6 | mono | 192 | 100.00% | 0 | 0.00035385 | 0 | 0 | 0 | 6.385e-06 |
| wall | fw-2-high | bem-2-6 | bi | 192 | 100.00% | 0 | 0.00048393 | 0 | 0 | 0 | 2.507e-06 |
| wall | bem-3-4 | bem-3-6 | mono | 192 | 100.00% | 0 | 0.0028446 | 0 | 0 | 0 | 1.975e-05 |
| wall | bem-3-4 | bem-3-6 | bi | 192 | 100.00% | 0 | 0.00086832 | 0 | 0 | 0 | 1.229e-05 |
| wall | fw-3-normal | bem-3-6 | mono | 192 | 100.00% | 0 | 0.00030169 | 0 | 0 | 0 | 6.846e-06 |
| wall | fw-3-normal | bem-3-6 | bi | 192 | 100.00% | 0 | 0.00036746 | 0 | 0 | 0 | 4.108e-06 |
| wall | fw-3-high | bem-3-6 | mono | 192 | 100.00% | 0 | 0.00018184 | 0 | 0 | 0 | 3.089e-06 |
| wall | fw-3-high | bem-3-6 | bi | 192 | 100.00% | 0 | 0.00031301 | 0 | 0 | 0 | 1.554e-06 |
| bulk | bem-2-4 | bem-2-6 | mono | 178 | 100.00% | 0 | 0.091061 | 14 | 0 | 0.23796 | 0.0002439 |
| bulk | bem-2-4 | bem-2-6 | bi | 190 | 100.00% | 0 | 0.039413 | 2 | 0 | 0.010573 | 0.0001119 |
| bulk | fw-2-normal | bem-2-6 | mono | 178 | 100.00% | 0 | 0.0088456 | 14 | 0 | 0.015658 | 5.101e-05 |
| bulk | fw-2-normal | bem-2-6 | bi | 190 | 100.00% | 0 | 0.0028237 | 2 | 0 | 0.003134 | 1.345e-05 |
| bulk | fw-2-high | bem-2-6 | mono | 178 | 100.00% | 0 | 0.011353 | 14 | 0 | 0.032259 | 3.13e-05 |
| bulk | fw-2-high | bem-2-6 | bi | 190 | 100.00% | 0 | 0.0019396 | 2 | 0 | 0.0014199 | 8.861e-06 |
| bulk | bem-3-4 | bem-3-6 | mono | 178 | 100.00% | 0 | 0.041821 | 14 | 0 | 0.094763 | 0.000124 |
| bulk | bem-3-4 | bem-3-6 | bi | 190 | 100.00% | 0 | 0.018364 | 2 | 0 | 0.0061766 | 4.917e-05 |
| bulk | fw-3-normal | bem-3-6 | mono | 178 | 100.00% | 0 | 0.0041377 | 14 | 0 | 0.012113 | 3.083e-05 |
| bulk | fw-3-normal | bem-3-6 | bi | 190 | 100.00% | 0 | 0.0011702 | 2 | 0 | 0.0012049 | 6.998e-06 |
| bulk | fw-3-high | bem-3-6 | mono | 178 | 100.00% | 0 | 0.0047418 | 14 | 0 | 0.012584 | 1.592e-05 |
| bulk | fw-3-high | bem-3-6 | bi | 190 | 100.00% | 0 | 0.00090555 | 2 | 0 | 0.00059006 | 4.396e-06 |

## Computational checks

AMD EPYC 9V74 80-Core Processor, Linux x64, four-core quota, 4 BLAS and kernel workers. Elapsed time includes all projections, the two cuts and the field save. The external route runs in a single process. Early calls include Numba compilation. Fixed meshes share one process per shape and public runs have one process per call pair. RSS is the process high-water mark including earlier calculations in that process. Residual is a relative linear-system check, reciprocity is monostatic cross-channel discrepancy relative to the peak. Far is the disagreement between direct radiation and receive projections in Bempp, relative to bistatic peak. These timings have different work per case.

| Case | Run | Unknowns | Wall s | CPU s | MiB | Residual | Reciprocity | Far |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| metal | bem-2-4 | 288 | 130.739 | 132.124 | 564.0 | 3.77e-15 | 3.513e-07 | 1.292e-15 |
| metal | bem-2-6 | 288 | 20.517 | 43.041 | 863.0 | 4.004e-15 | 2.402e-08 | 1.212e-15 |
| metal | bem-3-4 | 1,152 | 34.395 | 86.705 | 931.3 | 8.481e-15 | 7.527e-08 | 2.465e-15 |
| metal | bem-3-6 | 1,152 | 106.816 | 229.446 | 1179.2 | 8.546e-15 | 4.087e-09 | 2.08e-15 |
| metal | fw-2-normal | 288 | 0.943 | 2.199 | 69.5 | 2.105e-15 | 4.467e-05 | – |
| metal | fw-2-high | 288 | 1.902 | 5.479 | 70.1 | 2.165e-15 | 5.392e-07 | – |
| metal | fw-3-normal | 1,152 | 3.073 | 8.366 | 123.6 | 3.855e-15 | 7.615e-06 | – |
| metal | fw-3-high | 1,152 | 5.146 | 15.265 | 123.6 | 3.725e-15 | 7.696e-08 | – |
| metal | standard | 3,087 | 17.375 | 44.340 | 326.0 | 1.87e-10 | 1.7e-05 | – |
| metal | fine | 6,978 | 149.319 | 431.058 | 1265.3 | 8.589e-14 | 5.215e-06 | – |
| fold | bem-2-4 | 128 | 2.473 | 4.857 | 564.0 | 7.967e-15 | 1.078e-07 | 5.492e-16 |
| fold | bem-2-6 | 128 | 9.431 | 21.649 | 866.1 | 8.269e-15 | 7.346e-10 | 4.517e-16 |
| fold | bem-3-4 | 544 | 14.269 | 31.203 | 931.3 | 1.938e-14 | 2.353e-08 | 1.351e-15 |
| fold | bem-3-6 | 544 | 53.472 | 112.389 | 1179.2 | 1.974e-14 | 2.501e-10 | 1.304e-15 |
| fold | fw-2-normal | 128 | 0.719 | 1.440 | 65.3 | 6.192e-15 | 1.065e-05 | – |
| fold | fw-2-high | 128 | 1.388 | 3.464 | 65.3 | 6.977e-15 | 6.379e-07 | – |
| fold | fw-3-normal | 544 | 1.668 | 3.179 | 80.1 | 1.511e-14 | 2.943e-06 | – |
| fold | fw-3-high | 544 | 2.035 | 5.719 | 80.3 | 1.482e-14 | 1.669e-07 | – |
| fold | standard | 3,118 | 14.339 | 40.554 | 323.1 | 1.834e-13 | 8.057e-08 | – |
| fold | fine | 5,591 | 99.790 | 266.302 | 846.7 | 3.348e-12 | 3.488e-10 | – |
| film | bem-2-4 | 128 | 40.611 | 39.731 | 628.0 | 2.632e-15 | 1.818e-07 | 5.1e-16 |
| film | bem-2-6 | 128 | 11.645 | 24.882 | 866.1 | 2.865e-15 | 1.815e-09 | 5.035e-16 |
| film | bem-3-4 | 544 | 18.534 | 38.449 | 931.3 | 6.448e-15 | 3.876e-08 | 1.037e-15 |
| film | bem-3-6 | 544 | 50.134 | 103.553 | 1179.2 | 6.499e-15 | 4.658e-10 | 1.018e-15 |
| film | fw-2-normal | 128 | 0.361 | 0.877 | 65.6 | 2.625e-15 | 1.854e-05 | – |
| film | fw-2-high | 128 | 1.157 | 2.556 | 65.6 | 2.663e-15 | 6.273e-07 | – |
| film | fw-3-normal | 544 | 0.967 | 2.513 | 80.5 | 5.71e-15 | 5.27e-06 | – |
| film | fw-3-high | 544 | 2.618 | 6.212 | 80.6 | 5.993e-15 | 1.734e-07 | – |
| film | standard | 3,118 | 13.396 | 37.335 | 323.0 | 2.022e-11 | 1.179e-07 | – |
| film | fine | 5,591 | 80.347 | 213.455 | 846.5 | 4.236e-11 | 5.831e-10 | – |
| wall | bem-2-4 | 576 | 132.039 | 145.811 | 852.0 | 2.221e-15 | 2.175e-06 | 1.364e-15 |
| wall | bem-2-6 | 576 | 47.252 | 108.575 | 866.7 | 2.32e-15 | 1.068e-07 | 1.815e-15 |
| wall | bem-3-4 | 2,304 | 76.623 | 169.989 | 1163.0 | 3.021e-15 | 6.217e-07 | 3.003e-15 |
| wall | bem-3-6 | 2,304 | 327.212 | 702.272 | 1179.2 | 3.03e-15 | 3.222e-08 | 2.574e-15 |
| wall | fw-2-normal | 576 | 1.857 | 4.762 | 81.7 | 1.601e-15 | 1.573e-06 | – |
| wall | fw-2-high | 576 | 5.158 | 14.796 | 81.8 | 1.607e-15 | 1.061e-07 | – |
| wall | fw-3-normal | 2,304 | 7.336 | 22.019 | 287.2 | 2.191e-15 | 5.759e-07 | – |
| wall | fw-3-high | 2,304 | 16.581 | 51.039 | 287.3 | 2.225e-15 | 4.183e-08 | – |
| wall | standard | 6,174 | 66.078 | 193.254 | 1003.1 | 7.413e-12 | 2.523e-08 | – |
| wall | fine | 13,956 | 518.697 | 1595.077 | 4661.4 | 2.228e-11 | 1.394e-09 | – |
| bulk | bem-2-4 | 576 | 27.561 | 59.591 | 859.6 | 4.27e-15 | 1.095e-05 | 1.861e-15 |
| bulk | bem-2-6 | 576 | 107.575 | 249.892 | 868.1 | 4.248e-15 | 4.874e-07 | 2.266e-15 |
| bulk | bem-3-4 | 2,304 | 177.539 | 409.057 | 1179.2 | 9.256e-15 | 4.649e-06 | 4.883e-15 |
| bulk | bem-3-6 | 2,304 | 558.177 | 1314.731 | 1179.2 | 9.237e-15 | 2.422e-07 | 3.931e-15 |
| bulk | fw-2-normal | 576 | 3.741 | 7.502 | 82.0 | 3.328e-15 | 3.289e-06 | – |
| bulk | fw-2-high | 576 | 11.235 | 31.693 | 82.0 | 3.606e-15 | 5.461e-07 | – |
| bulk | fw-3-normal | 2,304 | 8.400 | 22.532 | 288.2 | 3.495e-15 | 1.123e-06 | – |
| bulk | fw-3-high | 2,304 | 34.531 | 99.434 | 288.3 | 3.468e-15 | 2.252e-07 | – |
| bulk | standard | 6,174 | 74.752 | 232.533 | 1289.9 | 1.542e-10 | 3.832e-07 | – |
| bulk | fine | 13,956 | 499.597 | 1735.136 | 6225.2 | 1.802e-13 | 5.255e-08 | – |

## Alerts

None.

## Repeat in tools/FULL_WAVE

Use the test environment in [bempp.jsonl](bempp.jsonl) and [bem_compare.jsonl](bem_compare.jsonl). The first command installs optional test dependencies under scratch only. For a report from archived fields, run only the last command without `--collect`.

~~~bash
python -m pip install --target scratch/bemlib --disable-pip-version-check --no-compile --no-cache-dir --only-binary=:all: --no-deps bempp-cl==0.4.2 numba==0.63.1 llvmlite==0.46.0 meshio==5.3.5 rich==14.2.0 markdown-it-py==4.0.0 mdurl==0.1.2 pygments==2.19.2
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
PYTHONPATH=scratch/bemlib NUMBA_CACHE_DIR="$PWD/scratch/bemcache" NUMBA_NUM_THREADS=4 python -m checks.bem_trial >results/bempp.jsonl
(
for kind in metal fold film wall bulk; do
  python -m checks.bem_compare --kinds "$kind" --public || exit
  for mode in standard fine; do
    python -m checks.bem_compare --kinds "$kind" --levels --public "$mode" || exit
  done
done
) >results/bem_compare.jsonl
python -m checks.bem_report --collect
~~~
