# Weak polarization on a volume grid

The [transmission orbit test](DUAL_ORBITS.md) misses very small but nonzero returns of a nearly transparent sphere. Here solve the same translated input by volume equations, with a single grid specified by the number of cells along the largest box side. This explicit setting suppresses the automatic scalar surface reduction. Compare all 672 channels and receive directions with the [high-precision reference](RADIAL_PRECISION.md) for the continuous sphere. Ratios are relative to the peak across all channels. Give the worst dB error within 40 dB of peak first, then the worst below the floor. Omit samples at or below 1e−12 of peak and record their maximum leakage. A dash means there is no finite weak group. See the [signed misses over 1 dB](interface_misses.csv).

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, one native and BLAS worker per run. NumPy 2.3.5, SciPy 1.17.0. These low-priority experiments shared the processor. Peak RSS is process-wide. For the tolerance trial start each run in a separate process. For the normal tests group the first four methods and the last two separately, one fresh process per grid and material in each group. Wall and process CPU seconds include the complete solve. In the second experiment they also include the discrete tensor symmetry audit.

## Iteration tolerance

Keep the original nearest-triangle unit normal. The first tolerance is the ordinary direct-frequency tolerance, the second changes only the polarization iteration. Use a fixed transmitter and evaluate every requested receiver directly.

| material / k₀a | grid | requested | iterations | residual | worst dB | leakage | wall s | CPU s | peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| weak / 0.02 | 12 | 2e-07 | 2 | 1.8073e-10 | 0.075092/3.7748 | 5.063e-11 | 1.288 | 0.335 | 74.1 |
| weak / 0.02 | 12 | 1e-13 | 3 | 4.3758e-15 | 0.075092/3.7744 | 5.063e-11 | 0.337 | 0.284 | 74.0 |
| weak / 0.02 | 18 | 2e-07 | 2 | 1.5028e-10 | 0.075079/45 | 1.166e-09 | 2.278 | 1.669 | 83.1 |
| weak / 0.02 | 18 | 1e-13 | 3 | 3.7476e-15 | 0.075079/44.983 | 1.166e-09 | 0.707 | 0.433 | 82.9 |
| weak / 0.02 | 26 | 2e-07 | 2 | 1.2704e-10 | 0.075077/0.48941 | 1.92e-11 | 5.519 | 2.636 | 110.6 |
| weak / 0.02 | 26 | 1e-13 | 3 | 4.0322e-15 | 0.075077/0.48908 | 1.92e-11 | 1.605 | 1.302 | 111.0 |
| weak / 0.02 | 36 | 2e-07 | 2 | 1.0938e-10 | 0.075077/5.1164 | 7.293e-11 | 5.993 | 3.023 | 139.8 |
| weak / 0.02 | 36 | 1e-13 | 3 | 4.4504e-15 | 0.075077/5.1158 | 7.293e-11 | 4.590 | 3.365 | 142.8 |
| weak / 0.02 | 48 | 2e-07 | 2 | 9.5083e-11 | 0.075076/1.8642 | 1.09e-10 | 23.117 | 6.708 | 254.8 |
| weak / 0.02 | 48 | 1e-13 | 3 | 4.367e-15 | 0.075076/1.8638 | 1.09e-10 | 18.510 | 5.984 | 257.8 |
| weak / 2e-08 | 18 | 1e-13 | 3 | 3.7491e-15 | 0.075076/– | 1.167e-09 | 0.522 | 0.429 | 83.0 |
| solid / 2e-08 | 18 | 1e-13 | 18 | 5.2848e-14 | 0.076156/– | 8.412e-06 | 2.224 | 1.767 | 92.9 |
| magnetic / 2e-08 | 18 | 1e-13 | 21 | 3.4295e-14 | 0.069208/– | 1.275e-05 | 1.362 | 1.092 | 93.0 |
| matched / 2e-08 | 18 | 1e-13 | 13 | 2.6812e-14 | 0.075309/0.072214 | 2.639e-06 | 2.737 | 0.899 | 92.8 |
| strong / 2e-08 | 18 | 1e-13 | 34 | 7.0682e-14 | 0.090302/0.091113 | 2.425e-05 | 3.006 | 2.459 | 95.7 |
| matched / 0.02 | 18 | 1e-13 | 13 | 3.0401e-14 | 0.075312/0.072167 | 2.636e-06 | 2.793 | 2.068 | 92.5 |

## Local interface direction

