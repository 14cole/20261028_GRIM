# G2D-0070 • Windows measurement tables

A is stock main. B adds only the two native assembly routines. C is the full 0068 combination. R is a separate unsplit stock dense reference. D means CPU dense, H hierarchical compression and T tiled compression. A pair AB compares B with A. Negative changes mean a decrease. Wall and CPU are in seconds. Memory peaks are in MiB. Display values are rounded. Use the CSVs for recomputation.

## Continuous requests

The three pilots preceded the two matched rounds. Rows within a profile follow launch order. WS is the sampled simultaneous working-set sum. Charge is the Windows job peak private commitment. Work is the sum of solver clocks across frequencies. Work, assembly, factorization, condition estimate and angular clocks can overlap. The clocks include the original retries.

| Request | Driver | Process | Job CPU | Charge | WS | Work | Assembly | Factor | Estimate | Angular | HH retries |
|---|---|---|---|---|---|---|---|---|---|---|---|
| historical-main1b | 441.99 | 443.16 | 790.97 | 3,297 | 2,826 | 441.44 | 302.47 | 40.30 | 0.00 | 79.93 | 3 |
| desktop-startup1 | 128.48 | 129.83 | 397.31 | 6,522 | 5,355 | 385.61 | 116.33 | 104.16 | 26.22 | 156.26 | 0 |
| desktop-specified1 | 422.39 | 423.79 | 891.11 | 5,855 | 4,720 | 878.84 | 528.30 | 77.33 | 105.11 | 148.85 | 3 |
| startup-A3 | 144.03 | 145.57 | 447.08 | 6,604 | 5,317 | 434.86 | 132.85 | 118.09 | 27.85 | 175.70 | 0 |
| startup-B3 | 144.37 | 145.79 | 447.20 | 6,613 | 5,337 | 435.90 | 133.01 | 119.12 | 28.13 | 175.76 | 0 |
| startup-C3 | 136.12 | 137.54 | 431.34 | 7,277 | 6,171 | 420.18 | 114.68 | 116.35 | 30.69 | 174.08 | 0 |
| startup-C4 | 135.37 | 136.79 | 431.78 | 7,278 | 6,170 | 420.01 | 114.18 | 117.03 | 30.70 | 175.07 | 0 |
| startup-B4 | 145.12 | 146.54 | 446.92 | 6,525 | 5,311 | 434.66 | 137.47 | 117.60 | 27.41 | 173.12 | 0 |
| startup-A4 | 144.53 | 145.93 | 448.89 | 6,520 | 5,309 | 436.70 | 133.35 | 119.38 | 27.97 | 176.59 | 0 |
| historical-A1 | 450.70 | 451.90 | 804.48 | 3,295 | 2,694 | 449.29 | 304.57 | 41.39 | 0.00 | 81.90 | 3 |
| historical-B1 | 414.78 | 419.05 | 720.16 | 3,291 | 2,700 | 414.37 | 275.88 | 39.61 | 0.00 | 78.94 | 3 |
| historical-C1 | 326.28 | 330.63 | 592.36 | 3,463 | 2,855 | 325.88 | 182.32 | 41.01 | 0.00 | 79.60 | 3 |
| historical-C2 | 326.39 | 327.81 | 593.53 | 3,462 | 2,882 | 325.98 | 183.54 | 41.17 | 0.00 | 79.69 | 3 |
| historical-B2 | 409.87 | 411.24 | 716.91 | 3,294 | 2,742 | 409.46 | 272.18 | 40.07 | 0.00 | 78.78 | 3 |
| historical-A2 | 427.60 | 428.80 | 776.62 | 3,294 | 2,737 | 426.96 | 290.47 | 39.32 | 0.00 | 78.52 | 3 |
| specified-A3 | 437.88 | 439.32 | 929.75 | 5,287 | 4,143 | 914.59 | 546.78 | 79.66 | 112.63 | 155.55 | 3 |
| specified-B3 | 409.72 | 411.12 | 859.17 | 5,797 | 4,740 | 845.34 | 479.97 | 78.93 | 112.42 | 153.77 | 3 |
| specified-C3 | 376.54 | 377.95 | 784.84 | 5,688 | 4,652 | 770.71 | 360.63 | 81.43 | 142.89 | 161.16 | 3 |
| specified-C4 | 390.42 | 391.82 | 779.78 | 6,490 | 5,441 | 764.66 | 359.94 | 87.36 | 140.10 | 159.70 | 3 |
| specified-B4 | 407.46 | 408.86 | 853.05 | 5,615 | 4,564 | 838.57 | 479.01 | 78.47 | 109.92 | 151.25 | 3 |
| specified-A4 | 432.94 | 434.37 | 920.11 | 5,292 | 4,076 | 905.52 | 543.10 | 79.26 | 110.29 | 152.99 | 3 |

Each order is a separate matched round. Percentages are based on the unrounded clocks. The two P1 profiles include high-frequency observations without a dense-field verdict.

