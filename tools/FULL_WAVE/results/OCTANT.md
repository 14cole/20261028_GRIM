# One octant of the volume spectrum

Linux x64, AMD EPYC 9V74 80-Core Processor. One low-priority worker, one BLAS thread, with other CPU-intensive jobs on a four-core quota. Wall times are sensitive to contention. CPU time can vary too. Use a different deterministic complex polarization each cycle, shuffle the order and reverse it on the next cycle.

Full uses the pruned FFT and the complete Fourier dyad at 1d99f87. Reflect evaluates only nonnegative spatial offsets and temporarily reflects one axis at a time to form a one-dimensional FFT. Trig uses type-I cosine or sine transforms for even padded lengths. Both omit separations beyond the physical grid and reflect tensor entries and curls using the parity of the component. No target symmetry is required.

## Paired products

Report wall and CPU medians in milliseconds per product, excluding a warm-up. Setup is in CPU seconds. The last column compares each result including warm-up with the full convolution in relative Euclidean norm. Operator storage counts only the complex Fourier coefficients. Peak process RSS includes all methods on that input, retained output vectors and Python.

| Grid | Components | Method | Spectrum MiB | RSS MiB | Setup | Wall ms | CPU ms | Relative |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|
| 1×2×3 | electric | full | 0.0013733 | 68.0 | 0.023073 | 0.072765 | 0.072357 | 0 |
| 1×2×3 | electric | reflect | 0.00054932 | 68.0 | 0.031617 | 0.05937 | 0.058964 | 2.283e-16 |
| 1×2×3 | electric | trig | 0.00054932 | 68.0 | 0.0063688 | 0.059034 | 0.059183 | 2.283e-16 |
| 1×2×3 | both | full | 0.0020599 | 68.0 | 0.0051099 | 0.069154 | 0.067575 | 0 |
| 1×2×3 | both | reflect | 0.00082397 | 68.0 | 0.0052435 | 0.058773 | 0.058827 | 2.355e-16 |
| 1×2×3 | both | trig | 0.00082397 | 68.0 | 0.0037962 | 0.050536 | 0.050485 | 2.355e-16 |
| 10×12×13 | electric | full | 1.0986 | 73.0 | 0.037222 | 1.3565 | 1.3566 | 0 |
| 10×12×13 | electric | reflect | 0.1702 | 73.0 | 0.0097665 | 1.3617 | 1.3587 | 4.081e-16 |
| 10×12×13 | electric | trig | 0.1702 | 73.0 | 0.011211 | 3.7055 | 1.5243 | 4.15e-16 |
| 10×12×13 | both | full | 1.6479 | 73.5 | 0.055904 | 38.256 | 11.357 | 0 |
| 10×12×13 | both | reflect | 0.25529 | 73.5 | 0.013991 | 34.551 | 8.9197 | 4.073e-16 |
| 10×12×13 | both | trig | 0.25529 | 73.5 | 0.014526 | 37.075 | 9.6438 | 4.15e-16 |
| 20×20×20 | electric | full | 5.8594 | 92.9 | 0.32849 | 51.551 | 9.8336 | 0 |
| 20×20×20 | electric | reflect | 0.84787 | 92.9 | 0.034097 | 37.642 | 8.787 | 4.267e-16 |
| 20×20×20 | electric | trig | 0.84787 | 92.9 | 0.028036 | 48.188 | 11.35 | 4.342e-16 |
| 20×20×20 | both | full | 8.7891 | 98.2 | 0.10086 | 24.255 | 23.419 | 0 |
| 20×20×20 | both | reflect | 1.2718 | 98.2 | 0.019153 | 32.52 | 26.341 | 4.217e-16 |
| 20×20×20 | both | trig | 1.2718 | 98.2 | 0.019915 | 26.339 | 26.333 | 4.3e-16 |
| 21×23×19 | electric | full | 6.9214 | 100.1 | 0.43172 | 11.006 | 11.01 | 0 |
| 21×23×19 | electric | reflect | 0.97284 | 100.1 | 0.016769 | 7.9189 | 7.9201 | 4.398e-16 |
| 21×23×19 | electric | trig | 0.97284 | 100.1 | 0.016612 | 9.3685 | 9.3688 | 4.452e-16 |
| 21×23×19 | both | full | 10.382 | 104.2 | 0.17693 | 85.252 | 72.548 | 0 |
| 21×23×19 | both | reflect | 1.4593 | 104.2 | 0.021714 | 55.966 | 53.322 | 4.389e-16 |
| 21×23×19 | both | trig | 1.4593 | 104.2 | 0.034328 | 93.724 | 73.458 | 4.45e-16 |
| 37×17×14 | electric | full | 6.118 | 93.9 | 0.12881 | 45.619 | 26.237 | 0 |
| 37×17×14 | electric | reflect | 0.828 | 93.9 | 0.016969 | 59.646 | 15.685 | 4.426e-16 |
| 37×17×14 | electric | trig | 0.828 | 93.9 | 0.017745 | 36.994 | 14.068 | 4.426e-16 |
| 37×17×14 | both | full | 9.177 | 99.8 | 0.12877 | 18.218 | 18.204 | 0 |
| 37×17×14 | both | reflect | 1.242 | 99.8 | 0.021526 | 28.761 | 23.266 | 4.417e-16 |
| 37×17×14 | both | trig | 1.242 | 99.8 | 0.059195 | 28.527 | 21.993 | 4.417e-16 |
| 25×31×6 | electric | full | 3.1089 | 84.4 | 0.05787 | 11.752 | 11.755 | 0 |
| 25×31×6 | electric | reflect | 0.43945 | 84.4 | 0.015655 | 12.206 | 12.143 | 4.096e-16 |
| 25×31×6 | electric | trig | 0.43945 | 84.4 | 0.01759 | 11.704 | 11.557 | 4.096e-16 |
| 25×31×6 | both | full | 4.6633 | 85.9 | 0.11251 | 15.065 | 14.969 | 0 |
| 25×31×6 | both | reflect | 0.65918 | 85.9 | 0.019383 | 8.8835 | 8.8896 | 4.118e-16 |
| 25×31×6 | both | trig | 0.65918 | 85.9 | 0.024845 | 7.1162 | 7.119 | 4.118e-16 |
| 30×32×32 | electric | full | 21.802 | 132.4 | 0.65505 | 104.75 | 77.434 | 0 |
| 30×32×32 | electric | reflect | 2.9062 | 132.4 | 0.043178 | 102.74 | 84.785 | 4.584e-16 |
| 30×32×32 | electric | trig | 2.9062 | 132.4 | 0.043114 | 84.717 | 60.538 | 4.618e-16 |
| 30×32×32 | both | full | 32.704 | 180.5 | 0.98975 | 292.05 | 195.91 | 0 |
| 30×32×32 | both | reflect | 4.3594 | 180.5 | 0.10893 | 438.99 | 175.81 | 4.577e-16 |
| 30×32×32 | both | trig | 4.3594 | 180.5 | 0.32824 | 258.77 | 150.12 | 4.627e-16 |
| 65×37×22 | electric | full | 39.88 | 185.5 | 0.55029 | 505.08 | 176.56 | 0 |
| 65×37×22 | electric | reflect | 5.3611 | 185.5 | 0.072947 | 202.01 | 158.1 | 4.576e-16 |
| 65×37×22 | electric | trig | 5.3611 | 185.5 | 0.10231 | 257.85 | 175.52 | 4.669e-16 |
| 65×37×22 | both | full | 59.821 | 263.3 | 1.3391 | 452.2 | 279.09 | 0 |
| 65×37×22 | both | reflect | 8.0417 | 263.3 | 0.23445 | 297.56 | 230.94 | 4.582e-16 |
| 65×37×22 | both | trig | 8.0417 | 263.3 | 0.3078 | 488.77 | 266.67 | 4.674e-16 |
| 50×52×47 | electric | full | 91.362 | 320.4 | 2.7474 | 402.78 | 213.89 | 0 |
| 50×52×47 | electric | reflect | 11.888 | 320.4 | 0.8071 | 438.52 | 273.59 | 4.709e-16 |
| 50×52×47 | electric | trig | 11.888 | 320.4 | 0.72061 | 386.6 | 223.97 | 4.714e-16 |
| 50×52×47 | both | full | 137.04 | 487.2 | 2.3789 | 1973.1 | 672.09 | 0 |
| 50×52×47 | both | reflect | 17.832 | 487.2 | 0.49423 | 2998.1 | 645.19 | 4.709e-16 |
| 50×52×47 | both | trig | 17.832 | 487.2 | 0.49146 | 2702.5 | 755.01 | 4.713e-16 |

