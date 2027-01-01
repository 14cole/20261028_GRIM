# Volume polarization iteration

Linux x64, AMD EPYC 9V74 80-Core Processor. One BLAS and native worker per process, running at low priority with other CPU workloads on a four-core quota. Time from the solve request to the returned field. No power check. Use process CPU times to interpret these shared-host measurements. Both wall and CPU times can change with the host load. RSS includes the independent reference and interpreter. Each invocation uses a fresh process.

Compare [four constant media](ELECTRICAL.md) with [two nonuniform spherical media](PULSE.md) at k₀a = 2.2 for the latter. The mapped medium is anisotropic. Use both incident polarizations of the same fixed transmitter and score all four transmit and receive pairs at 168 directions. Use 16 and 24 cells across the diameter, with exact fractions and no extrapolation. The design isolates iteration error on fixed grids, which can be too coarse for physical interpretation.

## Baseline profile

GMRES uses a left block diagonal preconditioner and restarts at 30. Sum over both right-hand sides, excluding the final independent residual check. The system timer covers the polarization interaction through the Fourier convolution. Other includes orthogonalization, residual accounting and workspace. All times in this table are CPU seconds.

| Medium | Grid | Unknowns | Public solve | Iteration | System | Precondition | Other | System % | Products |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | 16 | 8,184 | 0.7536 | 0.2205 | 0.184 | 0.006271 | 0.03028 | 83.43 | 46 |
| magnetic | 16 | 16,368 | 1.756 | 1.005 | 0.9091 | 0.01992 | 0.07616 | 90.44 | 50 |
| dense | 16 | 8,184 | 2.017 | 1.32 | 1.061 | 0.04009 | 0.2194 | 80.35 | 124 |
| loss | 16 | 16,368 | 1.953 | 1.463 | 1.291 | 0.02814 | 0.1437 | 88.25 | 116 |
| radial | 16 | 16,368 | 2.425 | 1.511 | 1.328 | 0.03844 | 0.1446 | 87.89 | 42 |
| mapped | 16 | 16,368 | 2.631 | 1.522 | 1.353 | 0.02881 | 0.1409 | 88.85 | 44 |
| electric | 24 | 25,512 | 2.882 | 1.783 | 1.626 | 0.03819 | 0.119 | 91.18 | 46 |
| magnetic | 24 | 51,024 | 4.466 | 3.075 | 2.867 | 0.05587 | 0.1514 | 93.26 | 52 |
| dense | 24 | 25,512 | 5.841 | 4.96 | 4.448 | 0.08316 | 0.4293 | 89.67 | 133 |
| loss | 24 | 51,024 | 10.1 | 8.222 | 7.48 | 0.1564 | 0.5853 | 90.98 | 118 |
| radial | 24 | 51,024 | 6.19 | 4.561 | 4.235 | 0.08861 | 0.238 | 92.84 | 44 |
| mapped | 24 | 51,024 | 4.671 | 2.436 | 2.223 | 0.05029 | 0.1629 | 91.25 | 45 |

## Alternatives

GM12 and GM20 shorten the Arnoldi basis at a similar maximum product count. BiCGSTAB uses the same diagonal preconditioner. COCG and COCR use three-term recurrences with a transpose bilinear form. Split the volume Green tensor as K = s I + K′, with s the self interaction. Let H = (I − sχ)⁻¹χ. In field variables the equation is (I − K′ H) u = uᵢ and the polarization is H u. The form with weight diag(I, −I) H makes that equation transpose symmetric. The minus sign applies to magnetic components. Neither the inverse of χ nor a conjugation is required. A vanishing bilinear form can cause breakdown. For every method recompute the full Euclidean residual of the original linear system before accepting the field.

CPU and memory ratios use corresponding GMRES runs on each grid. Report medians and extremes across completed pairs and count refusals. Product counts cover successful jobs only. Ratios are descriptive on a shared machine. ΔF compares all complex samples with GMRES, normalized to its peak. The dB comparison excludes exact polarization zeros.