| Profile | Round | Order | Pair | Driver % | Job CPU % | Charge % | WS % | Assembly % | Factor % | Estimate % | Geometry coefficients % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| historical | 1 | ABC | AB | -7.97 | -10.48 | -0.13 | 0.22 | -9.42 | -4.30 | — | 0.00 |
| historical | 1 | ABC | AC | -27.61 | -26.37 | 5.10 | 5.95 | -40.14 | -0.92 | — | -57.96 |
| historical | 1 | ABC | BC | -21.34 | -17.75 | 5.24 | 5.72 | -33.91 | 3.53 | — | -57.96 |
| historical | 2 | CBA | AB | -4.15 | -7.69 | 0.00 | 0.19 | -6.30 | 1.92 | — | 0.00 |
| historical | 2 | CBA | AC | -23.67 | -23.58 | 5.10 | 5.31 | -36.81 | 4.71 | — | -57.96 |
| historical | 2 | CBA | BC | -20.37 | -17.21 | 5.10 | 5.11 | -32.56 | 2.75 | — | -57.96 |
| startup | 3 | ABC | AB | 0.24 | 0.03 | 0.15 | 0.39 | 0.12 | 0.87 | 1.01 | 0.00 |
| startup | 3 | ABC | AC | -5.49 | -3.52 | 10.20 | 16.07 | -13.67 | -1.47 | 10.20 | -53.01 |
| startup | 3 | ABC | BC | -5.72 | -3.55 | 10.03 | 15.62 | -13.78 | -2.32 | 9.10 | -53.01 |
| startup | 4 | CBA | AB | 0.41 | -0.44 | 0.07 | 0.05 | 3.09 | -1.48 | -2.03 | 0.00 |
| startup | 4 | CBA | AC | -6.34 | -3.81 | 11.63 | 16.22 | -14.38 | -1.96 | 9.74 | -53.01 |
| startup | 4 | CBA | BC | -6.72 | -3.39 | 11.55 | 16.16 | -16.94 | -0.49 | 12.02 | -53.01 |
| specified | 3 | ABC | AB | -6.43 | -7.59 | 9.66 | 14.41 | -12.22 | -0.91 | -0.18 | 0.00 |
| specified | 3 | ABC | AC | -14.01 | -15.59 | 7.59 | 12.29 | -34.05 | 2.22 | 26.87 | -56.78 |
| specified | 3 | ABC | BC | -8.10 | -8.65 | -1.89 | -1.85 | -24.86 | 3.16 | 27.10 | -56.78 |
| specified | 4 | CBA | AB | -5.88 | -7.29 | 6.11 | 11.97 | -11.80 | -1.00 | -0.33 | 0.00 |
| specified | 4 | CBA | AC | -9.82 | -15.25 | 22.63 | 33.50 | -33.72 | 10.22 | 27.03 | -56.78 |
| specified | 4 | CBA | BC | -4.18 | -8.59 | 15.57 | 19.22 | -24.86 | 11.33 | 27.46 | -56.78 |

### Per-frequency solver work

Each timing cell shows the two solve clocks in round order. These are the solver stage totals of the individual frequency units. They do not measure the wall contribution of a unit running concurrently with other frequencies. For completion order, driver intervals, worker allocations, phase breakdown and validation draws see [frequencies](continuous/frequencies.csv).

#### Historical

| GHz | Unknowns | Backend | A | B | C | Coverage | Physical | Equilibrated | Field |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2,940 | H | 5.18 / 5.21 | 6.00 / 4.67 | 5.48 / 4.24 | LU_pass | 2.263e-14 | 3.071e-13 | 1.927e-12 |
| 2 | 5,730 | H | 9.96 / 9.79 | 9.04 / 8.96 | 7.95 / 8.01 | LU_pass | 1.591e-14 | 8.708e-14 | 8.166e-13 |
| 3 | 8,608 | H | 16.76 / 16.77 | 15.83 / 16.03 | 13.70 / 13.64 | LU_pass | 1.417e-13 | 1.196e-13 | 2.725e-12 |
| 4 | 11,392 | H | 23.37 / 22.97 | 21.73 / 21.83 | 18.05 / 18.20 | LU_pass | 4.664e-14 | 8.994e-14 | 2.276e-12 |
| 5 | 14,282 | H | 36.40 / 33.83 | 32.53 / 32.37 | 26.19 / 26.30 | LU_pass | 3.342e-14 | 1.328e-13 | 3.838e-12 |
| 6 | 17,060 | H | 48.50 / 44.07 | 42.36 / 41.78 | 30.84 / 30.96 | LU_pass | 8.251e-14 | 1.424e-13 | 4.306e-12 |
| 7 | 19,946 | H | 54.14 / 51.11 | 49.75 / 48.71 | 36.28 / 36.45 | residual_only | 3.768e-13 | 9.761e-14 | — |
| 8 | 22,730 | H | 68.07 / 64.54 | 63.01 / 61.49 | 48.47 / 48.42 | residual_only | 9.672e-14 | 1.100e-13 | — |
| 9 | 25,612 | H | 90.76 / 84.17 | 81.51 / 82.00 | 65.13 / 65.61 | residual_only | 7.014e-14 | 1.183e-13 | — |
| 10 | 28,402 | H | 96.16 / 94.51 | 92.62 / 91.62 | 73.79 / 74.15 | residual_only | 2.466e-13 | 1.007e-13 | — |

#### Specified

