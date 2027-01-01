# Spatially varying magnetic and dielectric spheres with clipped cell geometry

Repeat the [transformed tensor tests](TENSORS.md) with the [directly integrated fractions](CELL_FLUX.md). Compare with the same radial series. The fabric and input surface are unchanged. The transformations leave the exact exterior field invariant while varying both full tensors. The face coordinates approximate the exact sphere. Include the resulting shape error. The old runs used transverse samples and their own historical solver revisions. These end-to-end comparisons include every difference between those revisions.

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. One low-priority worker with concurrent jobs. Wall and CPU seconds cover the entire public solve. MiB is peak process RSS, including the control and any smaller grids in the same process. Volume is the largest relative discrepancy with signed triangle volume on either grid. Residual is the reported maximum relative algebraic residual for the returned grid before any extrapolation. B is bistatic and M monostatic.

| Profile | Map | ka | Mode | Grid | DOF | Wall s | CPU s | MiB | Volume | Residual | Alerts |
|:---|:---|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| air | linear | 1.32 | B | 10 | 4,320 | 1.081 | 0.837 | 77.7 | 4.98e-15 | 3.65e-08 | 1 |
| air | linear | 1.32 | B | 16 | 16,368 | 1.085 | 0.846 | 93.5 | 5.188e-15 | 7.21e-08 | 1 |
| air | linear | 1.32 | B | standard | 64,320 | 14.527 | 5.243 | 174.1 | 5.188e-15 | 1.19e-07 | 5 |
| air | smooth | 1.32 | B | 10 | 4,320 | 3.477 | 1.068 | 77.6 | 4.98e-15 | 1.81e-07 | 1 |
| air | smooth | 1.32 | B | 16 | 16,368 | 4.522 | 1.520 | 93.8 | 5.188e-15 | 3.31e-08 | 1 |
| air | smooth | 1.32 | B | standard | 64,320 | 7.953 | 4.971 | 175.4 | 5.188e-15 | 4.76e-08 | 3 |
| constant | none | 1.32 | B | 10 | 4,320 | 1.576 | 0.955 | 77.9 | 4.98e-15 | 1.26e-07 | 1 |
| constant | none | 1.32 | B | 16 | 16,368 | 3.595 | 1.416 | 93.7 | 5.188e-15 | 1.81e-07 | 1 |
| constant | none | 1.32 | B | standard | 64,320 | 11.656 | 6.081 | 174.2 | 5.188e-15 | 5.15e-08 | 1 |
| constant | linear | 1.32 | B | 10 | 4,320 | 3.664 | 1.448 | 77.9 | 4.98e-15 | 1.11e-07 | 3 |
| constant | linear | 1.32 | B | 16 | 16,368 | 4.567 | 2.310 | 93.3 | 5.188e-15 | 6.34e-08 | 2 |
| constant | linear | 1.32 | B | standard | 64,320 | 19.376 | 6.886 | 173.8 | 5.188e-15 | 9.6e-08 | 3 |
| radial | none | 1.32 | B | 10 | 4,320 | 1.052 | 0.994 | 78.1 | 4.98e-15 | 5.68e-08 | 1 |
| radial | none | 1.32 | B | 16 | 16,368 | 0.941 | 0.934 | 93.4 | 5.188e-15 | 7.41e-08 | 1 |
| radial | none | 1.32 | B | standard | 64,320 | 4.094 | 4.000 | 174.4 | 5.188e-15 | 8.76e-08 | 2 |
| radial | linear | 1.32 | B | 10 | 4,320 | 0.611 | 0.605 | 77.8 | 4.98e-15 | 1.76e-07 | 3 |
| radial | linear | 1.32 | B | 16 | 16,368 | 0.922 | 0.918 | 93.6 | 5.188e-15 | 1.03e-07 | 2 |
| radial | linear | 1.32 | B | standard | 64,320 | 6.060 | 5.294 | 175.2 | 5.188e-15 | 1.61e-07 | 3 |
| contrast | smooth | 1.32 | B | 10 | 4,320 | 1.112 | 0.928 | 77.4 | 4.98e-15 | 1.04e-07 | 3 |
| contrast | smooth | 1.32 | B | 16 | 16,368 | 2.674 | 1.534 | 93.6 | 5.188e-15 | 1.14e-07 | 3 |
| contrast | smooth | 1.32 | B | standard | 64,320 | 13.249 | 9.611 | 175.2 | 5.188e-15 | 1.84e-07 | 4 |
| radial | smooth | 2.03 | B | 16 | 16,368 | 7.118 | 2.980 | 93.7 | 5.188e-15 | 1.38e-07 | 3 |
| radial | smooth | 2.03 | B | standard | 64,320 | 12.318 | 8.684 | 175.0 | 5.188e-15 | 6.83e-08 | 4 |
| radial | smooth | 2.03 | B | fine | 207,858 | 37.797 | 25.981 | 361.3 | 5.188e-15 | 8.38e-08 | 3 |
| contrast | linear | 1.71 | B | standard | 64,320 | 105.402 | 12.403 | 174.9 | 5.188e-15 | 1.21e-07 | 3 |
| contrast | linear | 1.71 | B | fine | 207,858 | 31.146 | 26.890 | 384.3 | 5.188e-15 | 1.55e-07 | 2 |
| radial | smooth | 0.98 | M | standard | 64,320 | 11.975 | 11.943 | 174.7 | 5.188e-15 | 1.9e-07 | 2 |
| constant | linear | 1.71 | M | standard | 64,320 | 38.140 | 26.632 | 175.2 | 5.188e-15 | 1.93e-07 | 3 |