| Method | Runs | Refused | System products | CPU ratio | CPU range | RSS ratio | RSS range | Max ΔF | Max change dB |
|:---|---:|---:|---:|---:|:---|---:|:---|---:|---:|
| gmres | 12 | 0 | 860 | 1.000 | 1.000–1.000 | 1.000 | 1.000–1.000 | 0 | 0 |
| cocg | 12 | 0 | 827 | 0.890 | 0.468–2.515 | 0.953 | 0.903–0.978 | 2.96e-07 | 0.000194 |
| cocr | 12 | 0 | 809 | 0.979 | 0.408–2.259 | 0.953 | 0.911–0.983 | 2.964e-07 | 0.0001912 |
| bicgstab | 12 | 0 | 1165 | 1.570 | 0.553–2.097 | 0.927 | 0.848–0.984 | 2.979e-07 | 0.0004672 |
| gm12 | 12 | 0 | 1207 | 1.096 | 0.710–2.315 | 0.953 | 0.896–0.984 | 5.027e-07 | 0.0003943 |
| gm20 | 12 | 0 | 1011 | 1.180 | 0.541–2.883 | 0.978 | 0.937–0.988 | 4.285e-07 | 0.0003176 |

## Individual runs

Give the largest absolute error against the smooth-sphere series through −40 dB from its peak, and separately for weaker nonzero channels. Show zero if no weak finite amplitudes are present. Report leakage in meters where the exact response is zero. Iteration is CPU seconds. The series comparison also reflects faceting.