| GHz | Unknowns | Backend | A | B | C | Coverage | Physical | Equilibrated | Field |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2,996 | D | 10.17 / 10.11 | 7.64 / 7.78 | 7.59 / 7.57 | LU_pass | 8.776e-16 | 1.139e-13 | 7.783e-13 |
| 2 | 5,788 | D | 23.49 / 22.90 | 19.07 / 18.59 | 19.29 / 18.29 | LU_pass | 4.575e-17 | 1.312e-16 | 1.902e-14 |
| 3 | 8,666 | D | 61.20 / 61.20 | 52.23 / 51.50 | 50.04 / 59.71 | LU_pass | 6.527e-16 | 7.293e-14 | 1.192e-12 |
| 4 | 11,452 | H | 44.08 / 44.44 | 40.65 / 39.93 | 37.30 / 38.18 | LU_pass | 2.944e-14 | 4.214e-13 | 5.158e-12 |
| 5 | 14,346 | H | 67.50 / 67.12 | 71.22 / 71.22 | 62.49 / 54.76 | LU_pass | 2.553e-14 | 2.117e-13 | 4.182e-12 |
| 6 | 17,120 | H | 91.02 / 90.05 | 77.40 / 75.92 | 69.07 / 75.90 | LU_pass | 2.598e-14 | 1.775e-13 | 3.378e-12 |
| 7 | 20,008 | H | 106.52 / 105.97 | 101.22 / 100.66 | 89.34 / 88.29 | residual_only | 6.240e-13 | 3.437e-13 | — |
| 8 | 22,794 | H | 144.14 / 141.85 | 128.30 / 126.92 | 119.03 / 101.74 | residual_only | 5.081e-13 | 1.093e-13 | — |
| 9 | 25,672 | H | 169.28 / 166.73 | 163.21 / 162.74 | 140.95 / 146.29 | residual_only | 2.590e-14 | 1.706e-13 | — |
| 10 | 28,466 | H | 197.18 / 195.14 | 184.42 / 183.31 | 175.61 / 173.93 | residual_only | 1.946e-13 | 1.346e-13 | — |

#### Startup

| GHz | Unknowns | Backend | A | B | C | Coverage | Physical | Equilibrated | Field |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1,936 | D | 5.22 / 5.17 | 5.18 / 5.22 | 5.04 / 5.12 | LU_pass | 4.084e-16 | 5.648e-15 | 1.749e-13 |
| 2 | 2,956 | D | 8.92 / 8.92 | 8.86 / 8.51 | 9.12 / 8.98 | LU_pass | 3.305e-16 | 2.209e-14 | 3.646e-13 |
| 3 | 3,994 | D | 16.40 / 16.46 | 16.52 / 16.78 | 16.62 / 16.61 | LU_pass | 7.025e-16 | 2.026e-14 | 2.988e-13 |
| 4 | 5,032 | D | 23.72 / 24.02 | 23.85 / 21.82 | 24.04 / 24.10 | LU_pass | 4.038e-17 | 7.508e-17 | 1.278e-15 |
| 5 | 6,100 | D | 34.64 / 34.53 | 34.76 / 31.18 | 35.18 / 34.99 | LU_pass | 3.825e-17 | 6.750e-17 | 1.397e-15 |
| 6 | 7,420 | D | 60.37 / 60.50 | 60.49 / 57.57 | 58.05 / 57.83 | LU_pass | 1.266e-15 | 6.224e-14 | 8.494e-13 |
| 7 | 8,530 | D | 76.61 / 77.25 | 76.77 / 74.57 | 74.73 / 74.34 | LU_pass | 3.030e-15 | 3.376e-14 | 4.165e-13 |
| 8 | 8,962 | D | 79.89 / 80.31 | 80.14 / 82.60 | 81.60 / 82.66 | LU_pass | 1.510e-14 | 7.119e-14 | 5.661e-13 |
| 9 | 10,396 | H | 61.81 / 61.61 | 61.93 / 64.86 | 55.76 / 55.45 | LU_pass | 5.474e-13 | 1.747e-13 | 3.408e-12 |
| 10 | 11,434 | H | 67.29 / 67.92 | 67.40 / 71.56 | 60.03 / 59.94 | LU_pass | 2.577e-13 | 1.389e-13 | 1.150e-12 |

Errors are maxima over the three matching companions, both channels and all azimuths. LU_pass requires all three limits. Residual_only uses the separate coefficient stream, with no direct field reference. The startup table uses delivered P3 fields and P3 scores. P2 scores are retained in [anchors](audit/anchors.csv). See [coverage](continuous/coverage.csv) for the exact companion names and digests.

## Family transfer

One thread, 2 GiB per request, three paired triplets per case and policy. Columns AB, AC and BC give median paired process-wall changes. Remaining changes are C relative to A. A dash means no comparable denominator. All 144 timed fields matched full-row companions.

| Case | Policy | Unknowns | Route | AB % | AC % | BC % | Assembly % | Factor % | Charge % | WS % | Retained % | Coefficients % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fin | automatic | 1,956 | D | -13.55 | -12.94 | 0.83 | -38.89 | -0.61 | -0.19 | -0.35 | — | — |
| fin | compressed | 1,956 | H | -12.53 | -19.78 | -7.49 | -42.85 | -0.08 | 1.61 | 1.57 | 14.25 | -31.08 |
| lip | automatic | 1,410 | D | -12.23 | -12.11 | -3.11 | -43.23 | 0.21 | -0.53 | -0.80 | — | — |
| lip | compressed | 1,410 | H | -11.63 | -15.45 | -3.24 | -37.10 | 0.72 | -1.94 | -2.22 | 10.98 | -27.74 |
| strips | automatic | 1,331 | D | -11.17 | -12.99 | -3.34 | -39.69 | 0.08 | 0.24 | 0.33 | — | — |
| strips | compressed | 1,331 | H | -12.17 | -17.81 | -6.01 | -42.11 | 3.89 | -3.99 | -5.04 | 14.86 | -24.71 |
| magnet | automatic | 1,768 | D | -13.38 | -13.54 | 0.19 | -52.14 | 0.69 | -0.96 | -1.10 | — | — |
| magnet | compressed | 1,768 | H | -13.50 | -12.80 | 0.81 | -37.49 | 5.38 | -3.73 | -5.04 | 23.36 | 1.82 |
| backed | automatic | 1,657 | D | -13.43 | -13.19 | 0.05 | -45.57 | -0.56 | 0.05 | -0.18 | — | — |
| backed | compressed | 1,657 | H | -11.22 | -12.63 | -2.01 | -28.94 | 4.61 | -1.06 | -1.38 | 8.93 | -30.07 |
| insert | automatic | 1,808 | D | -13.81 | -12.89 | 1.10 | -51.73 | -0.23 | -0.29 | -0.50 | — | — |
| insert | compressed | 1,808 | H | -11.91 | -13.27 | -1.43 | -31.19 | 4.73 | -6.80 | -8.25 | 8.25 | -12.64 |
| islands | automatic | 1,908 | D | -14.15 | -14.33 | -0.04 | -53.21 | 0.76 | 0.14 | -0.32 | — | — |
| islands | compressed | 1,908 | H | -13.96 | -11.76 | 2.55 | -29.42 | 3.92 | -7.41 | -8.63 | 10.14 | -10.87 |
| loose | automatic | 2,055 | D | -13.28 | -13.61 | -0.13 | -34.73 | 0.15 | -0.15 | -0.10 | — | — |
| loose | compressed | 2,055 | H | -18.97 | -29.08 | -11.96 | -47.29 | 0.61 | 1.04 | 0.83 | 6.16 | -37.64 |