Ratios per grid use the full spectrum in the same process as denominator. Report the median of paired CPU ratios and their extremes across the full set. Sum setup CPU seconds across cases.

| Method | Setup CPU s | Median ratio | Min | Max | Largest error |
|:---|---:|---:|---:|---:|---:|
| full | 10.248 | 1.0000 | 1.0000 | 1.0000 | 0 |
| reflect | 1.9867 | 0.8945 | 0.5939 | 1.2791 | 4.709e-16 |
| trig | 2.2477 | 0.9693 | 0.4756 | 1.2081 | 4.714e-16 |

## Packaged library

Report wall and CPU medians in milliseconds per product, excluding a warm-up. Setup is in CPU seconds. The last column compares each result including warm-up with the full convolution in relative Euclidean norm. Operator storage counts only the complex Fourier coefficients. Peak process RSS includes all methods on that input, retained output vectors and Python.

| Grid | Components | Method | Spectrum MiB | RSS MiB | Setup | Wall ms | CPU ms | Relative |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|
| 1×2×3 | electric | full | 0.0013733 | 68.1 | 0.0068294 | 0.048964 | 0.049038 | 0 |
| 1×2×3 | electric | release | 0.00054932 | 68.1 | 0.0067577 | 0.054317 | 0.0542 | 2.72e-16 |
| 1×2×3 | both | full | 0.0020599 | 68.0 | 0.013194 | 0.058824 | 0.058853 | 0 |
| 1×2×3 | both | release | 0.00082397 | 68.0 | 0.04389 | 0.074362 | 0.07398 | 2.343e-16 |
| 10×12×13 | electric | full | 1.0986 | 73.2 | 0.02295 | 3.7154 | 3.7166 | 0 |
| 10×12×13 | electric | release | 0.1702 | 73.2 | 0.0070683 | 3.0427 | 3.0466 | 4.081e-16 |
| 10×12×13 | both | full | 1.6479 | 73.6 | 0.046417 | 3.0001 | 3.0037 | 0 |
| 10×12×13 | both | release | 0.25529 | 73.6 | 0.011103 | 3.0904 | 3.0928 | 4.042e-16 |
| 20×20×20 | electric | full | 5.8594 | 92.4 | 0.10376 | 22.905 | 20.648 | 0 |
| 20×20×20 | electric | release | 0.84787 | 92.4 | 0.015665 | 34.064 | 18.398 | 4.228e-16 |
| 20×20×20 | both | full | 8.7891 | 97.2 | 0.49926 | 30.995 | 24.767 | 0 |
| 20×20×20 | both | release | 1.2718 | 97.2 | 0.08752 | 32.417 | 24.713 | 4.214e-16 |
| 21×23×19 | electric | full | 6.9214 | 100.1 | 0.33228 | 30.761 | 26.225 | 0 |
| 21×23×19 | electric | release | 0.97284 | 100.1 | 0.046152 | 29.051 | 21.654 | 4.384e-16 |
| 21×23×19 | both | full | 10.382 | 103.6 | 0.17065 | 47.219 | 41.881 | 0 |
| 21×23×19 | both | release | 1.4593 | 103.6 | 0.018898 | 56.731 | 39.485 | 4.381e-16 |
| 37×17×14 | electric | full | 6.118 | 93.4 | 0.26183 | 19.51 | 13.67 | 0 |
| 37×17×14 | electric | release | 0.828 | 93.4 | 0.031392 | 8.0969 | 8.0447 | 4.426e-16 |
| 37×17×14 | both | full | 9.177 | 98.5 | 0.37057 | 43.393 | 36.762 | 0 |
| 37×17×14 | both | release | 1.242 | 98.5 | 0.037432 | 35.814 | 34.139 | 4.416e-16 |
| 25×31×6 | electric | full | 3.1089 | 84.3 | 0.13177 | 9.4913 | 7.3439 | 0 |
| 25×31×6 | electric | release | 0.43945 | 84.3 | 0.029424 | 9.8123 | 9.8127 | 4.125e-16 |
| 25×31×6 | both | full | 4.6633 | 86.1 | 0.050463 | 12.488 | 12.492 | 0 |
| 25×31×6 | both | release | 0.65918 | 86.1 | 0.012165 | 12.002 | 11.992 | 4.091e-16 |
| 30×32×32 | electric | full | 21.802 | 132.6 | 0.33183 | 108.68 | 89.303 | 0 |
| 30×32×32 | electric | release | 2.9062 | 132.6 | 0.19759 | 210.75 | 128.26 | 4.571e-16 |
| 30×32×32 | both | full | 32.704 | 178.1 | 0.52343 | 236.91 | 194.83 | 0 |
| 30×32×32 | both | release | 4.3594 | 178.1 | 0.061512 | 215.88 | 157.59 | 4.579e-16 |
| 65×37×22 | electric | full | 39.88 | 161.0 | 0.46805 | 103.72 | 80.445 | 0 |
| 65×37×22 | electric | release | 5.3611 | 161.0 | 0.076091 | 151.18 | 92.941 | 4.574e-16 |
| 65×37×22 | both | full | 59.821 | 253.5 | 0.96611 | 344.95 | 273.59 | 0 |
| 65×37×22 | both | release | 8.0417 | 253.5 | 0.25859 | 265.27 | 203.59 | 4.574e-16 |
| 50×52×47 | electric | full | 91.362 | 306.6 | 2.2395 | 431.61 | 345.2 | 0 |
| 50×52×47 | electric | release | 11.888 | 306.6 | 0.54937 | 612.1 | 435.68 | 4.711e-16 |
| 50×52×47 | both | full | 137.04 | 469.2 | 1.086 | 895.8 | 690.23 | 0 |
| 50×52×47 | both | release | 17.832 | 469.2 | 0.25032 | 832.06 | 677.34 | 4.709e-16 |

