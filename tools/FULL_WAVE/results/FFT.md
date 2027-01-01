# Profiling and pruning the volume FFT

Linux x64 on AMD EPYC 9V74 80-Core Processor. One low-priority worker and one BLAS thread with concurrent jobs on a four-core quota. CPU seconds are process time. Wall seconds include contention. Each complete solve starts a fresh process. RSS includes its Python interpreter and small reference. All linear algebra uses complex double precision.

A fixed monostatic sweep on a translated sphere uses both incident polarizations and all four output channels. Compare the co-polarized fields to the separate Mie series for the electric sphere or the [transformed tensor solution](TENSORS.md) for the radial case. Report absolute leakage for the zero cross channels. Cells refers to the requested number of cells across the diameter. These manual grids disable extrapolation. A small Krylov residual alone does not measure the physical error.

## Original full-grid profile

CPU breakdown includes input-to-grid material sampling, formation of the Toeplitz kernel and repeated applications. Transforms include the setup FFT when it was in the timed module. Some columns overlap. Compare complete fields to the original run at the same grid in the last column, including the phase of every weak channel. ΔF is normalized by the original field peak.

| Profile | Cells | Method | DOF | Wall s | CPU s | MiB | Grid | Kernel | Apply | FFTs | Products | Residual | Worst dB | Leakage m | Max ΔF / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | 12 | original | 3,768 | 1.099 | 0.731 | 77.4 | 0.019 | 0.048 | 0.409 | 0.275 | 90 | 1.569e-07 | 0.33158 | 2.376e-05 | 0 |
| radial | 12 | original | 7,536 | 1.246 | 0.969 | 79.1 | 0.032 | 0.027 | 0.672 | 0.455 | 100 | 1.953e-07 | 1.99321 | 4.928e-05 | 0 |
| electric | 20 | original | 15,336 | 20.300 | 2.852 | 96.9 | 0.190 | 0.150 | 2.038 | 1.413 | 92 | 1.968e-07 | 0.283337 | 1.691e-05 | 0 |
| radial | 20 | original | 30,672 | 26.097 | 5.523 | 114.4 | 0.251 | 0.113 | 4.141 | 2.672 | 102 | 1.107e-07 | 1.27538 | 3.39e-05 | 0 |
| electric | 28 | original | 39,888 | 6.555 | 6.441 | 138.5 | 0.417 | 0.697 | 4.430 | 3.494 | 96 | 5.836e-08 | 0.246391 | 1.152e-05 | 0 |
| radial | 28 | original | 79,776 | 14.082 | 12.068 | 169.3 | 0.299 | 0.324 | 10.539 | 7.144 | 102 | 1.585e-07 | 1.01859 | 2.571e-05 | 0 |

## Experiments

Test random complex polarizations against the complete padded convolution at identical occupancy and Fourier coefficients. Use a new vector each cycle. Mix the order of the trials and reverse it in the following cycle. Omit the warm-up cycle from the paired timings and check its output too. See [the first run](fft_panel.jsonl) and [the blocked variants](fft_tile.jsonl).

* Original transforms every padded row along all three axes. Whole repeats that path in the trial harness. Fused replaces the broadcast products by a native loop using one symmetric dyad and the electric and magnetic curl terms at each frequency.
* X or Z starts at that coordinate, leaves all-zero rows untransformed, then uses reverse order after multiplication. The plain variants keep the original NumPy products. Copy grows a compact array one transform axis at a time.
* Tile and thin execute the last forward transform, multiplication and first inverse transform on a group of lines. The suffix is the approximate maximum complex values per component in units of 1,024. Thin also grows compact storage along the other two axes.

## Separate changes

Report the sum of the per-grid medians and the median CPU ratio to original on the same grid. Minimum and maximum are the extremes of those ratios. MiB is the maximum process RSS for the paired experiment. A win means lowest median CPU seconds among all candidates in that row. Error is the maximum relative Euclidean error over every complex vector.

