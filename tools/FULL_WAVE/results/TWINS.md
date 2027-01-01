# Reusing a test on the other current

Linux x64 on AMD EPYC 9V74 80-Core Processor, shared four-core quota, 4 native and BLAS workers. Use the 100 inch impedance body at 100 + 15j Ω with the earlier survey mesh ordering. The trial covers assembly and projection before compression. Each group uses a single process, starts with the current version and reverses the order in alternate cycles. Time excludes the mesh and the comparison. MiB is cumulative peak RSS including the original blocks for comparison.

The full free-space kernel has blocks [T, K] and [K, −T] when the two currents share the same basis. A test of the magnetic row can therefore use the electric row, exchanging electric and magnetic source columns and changing one sign. Do this only if no source and test share a triangle. For a pair split by a cut, add the missing source to the integration, using it only to complete the signed sum. Keep all local terms. Check the full set of original rows on the diagonal. Each formulation still requires both currents and both sets of radiation integrals.

Current is the ordinary direct integration and separate projection. Orbit projects straight from a physical row to single precision across all sectors. Cluster also assigns spatially adjacent rows together. Pair adds reuse to orbit. Ordered adds the same spatial ordering to pair. See [twins.py](../checks/twins.py) and [orbits.c](../checks/orbits.c).

Fold all sectors of the stated strip. Absolute and Frobenius relative changes are maxima over sectors against current, in the stored precision. The CPU ratio divides the mean current CPU time by this observation. R and C are the actual number of physical rows and columns integrated. Adjacent counts the source triangles checked to preserve local terms. Results concern matrix entries. They do not bound physical field error.

## 4 GHz, test leaf 8, sources [8, 9)

75,024 currents, 16 leaves. The unmodified rectangle has 613 rows and 4,680 columns. Setup took 2.696 s.

| Cycle | Method | R | C | Adjacent | Assembly s | Reduction s | CPU s | Wall s | Ratio | MiB | Absolute | Relative |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | current | 613 | 4,680 | – | 0.703 | 0.049 | 2.161 | 0.752 | 1.276 | 199.4 | 0 | 0 |
| 1 | orbit | 613 | 4,680 | – | 0.683 | 0.030 | 2.229 | 0.716 | 1.237 | 212.7 | 0 | 0 |
| 1 | cluster | 613 | 4,680 | – | 1.121 | 0.025 | 3.335 | 1.147 | 0.827 | 212.8 | 0 | 0 |
| 1 | pair | 613 | 4,680 | 1616 | 1.381 | 0.069 | 4.101 | 1.451 | 0.672 | 213.3 | 0 | 0 |
| 1 | ordered | 613 | 4,680 | 1616 | 1.268 | 0.050 | 3.809 | 1.317 | 0.724 | 213.3 | 0 | 0 |
| 2 | ordered | 613 | 4,680 | 1616 | 1.250 | 0.042 | 3.903 | 1.292 | 0.706 | 213.3 | 0 | 0 |
| 2 | pair | 613 | 4,680 | 1616 | 1.506 | 0.053 | 4.572 | 1.560 | 0.603 | 213.3 | 0 | 0 |
| 2 | cluster | 613 | 4,680 | – | 0.834 | 0.035 | 2.562 | 0.870 | 1.076 | 213.3 | 0 | 0 |
| 2 | orbit | 613 | 4,680 | – | 1.469 | 0.043 | 3.249 | 1.514 | 0.849 | 213.3 | 0 | 0 |
| 2 | current | 613 | 4,680 | – | 1.067 | 0.084 | 3.354 | 1.151 | 0.822 | 231.6 | 0 | 0 |

## 4 GHz, test leaf 7, sources [8, 12)

75,024 currents, 16 leaves. The unmodified rectangle has 614 rows and 18,744 columns. Setup took 3.615 s.

| Cycle | Method | R | C | Adjacent | Assembly s | Reduction s | CPU s | Wall s | Ratio | MiB | Absolute | Relative |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | current | 614 | 18,744 | – | 1.582 | 0.260 | 5.340 | 1.844 | 0.780 | 350.6 | 0 | 0 |
| 1 | orbit | 614 | 18,744 | – | 1.098 | 0.083 | 3.467 | 1.182 | 1.201 | 417.3 | 0 | 0 |
| 1 | cluster | 614 | 18,744 | – | 0.867 | 0.097 | 2.938 | 0.965 | 1.417 | 422.2 | 0 | 0 |
| 1 | pair | 315 | 18,752 | 6304 | 0.456 | 0.064 | 1.749 | 0.520 | 2.381 | 422.2 | 0 | 0 |
| 1 | ordered | 315 | 18,752 | 6304 | 0.394 | 0.053 | 1.580 | 0.448 | 2.635 | 422.2 | 0 | 0 |
| 2 | ordered | 315 | 18,752 | 6304 | 0.444 | 0.078 | 1.640 | 0.522 | 2.539 | 422.2 | 0 | 0 |
| 2 | pair | 315 | 18,752 | 6304 | 0.615 | 0.068 | 2.272 | 0.684 | 1.833 | 422.2 | 0 | 0 |
| 2 | cluster | 614 | 18,744 | – | 0.890 | 0.087 | 3.304 | 0.980 | 1.260 | 422.8 | 0 | 0 |
| 2 | orbit | 614 | 18,744 | – | 0.765 | 0.058 | 2.639 | 0.824 | 1.578 | 422.8 | 0 | 0 |
| 2 | current | 614 | 18,744 | – | 0.857 | 0.155 | 2.988 | 1.013 | 1.393 | 475.6 | 0 | 0 |

