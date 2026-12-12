| case | unknowns | method | n | main s (min-max) | branch s (min-max) | speedup | main peak MiB | branch peak MiB | main op/inv MiB | branch op/inv MiB |
|---|---|---|---|---|---|---|---|---|---|---|
| egg2_1.0 | 3843 | compressed | 2/2 | 20.5 (20.5-20.5) | 15.4 (15.2-15.6) | 1.33x | 314 | 285 | 136/68 | 107/68 |
| egg2_1.0 | 3843 | dense | 2/2 | 14.8 (14.7-15.0) | 12.6 (12.5-12.7) | 1.18x | 820 | 820 | 0/0 | 0/0 |
| egg2_2.0 | 6125 | compressed | 2/2 | 34.5 (33.9-35.2) | 28.6 (27.0-30.2) | 1.21x | 494 | 434 | 264/121 | 199/122 |
| egg2_2.0 | 6125 | dense | 2/2 | 35.6 (35.4-35.8) | 32.7 (32.6-32.7) | 1.09x | 1886 | 1885 | 0/0 | 0/0 |
| egg2_3.0 | 9133 | compressed | 2/2 | 55.3 (54.7-55.9) | 43.6 (43.1-44.0) | 1.27x | 711 | 628 | 407/198 | 325/199 |
| egg2_3.0 | 9133 | dense | 2/2 | 86.9 (83.9-89.9) | 77.4 (76.9-77.9) | 1.12x | 4015 | 4016 | 0/0 | 0/0 |
| foil_1.35 | 4156 | compressed | 2/2 | 19.0 (19.0-19.0) | 16.7 (16.3-17.1) | 1.14x | 361 | 318 | 172/79 | 127/80 |
| foil_1.35 | 4156 | dense | 2/2 | 17.9 (17.6-18.3) | 14.0 (13.7-14.4) | 1.28x | 940 | 940 | 0/0 | 0/0 |
| foil_2.7 | 7850 | compressed | 2/2 | 42.2 (41.5-42.9) | 33.8 (32.9-34.7) | 1.25x | 598 | 546 | 322/163 | 267/164 |
| foil_2.7 | 7850 | dense | 2/2 | 61.2 (60.5-61.9) | 54.2 (53.6-54.8) | 1.13x | 3016 | 3010 | 0/0 | 0/0 |
| kite_12 | 7886 | compressed | 3/3 | 56.6 (55.2-60.2) | 42.8 (41.4-44.5) | 1.32x | 683 | 638 | 371/226 | 321/226 |
| kite_12 | 7886 | dense | 3/3 | 72.0 (68.1-78.5) | 59.7 (56.4-65.7) | 1.21x | 3048 | 3048 | 0/0 | 0/0 |
| kite_12_t4 | 7886 | compressed | 2/2 | 38.7 (38.5-38.9) | 30.4 (30.1-30.8) | 1.27x | 844 | 880 | 371/226 | 321/226 |
| kite_12_t4 | 7886 | dense | 2/2 | 30.0 (29.9-30.1) | 26.4 (25.8-26.9) | 1.14x | 3066 | 3070 | 0/0 | 0/0 |
| kite_24 | 15322 | compressed | 2/2 | 199.6 (166.4-232.7) | 240.6 (240.3-240.9) | 0.83x | 1694 | 2414 | 990/705 | 893/706 |
| kite_3 | 2322 | compressed | 3/3 | 8.6 (7.9-9.1) | 6.7 (6.1-6.7) | 1.29x | 212 | 195 | 68/31 | 52/31 |
| kite_3 | 2322 | dense | 3/3 | 6.5 (6.0-6.7) | 5.1 (4.3-5.3) | 1.27x | 378 | 378 | 0/0 | 0/0 |
| kite_6 | 4206 | compressed | 3/3 | 21.0 (20.2-22.9) | 15.8 (14.7-17.8) | 1.33x | 348 | 311 | 156/78 | 120/78 |
| kite_6 | 4206 | dense | 3/3 | 19.3 (18.6-19.9) | 15.6 (14.3-16.3) | 1.23x | 963 | 964 | 0/0 | 0/0 |
| kitep2 | 5736 | compressed | 2/2 | 32.6 (32.0-33.1) | 31.5 (31.5-31.6) | 1.03x | 424 | 393 | 187/94 | 156/95 |
| kitep2 | 5736 | dense | 2/2 | 38.0 (37.5-38.5) | 38.4 (37.9-38.9) | 0.99x | 1702 | 1702 | 0/0 | 0/0 |
| mixed2 | 5042 | dense | 2/2 | 72.9 (71.9-73.8) | 35.4 (34.7-36.2) | 2.06x | 1209 | 954 | 0/0 | 0/0 |