| Product | Sum wall s | Sum CPU s | Median ratio | Min | Max | Wins | MiB | Max Δ |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| original | 0.70943 | 0.51020 | 1.0000 | 1.0000 | 1.0000 | 0 | 164.5 | 0 |
| whole | 0.73169 | 0.49981 | 0.9654 | 0.6632 | 1.8712 | 0 | 164.5 | 0 |
| fused | 0.57462 | 0.43269 | 0.8647 | 0.4785 | 1.0912 | 0 | 164.5 | 1.958e-16 |
| x | 0.39651 | 0.29972 | 0.5099 | 0.3539 | 1.1069 | 6 | 164.5 | 2.909e-16 |
| z | 0.41412 | 0.27170 | 0.5570 | 0.3834 | 0.7366 | 2 | 164.5 | 3.483e-16 |
| xplain | 0.50116 | 0.36097 | 0.7130 | 0.3614 | 1.1052 | 1 | 164.5 | 2.888e-16 |
| zplain | 0.60071 | 0.39187 | 0.6864 | 0.4445 | 1.0552 | 0 | 164.5 | 3.476e-16 |
| copy | 0.45548 | 0.29283 | 0.5818 | 0.3526 | 0.8307 | 3 | 164.5 | 3.483e-16 |

Median milliseconds of process CPU per product. The two systems use electric polarizations only, or both electric and magnetic. A fresh process runs all methods for one grid and system.

| Grid | System | MiB | original | whole | fused | x | z | xplain | zplain | copy |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10×12×13 | electric | 71.6 | 1.5677 | 1.8384 | 1.4186 | 1.1353 | 0.9964 | 1.0872 | 1.0634 | 0.9592 |
| 10×12×13 | both | 72.2 | 4.5447 | 4.5159 | 3.2426 | 2.4764 | 2.5150 | 3.2855 | 3.6822 | 2.6085 |
| 20×20×20 | electric | 92.3 | 22.7231 | 15.1099 | 16.2155 | 8.0412 | 8.7111 | 16.5761 | 12.2183 | 9.4079 |
| 20×20×20 | both | 95.5 | 42.8930 | 80.2603 | 39.6281 | 47.4801 | 31.5941 | 47.4055 | 45.2627 | 26.7940 |
| 21×23×19 | electric | 98.8 | 14.7928 | 16.1951 | 13.2370 | 10.5621 | 9.6764 | 9.6293 | 10.2741 | 12.2891 |
| 21×23×19 | both | 102.2 | 73.0979 | 52.1643 | 34.9759 | 29.2861 | 31.2808 | 26.4166 | 32.4919 | 25.7740 |
| 37×17×14 | electric | 92.6 | 25.6534 | 28.0659 | 19.7218 | 11.1199 | 14.5283 | 11.8491 | 15.6973 | 13.6800 |
| 37×17×14 | both | 95.0 | 51.5981 | 38.3376 | 34.5076 | 18.7062 | 22.4283 | 36.2745 | 35.9754 | 27.5399 |
| 25×31×6 | electric | 83.4 | 6.5314 | 6.1201 | 5.4508 | 3.1020 | 3.6615 | 3.8355 | 4.2423 | 3.7161 |
| 25×31×6 | both | 84.5 | 21.8381 | 14.4824 | 20.7536 | 7.9870 | 11.4967 | 20.9635 | 14.5034 | 13.4766 |
| 30×32×32 | electric | 130.8 | 99.7434 | 123.2065 | 108.8445 | 69.2100 | 49.3315 | 77.4413 | 96.6477 | 58.8185 |
| 30×32×32 | both | 164.5 | 145.2203 | 119.5162 | 134.6975 | 90.6122 | 85.4794 | 106.2020 | 119.8125 | 97.7622 |

## Tiling the last axis

Report the sum of the per-grid medians and the median CPU ratio to original on the same grid. Minimum and maximum are the extremes of those ratios. MiB is the maximum process RSS for the paired experiment. A win means lowest median CPU seconds among all candidates in that row. Error is the maximum relative Euclidean error over every complex vector.