## 6 GHz, test leaf 15, sources [16, 24)

187,464 currents, 32 leaves. The unmodified rectangle has 756 rows and 46,600 columns. Setup took 7.445 s.

| Cycle | Method | R | C | Adjacent | Assembly s | Reduction s | CPU s | Wall s | Ratio | MiB | Absolute | Relative |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | current | 756 | 46,600 | – | 3.788 | 0.825 | 14.037 | 4.619 | 1.180 | 657.1 | 0 | 0 |
| 1 | orbit | 756 | 46,600 | – | 4.243 | 0.210 | 14.055 | 4.456 | 1.178 | 883.5 | 0 | 0 |
| 1 | cluster | 756 | 46,600 | – | 7.203 | 0.692 | 24.796 | 7.899 | 0.668 | 891.6 | 0 | 0 |
| 1 | pair | 395 | 46,600 | 15640 | 3.601 | 0.342 | 12.820 | 3.946 | 1.292 | 891.6 | 0 | 0 |
| 1 | ordered | 395 | 46,600 | 15640 | 3.551 | 0.376 | 12.977 | 3.929 | 1.276 | 891.6 | 0 | 0 |
| 2 | ordered | 395 | 46,600 | 15640 | 3.352 | 0.287 | 12.048 | 3.647 | 1.375 | 891.6 | 0 | 0 |
| 2 | pair | 395 | 46,600 | 15640 | 2.265 | 0.308 | 8.679 | 2.577 | 1.908 | 891.6 | 0 | 0 |
| 2 | cluster | 756 | 46,600 | – | 5.951 | 0.332 | 19.887 | 6.289 | 0.833 | 891.6 | 0 | 0 |
| 2 | orbit | 756 | 46,600 | – | 3.583 | 0.209 | 13.499 | 3.797 | 1.227 | 891.6 | 0 | 0 |
| 2 | current | 756 | 46,600 | – | 5.268 | 0.721 | 19.088 | 5.997 | 0.868 | 915.8 | 0 | 0 |

## 10 GHz, test leaf 31, sources [32, 33)

474,408 currents, 64 leaves. The unmodified rectangle has 949 rows and 7,368 columns. Setup took 22.113 s.

| Cycle | Method | R | C | Adjacent | Assembly s | Reduction s | CPU s | Wall s | Ratio | MiB | Absolute | Relative |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | current | 949 | 7,368 | – | 0.976 | 0.141 | 3.608 | 1.117 | 0.699 | 592.8 | 0 | 0 |
| 1 | orbit | 949 | 7,368 | – | 0.912 | 0.056 | 3.050 | 0.969 | 0.827 | 603.2 | 0 | 0 |
| 1 | cluster | 949 | 7,368 | – | 0.587 | 0.061 | 2.194 | 0.648 | 1.149 | 603.2 | 0 | 0 |
| 1 | pair | 501 | 7,368 | 2592 | 0.600 | 0.110 | 2.068 | 0.710 | 1.219 | 603.2 | 0 | 0 |
| 1 | ordered | 501 | 7,368 | 2592 | 0.612 | 0.093 | 2.136 | 0.708 | 1.180 | 603.2 | 0 | 0 |
| 2 | ordered | 501 | 7,368 | 2592 | 0.681 | 0.080 | 2.421 | 0.763 | 1.041 | 603.2 | 0 | 0 |
| 2 | pair | 501 | 7,368 | 2592 | 0.495 | 0.034 | 1.519 | 0.530 | 1.660 | 603.2 | 0 | 0 |
| 2 | cluster | 949 | 7,368 | – | 0.529 | 0.048 | 1.726 | 0.579 | 1.461 | 603.2 | 0 | 0 |
| 2 | orbit | 949 | 7,368 | – | 0.569 | 0.055 | 2.022 | 0.625 | 1.247 | 603.2 | 0 | 0 |
| 2 | current | 949 | 7,368 | – | 0.407 | 0.094 | 1.435 | 0.501 | 1.757 | 648.4 | 0 | 0 |

## 10 GHz, test leaf 31, sources [32, 37)