Each run shares one reference peak across every channel and angle. Through covers the top 40 dB. Weak covers all other reference magnitudes above 1e−12 of peak. At the remaining zeros report absolute leakage in meters. The historical column gives maximum dB errors through and below the cutoff, or peak leakage for zero scattering. [Every new error over 1 dB](flux_misses.csv) and [all complex fields](flux_fields.jsonl) are retained.

| Profile | Map | ka | Mode | Grid | Through | ≤1 | >3 | Worst dB | Weak | >3 | Weak dB | Max ΔF / peak | Zeros | Leak m | Historical |
|:---|:---|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| air | linear | 1.32 | B | 10 | — | — | — | — | — | — | — | — | 672 | 7.6366e-05 | 7.7388e-05 m |
| air | linear | 1.32 | B | 16 | — | — | — | — | — | — | — | — | 672 | 4.6082e-05 | 4.6994e-05 m |
| air | linear | 1.32 | B | standard | — | — | — | — | — | — | — | — | 672 | 2.7836e-05 | 2.8294e-05 m |
| air | smooth | 1.32 | B | 10 | — | — | — | — | — | — | — | — | 672 | 0.0001075 | 0.00010803 m |
| air | smooth | 1.32 | B | 16 | — | — | — | — | — | — | — | — | 672 | 4.2649e-05 | 4.2699e-05 m |
| air | smooth | 1.32 | B | standard | — | — | — | — | — | — | — | — | 672 | 1.6232e-05 | 1.6236e-05 m |
| constant | none | 1.32 | B | 10 | 632 | 92.247% | 1 | 3.1013 | 12 | 2 | 7.2435 | 0.024787 | 28 | 4.7069e-05 | 3.1209 / 7.0831 |
| constant | none | 1.32 | B | 16 | 632 | 97.468% | 0 | 2.1337 | 12 | 2 | 3.7717 | 0.011723 | 28 | 3.8716e-05 | 2.1629 / 3.8087 |
| constant | none | 1.32 | B | standard | 632 | 100.000% | 0 | 0.17286 | 12 | 0 | 0.19706 | 0.0028909 | 28 | 9.7753e-06 | 0.14747 / 0.17416 |
| constant | linear | 1.32 | B | 10 | 632 | 91.772% | 1 | 3.2884 | 12 | 3 | 8.1526 | 0.026346 | 28 | 0.00010082 | 3.3148 / 8.1678 |
| constant | linear | 1.32 | B | 16 | 632 | 97.627% | 0 | 2.2791 | 12 | 2 | 4.0638 | 0.0126 | 28 | 6.0214e-05 | 2.3042 / 4.1239 |
| constant | linear | 1.32 | B | standard | 632 | 100.000% | 0 | 0.20742 | 12 | 0 | 0.30343 | 0.0032242 | 28 | 1.7107e-05 | 0.18273 / 0.33015 |
| radial | none | 1.32 | B | 10 | 636 | 88.050% | 6 | 3.4717 | 8 | 0 | 2.0353 | 0.026529 | 28 | 4.0421e-05 | 3.4373 / 2.0328 |
| radial | none | 1.32 | B | 16 | 636 | 96.069% | 0 | 2.041 | 8 | 0 | 1.5015 | 0.014513 | 28 | 3.5438e-05 | 2.0494 / 1.5286 |
| radial | none | 1.32 | B | standard | 636 | 100.000% | 0 | 0.26552 | 8 | 0 | 0.27261 | 0.0012021 | 28 | 6.9078e-06 | 0.21529 / 0.23061 |
| radial | linear | 1.32 | B | 10 | 636 | 84.906% | 2 | 3.2634 | 8 | 0 | 2.6093 | 0.028004 | 28 | 0.00018732 | 3.2286 / 2.5969 |
| radial | linear | 1.32 | B | 16 | 636 | 94.025% | 0 | 1.8257 | 8 | 0 | 1.724 | 0.015373 | 28 | 0.00013956 | 1.8707 / 1.756 |
| radial | linear | 1.32 | B | standard | 636 | 100.000% | 0 | 0.3687 | 8 | 0 | 0.34471 | 0.0016004 | 28 | 2.5571e-05 | 0.31279 / 0.35642 |
| contrast | smooth | 1.32 | B | 10 | 634 | 88.328% | 5 | 7.1101 | 10 | 4 | 15.696 | 0.050416 | 28 | 0.00037514 | 6.913 / 14.94 |
| contrast | smooth | 1.32 | B | 16 | 634 | 96.688% | 2 | 4.7729 | 10 | 4 | 12.059 | 0.022764 | 28 | 0.00016713 | 4.8039 / 12.373 |
| contrast | smooth | 1.32 | B | standard | 634 | 100.000% | 0 | 0.55593 | 10 | 0 | 0.3472 | 0.0087093 | 28 | 9.2538e-05 | 0.48403 / 0.3945 |
| radial | smooth | 2.03 | B | 16 | 644 | 95.963% | 0 | 2.663 | 0 | 0 | 0 | 0.019327 | 28 | 0.00031165 | 2.6871 / 0 |
| radial | smooth | 2.03 | B | standard | 644 | 100.000% | 0 | 0.46898 | 0 | 0 | 0 | 0.0064984 | 28 | 0.0001119 | 0.47918 / 0 |
| radial | smooth | 2.03 | B | fine | 644 | 100.000% | 0 | 0.20606 | 0 | 0 | 0 | 0.0023271 | 28 | 5.3171e-05 | 0.22244 / 0 |
| contrast | linear | 1.71 | B | standard | 630 | 100.000% | 0 | 0.50475 | 14 | 0 | 1.4714 | 0.011991 | 28 | 0.00013008 | 0.45579 / 1.6389 |
| contrast | linear | 1.71 | B | fine | 630 | 100.000% | 0 | 0.22065 | 14 | 0 | 0.76852 | 0.0048767 | 28 | 6.1509e-05 | 0.1995 / 0.73684 |
| radial | smooth | 0.98 | M | standard | 8 | 100.000% | 0 | 0.016668 | 0 | 0 | 0 | 0.0022901 | 8 | 2.0428e-05 | 0.011337 / 0 |
| constant | linear | 1.71 | M | standard | 8 | 100.000% | 0 | 0.15099 | 0 | 0 | 0 | 0.028234 | 8 | 1.004e-05 | 0.17139 / 0 |