| Product | Sum wall s | Sum CPU s | Median ratio | Min | Max | Wins | MiB | Max Δ |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| original | 0.46037 | 0.37930 | 1.0000 | 1.0000 | 1.0000 | 0 | 164.9 | 0 |
| x | 0.24185 | 0.19974 | 0.5450 | 0.3422 | 0.7628 | 5 | 164.9 | 2.903e-16 |
| z | 0.29440 | 0.23023 | 0.5934 | 0.4635 | 0.7746 | 1 | 164.9 | 3.5e-16 |
| copy | 0.28498 | 0.22291 | 0.6834 | 0.4406 | 0.9007 | 0 | 164.9 | 3.5e-16 |
| tile8 | 0.25608 | 0.21226 | 0.5846 | 0.4480 | 0.7549 | 2 | 164.9 | 2.903e-16 |
| tile32 | 0.26740 | 0.21226 | 0.6404 | 0.3570 | 0.8721 | 1 | 164.9 | 2.903e-16 |
| tile128 | 0.31551 | 0.23060 | 0.6069 | 0.4872 | 0.9816 | 0 | 164.9 | 2.903e-16 |
| tile512 | 0.30857 | 0.24544 | 0.6561 | 0.4402 | 1.1292 | 0 | 164.9 | 2.903e-16 |
| thin8 | 0.26331 | 0.23118 | 0.7191 | 0.4449 | 0.9441 | 1 | 164.9 | 2.903e-16 |
| thin32 | 0.27747 | 0.22614 | 0.6078 | 0.3941 | 1.1926 | 2 | 164.9 | 2.903e-16 |
| thin128 | 0.31181 | 0.22785 | 0.6559 | 0.4567 | 0.8972 | 0 | 164.9 | 2.903e-16 |

Median milliseconds of process CPU per product. The two systems use electric polarizations only, or both electric and magnetic. A fresh process runs all methods for one grid and system.

| Grid | System | MiB | original | x | z | copy | tile8 | tile32 | tile128 | tile512 | thin8 | thin32 | thin128 |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10×12×13 | electric | 71.4 | 1.8974 | 1.4472 | 1.1088 | 1.4041 | 1.3203 | 1.4316 | 1.5310 | 2.1425 | 1.7913 | 1.4876 | 1.7024 |
| 10×12×13 | both | 72.1 | 5.9769 | 3.3515 | 4.6294 | 5.3833 | 3.3651 | 3.9898 | 3.5638 | 3.9701 | 4.6498 | 7.1278 | 4.2500 |
| 20×20×20 | electric | 92.4 | 13.2954 | 6.9315 | 10.0941 | 9.2540 | 9.6134 | 11.5955 | 13.0502 | 9.9027 | 11.7503 | 9.0062 | 9.6068 |
| 20×20×20 | both | 95.0 | 47.1767 | 16.1443 | 25.6605 | 20.7858 | 28.6018 | 16.8433 | 34.6324 | 23.9112 | 20.9869 | 25.5063 | 23.6473 |
| 21×23×19 | electric | 99.0 | 13.7378 | 7.2715 | 8.6495 | 10.2403 | 8.8187 | 8.9604 | 7.6902 | 9.7607 | 11.4704 | 8.3506 | 9.9242 |
| 21×23×19 | both | 102.2 | 37.7110 | 22.2938 | 25.8138 | 26.4623 | 25.8064 | 25.7016 | 23.6855 | 26.0420 | 30.2086 | 21.5050 | 25.6619 |
| 37×17×14 | electric | 93.5 | 12.6040 | 5.7288 | 6.6336 | 5.7598 | 5.6466 | 5.5397 | 6.1404 | 7.9042 | 6.5235 | 6.3136 | 7.1372 |
| 37×17×14 | both | 96.1 | 33.7551 | 14.6564 | 24.6302 | 16.9815 | 15.7242 | 17.6609 | 16.8526 | 14.8597 | 15.4384 | 13.3016 | 15.4174 |
| 25×31×6 | electric | 83.5 | 10.0729 | 4.5391 | 4.6686 | 7.7050 | 7.6041 | 7.5196 | 7.0025 | 5.6566 | 6.6507 | 6.1227 | 7.7280 |
| 25×31×6 | both | 85.0 | 19.7716 | 12.4125 | 10.5044 | 13.2618 | 10.0387 | 10.1690 | 12.2117 | 10.6719 | 11.0424 | 12.3114 | 10.7550 |
| 30×32×32 | electric | 131.2 | 56.8608 | 33.3904 | 31.6786 | 33.1642 | 29.0404 | 35.7360 | 30.7639 | 48.7013 | 46.0570 | 40.5369 | 32.1860 |
| 30×32×32 | both | 164.9 | 126.4404 | 71.5690 | 76.1635 | 72.5107 | 66.6793 | 67.1100 | 73.4788 | 81.9164 | 64.6105 | 74.5731 | 79.8322 |