| Medium and grid | Method | Wall s | CPU s | MiB | Products | Iteration | Residual | ΔF | Worst dB | Weak dB | Null m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric-16 | gmres | 0.758 | 0.754 | 82.3 | 46 | 0.221 | 9.421e-08 | 0 | 2.8741 | 2.5264 | 0.0005728 |
| magnetic-16 | gmres | 4.477 | 1.756 | 90.8 | 50 | 1.005 | 1.806e-07 | 0 | 4.295 | 2.6994 | 0.0006314 |
| dense-16 | gmres | 2.078 | 2.017 | 82.7 | 124 | 1.320 | 1.77e-07 | 0 | 26.4 | 18.924 | 0.004736 |
| loss-16 | gmres | 1.961 | 1.953 | 91.6 | 116 | 1.463 | 1.841e-07 | 0 | 3.9832 | 0 | 0.00195 |
| radial-16 | gmres | 3.009 | 2.425 | 90.1 | 42 | 1.511 | 1.975e-07 | 0 | 2.6751 | 4.1858 | 0.0003303 |
| mapped-16 | gmres | 8.636 | 2.631 | 90.6 | 44 | 1.522 | 1.831e-07 | 0 | 1.0388 | 3.367 | 0.0002675 |
| electric-24 | gmres | 3.642 | 2.882 | 102.9 | 46 | 1.783 | 1.31e-07 | 0 | 1.579 | 1.4767 | 0.0002926 |
| magnetic-24 | gmres | 6.953 | 4.466 | 130.4 | 52 | 3.075 | 9.506e-08 | 0 | 2.118 | 1.3412 | 0.0003125 |
| dense-24 | gmres | 6.361 | 5.841 | 104.6 | 133 | 4.960 | 1.918e-07 | 0 | 26.068 | 15.354 | 0.003264 |
| loss-24 | gmres | 14.197 | 10.105 | 133.3 | 118 | 8.222 | 1.77e-07 | 0 | 2.0968 | 0 | 0.001069 |
| radial-24 | gmres | 7.712 | 6.190 | 128.7 | 44 | 4.561 | 9.655e-08 | 0 | 1.7146 | 1.7163 | 0.0001845 |
| mapped-24 | gmres | 5.049 | 4.671 | 128.5 | 45 | 2.436 | 1.836e-07 | 0 | 0.58434 | 2.0643 | 0.0001609 |
| electric-16 | cocg | 1.865 | 1.299 | 80.5 | 46 | 0.430 | 7.964e-08 | 1.47e-08 | 2.8741 | 2.5264 | 0.0005728 |
| magnetic-16 | cocg | 1.355 | 1.353 | 87.4 | 54 | 0.721 | 6.25e-08 | 5.9e-08 | 4.295 | 2.6994 | 0.0006314 |
| dense-16 | cocg | 1.742 | 0.999 | 80.9 | 113 | 0.537 | 1.957e-07 | 2.58e-07 | 26.4 | 18.924 | 0.004736 |
| loss-16 | cocg | 4.938 | 4.911 | 86.8 | 106 | 3.799 | 8.88e-08 | 1.19e-07 | 3.9832 | 0 | 0.00195 |
| radial-16 | cocg | 6.244 | 2.324 | 87.4 | 47 | 1.320 | 1.407e-07 | 8.51e-08 | 2.6751 | 4.1859 | 0.0003303 |
| mapped-16 | cocg | 1.234 | 1.232 | 87.4 | 49 | 0.618 | 1.152e-07 | 1.1e-07 | 1.0388 | 3.367 | 0.0002675 |
| electric-24 | cocg | 2.371 | 2.368 | 98.5 | 46 | 1.304 | 1.442e-07 | 2.22e-08 | 1.579 | 1.4767 | 0.0002926 |
| magnetic-24 | cocg | 12.564 | 4.488 | 120.2 | 52 | 3.085 | 2e-07 | 3.38e-08 | 2.118 | 1.3411 | 0.0003125 |
| dense-24 | cocg | 4.614 | 4.609 | 98.7 | 116 | 3.280 | 1.801e-07 | 2.96e-07 | 26.068 | 15.354 | 0.003264 |
| loss-24 | cocg | 19.103 | 10.278 | 120.4 | 106 | 8.949 | 1.678e-07 | 1.51e-07 | 2.0968 | 0 | 0.001069 |
| radial-24 | cocg | 4.957 | 4.918 | 120.5 | 44 | 3.407 | 1.633e-07 | 4.43e-08 | 1.7146 | 1.7163 | 0.0001845 |
| mapped-24 | cocg | 11.380 | 5.653 | 121.3 | 48 | 4.597 | 1.136e-07 | 9.55e-08 | 0.58433 | 2.0642 | 0.0001609 |
| electric-16 | cocr | 1.343 | 1.319 | 80.9 | 46 | 0.215 | 7.257e-08 | 1.45e-08 | 2.8741 | 2.5264 | 0.0005728 |
| magnetic-16 | cocr | 3.872 | 3.047 | 86.9 | 54 | 1.756 | 5.352e-08 | 5.76e-08 | 4.295 | 2.6994 | 0.0006314 |
| dense-16 | cocr | 2.262 | 2.261 | 80.7 | 112 | 1.126 | 1.772e-07 | 2.58e-07 | 26.4 | 18.924 | 0.004736 |
| loss-16 | cocr | 12.855 | 4.412 | 87.1 | 98 | 3.571 | 1.918e-07 | 1.45e-07 | 3.9832 | 0 | 0.00195 |
| radial-16 | cocr | 1.764 | 1.271 | 87.1 | 44 | 0.598 | 1.921e-07 | 8.31e-08 | 2.6751 | 4.1858 | 0.0003303 |
| mapped-16 | cocr | 1.073 | 1.073 | 87.1 | 48 | 0.536 | 1.523e-07 | 1.05e-07 | 1.0388 | 3.367 | 0.0002675 |
| electric-24 | cocr | 2.329 | 1.955 | 98.3 | 46 | 0.854 | 1.318e-07 | 2.26e-08 | 1.579 | 1.4767 | 0.0002926 |
| magnetic-24 | cocr | 4.549 | 3.063 | 120.4 | 50 | 2.228 | 1.879e-07 | 2.82e-08 | 2.118 | 1.3411 | 0.0003125 |
| dense-24 | cocr | 6.374 | 5.475 | 98.5 | 116 | 3.720 | 1.89e-07 | 2.96e-07 | 26.068 | 15.354 | 0.003264 |
| loss-24 | cocr | 11.539 | 10.311 | 121.5 | 104 | 8.817 | 1.278e-07 | 1.55e-07 | 2.0968 | 0 | 0.001069 |
| radial-24 | cocr | 8.268 | 4.244 | 120.0 | 43 | 2.559 | 1.981e-07 | 3.05e-08 | 1.7146 | 1.7163 | 0.0001845 |
| mapped-24 | cocr | 6.983 | 6.078 | 121.3 | 48 | 3.809 | 1.327e-07 | 9.42e-08 | 0.58433 | 2.0642 | 0.0001609 |
| electric-16 | bicgstab | 1.505 | 1.416 | 81.0 | 56 | 0.599 | 1.267e-07 | 1.04e-07 | 2.8741 | 2.5264 | 0.0005728 |
| magnetic-16 | bicgstab | 3.892 | 3.084 | 85.0 | 64 | 2.063 | 1.526e-07 | 6.84e-08 | 4.2949 | 2.6994 | 0.0006314 |
| dense-16 | bicgstab | 4.788 | 3.685 | 80.9 | 199 | 2.616 | 1.881e-07 | 2.58e-07 | 26.4 | 18.924 | 0.004736 |
| loss-16 | bicgstab | 3.348 | 3.342 | 85.3 | 146 | 2.785 | 1.873e-07 | 1.87e-07 | 3.9832 | 0 | 0.00195 |
| radial-16 | bicgstab | 1.984 | 1.737 | 84.9 | 56 | 1.152 | 1.691e-07 | 1.59e-07 | 2.6751 | 4.1858 | 0.0003303 |
| mapped-16 | bicgstab | 1.847 | 1.456 | 85.0 | 50 | 0.876 | 1.664e-07 | 1.01e-07 | 1.0388 | 3.3669 | 0.0002675 |
| electric-24 | bicgstab | 13.308 | 4.552 | 95.0 | 55 | 2.530 | 1.528e-07 | 7.08e-08 | 1.579 | 1.4767 | 0.0002926 |
| magnetic-24 | bicgstab | 9.456 | 6.972 | 113.4 | 68 | 5.329 | 1.715e-07 | 8.09e-08 | 2.118 | 1.3412 | 0.0003125 |
| dense-24 | bicgstab | 34.562 | 12.248 | 94.4 | 214 | 10.559 | 1.975e-07 | 2.98e-07 | 26.069 | 15.354 | 0.003264 |
| loss-24 | bicgstab | 17.493 | 14.288 | 113.1 | 148 | 12.328 | 1.76e-07 | 2.39e-07 | 2.0969 | 0 | 0.001069 |
| radial-24 | bicgstab | 26.621 | 5.792 | 113.1 | 57 | 4.034 | 1.709e-07 | 1.31e-07 | 1.7146 | 1.7163 | 0.0001845 |
| mapped-24 | bicgstab | 5.130 | 4.091 | 112.9 | 52 | 2.994 | 1.83e-07 | 1.05e-07 | 0.58433 | 2.0642 | 0.0001609 |
| electric-16 | gm12 | 0.812 | 0.645 | 80.9 | 50 | 0.185 | 1.305e-07 | 6.73e-08 | 2.8741 | 2.5264 | 0.0005728 |
| magnetic-16 | gm12 | 4.810 | 2.041 | 87.0 | 62 | 1.220 | 1.562e-07 | 1.23e-07 | 4.295 | 2.6994 | 0.0006314 |
| dense-16 | gm12 | 2.645 | 1.587 | 81.0 | 200 | 1.097 | 1.753e-07 | 4.02e-07 | 26.4 | 18.924 | 0.004736 |
| loss-16 | gm12 | 5.892 | 4.521 | 87.4 | 165 | 3.538 | 1.909e-07 | 3.15e-07 | 3.9832 | 0 | 0.00195 |
| radial-16 | gm12 | 3.225 | 2.598 | 87.5 | 52 | 1.669 | 1.063e-07 | 9.38e-08 | 2.6751 | 4.1858 | 0.0003303 |
| mapped-16 | gm12 | 2.838 | 2.239 | 87.3 | 50 | 1.238 | 1.82e-07 | 1.31e-07 | 1.0388 | 3.367 | 0.0002675 |
| electric-24 | gm12 | 3.811 | 3.032 | 97.8 | 50 | 1.817 | 1.758e-07 | 7.96e-08 | 1.579 | 1.4767 | 0.0002926 |
| magnetic-24 | gm12 | 6.237 | 5.004 | 118.9 | 63 | 3.724 | 1.975e-07 | 1.2e-07 | 2.118 | 1.3411 | 0.0003125 |
| dense-24 | gm12 | 37.197 | 12.569 | 97.7 | 228 | 11.370 | 1.896e-07 | 5.03e-07 | 26.068 | 15.354 | 0.003264 |
| loss-24 | gm12 | 45.296 | 15.503 | 119.4 | 181 | 14.204 | 1.811e-07 | 2.98e-07 | 2.0968 | 0 | 0.001069 |
| radial-24 | gm12 | 5.462 | 4.395 | 119.6 | 52 | 3.039 | 1.616e-07 | 5.53e-08 | 1.7146 | 1.7163 | 0.0001845 |
| mapped-24 | gm12 | 18.795 | 5.881 | 118.9 | 54 | 4.149 | 1.924e-07 | 1.45e-07 | 0.58434 | 2.0643 | 0.0001609 |
| electric-16 | gm20 | 3.547 | 1.068 | 81.1 | 48 | 0.346 | 1.317e-07 | 3.11e-08 | 2.8741 | 2.5264 | 0.0005728 |
| magnetic-16 | gm20 | 2.624 | 2.061 | 88.9 | 56 | 0.981 | 1.794e-07 | 1.31e-07 | 4.295 | 2.6994 | 0.0006314 |
| dense-16 | gm20 | 2.993 | 2.222 | 81.6 | 153 | 1.245 | 1.914e-07 | 3.33e-07 | 26.4 | 18.924 | 0.004736 |
| loss-16 | gm20 | 18.891 | 5.630 | 89.0 | 146 | 4.641 | 1.513e-07 | 1.46e-07 | 3.9832 | 0 | 0.00195 |
| radial-16 | gm20 | 1.824 | 1.468 | 89.0 | 42 | 0.819 | 1.975e-07 | 0 | 2.6751 | 4.1858 | 0.0003303 |
| mapped-16 | gm20 | 1.797 | 1.423 | 89.0 | 46 | 0.770 | 1.954e-07 | 3.69e-08 | 1.0388 | 3.367 | 0.0002675 |
| electric-24 | gm20 | 4.716 | 3.777 | 101.2 | 48 | 2.367 | 1.859e-07 | 4.78e-08 | 1.579 | 1.4767 | 0.0002926 |
| magnetic-24 | gm20 | 10.210 | 7.754 | 125.4 | 63 | 6.007 | 1.288e-07 | 6.73e-08 | 2.118 | 1.3412 | 0.0003125 |
| dense-24 | gm20 | 33.263 | 6.627 | 100.6 | 168 | 5.680 | 1.784e-07 | 4.29e-07 | 26.068 | 15.354 | 0.003264 |
| loss-24 | gm20 | 24.546 | 13.435 | 125.0 | 147 | 11.985 | 1.979e-07 | 1.79e-07 | 2.0969 | 0 | 0.001069 |
| radial-24 | gm20 | 42.693 | 5.870 | 125.8 | 46 | 4.471 | 1.244e-07 | 2.55e-08 | 1.7146 | 1.7163 | 0.0001845 |
| mapped-24 | gm20 | 12.134 | 5.536 | 125.0 | 48 | 4.092 | 1.426e-07 | 6.35e-08 | 0.58434 | 2.0643 | 0.0001609 |