Ratios per grid use the full spectrum in the same process as denominator. Report the median of paired CPU ratios and their extremes across the full set. Sum setup CPU seconds across cases.

| Method | Setup CPU s | Median ratio | Min | Max | Largest error |
|:---|---:|---:|---:|---:|---:|
| full | 7.6248 | 1.0000 | 1.0000 | 1.0000 | 0 |
| release | 1.7409 | 0.9706 | 0.5885 | 1.4363 | 4.711e-16 |

## Complete solves

Use translated dielectric and transformed radial spheres from the [pruning trials](FFT.md). Increase the largest grid. Retain the same directions, input shapes and ka. Compare the two co-polarized channels with the independent series. Give absolute leakage in the theoretically zero cross channels. Normalize the maximum change of all complex channels by the full-spectrum peak. Each run uses a fresh process. Wall and CPU seconds cover the public solve, peak RSS includes interpreter and reference.

| Medium | Cells | Method | DOF | Wall s | CPU s | MiB | Residual | Worst dB | Leakage m | ΔF / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | 12 | full | 3,768 | 1.056 | 0.416 | 77.3 | 1.57e-07 | 0.33158 | 2.376e-05 | 0 |
| electric | 12 | reflect | 3,768 | 0.691 | 0.452 | 73.0 | 1.57e-07 | 0.33158 | 2.376e-05 | 1.437e-15 |
| electric | 12 | release | 3,768 | 1.036 | 0.892 | 73.1 | 1.57e-07 | 0.33158 | 2.376e-05 | 1.437e-15 |
| electric | 12 | trig | 3,768 | 2.018 | 0.759 | 72.9 | 1.57e-07 | 0.33158 | 2.376e-05 | 1.571e-15 |
| electric | 20 | full | 15,336 | 4.106 | 2.204 | 97.2 | 1.97e-07 | 0.283337 | 1.691e-05 | 0 |
| electric | 20 | reflect | 15,336 | 7.888 | 2.554 | 86.4 | 1.97e-07 | 0.283337 | 1.691e-05 | 1.445e-15 |
| electric | 20 | release | 15,336 | 2.063 | 1.886 | 86.2 | 1.97e-07 | 0.283337 | 1.691e-05 | 1.445e-15 |
| electric | 20 | trig | 15,336 | 5.366 | 2.155 | 86.5 | 1.97e-07 | 0.283337 | 1.691e-05 | 1.512e-15 |
| electric | 32 | full | 58,560 | 31.276 | 10.565 | 157.1 | 5.83e-08 | 0.23073 | 9.606e-06 | 0 |
| electric | 32 | reflect | 58,560 | 22.456 | 10.396 | 137.4 | 5.83e-08 | 0.23073 | 9.606e-06 | 1.243e-15 |
| electric | 32 | release | 58,560 | 5.728 | 5.649 | 137.4 | 5.83e-08 | 0.23073 | 9.606e-06 | 1.243e-15 |
| electric | 32 | trig | 58,560 | 45.062 | 11.013 | 137.2 | 5.83e-08 | 0.23073 | 9.606e-06 | 1.243e-15 |
| radial | 12 | full | 7,536 | 1.205 | 0.936 | 78.3 | 1.95e-07 | 1.99321 | 4.928e-05 | 0 |
| radial | 12 | reflect | 7,536 | 4.111 | 1.195 | 76.3 | 1.95e-07 | 1.99321 | 4.928e-05 | 2.103e-15 |
| radial | 12 | release | 7,536 | 1.887 | 1.038 | 76.2 | 1.95e-07 | 1.99321 | 4.928e-05 | 2.103e-15 |
| radial | 12 | trig | 7,536 | 3.399 | 1.503 | 76.0 | 1.95e-07 | 1.99321 | 4.928e-05 | 3.549e-15 |
| radial | 20 | full | 30,672 | 12.990 | 5.785 | 111.7 | 1.11e-07 | 1.27538 | 3.39e-05 | 0 |
| radial | 20 | reflect | 30,672 | 7.712 | 4.710 | 101.7 | 1.11e-07 | 1.27538 | 3.39e-05 | 2.376e-15 |
| radial | 20 | release | 30,672 | 3.133 | 2.681 | 102.0 | 1.11e-07 | 1.27538 | 3.39e-05 | 2.376e-15 |
| radial | 20 | trig | 30,672 | 22.808 | 4.292 | 101.6 | 1.11e-07 | 1.27538 | 3.39e-05 | 2.079e-15 |
| radial | 32 | full | 117,120 | 72.747 | 22.319 | 209.2 | 1.66e-07 | 0.940061 | 2.252e-05 | 0 |
| radial | 32 | reflect | 117,120 | 154.789 | 24.306 | 179.4 | 1.66e-07 | 0.940061 | 2.252e-05 | 3.136e-15 |
| radial | 32 | release | 117,120 | 15.478 | 15.264 | 179.3 | 1.66e-07 | 0.940061 | 2.252e-05 | 3.136e-15 |
| radial | 32 | trig | 117,120 | 43.646 | 26.974 | 179.0 | 1.66e-07 | 0.940061 | 2.252e-05 | 3.136e-15 |