## Full solves with the candidate products

CPU breakdown includes input-to-grid material sampling, formation of the Toeplitz kernel and repeated applications. Transforms include the setup FFT when it was in the timed module. Some columns overlap. Compare complete fields to the original run at the same grid in the last column, including the phase of every weak channel. ΔF is normalized by the original field peak.

| Profile | Cells | Method | DOF | Wall s | CPU s | MiB | Grid | Kernel | Apply | FFTs | Products | Residual | Worst dB | Leakage m | Max ΔF / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | 12 | x | 3,768 | 0.573 | 0.490 | 77.6 | 0.024 | 0.086 | 0.133 | 0.098 | 90 | 1.569e-07 | 0.33158 | 2.376e-05 | 1.069e-15 |
| radial | 12 | z | 7,536 | 1.320 | 1.084 | 78.5 | 0.115 | 0.118 | 0.523 | 0.362 | 100 | 1.953e-07 | 1.99321 | 4.928e-05 | 2.593e-15 |
| electric | 12 | copy | 3,768 | 0.468 | 0.370 | 77.8 | 0.024 | 0.068 | 0.128 | 0.102 | 90 | 1.569e-07 | 0.33158 | 2.376e-05 | 1.531e-15 |
| radial | 12 | original | 7,536 | 0.994 | 0.905 | 79.5 | 0.043 | 0.053 | 0.564 | 0.352 | 100 | 1.953e-07 | 1.99321 | 4.928e-05 | 0 |
| electric | 12 | original | 3,768 | 1.318 | 1.061 | 77.6 | 0.136 | 0.089 | 0.386 | 0.259 | 90 | 1.569e-07 | 0.33158 | 2.376e-05 | 0 |
| radial | 12 | copy | 7,536 | 1.798 | 1.468 | 78.3 | 0.043 | 0.028 | 0.763 | 0.502 | 100 | 1.953e-07 | 1.99321 | 4.928e-05 | 2.593e-15 |
| electric | 12 | z | 3,768 | 0.709 | 0.571 | 77.6 | 0.017 | 0.038 | 0.316 | 0.208 | 90 | 1.569e-07 | 0.33158 | 2.376e-05 | 1.531e-15 |
| radial | 12 | x | 7,536 | 1.456 | 1.236 | 78.4 | 0.060 | 0.068 | 0.613 | 0.351 | 100 | 1.953e-07 | 1.99321 | 4.928e-05 | 2.556e-15 |
| electric | 20 | x | 15,336 | 2.210 | 1.903 | 97.2 | 0.115 | 0.137 | 1.039 | 0.776 | 92 | 1.968e-07 | 0.283337 | 1.691e-05 | 1.482e-15 |
| radial | 20 | z | 30,672 | 3.313 | 2.812 | 100.9 | 0.217 | 0.220 | 1.784 | 1.213 | 102 | 1.107e-07 | 1.27538 | 3.39e-05 | 1.612e-15 |
| electric | 20 | copy | 15,336 | 8.563 | 3.353 | 97.1 | 0.171 | 0.537 | 1.957 | 1.582 | 92 | 1.968e-07 | 0.283337 | 1.691e-05 | 1.201e-15 |
| radial | 20 | original | 30,672 | 6.409 | 5.059 | 114.5 | 0.174 | 0.196 | 4.066 | 2.610 | 102 | 1.107e-07 | 1.27538 | 3.39e-05 | 0 |
| electric | 20 | original | 15,336 | 1.855 | 1.382 | 97.1 | 0.075 | 0.075 | 0.949 | 0.702 | 92 | 1.968e-07 | 0.283337 | 1.691e-05 | 0 |
| radial | 20 | copy | 30,672 | 4.427 | 3.363 | 108.6 | 0.205 | 0.093 | 2.491 | 1.819 | 102 | 1.107e-07 | 1.27538 | 3.39e-05 | 1.612e-15 |
| electric | 20 | z | 15,336 | 1.570 | 1.223 | 97.2 | 0.068 | 0.062 | 0.772 | 0.551 | 92 | 1.968e-07 | 0.283337 | 1.691e-05 | 1.201e-15 |
| radial | 20 | x | 30,672 | 6.435 | 4.692 | 100.3 | 0.127 | 0.237 | 3.465 | 2.230 | 102 | 1.107e-07 | 1.27538 | 3.39e-05 | 1.814e-15 |
| electric | 28 | x | 39,888 | 5.638 | 4.014 | 131.4 | 0.387 | 0.195 | 2.798 | 2.195 | 96 | 5.836e-08 | 0.246391 | 1.152e-05 | 8.773e-16 |
| radial | 28 | z | 79,776 | 21.807 | 10.672 | 148.6 | 0.479 | 0.418 | 8.549 | 6.559 | 102 | 1.585e-07 | 1.01859 | 2.571e-05 | 3.212e-15 |
| electric | 28 | copy | 39,888 | 11.694 | 5.615 | 132.3 | 0.189 | 0.226 | 4.371 | 3.756 | 96 | 5.836e-08 | 0.246391 | 1.152e-05 | 9.65e-16 |
| radial | 28 | original | 79,776 | 35.970 | 18.156 | 170.2 | 0.401 | 0.237 | 16.120 | 10.640 | 102 | 1.585e-07 | 1.01859 | 2.571e-05 | 0 |
| electric | 28 | original | 39,888 | 11.918 | 8.007 | 139.1 | 0.196 | 0.186 | 6.769 | 5.216 | 96 | 5.836e-08 | 0.246391 | 1.152e-05 | 0 |
| radial | 28 | copy | 79,776 | 15.084 | 11.836 | 160.3 | 0.705 | 0.455 | 9.191 | 7.410 | 102 | 1.585e-07 | 1.01859 | 2.571e-05 | 3.212e-15 |
| electric | 28 | z | 39,888 | 8.238 | 6.288 | 131.2 | 0.416 | 0.770 | 4.023 | 3.340 | 96 | 5.836e-08 | 0.246391 | 1.152e-05 | 9.65e-16 |
| radial | 28 | x | 79,776 | 17.352 | 7.700 | 148.6 | 0.577 | 0.323 | 5.600 | 4.268 | 102 | 1.585e-07 | 1.01859 | 2.571e-05 | 3.075e-15 |