The overall statistic uses an equal-weight median across the eight family medians. The leave-one-family-out interval shows sensitivity to case composition. It is not a confidence interval.

| Policy | Pair | Faster pairs / 24 | Faster cases / 8 | Median % | Omit one range % | Process CPU % | Assembly % | Factor % | Charge % | WS % |
|---|---|---|---|---|---|---|---|---|---|---|
| automatic | AB | 24 | 8 | -13.40 | -13.43 to -13.38 | -14.07 | -42.77 | -0.06 | -0.18 | -0.25 |
| automatic | AC | 24 | 8 | -13.09 | -13.19 to -12.99 | -13.23 | -44.40 | 0.11 | -0.17 | -0.33 |
| automatic | BC | 11 | 4 | 0.00 | -0.04 to 0.05 | 0.24 | -0.48 | -0.22 | -0.06 | -0.13 |
| compressed | AB | 24 | 8 | -12.35 | -12.53 to -12.17 | -12.95 | -29.29 | 0.77 | -0.21 | -0.17 |
| compressed | AC | 24 | 8 | -14.36 | -15.45 to -13.27 | -14.92 | -37.29 | 3.90 | -2.84 | -3.63 |
| compressed | BC | 17 | 6 | -2.63 | -3.24 to -2.01 | -3.26 | -8.21 | 2.05 | -2.44 | -3.17 |

## Full dense audits

Each row groups the three arms on the same mesh. The triplet is the number of physical, equilibrated and field misses out of 722 in each arm. A column can fail more than one check. The final three columns give the maximum C scores. An asterisk beside a case indicates that A and C agreed with the Linux mesh digest for that case. Route controls are kept separate from the 34 ordinary fixtures.

### Ordinary compressed

| Case | Policy | Unknowns | Route | A misses | B misses | C misses | C physical | C equilibrated | C field |
|---|---|---|---|---|---|---|---|---|---|
| notch ∗ | h | 1,744 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.164e-14 | 4.172e-15 | 2.138e-13 |
| fin ∗ | h | 1,956 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.423e-14 | 6.408e-15 | 9.403e-14 |
| shield ∗ | h | 1,667 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.331e-14 | 5.458e-15 | 1.267e-13 |
| lip ∗ | h | 1,410 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.493e-14 | 5.401e-15 | 3.543e-14 |
| ramp ∗ | h | 1,422 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4.639e-14 | 3.246e-15 | 1.291e-13 |
| strips ∗ | h | 1,331 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.617e-14 | 1.576e-15 | 2.595e-13 |
| prism ∗ | h | 1,972 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 9.220e-17 | 7.531e-15 | 1.438e-13 |
| magnet ∗ | h | 1,768 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.029e-16 | 1.733e-14 | 1.074e-13 |
| foil ∗ | h | 1,368 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4.864e-16 | 4.129e-14 | 2.824e-13 |
| backed ∗ | h | 1,657 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.059e-14 | 3.882e-14 | 3.695e-13 |
| offset ∗ | h | 1,884 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4.644e-15 | 2.075e-14 | 2.550e-13 |
| insert ∗ | h | 1,808 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 8.526e-15 | 9.966e-14 | 3.605e-13 |
| gap ∗ | h | 1,936 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.074e-14 | 1.851e-16 | 2.117e-13 |
| islands ∗ | h | 1,908 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 5.939e-15 | 9.332e-15 | 4.615e-13 |
| bridge ∗ | h | 2,127 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4.921e-15 | 1.094e-15 | 4.156e-13 |
| loose ∗ | h | 2,055 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 3.567e-15 | 9.313e-16 | 2.138e-13 |
| offsetP2 ∗ | h | 1,684 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.937e-15 | 1.558e-14 | 3.200e-13 |
| finP3 ∗ | h | 2,634 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.502e-14 | 9.418e-15 | 2.418e-13 |
| talon ∗ | h | 4,105 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 6.628e-14 | 2.787e-14 | 2.337e-13 |
| pebbles ∗ | h | 4,082 | H | 0 / 0 / 3 | 0 / 0 / 3 | 0 / 0 / 0 | 1.926e-14 | 1.413e-15 | 4.271e-12 |
| sails ∗ | h | 4,172 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.484e-14 | 7.411e-15 | 2.528e-13 |
| stack | h | 1,940 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.697e-15 | 8.793e-16 | 6.279e-14 |
| ecc | h | 1,510 | H | 0 / 361 / 0 | 0 / 361 / 0 | 0 / 0 / 0 | 5.830e-16 | 5.420e-13 | 7.075e-11 |
| loss | h | 1,510 | H | 0 / 82 / 0 | 0 / 82 / 0 | 0 / 0 / 0 | 7.094e-15 | 8.246e-14 | 1.060e-12 |
| cyl192 | h | 768 | T | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.094e-16 | 6.620e-13 | 3.697e-11 |
| cyl384 | h | 1,536 | H | 0 / 181 / 0 | 0 / 181 / 0 | 0 / 0 / 0 | 2.228e-16 | 6.110e-14 | 8.039e-13 |
| cyl768 | h | 3,072 | H | 0 / 722 / 56 | 0 / 722 / 56 | 0 / 0 / 0 | 3.618e-15 | 2.787e-13 | 1.256e-11 |
| extreme | h | 3,072 | H | 0 / 722 / 575 | 0 / 722 / 575 | 0 / 0 / 0 | 5.334e-15 | 7.157e-14 | 4.493e-13 |
| xfer_mag | h | 1,510 | H | 0 / 554 / 139 | 0 / 554 / 139 | 0 / 0 / 0 | 1.401e-15 | 1.010e-13 | 1.398e-11 |
| xfer_skew | h | 1,510 | H | 0 / 677 / 291 | 0 / 677 / 291 | 0 / 0 / 0 | 8.372e-16 | 4.717e-14 | 8.465e-12 |
| xfer_weak | h | 1,510 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.597e-15 | 9.410e-15 | 1.379e-13 |
| xfer_loss | h | 1,510 | H | 0 / 473 / 0 | 0 / 473 / 0 | 0 / 0 / 0 | 5.108e-16 | 3.493e-13 | 9.044e-12 |
| xfer_three | h | 1,940 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.327e-15 | 3.280e-15 | 1.009e-13 |
| xfer_p2 | h | 3,020 | H | 0 / 722 / 361 | 0 / 722 / 361 | 0 / 0 / 0 | 1.273e-14 | 4.480e-14 | 2.533e-12 |