Each method uses the same clipped volume fractions and the same laminate formula. Only the normal input changes. Test the full discrete contrast tensors under the 24 signed cyclic permutations of the input sphere. Point is the largest entrywise mismatch relative to the largest coefficient. Integral measures the largest entry of the traceless part of each summed tensor relative to the largest summed entry. A negligible integral defect alone cannot guarantee a small radiation error. Normal CPU time is in milliseconds.

* Closest uses the face selected by Euclidean projection of the cell center. At an edge or vertex several faces can be tied.
* Gradient takes centered differences of the fill fractions with air padding.
* Shift differentiates the clipped fractions after moving the grid by ±1e−5 cells. The limiting derivative gives the oriented area vector.
* Average sets the normal to zero and therefore mixes the two tensors linearly.
* Area clips each triangle inside the open cell and sums its vector area.
* Moment integrates the dyad of the normal by the same clipping and uses the eigenvector of the largest eigenvalue. If the largest two eigenvalues tie, use the average.

| material / k₀a | grid | normal | point | integral | worst dB | over 3 dB | leakage | field error | normal ms | wall s | CPU s | peak MiB |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| weak / 0.02 | 18 | closest | 7.44e-07 | 1.015e-09 | 0.075079/45 | 0/33 | 1.166e-09 | 0.0086066 | 27.214 | 1.504 | 0.908 | 82.9 |
| weak / 0.02 | 18 | gradient | 6.37e-15 | 4.561e-15 | 0.075079/0.38709 | 0/0 | 5.118e-12 | 0.0086066 | 0.594 | 0.433 | 0.375 | 83.5 |
| weak / 0.02 | 18 | shift | 6.848e-15 | 1.46e-15 | 0.075079/0.4762 | 0/0 | 2.637e-11 | 0.0086066 | 14.037 | 0.536 | 0.463 | 83.5 |
| weak / 0.02 | 18 | average | 6.37e-15 | 0 | 0.075063/1.3561 | 0/0 | 2.645e-11 | 0.0086047 | 0.145 | 0.460 | 0.361 | 83.7 |
| weak / 0.02 | 18 | area | 6.37e-15 | 1.825e-15 | 0.075079/0.4762 | 0/0 | 2.637e-11 | 0.0086066 | 1.940 | 0.510 | 0.369 | 83.0 |
| weak / 0.02 | 18 | moment | 6.37e-15 | 1.462e-15 | 0.075079/0.47619 | 0/0 | 2.637e-11 | 0.0086066 | 4.697 | 0.367 | 0.282 | 84.4 |
| weak / 0.02 | 12 | closest | 9.028e-08 | 2.952e-10 | 0.075092/3.7748 | 0/2 | 5.063e-11 | 0.0086071 | 11.278 | 0.547 | 0.436 | 74.3 |
| weak / 0.02 | 12 | gradient | 3.253e-15 | 1.386e-15 | 0.075092/0.53163 | 0/0 | 1.141e-11 | 0.0086071 | 2.700 | 0.412 | 0.347 | 75.1 |
| weak / 0.02 | 12 | shift | 3.388e-15 | 7.736e-16 | 0.075092/0.60453 | 0/0 | 3.326e-11 | 0.0086071 | 13.460 | 0.338 | 0.284 | 75.2 |
| weak / 0.02 | 12 | average | 3.253e-15 | 0 | 0.075068/2 | 0/0 | 3.685e-11 | 0.0086043 | 0.016 | 0.190 | 0.152 | 75.2 |
| weak / 0.02 | 12 | area | 3.253e-15 | 1.39e-15 | 0.075092/0.60453 | 0/0 | 3.326e-11 | 0.0086071 | 1.475 | 0.257 | 0.224 | 74.3 |
| weak / 0.02 | 12 | moment | 3.253e-15 | 1.239e-15 | 0.075092/0.60454 | 0/0 | 3.327e-11 | 0.0086071 | 2.521 | 0.319 | 0.255 | 75.2 |
| weak / 0.02 | 26 | closest | 1.47e-07 | 1.6e-11 | 0.075077/0.48941 | 0/0 | 1.92e-11 | 0.0086064 | 68.557 | 2.755 | 1.473 | 110.8 |
| weak / 0.02 | 26 | gradient | 1.037e-14 | 5.122e-16 | 0.075077/0.31584 | 0/0 | 2.489e-12 | 0.0086064 | 2.620 | 2.175 | 1.731 | 111.5 |
| weak / 0.02 | 26 | shift | 1.393e-14 | 1.377e-15 | 0.075077/0.37665 | 0/0 | 1.948e-11 | 0.0086064 | 12.289 | 1.206 | 1.060 | 112.0 |
| weak / 0.02 | 26 | average | 1.037e-14 | 0 | 0.075066/0.97048 | 0/0 | 1.917e-11 | 0.0086051 | 0.035 | 2.029 | 1.706 | 112.0 |
| weak / 0.02 | 26 | area | 1.037e-14 | 1.82e-15 | 0.075077/0.37665 | 0/0 | 1.948e-11 | 0.0086064 | 2.596 | 4.692 | 1.077 | 110.4 |
| weak / 0.02 | 26 | moment | 1.037e-14 | 7.568e-16 | 0.075077/0.37665 | 0/0 | 1.948e-11 | 0.0086064 | 8.224 | 10.154 | 0.851 | 111.5 |
| weak / 0.02 | 36 | closest | 1.139e-06 | 1.167e-10 | 0.075077/5.1164 | 0/2 | 7.293e-11 | 0.0086063 | 221.446 | 4.336 | 3.515 | 139.8 |
| weak / 0.02 | 36 | gradient | 1.464e-14 | 1.827e-15 | 0.075077/0.26849 | 0/0 | 2.115e-12 | 0.0086063 | 2.675 | 5.652 | 4.351 | 141.9 |
| weak / 0.02 | 36 | shift | 1.84e-14 | 5.839e-15 | 0.075077/0.3123 | 0/0 | 1.481e-11 | 0.0086063 | 41.975 | 3.007 | 2.392 | 141.9 |
| weak / 0.02 | 36 | average | 1.464e-14 | 0 | 0.075068/0.73225 | 0/0 | 1.414e-11 | 0.0086053 | 0.038 | 9.585 | 2.789 | 141.9 |
| weak / 0.02 | 36 | area | 1.464e-14 | 6.205e-15 | 0.075077/0.3123 | 0/0 | 1.481e-11 | 0.0086063 | 11.352 | 4.625 | 3.072 | 140.1 |
| weak / 0.02 | 36 | moment | 1.464e-14 | 3.832e-15 | 0.075077/0.31231 | 0/0 | 1.481e-11 | 0.0086063 | 13.003 | 4.463 | 2.517 | 141.3 |
| weak / 0.02 | 48 | closest | 8.32e-07 | 1.18e-10 | 0.075076/1.8642 | 0/0 | 1.09e-10 | 0.0086062 | 381.847 | 26.585 | 7.325 | 254.5 |
| weak / 0.02 | 48 | gradient | 1.742e-14 | 6.468e-15 | 0.075076/0.23672 | 0/0 | 2.007e-12 | 0.0086062 | 38.769 | 11.958 | 6.821 | 257.6 |
| weak / 0.02 | 48 | shift | 1.949e-14 | 3.702e-15 | 0.075076/0.26881 | 0/0 | 1.141e-11 | 0.0086062 | 88.203 | 22.382 | 7.069 | 257.6 |
| weak / 0.02 | 48 | average | 1.742e-14 | 1.539e-16 | 0.07507/0.57803 | 0/0 | 1.093e-11 | 0.0086055 | 0.084 | 17.823 | 5.556 | 257.6 |
| weak / 0.02 | 48 | area | 1.742e-14 | 4.165e-15 | 0.075076/0.26881 | 0/0 | 1.141e-11 | 0.0086062 | 23.329 | 9.467 | 6.775 | 255.2 |
| weak / 0.02 | 48 | moment | 1.742e-14 | 5.544e-15 | 0.075076/0.26881 | 0/0 | 1.141e-11 | 0.0086062 | 43.266 | 15.897 | 7.523 | 259.2 |
| solid / 2e-08 | 18 | closest | 0.004442 | 6.081e-06 | 0.076155/– | 0/0 | 8.412e-06 | 0.0082056 | 18.073 | 2.012 | 0.798 | 92.7 |
| solid / 2e-08 | 18 | gradient | 6.083e-15 | 4.872e-16 | 0.07482/– | 0/0 | 1.099e-16 | 0.007954 | 1.695 | 1.827 | 0.770 | 95.1 |
| solid / 2e-08 | 18 | shift | 3.027e-11 | 5.667e-14 | 0.074923/– | 0/0 | 3.821e-14 | 0.0082224 | 15.904 | 0.869 | 0.691 | 95.1 |
| solid / 2e-08 | 18 | average | 6.306e-15 | 1.202e-16 | 0.64381/– | 0/0 | 1.432e-16 | 0.012942 | 0.021 | 3.479 | 0.664 | 95.1 |
| solid / 2e-08 | 18 | area | 6.844e-15 | 9.747e-16 | 0.074923/– | 0/0 | 1.081e-16 | 0.0082224 | 23.889 | 2.888 | 2.291 | 92.9 |
| solid / 2e-08 | 18 | moment | 6.934e-15 | 2.464e-16 | 0.074923/– | 0/0 | 7.416e-17 | 0.0082224 | 5.837 | 1.804 | 1.443 | 94.8 |
| magnetic / 2e-08 | 18 | closest | 0.005139 | 7.05e-06 | 0.069208/– | 0/0 | 1.275e-05 | 0.007862 | 14.172 | 2.500 | 1.454 | 94.9 |
| magnetic / 2e-08 | 18 | gradient | 5.964e-15 | 1.224e-15 | 0.064419/– | 0/0 | 2.022e-16 | 0.007389 | 1.011 | 1.990 | 1.184 | 95.7 |
| magnetic / 2e-08 | 18 | shift | 3.724e-11 | 6.839e-14 | 0.068836/– | 0/0 | 5.541e-14 | 0.0078938 | 11.143 | 18.116 | 1.478 | 95.8 |
| magnetic / 2e-08 | 18 | average | 6.344e-15 | 1.717e-16 | 0.19359/– | 0/0 | 2.06e-16 | 0.02254 | 0.025 | 4.244 | 1.284 | 95.8 |
| magnetic / 2e-08 | 18 | area | 7.359e-15 | 3.498e-16 | 0.068836/– | 0/0 | 2.695e-16 | 0.0078938 | 3.761 | 3.602 | 2.120 | 94.9 |
| magnetic / 2e-08 | 18 | moment | 7.233e-15 | 1.924e-15 | 0.068836/– | 0/0 | 2.061e-16 | 0.0078938 | 9.355 | 3.018 | 1.589 | 95.8 |
| matched / 2e-08 | 18 | closest | 0.002585 | 3.529e-06 | 0.075309/0.072214 | 0/0 | 2.639e-06 | 0.0084904 | 16.020 | 9.058 | 1.599 | 94.5 |
| matched / 2e-08 | 18 | gradient | 6.383e-15 | 1.512e-15 | 0.07345/0.07345 | 0/0 | 2.65e-16 | 0.0084206 | 0.920 | 1.659 | 1.149 | 95.3 |
| matched / 2e-08 | 18 | shift | 1.52e-11 | 2.888e-14 | 0.074111/0.074111 | 0/0 | 2.584e-14 | 0.0084961 | 9.945 | 1.633 | 1.293 | 95.3 |
| matched / 2e-08 | 18 | average | 6.328e-15 | 1.502e-16 | 0.0070584/0.0070584 | 0/0 | 1.659e-16 | 0.00098997 | 0.026 | 3.129 | 2.192 | 95.3 |
| matched / 2e-08 | 18 | area | 6.272e-15 | 3.022e-15 | 0.074111/0.074111 | 0/0 | 8.689e-17 | 0.0084961 | 2.584 | 26.635 | 1.445 | 93.0 |
| matched / 2e-08 | 18 | moment | 6.272e-15 | 2.419e-15 | 0.074111/0.074111 | 0/0 | 1.942e-16 | 0.0084961 | 9.798 | 7.673 | 1.444 | 95.4 |
| strong / 2e-08 | 18 | closest | 0.007022 | 9.729e-06 | 0.090302/0.091113 | 0/0 | 2.425e-05 | 0.0062233 | 16.226 | 19.581 | 1.856 | 92.4 |
| strong / 2e-08 | 18 | gradient | 6.333e-15 | 4.602e-16 | 0.075033/0.075033 | 0/0 | 3.385e-16 | 0.0046234 | 0.783 | 1.915 | 1.527 | 94.8 |
| strong / 2e-08 | 18 | shift | 6.138e-11 | 1.152e-13 | 0.07505/0.07505 | 0/0 | 9.778e-14 | 0.0063357 | 5.584 | 4.381 | 1.693 | 94.9 |
| strong / 2e-08 | 18 | average | 6.332e-15 | 1.113e-16 | 0.66877/0.063729 | 0/0 | 1.191e-16 | 0.063205 | 0.030 | 3.597 | 1.980 | 94.9 |
| strong / 2e-08 | 18 | area | 8.224e-15 | 1.265e-15 | 0.07505/0.07505 | 0/0 | 1.486e-16 | 0.0063357 | 16.472 | 4.092 | 2.013 | 92.8 |
| strong / 2e-08 | 18 | moment | 8.553e-15 | 5.754e-16 | 0.07505/0.07505 | 0/0 | 7.302e-17 | 0.0063357 | 12.414 | 7.607 | 2.684 | 95.0 |
| matched / 0.02 | 18 | closest | 0.002585 | 3.529e-06 | 0.075312/0.072167 | 0/0 | 2.636e-06 | 0.008492 | 19.897 | 2.952 | 1.172 | 92.7 |
| matched / 0.02 | 18 | gradient | 6.383e-15 | 1.512e-15 | 0.073467/0.07346 | 0/0 | 1.533e-08 | 0.0084222 | 1.047 | 13.303 | 1.079 | 95.0 |
| matched / 0.02 | 18 | shift | 1.52e-11 | 2.888e-14 | 0.074181/0.074055 | 0/0 | 7.851e-08 | 0.0084977 | 21.251 | 18.763 | 1.541 | 95.0 |
| matched / 0.02 | 18 | average | 6.328e-15 | 1.502e-16 | 0.0071615/0.0073169 | 0/0 | 8.326e-08 | 0.00098897 | 0.031 | 3.103 | 1.097 | 95.0 |
| matched / 0.02 | 18 | area | 6.272e-15 | 3.022e-15 | 0.074181/0.074055 | 0/0 | 7.851e-08 | 0.0084977 | 4.925 | 6.593 | 1.195 | 92.6 |
| matched / 0.02 | 18 | moment | 6.272e-15 | 2.419e-15 | 0.074181/0.074055 | 0/0 | 7.851e-08 | 0.0084977 | 17.307 | 2.219 | 1.767 | 94.7 |
| weak / 2e-08 | 18 | closest | 7.44e-07 | 1.015e-09 | 0.075076/– | 0/0 | 1.167e-09 | 0.0086062 | 48.767 | 4.270 | 0.674 | 82.9 |
| weak / 2e-08 | 18 | gradient | 6.37e-15 | 4.561e-15 | 0.075076/– | 0/0 | 1.823e-16 | 0.0086062 | 1.458 | 0.482 | 0.385 | 83.4 |
| weak / 2e-08 | 18 | shift | 6.848e-15 | 1.46e-15 | 0.075076/– | 0/0 | 2.264e-16 | 0.0086062 | 9.108 | 0.817 | 0.666 | 83.5 |
| weak / 2e-08 | 18 | average | 6.37e-15 | 0 | 0.07506/– | 0/0 | 2.714e-16 | 0.0086043 | 0.016 | 0.471 | 0.367 | 83.6 |
| weak / 2e-08 | 18 | area | 6.37e-15 | 1.825e-15 | 0.075076/– | 0/0 | 2.267e-16 | 0.0086062 | 6.502 | 0.895 | 0.716 | 82.7 |
| weak / 2e-08 | 18 | moment | 6.37e-15 | 1.462e-15 | 0.075076/– | 0/0 | 1.809e-16 | 0.0086062 | 4.892 | 0.785 | 0.621 | 83.6 |