## Packaged implementation

CPU breakdown includes input-to-grid material sampling, formation of the Toeplitz kernel and repeated applications. Transforms include the setup FFT when it was in the timed module. Some columns overlap. Compare complete fields to the original run at the same grid in the last column, including the phase of every weak channel. ΔF is normalized by the original field peak.

| Profile | Cells | Method | DOF | Wall s | CPU s | MiB | Grid | Kernel | Apply | FFTs | Products | Residual | Worst dB | Leakage m | Max ΔF / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | 12 | release | 3,768 | 6.455 | 0.711 | 77.5 | 0.040 | 0.088 | 0.247 | 0.140 | 90 | 1.569e-07 | 0.33158 | 2.376e-05 | 1.069e-15 |
| radial | 12 | release | 7,536 | 2.639 | 1.032 | 77.9 | 0.081 | 0.094 | 0.523 | 0.252 | 100 | 1.953e-07 | 1.99321 | 4.928e-05 | 2.556e-15 |
| electric | 20 | release | 15,336 | 3.126 | 2.424 | 97.2 | 0.137 | 0.186 | 1.640 | 0.933 | 92 | 1.968e-07 | 0.283337 | 1.691e-05 | 1.482e-15 |
| radial | 20 | release | 30,672 | 3.619 | 2.902 | 111.6 | 0.106 | 0.173 | 2.187 | 1.113 | 102 | 1.107e-07 | 1.27538 | 3.39e-05 | 1.814e-15 |
| electric | 28 | release | 39,888 | 17.940 | 9.115 | 131.3 | 0.231 | 0.278 | 7.393 | 3.982 | 96 | 5.836e-08 | 0.246391 | 1.152e-05 | 8.773e-16 |
| radial | 28 | release | 79,776 | 19.820 | 12.857 | 163.6 | 0.492 | 0.209 | 10.816 | 5.314 | 102 | 1.585e-07 | 1.01859 | 2.571e-05 | 3.075e-15 |