### Transfer Automatic

| Case | Policy | Unknowns | Route | A misses | B misses | C misses | C physical | C equilibrated | C field |
|---|---|---|---|---|---|---|---|---|---|
| fin ∗ | u | 1,956 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4.809e-15 | 8.234e-16 | 6.764e-15 |
| lip ∗ | u | 1,410 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 9.328e-15 | 2.872e-15 | 4.138e-14 |
| strips ∗ | u | 1,331 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 8.984e-15 | 7.778e-16 | 5.234e-15 |
| magnet ∗ | u | 1,768 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.040e-17 | 8.701e-17 | 2.406e-14 |
| backed ∗ | u | 1,657 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 7.014e-16 | 1.846e-16 | 7.998e-14 |
| insert ∗ | u | 1,808 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 6.079e-16 | 1.067e-16 | 6.362e-14 |
| islands ∗ | u | 1,908 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.645e-15 | 2.277e-16 | 9.042e-14 |
| loose ∗ | u | 2,055 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 6.523e-16 | 1.413e-16 | 1.000e-14 |

### Adverse controls

| Case | Policy | Unknowns | Route | A misses | B misses | C misses | C physical | C equilibrated | C field |
|---|---|---|---|---|---|---|---|---|---|
| skew400 | h | 2,000 | H | 0 / 722 / 361 | 0 / 722 / 361 | 0 / 0 / 0 | 3.386e-15 | 3.705e-14 | 6.679e-13 |
| pecnear | h | 2,257 | H | 0 / 722 / 361 | 0 / 722 / 361 | 0 / 361 / 181 | 1.134e-14 | 5.622e-11 | 2.404e-10 |
| projection | h | 2,000 | H | 0 / 722 / 361 | 0 / 722 / 361 | 0 / 722 / 361 | 3.260e-14 | 2.456e-10 | 4.251e-09 |
| tiled | h | 2,000 | T | 0 / 361 / 218 | 0 / 361 / 200 | 0 / 361 / 200 | 2.995e-16 | 3.936e-12 | 2.857e-10 |

### Other monostatic controls and frequencies