## Installed gradient

Recheck the first tolerance table with the installed direction at `1059fb6`. Repeat with tighter iteration requested as before. Every run starts a fresh process on the same machine with one worker. For comparison with the installed ordinary tolerance, the gradient pilot used a full padded array. The solver reads only six neighboring cells. ΔF is the maximum difference from that pilot divided by the reference peak. Lost counts unresolved directions in partial cells.

| material / k₀a | grid | requested | lost | iterations | residual | worst dB | leakage | ΔF | wall s | CPU s | peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| weak / 0.02 | 12 | 2e-07 | 0 | 2 | 1.8073e-10 | 0.075092/0.53163 | 1.141e-11 | 0 | 0.597 | 0.280 | 74.1 |
| weak / 0.02 | 12 | 1e-13 | 0 | 3 | 4.4741e-15 | 0.075092/0.53135 | 1.141e-11 | 2.715e-11 | 0.890 | 0.425 | 74.0 |
| weak / 0.02 | 18 | 2e-07 | 0 | 2 | 1.5028e-10 | 0.075079/0.38709 | 5.118e-12 | 0 | 0.536 | 0.422 | 82.9 |
| weak / 0.02 | 18 | 1e-13 | 0 | 3 | 3.8231e-15 | 0.075079/0.38678 | 5.118e-12 | 1.842e-11 | 0.696 | 0.539 | 82.9 |
| weak / 0.02 | 26 | 2e-07 | 0 | 2 | 1.2704e-10 | 0.075077/0.31584 | 2.489e-12 | 0 | 7.045 | 1.528 | 110.8 |
| weak / 0.02 | 26 | 1e-13 | 0 | 3 | 3.4213e-15 | 0.075077/0.31552 | 2.489e-12 | 1.333e-11 | 3.710 | 1.276 | 111.0 |
| weak / 0.02 | 36 | 2e-07 | 0 | 2 | 1.0938e-10 | 0.075077/0.26849 | 2.115e-12 | 0 | 3.796 | 2.955 | 139.7 |
| weak / 0.02 | 36 | 1e-13 | 0 | 3 | 6.0582e-15 | 0.075077/0.26816 | 2.115e-12 | 9.752e-12 | 3.889 | 3.116 | 141.7 |
| weak / 0.02 | 48 | 2e-07 | 0 | 2 | 9.5083e-11 | 0.075076/0.23672 | 2.007e-12 | 0 | 31.332 | 8.811 | 254.8 |
| weak / 0.02 | 48 | 1e-13 | 0 | 3 | 1.1282e-14 | 0.075076/0.23638 | 2.007e-12 | 7.25e-12 | 32.106 | 7.429 | 257.2 |
| weak / 2e-08 | 18 | 1e-13 | 0 | 3 | 3.7263e-15 | 0.075076/– | 2.719e-16 | 1.832e-11 | 1.619 | 0.768 | 82.8 |
| solid / 2e-08 | 18 | 1e-13 | 0 | 18 | 5.2866e-14 | 0.07482/– | 7.343e-17 | 3.283e-09 | 2.248 | 1.835 | 92.5 |
| magnetic / 2e-08 | 18 | 1e-13 | 0 | 21 | 3.412e-14 | 0.064419/– | 2.144e-16 | 2.407e-09 | 5.939 | 2.611 | 94.5 |
| matched / 2e-08 | 18 | 1e-13 | 0 | 13 | 2.6777e-14 | 0.07345/0.07345 | 8.681e-17 | 1.096e-09 | 2.269 | 1.797 | 94.6 |
| strong / 2e-08 | 18 | 1e-13 | 0 | 34 | 7.0602e-14 | 0.075033/0.075033 | 1.481e-16 | 3.484e-09 | 4.902 | 2.567 | 95.4 |
| matched / 0.02 | 18 | 1e-13 | 0 | 13 | 3.041e-14 | 0.073467/0.07346 | 1.533e-08 | 1.457e-09 | 6.971 | 2.127 | 92.6 |