## Repeat

The prototype products use GCC on Linux. The release library uses the normal [Zig build](../README.md#tests-and-rebuild). Run from the tool directory.

~~~sh
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
gcc -std=c11 -O3 -fno-math-errno -ffp-contract=off -Wall -Wextra -Werror -fPIC -shared -o scratch/fft_product.so checks/fft_product.c
cp scratch/fft_product.so scratch/fft_strip.so
(
  nice -n 19 python -m checks.fft_trial electric 12 original --turn 1 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 12 original --turn 1 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 20 original --turn 1 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 20 original --turn 1 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 28 original --turn 1 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 28 original --turn 1 --ka 1.48 --count 3 --threads 1 || exit
) >results/fft_profile.jsonl
(
  nice -n 19 python -m checks.fft_panel short electric --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel short both --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel ordinary electric --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel ordinary both --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel odd electric --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel odd both --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel long electric --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel long both --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel sheet electric --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel sheet both --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel large electric --cycles 10 --methods original whole fused x z xplain zplain copy || exit
  nice -n 19 python -m checks.fft_panel large both --cycles 10 --methods original whole fused x z xplain zplain copy || exit
) >results/fft_panel.jsonl
(
  nice -n 19 python -m checks.fft_panel short electric --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel short both --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel ordinary electric --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel ordinary both --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel odd electric --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel odd both --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel long electric --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel long both --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel sheet electric --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel sheet both --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel large electric --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
  nice -n 19 python -m checks.fft_panel large both --cycles 8 --methods original x z copy tile8 tile32 tile128 tile512 thin8 thin32 thin128 || exit
) >results/fft_tile.jsonl
(
  nice -n 19 python -m checks.fft_trial electric 12 x --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 12 z --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 12 copy --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 12 original --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 12 original --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 12 copy --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 12 z --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 12 x --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 20 x --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 20 z --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 20 copy --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 20 original --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 20 original --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 20 copy --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 20 z --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 20 x --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 28 x --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 28 z --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 28 copy --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 28 original --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 28 original --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 28 copy --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 28 z --turn 2 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 28 x --turn 2 --ka 1.48 --count 3 --threads 1 || exit
) >results/fft_whole.jsonl
(
  nice -n 19 python -m checks.fft_trial electric 12 release --turn 3 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 12 release --turn 3 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 20 release --turn 3 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 20 release --turn 3 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial electric 28 release --turn 3 --ka 1.48 --count 3 --threads 1 || exit
  nice -n 19 python -m checks.fft_trial radial 28 release --turn 3 --ka 1.48 --count 3 --threads 1 || exit
) >results/fft_release.jsonl
python -m checks.fft_report --release
~~~