| Case | Policy | Unknowns | Route | A misses | B misses | C misses | C physical | C equilibrated | C field |
|---|---|---|---|---|---|---|---|---|---|
| airfoil1 ∗ | u | 2,996 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 8.641e-16 | 1.139e-13 | 7.783e-13 |
| airfoil2 ∗ | u | 5,788 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 5.419e-17 | 2.188e-16 | 2.496e-14 |
| airfoil3 ∗ | u | 8,666 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 6.527e-16 | 7.293e-14 | 1.192e-12 |
| duet1 | h | 960 | T | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 3.082e-16 | 1.172e-14 | 1.992e-12 |
| duet1 | u | 960 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.329e-15 | 2.893e-16 | 1.968e-13 |
| duet2 | h | 1,856 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.511e-14 | 4.000e-15 | 1.446e-12 |
| duet2 | u | 1,856 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.960e-15 | 6.607e-16 | 7.710e-13 |
| duet3 | h | 2,750 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.864e-14 | 1.118e-14 | 6.185e-12 |
| duet3 | u | 2,750 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4.658e-15 | 1.248e-15 | 1.759e-12 |
| duet10 | u | 9,016 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4.223e-15 | 1.429e-15 | 7.073e-12 |
| mantle1 | h | 898 | T | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 3.041e-16 | 1.178e-14 | 3.259e-12 |
| mantle1 | u | 898 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.284e-15 | 5.648e-16 | 3.237e-13 |
| mantle2 | h | 1,732 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.891e-14 | 2.202e-14 | 2.382e-12 |
| mantle2 | u | 1,732 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.239e-15 | 1.006e-15 | 1.225e-12 |
| mantle3 | h | 2,559 | H | 0 / 0 / 60 | 0 / 0 / 60 | 0 / 0 / 0 | 2.038e-14 | 2.012e-14 | 1.749e-11 |
| mantle3 | u | 2,559 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 5.178e-15 | 1.268e-15 | 1.749e-12 |
| mantle10 | u | 8,372 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.055e-14 | 3.010e-15 | 7.333e-12 |
| duet4 | u | 3,652 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.324e-14 | 2.443e-15 | 3.471e-12 |
| mantle4 | u | 3,401 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 8.403e-15 | 1.934e-15 | 2.697e-12 |
| airfoil4 ∗ | u | 11,452 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 5.494e-15 | 4.114e-13 | 5.158e-12 |
| duet5 | u | 4,538 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 6.184e-15 | 1.871e-15 | 2.129e-12 |
| mantle5 | u | 4,224 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.203e-14 | 2.249e-15 | 3.464e-12 |
| duet6 | u | 5,436 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.689e-14 | 2.662e-15 | 3.378e-12 |
| mantle6 | u | 5,046 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.605e-14 | 2.795e-15 | 3.466e-12 |
| duet7 | u | 6,344 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.004e-14 | 2.323e-15 | 5.635e-12 |
| mantle7 | u | 5,886 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.813e-14 | 2.771e-15 | 5.919e-12 |
| duet8 | u | 7,236 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.631e-14 | 2.942e-15 | 8.055e-12 |
| mantle8 | u | 6,718 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2.722e-14 | 2.614e-15 | 8.232e-12 |
| duet9 | u | 8,120 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4.710e-15 | 1.455e-15 | 6.041e-12 |
| mantle9 | u | 7,545 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 9.853e-15 | 2.476e-15 | 7.376e-12 |
| noDiskduet | u | 9,016 | H | 0 / 0 / 22 | 0 / 0 / 22 | 0 / 0 / 0 | 3.184e-14 | 2.950e-15 | 6.876e-11 |
| noDiskmantle | u | 8,372 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.161e-14 | 3.010e-15 | 7.333e-12 |
| desktop2 ∗ | u | 5,788 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4.575e-17 | 1.312e-16 | 1.829e-14 |
| desktop3 ∗ | u | 8,666 | D | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 6.527e-16 | 7.293e-14 | 1.192e-12 |
| airfoil5 ∗ | u | 14,346 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1.929e-15 | 1.592e-13 | 4.182e-12 |
| airfoil6 ∗ | u | 17,120 | H | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 5.488e-15 | 1.407e-13 | 2.482e-12 |

The policy code h means compressed. The code u means Automatic. The separately named noDisk cases deny scratch availability in a disposable worker. The desktop2 and desktop3 companions restore the existing desktop reflection policy. See [all failed angles](audit/all_misses.csv), [operator records](audit/operator_factors.csv) and [Linux matching](audit/linux_vs_windows.csv).

## Cylinder cross-check

Complex relative error against the independent circular series. The ratio is previous error divided by current error after doubling resolution. This test includes physical discretization error.

| Elements index | Unknowns | Channel | A | B | C | Dense | C ratio |
|---|---|---|---|---|---|---|---|
| 192 | 768 | VV | 1.189e-03 | 1.189e-03 | 1.189e-03 | 1.189e-03 | — |
| 192 | 768 | HH | 1.329e-03 | 1.329e-03 | 1.329e-03 | 1.329e-03 | — |
| 384 | 1536 | VV | 2.971e-04 | 2.971e-04 | 2.971e-04 | 2.971e-04 | 4.0038 |
| 384 | 1536 | HH | 3.362e-04 | 3.362e-04 | 3.362e-04 | 3.362e-04 | 3.9541 |
| 768 | 3072 | VV | 7.424e-05 | 7.424e-05 | 7.424e-05 | 7.424e-05 | 4.0018 |
| 768 | 3072 | HH | 8.455e-05 | 8.455e-05 | 8.455e-05 | 8.455e-05 | 3.9763 |

## Isolated Automatic comparisons

One fresh process at a time, one thread per solve. The two repetitions alternate order at each frequency. Sum process and stage times over ten independent launches per arm. Use the maximum process memory over the ten. Airfoil includes points without dense field references. All points appear as costs, independent of coverage.