## Repeat

Rescore with the last command alone. The optional recomputation checks every saved control against a fresh solution of the separated radial equations.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.tensor_cases air linear --ka 1.32 --subdivision 4 --tag flux --retain --methods 10 16 standard || exit
  nice -n 19 python -m checks.tensor_cases air smooth --ka 1.32 --subdivision 4 --tag flux --retain --methods 10 16 standard || exit
  nice -n 19 python -m checks.tensor_cases constant none --ka 1.32 --subdivision 4 --tag flux --retain --methods 10 16 standard || exit
  nice -n 19 python -m checks.tensor_cases constant linear --ka 1.32 --subdivision 4 --tag flux --retain --methods 10 16 standard || exit
  nice -n 19 python -m checks.tensor_cases radial none --ka 1.32 --subdivision 4 --tag flux --retain --methods 10 16 standard || exit
  nice -n 19 python -m checks.tensor_cases radial linear --ka 1.32 --subdivision 4 --tag flux --retain --methods 10 16 standard || exit
  nice -n 19 python -m checks.tensor_cases contrast smooth --ka 1.32 --subdivision 4 --tag flux --retain --methods 10 16 standard || exit
  nice -n 19 python -m checks.tensor_cases radial smooth --ka 2.03 --subdivision 4 --tag flux --retain --methods 16 standard fine || exit
  nice -n 19 python -m checks.tensor_cases contrast linear --ka 1.71 --subdivision 4 --tag flux --retain --methods standard fine || exit
  nice -n 19 python -m checks.tensor_cases radial smooth --ka 0.98 --subdivision 4 --tag flux --retain --methods standard --mono || exit
  nice -n 19 python -m checks.tensor_cases constant linear --ka 1.71 --subdivision 4 --tag flux --retain --methods standard --mono || exit
) >results/flux_fields.jsonl
python -m checks.flux_report --recompute
~~~