474,408 currents, 64 leaves. The unmodified rectangle has 949 rows and 36,800 columns. Setup took 22.863 s.

| Cycle | Method | R | C | Adjacent | Assembly s | Reduction s | CPU s | Wall s | Ratio | MiB | Absolute | Relative |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | current | 949 | 36,800 | – | 4.376 | 0.525 | 15.726 | 4.903 | 0.961 | 836.4 | 0 | 0 |
| 1 | orbit | 949 | 36,800 | – | 3.278 | 0.239 | 11.798 | 3.520 | 1.281 | 1070.0 | 0 | 0 |
| 1 | cluster | 949 | 36,800 | – | 3.473 | 0.175 | 12.234 | 3.649 | 1.236 | 1075.8 | 0 | 0 |
| 1 | pair | 501 | 36,808 | 12416 | 3.161 | 0.321 | 11.099 | 3.483 | 1.362 | 1075.8 | 0 | 0 |
| 1 | ordered | 501 | 36,808 | 12416 | 2.463 | 0.261 | 9.001 | 2.725 | 1.680 | 1075.8 | 0 | 0 |
| 2 | ordered | 501 | 36,808 | 12416 | 1.831 | 0.194 | 6.954 | 2.026 | 2.174 | 1079.3 | 0 | 0 |
| 2 | pair | 501 | 36,808 | 12416 | 1.626 | 0.172 | 5.925 | 1.799 | 2.552 | 1079.3 | 0 | 0 |
| 2 | cluster | 949 | 36,800 | – | 4.386 | 0.251 | 15.985 | 4.645 | 0.946 | 1079.3 | 0 | 0 |
| 2 | orbit | 949 | 36,800 | – | 3.197 | 0.198 | 11.680 | 3.398 | 1.294 | 1079.3 | 0 | 0 |
| 2 | current | 949 | 36,800 | – | 4.002 | 0.598 | 14.512 | 4.603 | 1.042 | 1106.0 | 0 | 0 |

## 10 GHz, test leaf 27, sources [32, 48)

474,408 currents, 64 leaves. The unmodified rectangle has 949 rows and 117,800 columns. Setup took 21.002 s.

| Cycle | Method | R | C | Adjacent | Assembly s | Reduction s | CPU s | Wall s | Ratio | MiB | Absolute | Relative |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | current | 949 | 117,800 | – | 16.812 | 2.720 | 61.383 | 19.549 | 0.810 | 1406.6 | 0 | 0 |
| 1 | orbit | 949 | 117,800 | – | 10.443 | 0.743 | 37.977 | 11.198 | 1.309 | 2237.5 | 0 | 0 |
| 1 | cluster | 949 | 117,800 | – | 12.155 | 0.612 | 42.383 | 12.778 | 1.173 | 2256.6 | 0 | 0 |
| 1 | pair | 475 | 117,800 | 39424 | 5.894 | 0.796 | 21.288 | 6.697 | 2.335 | 2256.6 | 0 | 0 |
| 1 | ordered | 475 | 117,800 | 39424 | 4.646 | 0.560 | 18.117 | 5.216 | 2.744 | 2256.6 | 0 | 0 |
| 2 | ordered | 475 | 117,800 | 39424 | 6.173 | 0.700 | 23.765 | 6.883 | 2.092 | 2256.6 | 0 | 0 |
| 2 | pair | 475 | 117,800 | 39424 | 5.019 | 0.741 | 18.970 | 5.793 | 2.620 | 2256.6 | 0 | 0 |
| 2 | cluster | 949 | 117,800 | – | 10.229 | 0.566 | 35.994 | 10.807 | 1.381 | 2256.6 | 0 | 0 |
| 2 | orbit | 949 | 117,800 | – | 10.111 | 0.745 | 35.778 | 10.864 | 1.389 | 2256.6 | 0 | 0 |
| 2 | current | 949 | 117,800 | – | 10.178 | 1.486 | 38.031 | 11.672 | 1.307 | 2256.6 | 0 | 0 |

## Repeat in tools/FULL_WAVE

Use Zig 0.13.0 in PATH for the trial projector and retain the checkout.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.twin_trial 4 1 --offset 0 --threads 4 --cycles 2 --tile 8192 || exit
  python -m checks.twin_trial 4 4 --offset -1 --threads 4 --cycles 2 --tile 8192 || exit
  python -m checks.twin_trial 6 8 --offset -1 --threads 4 --cycles 2 --tile 8192 || exit
  python -m checks.twin_trial 10 1 --offset -1 --threads 4 --cycles 2 --tile 8192 || exit
  python -m checks.twin_trial 10 5 --offset -1 --threads 4 --cycles 2 --tile 8192 || exit
  python -m checks.twin_trial 10 16 --offset -5 --threads 4 --cycles 2 --tile 8192 || exit
) >results/twin_sweeps.jsonl
python -m checks.twin_report results/twin_sweeps.jsonl
~~~