## Repeat from tools/FULL_WAVE

GCC builds the test loop for the Linux prototype. The released binaries use the normal Zig build.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
gcc -std=c11 -O3 -fno-math-errno -ffp-contract=off -Wall -Wextra -Werror -shared -fPIC -o scratch/compact_fft.so checks/compact_fft.c
(
  nice -n 19 python -m checks.octant_trial panel tiny electric --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel tiny both --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel short electric --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel short both --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel ordinary electric --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel ordinary both --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel odd electric --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel odd both --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel long electric --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel long both --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel sheet electric --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel sheet both --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel large electric --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel large both --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel wide electric --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel wide both --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel grid electric --cycles 8 || exit
  nice -n 19 python -m checks.octant_trial panel grid both --cycles 8 || exit
) >results/octant_panel.jsonl
(
  nice -n 19 python -m checks.octant_trial solve electric 12 full --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 12 reflect --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve electric 12 trig --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 12 full --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve electric 12 reflect --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 12 trig --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve electric 20 full --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 20 reflect --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve electric 20 trig --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 20 full --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve electric 20 reflect --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 20 trig --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve electric 32 full --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 32 reflect --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve electric 32 trig --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 32 full --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve electric 32 reflect --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 32 trig --count 3 --ka 1.48 || exit
) >results/octant_full.jsonl
(
  nice -n 19 python -m checks.octant_trial panel tiny electric --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel tiny both --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel short electric --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel short both --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel ordinary electric --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel ordinary both --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel odd electric --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel odd both --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel long electric --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel long both --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel sheet electric --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel sheet both --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel large electric --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel large both --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel wide electric --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel wide both --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel grid electric --cycles 8 --release || exit
  nice -n 19 python -m checks.octant_trial panel grid both --cycles 8 --release || exit
) >results/octant_packed.jsonl
(
  nice -n 19 python -m checks.octant_trial solve electric 12 release --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 12 release --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve electric 20 release --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 20 release --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve electric 32 release --count 3 --ka 1.48 || exit
  nice -n 19 python -m checks.octant_trial solve radial 32 release --count 3 --ka 1.48 || exit
) >results/octant_release.jsonl
python -m checks.octant_report --release
~~~