| Case | Round | Arm | D points | LU links | Wall | CPU | Solve | Assembly | Factor | Estimate | Angular | Charge | WS | Scratch |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| airfoil | 1 | A | 3 | 6 | 666.82 | 663.58 | 653.13 | 362.03 | 72.07 | 80.11 | 104.77 | 3,781 | 3,497 | 0 |
| airfoil | 1 | B | 3 | 6 | 621.63 | 618.47 | 607.87 | 317.48 | 72.09 | 80.11 | 104.25 | 3,780 | 3,497 | 0 |
| airfoil | 1 | C | 3 | 6 | 583.31 | 580.92 | 569.57 | 245.10 | 73.90 | 104.64 | 108.92 | 3,779 | 3,495 | 0 |
| airfoil | 2 | A | 3 | 6 | 666.26 | 663.03 | 652.50 | 362.14 | 71.98 | 80.09 | 104.38 | 3,780 | 3,496 | 0 |
| airfoil | 2 | B | 3 | 6 | 621.51 | 618.91 | 607.80 | 317.41 | 72.02 | 80.06 | 104.40 | 3,780 | 3,496 | 0 |
| airfoil | 2 | C | 3 | 6 | 584.22 | 580.92 | 570.45 | 245.30 | 74.32 | 104.70 | 109.14 | 3,780 | 3,498 | 0 |
| duet | 1 | A | 10 | 10 | 219.86 | 220.92 | 206.09 | 42.89 | 93.74 | 2.91 | 49.18 | 1,948 | 1,918 | 1,240 |
| duet | 1 | B | 10 | 10 | 206.14 | 206.95 | 192.23 | 29.01 | 93.81 | 2.92 | 49.26 | 1,946 | 1,917 | 1,240 |
| duet | 1 | C | 10 | 10 | 206.09 | 207.25 | 192.24 | 28.89 | 93.87 | 2.91 | 49.25 | 1,945 | 1,915 | 1,240 |
| duet | 2 | A | 10 | 10 | 218.89 | 219.86 | 205.47 | 42.64 | 93.80 | 2.91 | 49.07 | 1,950 | 1,920 | 1,240 |
| duet | 2 | B | 10 | 10 | 205.27 | 205.56 | 191.79 | 28.82 | 93.85 | 2.91 | 49.11 | 1,947 | 1,917 | 1,240 |
| duet | 2 | C | 10 | 10 | 205.44 | 205.91 | 191.90 | 28.90 | 93.85 | 2.94 | 49.12 | 1,949 | 1,919 | 1,240 |
| mantle | 1 | A | 10 | 10 | 221.67 | 221.91 | 207.84 | 71.71 | 75.69 | 2.80 | 41.32 | 2,112 | 2,081 | 1,069 |
| mantle | 1 | B | 10 | 10 | 201.64 | 201.48 | 187.77 | 53.30 | 75.54 | 2.80 | 39.68 | 2,102 | 2,073 | 1,069 |
| mantle | 1 | C | 10 | 10 | 200.68 | 201.14 | 186.82 | 52.98 | 75.21 | 2.78 | 39.68 | 2,110 | 2,080 | 1,069 |
| mantle | 2 | A | 10 | 10 | 220.98 | 221.23 | 207.46 | 71.85 | 75.49 | 2.80 | 41.12 | 2,113 | 2,081 | 1,069 |
| mantle | 2 | B | 10 | 10 | 200.92 | 201.09 | 187.34 | 53.26 | 75.40 | 2.79 | 39.67 | 2,108 | 2,078 | 1,069 |
| mantle | 2 | C | 10 | 10 | 201.13 | 201.33 | 187.52 | 53.10 | 75.56 | 2.80 | 39.86 | 2,112 | 2,082 | 1,069 |

Changes in summed process wall and CPU. The last column lists slower or tied frequency points in GHz. Matched-only rows require both arms to link to passing LU companions.

| Case | Round | Pair | View | Points | Before | After | Wall % | CPU % | Assembly % | Charge % | Slower or tied |
|---|---|---|---|---|---|---|---|---|---|---|---|
| airfoil | 1 | AB | all_observations | 10 | 666.82 | 621.63 | -6.78 | -6.80 | -12.31 | -0.01 | — |
| airfoil | 1 | AB | matched_only | 6 | 228.72 | 210.92 | -7.78 | -7.82 | -15.48 | -0.01 | — |
| airfoil | 1 | AC | all_observations | 10 | 666.82 | 583.31 | -12.52 | -12.46 | -32.30 | -0.03 | — |
| airfoil | 1 | AC | matched_only | 6 | 228.72 | 200.95 | -12.14 | -11.98 | -31.93 | -0.03 | — |
| airfoil | 1 | BC | all_observations | 10 | 621.63 | 583.31 | -6.16 | -6.07 | -22.80 | -0.02 | 1/2 |
| airfoil | 1 | BC | matched_only | 6 | 210.92 | 200.95 | -4.73 | -4.52 | -19.47 | -0.02 | 1/2 |
| airfoil | 2 | AB | all_observations | 10 | 666.26 | 621.51 | -6.72 | -6.66 | -12.35 | 0.00 | — |
| airfoil | 2 | AB | matched_only | 6 | 227.94 | 210.81 | -7.52 | -7.63 | -15.49 | 0.00 | — |
| airfoil | 2 | AC | all_observations | 10 | 666.26 | 584.22 | -12.31 | -12.38 | -32.26 | 0.02 | — |
| airfoil | 2 | AC | matched_only | 6 | 227.94 | 200.91 | -11.86 | -11.93 | -31.94 | 0.02 | — |
| airfoil | 2 | BC | all_observations | 10 | 621.51 | 584.22 | -6.00 | -6.14 | -22.72 | 0.02 | 1/3 |
| airfoil | 2 | BC | matched_only | 6 | 210.81 | 200.91 | -4.70 | -4.65 | -19.47 | 0.02 | 1/3 |
| duet | 1 | AB | all_observations | 10 | 219.86 | 206.14 | -6.24 | -6.32 | -32.37 | -0.08 | — |
| duet | 1 | AC | all_observations | 10 | 219.86 | 206.09 | -6.26 | -6.19 | -32.64 | -0.18 | — |
| duet | 1 | BC | all_observations | 10 | 206.14 | 206.09 | -0.02 | 0.14 | -0.41 | -0.09 | 3/4/5/8/9 |
| duet | 2 | AB | all_observations | 10 | 218.89 | 205.27 | -6.22 | -6.50 | -32.41 | -0.13 | — |
| duet | 2 | AC | all_observations | 10 | 218.89 | 205.44 | -6.14 | -6.35 | -32.23 | -0.01 | — |
| duet | 2 | BC | all_observations | 10 | 205.27 | 205.44 | 0.08 | 0.17 | 0.26 | 0.13 | 2/4/6/8/9 |
| mantle | 1 | AB | all_observations | 10 | 221.67 | 201.64 | -9.04 | -9.20 | -25.68 | -0.47 | — |
| mantle | 1 | AC | all_observations | 10 | 221.67 | 200.68 | -9.47 | -9.36 | -26.12 | -0.11 | — |
| mantle | 1 | BC | all_observations | 10 | 201.64 | 200.68 | -0.47 | -0.17 | -0.60 | 0.36 | 7 |
| mantle | 2 | AB | all_observations | 10 | 220.98 | 200.92 | -9.08 | -9.10 | -25.88 | -0.26 | — |
| mantle | 2 | AC | all_observations | 10 | 220.98 | 201.13 | -8.98 | -9.00 | -26.10 | -0.07 | — |
| mantle | 2 | BC | all_observations | 10 | 200.92 | 201.13 | 0.11 | 0.12 | -0.30 | 0.19 | 1/2/4/5/6/8 |