At 18 cells the weak-channel maximum was 45 dB using the nearest face, 0.38709 with centered differences and 0.4762 using clipped surface area. The tighter iteration alone did little. The two discrete normal integrations and the centered difference preserve the input symmetry to much higher precision here. A shape without that symmetry is a separate test.

## Repeat from the tool directory

Use the surface and volume modules at `5b9972f` to reconstruct the original nearest-face behavior. The second group also requires Zig 0.13.0 and a Linux x64 host for the experimental area code. Neither the native experiment nor the optional high precision package is needed to rescore.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/base
git archive 5b9972f -- fullwave | tar -xf - -C scratch/base
export PYTHONPATH="$PWD/scratch/base:$PWD"
for i in {0..15}; do nice -n 19 python -P -m checks.transparent_cells "$i" || exit; done >results/transparent_cells.jsonl
for i in {0..10}; do nice -n 19 python -P -m checks.interface_probe "$i" || exit; done >results/interface_probe.jsonl
zig cc -target x86_64-linux-gnu.2.28 -march=x86_64 -std=c11 -O3 -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror -shared -s -fPIC checks/section.c -o scratch/section.so -lm
for i in {0..10}; do nice -n 19 python -P -m checks.section_probe "$i" || exit; done >results/section_probe.jsonl
unset PYTHONPATH
mkdir -p scratch/gradient_control
git archive 1059fb6 -- fullwave | tar -xf - -C scratch/gradient_control
export PYTHONPATH="$PWD/scratch/gradient_control:$PWD"
for i in {0..15}; do nice -n 19 python -P -m checks.transparent_cells "$i" || exit; done >results/transparent_gradient.jsonl
unset PYTHONPATH
python -m checks.interface_report --public
```