## Repeat from tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for n in 16 24; do
  for name in electric magnetic dense loss radial mapped; do
    nice -n 19 python -m checks.krylov_profile "$name" "$n" gmres || exit
  done
done >results/krylov_base.jsonl
for n in 16 24; do
  for name in electric magnetic dense loss radial mapped; do
    nice -n 19 python -m checks.krylov_profile "$name" "$n" cocg || exit
  done
done >results/krylov_cocg.jsonl
for n in 16 24; do
  for name in electric magnetic dense loss radial mapped; do
    nice -n 19 python -m checks.krylov_profile "$name" "$n" cocr || exit
  done
done >results/krylov_cocr.jsonl
for n in 16 24; do
  for name in electric magnetic dense loss radial mapped; do
    nice -n 19 python -m checks.krylov_profile "$name" "$n" bicgstab || exit
  done
done >results/krylov_bicgstab.jsonl
for n in 16 24; do
  for name in electric magnetic dense loss radial mapped; do
    nice -n 19 python -m checks.krylov_profile "$name" "$n" gm12 || exit
  done
done >results/krylov_gm12.jsonl
for n in 16 24; do
  for name in electric magnetic dense loss radial mapped; do
    nice -n 19 python -m checks.krylov_profile "$name" "$n" gm20 || exit
  done
done >results/krylov_gm20.jsonl
python -m checks.krylov_report cocg cocr bicgstab gm12 gm20
~~~