### Process seconds by frequency and round

| Case | GHz | Unknowns | Route | A | B | C | Direct status |
|---|---|---|---|---|---|---|---|
| airfoil | 1 | 2,996 | D | 7.36 / 7.33 | 6.38 / 6.40 | 6.39 / 6.41 | matched |
| airfoil | 2 | 5,788 | D | 20.77 / 20.79 | 19.02 / 19.09 | 19.07 / 19.03 | matched |
| airfoil | 3 | 8,666 | D | 48.97 / 48.39 | 46.45 / 46.29 | 45.89 / 46.39 | matched |
| airfoil | 4 | 11,452 | H | 36.26 / 36.21 | 33.04 / 32.91 | 31.43 / 31.24 | matched |
| airfoil | 5 | 14,346 | H | 53.14 / 53.01 | 48.83 / 48.75 | 43.93 / 43.68 | matched |
| airfoil | 6 | 17,120 | H | 62.21 / 62.21 | 57.20 / 57.36 | 54.24 / 54.15 | matched |
| airfoil | 7 | 20,008 | H | 76.79 / 76.54 | 70.88 / 71.10 | 65.34 / 65.57 | timing_only |
| airfoil | 8 | 22,794 | H | 97.74 / 98.18 | 91.78 / 91.68 | 87.26 / 87.49 | timing_only |
| airfoil | 9 | 25,672 | H | 125.52 / 124.98 | 117.97 / 117.34 | 104.27 / 104.30 | timing_only |
| airfoil | 10 | 28,466 | H | 138.06 / 138.61 | 130.08 / 130.58 | 125.50 / 125.94 | timing_only |
| duet | 1 | 960 | D | 3.42 / 2.64 | 3.02 / 2.40 | 2.92 / 2.38 | matched |
| duet | 2 | 1,856 | D | 3.89 / 3.90 | 3.39 / 3.38 | 3.39 / 3.42 | matched |
| duet | 3 | 2,750 | D | 5.82 / 5.80 | 5.06 / 5.10 | 5.13 / 5.06 | matched |
| duet | 4 | 3,652 | D | 8.73 / 8.65 | 7.63 / 7.63 | 7.63 / 7.65 | matched |
| duet | 5 | 4,538 | D | 12.33 / 12.30 | 11.07 / 11.09 | 11.09 / 11.07 | matched |
| duet | 6 | 5,436 | D | 17.43 / 17.45 | 15.92 / 15.87 | 15.86 / 15.93 | matched |
| duet | 7 | 6,344 | D | 25.18 / 25.09 | 23.58 / 23.50 | 23.46 / 23.41 | matched |
| duet | 8 | 7,236 | D | 33.87 / 33.97 | 31.93 / 31.82 | 32.04 / 32.10 | matched |
| duet | 9 | 8,120 | D | 48.24 / 47.68 | 45.67 / 45.49 | 45.76 / 45.68 | matched |
| duet | 10 | 9,016 | D | 60.94 / 61.40 | 58.87 / 59.00 | 58.81 / 58.74 | matched |
| mantle | 1 | 898 | D | 3.33 / 2.60 | 2.97 / 2.38 | 2.73 / 2.38 | matched |
| mantle | 2 | 1,732 | D | 3.81 / 3.83 | 3.40 / 3.36 | 3.38 / 3.40 | matched |
| mantle | 3 | 2,559 | D | 5.70 / 5.71 | 5.01 / 5.05 | 4.99 / 5.03 | matched |
| mantle | 4 | 3,401 | D | 8.31 / 8.41 | 7.43 / 7.42 | 7.40 / 7.45 | matched |
| mantle | 5 | 4,224 | D | 11.78 / 11.80 | 10.76 / 10.64 | 10.76 / 10.74 | matched |
| mantle | 6 | 5,046 | D | 16.24 / 16.21 | 14.90 / 14.86 | 14.85 / 14.96 | matched |
| mantle | 7 | 5,886 | D | 22.15 / 22.04 | 20.50 / 20.68 | 20.53 / 20.67 | matched |
| mantle | 8 | 6,718 | D | 36.71 / 36.90 | 33.38 / 33.11 | 33.10 / 33.23 | matched |
| mantle | 9 | 7,545 | D | 50.10 / 50.21 | 45.95 / 46.08 | 45.63 / 46.02 | matched |
| mantle | 10 | 8,372 | D | 63.54 / 63.27 | 57.34 / 57.33 | 57.31 / 57.24 | matched |

See [processes](isolated/processes.csv), [all timings](isolated/pairs.csv), [comparison with Linux and desktop](isolated/linkage.csv) and [residual coverage](isolated/coverage.csv).