| case | method | branch | stage medians (s) | gate | err |
|---|---|---|---|---|---|
| egg2_1.0 | compressed | dev | compressed_assembly 11.86, condition_estimation 0.84, factorization 1.38, hmatrix_assembly 11.73, hmatrix_norms 0.26, linear_solve 0.74, operators 8.23, rhs_compression 0.77 | {'True'} | {'None'} |
| egg2_1.0 | compressed | main | compressed_assembly 16.75, condition_estimation 0.88, factorization 1.53, hmatrix_assembly 16.62, hmatrix_norms 0.23, linear_solve 0.78, operators 12.66, rhs_compression 0.79 | {'True'} | {'None'} |
| egg2_1.0 | dense | dev | condition_estimation 0.34, condition_scaling 0.06, factorization 3.91, linear_solve 0.72, operators 6.36, rhs_compression 0.74, rhs_solve 0.33 | {'True'} | {'None'} |
| egg2_1.0 | dense | main | condition_estimation 0.34, condition_scaling 0.05, factorization 3.87, linear_solve 0.76, operators 8.60, rhs_compression 0.77, rhs_solve 0.33 | {'True'} | {'None'} |
| egg2_2.0 | compressed | dev | compressed_assembly 21.55, condition_estimation 2.60, excitation 0.03, factorization 2.31, hmatrix_assembly 21.34, hmatrix_norms 0.65, linear_solve 1.35, operators 15.05, rhs_compression 1.38 | {'True'} | {'None'} |
| egg2_2.0 | compressed | main | compressed_assembly 27.14, condition_estimation 2.62, excitation 0.06, factorization 2.46, hmatrix_assembly 26.95, hmatrix_norms 0.58, linear_solve 1.52, operators 20.29, rhs_compression 1.55 | {'True'} | {'None'} |
| egg2_2.0 | dense | dev | condition_estimation 1.46, condition_scaling 0.12, excitation 0.06, factorization 15.22, linear_solve 1.92, operators 11.70, rhs_compression 1.95, rhs_solve 0.84 | {'True'} | {'None'} |
| egg2_2.0 | dense | main | condition_estimation 1.46, condition_scaling 0.12, excitation 0.06, factorization 15.29, linear_solve 1.83, operators 14.45, rhs_compression 1.84, rhs_solve 0.80 | {'True'} | {'None'} |
| egg2_3.0 | compressed | dev | compressed_assembly 33.17, condition_estimation 3.27, excitation 0.07, factorization 3.96, hmatrix_assembly 32.84, hmatrix_norms 1.48, hmatrix_validation 0.08, linear_solve 2.12, operators 19.09, rhs_compression 2.16 | {'False'} | {'None'} |
| egg2_3.0 | compressed | main | compressed_assembly 44.38, condition_estimation 3.38, excitation 0.09, factorization 4.20, hmatrix_assembly 44.01, hmatrix_norms 1.32, hmatrix_validation 0.07, linear_solve 2.25, operators 28.88, rhs_compression 2.30 | {'False'} | {'None'} |
| egg2_3.0 | dense | dev | condition_estimation 2.26, condition_scaling 0.26, excitation 0.08, factorization 50.36, linear_solve 4.00, operators 15.96, rhs_compression 4.04, rhs_solve 1.78 | {'False'} | {'None'} |
| egg2_3.0 | dense | main | condition_estimation 2.34, condition_scaling 0.26, excitation 0.11, factorization 52.34, linear_solve 4.10, operators 23.09, rhs_compression 4.13, rhs_solve 1.85 | {'False'} | {'None'} |
| foil_1.35 | compressed | dev | compressed_assembly 13.12, condition_estimation 0.92, factorization 1.29, hmatrix_assembly 12.96, hmatrix_norms 0.32, linear_solve 0.83, operators 7.78, rhs_compression 0.84 | {'True'} | {'None'} |
| foil_1.35 | compressed | main | compressed_assembly 15.04, condition_estimation 0.93, factorization 1.49, hmatrix_assembly 14.88, hmatrix_norms 0.27, linear_solve 0.93, operators 11.31, rhs_compression 0.95 | {'True'} | {'None'} |
| foil_1.35 | dense | dev | condition_estimation 0.31, condition_scaling 0.05, factorization 4.84, linear_solve 0.83, operators 5.73, rhs_compression 0.85, rhs_solve 0.38 | {'True'} | {'None'} |
| foil_1.35 | dense | main | condition_estimation 0.31, condition_scaling 0.06, factorization 4.87, linear_solve 0.85, operators 9.61, rhs_compression 0.86, rhs_solve 0.38 | {'True'} | {'None'} |
| foil_2.7 | compressed | dev | compressed_assembly 25.42, condition_estimation 2.76, excitation 0.06, factorization 3.04, hmatrix_assembly 25.12, hmatrix_norms 1.08, hmatrix_validation 0.07, linear_solve 1.71, operators 13.52, rhs_compression 1.75 | {'True'} | {'None'} |
| foil_2.7 | compressed | main | compressed_assembly 33.56, condition_estimation 2.51, excitation 0.07, factorization 3.41, hmatrix_assembly 33.29, hmatrix_norms 0.99, hmatrix_validation 0.06, linear_solve 1.81, operators 22.86, rhs_compression 1.84 | {'True'} | {'None'} |
| foil_2.7 | dense | dev | condition_estimation 1.11, condition_scaling 0.17, excitation 0.08, factorization 31.45, linear_solve 2.94, operators 13.30, rhs_compression 2.96, rhs_solve 1.29 | {'True'} | {'None'} |
| foil_2.7 | dense | main | condition_estimation 1.08, condition_scaling 0.17, excitation 0.08, factorization 31.01, linear_solve 2.96, operators 20.47, rhs_compression 2.98, rhs_solve 1.29 | {'True'} | {'None'} |
| kite_12 | compressed | dev | compressed_assembly 34.14, condition_estimation 1.97, excitation 0.12, factorization 4.56, hmatrix_assembly 33.87, hmatrix_norms 1.19, hmatrix_validation 0.08, linear_solve 1.14, operators 22.83, rhs_compression 1.17 | {'True'} | {'None'} |
| kite_12 | compressed | main | compressed_assembly 47.39, condition_estimation 2.02, excitation 0.17, factorization 4.87, hmatrix_assembly 47.04, hmatrix_norms 1.06, hmatrix_validation 0.08, linear_solve 1.27, operators 36.88, rhs_compression 1.30 | {'True'} | {'None'} |
| kite_12 | dense | dev | condition_estimation 1.00, condition_scaling 0.15, excitation 0.14, factorization 28.67, linear_solve 5.57, operators 21.07, rhs_compression 5.59, rhs_solve 2.32 | {'True'} | {'None'} |
| kite_12 | dense | main | condition_estimation 0.94, condition_scaling 0.14, excitation 0.17, factorization 28.04, linear_solve 5.36, operators 34.31, rhs_compression 5.38, rhs_solve 2.23 | {'True'} | {'None'} |
| kite_12_t4 | compressed | dev | compressed_assembly 20.88, condition_estimation 1.54, excitation 0.17, factorization 5.59, hmatrix_assembly 20.43, hmatrix_norms 0.56, hmatrix_validation 0.10, linear_solve 1.08, operators 42.33, rhs_compression 1.11 | {'True'} | {'None'} |
| kite_12_t4 | compressed | main | compressed_assembly 28.58, condition_estimation 1.58, excitation 0.23, factorization 6.03, hmatrix_assembly 28.20, hmatrix_norms 0.51, hmatrix_validation 0.10, linear_solve 1.11, operators 59.97, rhs_compression 1.14 | {'True'} | {'None'} |
| kite_12_t4 | dense | dev | condition_estimation 1.04, condition_scaling 0.21, excitation 0.24, factorization 8.41, linear_solve 3.06, operators 9.20, rhs_compression 3.15, rhs_solve 1.61 | {'True'} | {'None'} |
| kite_12_t4 | dense | main | condition_estimation 0.96, condition_scaling 0.17, excitation 0.29, factorization 8.41, linear_solve 3.16, operators 13.02, rhs_compression 3.18, rhs_solve 1.73 | {'True'} | {'None'} |
| kite_24 | compressed | dev | compressed_assembly 202.26, condition_estimation 10.05, excitation 0.33, factorization 22.16, hmatrix_assembly 201.56, hmatrix_norms 6.83, hmatrix_validation 0.38, linear_solve 3.54, operators 98.63, rhs_compression 3.60 | {'True'} | {'None'} |
| kite_24 | compressed | main | compressed_assembly 164.86, condition_estimation 8.48, excitation 0.37, factorization 20.55, hmatrix_assembly 164.20, hmatrix_norms 5.63, hmatrix_validation 0.33, linear_solve 3.33, operators 121.49, rhs_compression 3.38 | {'True'} | {'None'} |
| kite_3 | compressed | dev | compressed_assembly 5.26, condition_estimation 0.23, factorization 0.55, hmatrix_assembly 5.18, hmatrix_norms 0.08, linear_solve 0.25, operators 4.07, rhs_compression 0.26 | {'True'} | {'None'} |
| kite_3 | compressed | main | compressed_assembly 7.07, condition_estimation 0.23, excitation 0.00, factorization 0.66, hmatrix_assembly 7.00, hmatrix_norms 0.07, linear_solve 0.27, operators 6.06, rhs_compression 0.27 | {'True'} | {'None'} |
| kite_3 | dense | dev | condition_estimation 0.08, factorization 0.84, linear_solve 0.51, operators 3.04, rhs_compression 0.51, rhs_solve 0.23 | {'True'} | {'None'} |
| kite_3 | dense | main | condition_estimation 0.08, excitation 0.05, factorization 0.87, linear_solve 0.52, operators 4.37, rhs_compression 0.52, rhs_solve 0.24 | {'True'} | {'None'} |
| kite_6 | compressed | dev | compressed_assembly 12.77, condition_estimation 0.60, excitation 0.06, factorization 1.35, hmatrix_assembly 12.58, hmatrix_norms 0.28, linear_solve 0.50, operators 9.32, rhs_compression 0.51 | {'True'} | {'None'} |
| kite_6 | compressed | main | compressed_assembly 17.57, condition_estimation 0.63, excitation 0.09, factorization 1.63, hmatrix_assembly 17.38, hmatrix_norms 0.25, linear_solve 0.58, operators 14.61, rhs_compression 0.59 | {'True'} | {'None'} |
| kite_6 | dense | dev | condition_estimation 0.26, excitation 0.08, factorization 4.61, linear_solve 1.61, operators 7.86, rhs_compression 1.62, rhs_solve 0.68 | {'True'} | {'None'} |
| kite_6 | dense | main | condition_estimation 0.27, excitation 0.10, factorization 4.77, linear_solve 1.65, operators 11.33, rhs_compression 1.66, rhs_solve 0.70 | {'True'} | {'None'} |
| kitep2 | compressed | dev | compressed_assembly 27.31, condition_estimation 0.99, excitation 0.08, factorization 1.83, hmatrix_assembly 27.10, hmatrix_norms 0.51, linear_solve 0.72, operators 22.23, rhs_compression 0.74 | {'True'} | {'None'} |
| kitep2 | compressed | main | compressed_assembly 27.88, condition_estimation 1.04, excitation 0.23, factorization 2.09, hmatrix_assembly 27.71, hmatrix_norms 0.46, hmatrix_validation 0.03, linear_solve 0.77, operators 23.19, rhs_compression 0.79 | {'True'} | {'None'} |
| kitep2 | dense | dev | condition_estimation 0.57, condition_scaling 0.10, excitation 0.07, factorization 12.54, linear_solve 3.11, operators 19.80, rhs_compression 3.13, rhs_solve 1.40 | {'True'} | {'None'} |
| kitep2 | dense | main | condition_estimation 0.57, condition_scaling 0.09, excitation 0.22, factorization 12.26, linear_solve 3.06, operators 19.86, rhs_compression 3.08, rhs_solve 1.38 | {'True'} | {'None'} |
| mixed2 | dense | dev | condition_estimation 0.43, condition_scaling 0.09, excitation 0.10, factorization 8.57, far_field 0.15, linear_solve 2.42, operators 21.98, rhs_compression 2.44, rhs_solve 1.11 | {'True'} | {'None'} |
| mixed2 | dense | main | condition_estimation 0.47, condition_scaling 0.08, excitation 0.11, factorization 8.88, far_field 0.14, linear_solve 2.46, near_and_hypersingular 15.87, operators 42.77, rhs_compression 2.49, rhs_solve 1.10 | {'True'} | {'None'} |
