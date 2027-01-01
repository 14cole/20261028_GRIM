# Weak returns from tilted rectangular prisms

A dielectric or magnetic prism does not have the uniform static interior of an ellipsoid. Test the [mean correction](MEAN_FIELDS.md) on planar faces, including polarizations with a vanishing first-order response. Ordinarily a small residual relative to the whole incident field does not ensure a resolved higher-order response.

## Reference and remainder

The relative material property in the table is 1 + δ, δ = s (1−0.2j). The other property is one. Widths are in meters, D is the box diagonal and the extrinsic x, y, z rotations are in degrees. Translate to (0.037, −0.083, 0.024) m. Use all four channels at 168 [bistatic receive directions](LONG_WAVE.md).

| body | widths | angles | property |
|---|---|---|---|
| oblong | (0.18, 0.11, 0.052) | (37.0, 12.0, -51.0) | eps |
| strip | (0.22, 0.107, 0.024) | (-23.0, 64.0, 49.0) | eps |
| bar | (0.172, 0.052, 0.033) | (53.0, -29.0, 82.0) | mu |

The volume equation for this single scalar contrast has a Neumann series in δ. Use the first two terms. Retain the exact Fourier integral of the first term. For the second, at kD = 2e−8, use the [independent prism integral](STATIC_CHARGE.md#independent-controls). With r and sᵣ pointing toward the transmitter and receiver, p and q the polarizations and o the center, the electric response is

```text
F = [k² V/(4π)] exp(j k (r+sᵣ)·o) [δ T(0) q·p + δ² qᵀ B₂ p + remainder].
B₂ ≈ −N at kD = 2e−8.
```

For magnetism replace p and q by p×r and q×sᵣ and negate the amplitude. T is defined below. Compute the exact double-precision contrast after adding one to the specified increment.

On all of space the static dyad H₀ is minus the longitudinal orthogonal projection. Zero extension and restriction give a volume operator norm at most one. For x = kR ≤ 1 the changes of the two pointwise eigenvalues after removing 1/(4πR³) are bounded by x². Their derivatives are (x−jx²) exp(−jx) and 2x exp(−jx). The Schur integral of k²/(4πR) over a ball of radius D is (kD)²/2. Thus the norm of Hₖ is at most b = 1+(kD)²/2. Cauchy–Schwarz on the incident and receive plane waves gives a remainder at most |δ|³ b²/(1−|δ|b), excluding the prefactor. For the static second term also allow |δ|² [kD+(kD)²/2]. The two centered phase factors differ from one by at most kD/2 each. This bounds the series truncation in exact arithmetic. It does not bound floating-point error or the numerical reference integrals.

## Fixed grid, four choices

Linux x64, AMD EPYC 9V74 80-Core Processor, one worker sharing a four-core quota. NumPy 2.3.5, SciPy 1.17.0. For each body and increment run the methods in table order in one fresh process. MiB are process high-water marks. Wall and CPU times include the complete solve. Base uses ordinary tolerance 2e−7. Tight targets max(1e−14, 2e−7 |δ|). Mean adds only the static correction. Both uses the correction and tighter iteration. These experimental settings use 18 cells across the widest world-axis span.

Give main and weak dB maxima separately, split at −40 dB of the reference peak. Include every channel, even when the first term vanishes. ΔF is maximum absolute complex error divided by peak. The last dB column takes the worse ratio against the two endpoints of the allowed reference magnitude interval, then the largest over all samples. [Signed misses above 1 dB](weak_prism_misses.csv) give the complex error and reference allowance in meters.

| shape | kD | s | grid | method | steps | residual | wall s | CPU s | peak MiB | main % in 1 dB | worst dB | over 3 dB | incl. remainder dB | ΔF |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| oblong | 2e-08 | 0.0001 | 18 | base | 2 | 3.68e-10 | 0.2722 | 0.2025 | 75.8 | 100.00 | 0.00010588/2.7152 | 0/0 | 2.7488 | 1.408e-06 |
| oblong | 2e-08 | 0.0001 | 18 | tight | 3 | 8.9e-15 | 0.1851 | 0.1542 | 75.8 | 100.00 | 0.00010587/2.7154 | 0/0 | 2.7489 | 1.408e-06 |
| oblong | 2e-08 | 0.0001 | 18 | mean | 2 | 3.82e-10 | 0.1963 | 0.1499 | 76.1 | 100.00 | 1.5281e-07/0.00079799 | 0/0 | 0.04069 | 3.347e-09 |
| oblong | 2e-08 | 0.0001 | 18 | both | 3 | 9.19e-15 | 0.1633 | 0.1280 | 76.4 | 100.00 | 1.3685e-07/0.00078326 | 0/0 | 0.040616 | 3.244e-09 |
| strip | 2e-08 | 0.0001 | 18 | base | 2 | 3.9e-10 | 0.1000 | 0.0847 | 73.3 | 100.00 | 0.000298/24.512 | 0/1 | 24.698 | 3.368e-06 |
| strip | 2e-08 | 0.0001 | 18 | tight | 3 | 6.42e-15 | 0.1000 | 0.0663 | 73.7 | 100.00 | 0.00029799/24.501 | 0/1 | 24.687 | 3.367e-06 |
| strip | 2e-08 | 0.0001 | 18 | mean | 2 | 4.29e-10 | 0.2634 | 0.0696 | 74.0 | 100.00 | 3.1269e-07/0.0014536 | 0/0 | 0.19176 | 4.734e-09 |
| strip | 2e-08 | 0.0001 | 18 | both | 3 | 7.29e-15 | 0.3872 | 0.2098 | 74.0 | 100.00 | 3.0033e-07/0.0029609 | 0/0 | 0.19326 | 4.61e-09 |
| bar | 2e-08 | 0.0001 | 18 | base | 2 | 3.89e-10 | 0.3021 | 0.2370 | 76.2 | 100.00 | 9.842e-05/1.4957 | 0/0 | 1.5115 | 1.417e-06 |
| bar | 2e-08 | 0.0001 | 18 | tight | 3 | 8.93e-15 | 0.1450 | 0.1054 | 76.2 | 100.00 | 9.8413e-05/1.4957 | 0/0 | 1.5115 | 1.417e-06 |
| bar | 2e-08 | 0.0001 | 18 | mean | 2 | 4.01e-10 | 0.2049 | 0.1853 | 76.3 | 100.00 | 1.9183e-07/0.00075412 | 0/0 | 0.029918 | 2.482e-09 |
| bar | 2e-08 | 0.0001 | 18 | both | 3 | 9.27e-15 | 0.2843 | 0.2285 | 76.7 | 100.00 | 1.8388e-07/0.00070971 | 0/0 | 0.029854 | 2.374e-09 |
| oblong | 2e-08 | 1e-06 | 18 | base | 1 | 1.76e-07 | 0.0992 | 0.0992 | 76.0 | 100.00 | 1.2421e-05/27.662 | 0/64 | 27.662 | 1.122e-07 |
| oblong | 2e-08 | 1e-06 | 18 | tight | 2 | 3.68e-14 | 0.0799 | 0.0798 | 76.2 | 100.00 | 1.0573e-06/2.7146 | 0/0 | 2.715 | 1.405e-08 |
| oblong | 2e-08 | 1e-06 | 18 | mean | 1 | 1.82e-07 | 0.0668 | 0.0668 | 76.3 | 100.00 | 1.2326e-05/27.662 | 0/64 | 27.662 | 1.117e-07 |
| oblong | 2e-08 | 1e-06 | 18 | both | 2 | 3.82e-14 | 0.0952 | 0.0940 | 76.7 | 100.00 | 1.0062e-10/7.3156e-05 | 0/0 | 0.00042446 | 1.547e-12 |
| strip | 2e-08 | 1e-06 | 18 | base | 2 | 1.34e-07 | 0.4416 | 0.3464 | 73.8 | 100.00 | 9.8267e-06/24.521 | 0/15 | 24.523 | 9.187e-08 |
| strip | 2e-08 | 1e-06 | 18 | tight | 2 | 3.9e-14 | 0.6191 | 0.2431 | 73.9 | 100.00 | 2.9768e-06/24.521 | 0/1 | 24.523 | 3.364e-08 |
| strip | 2e-08 | 1e-06 | 18 | mean | 2 | 1.4e-07 | 0.2340 | 0.1163 | 74.2 | 100.00 | 9.6445e-06/11.463 | 0/14 | 11.463 | 9.505e-08 |
| strip | 2e-08 | 1e-06 | 18 | both | 2 | 4.29e-14 | 0.3186 | 0.2331 | 74.2 | 100.00 | 5.9265e-10/0.0014889 | 0/0 | 0.0034078 | 7.211e-12 |
| bar | 2e-08 | 1e-06 | 18 | base | 2 | 1.39e-07 | 0.0908 | 0.0835 | 76.2 | 100.00 | 8.7455e-06/11.628 | 0/14 | 11.628 | 7.925e-08 |
| bar | 2e-08 | 1e-06 | 18 | tight | 2 | 3.89e-14 | 0.1354 | 0.1201 | 76.2 | 100.00 | 9.8315e-07/1.4951 | 0/0 | 1.4953 | 1.416e-08 |
| bar | 2e-08 | 1e-06 | 18 | mean | 2 | 1.4e-07 | 0.2603 | 0.1971 | 76.5 | 100.00 | 8.7757e-06/11.628 | 0/14 | 11.628 | 7.925e-08 |
| bar | 2e-08 | 1e-06 | 18 | both | 2 | 4.02e-14 | 0.1163 | 0.0969 | 76.9 | 100.00 | 3.5019e-10/0.00014579 | 0/0 | 0.00042152 | 3.503e-12 |
| oblong | 2e-08 | 1e-08 | 18 | base | 1 | 1.76e-09 | 0.1282 | 0.1088 | 76.1 | 100.00 | 1.2421e-07/27.662 | 0/64 | 27.662 | 1.122e-09 |
| oblong | 2e-08 | 1e-08 | 18 | tight | 2 | 8.39e-16 | 0.0725 | 0.0723 | 76.2 | 100.00 | 1.0573e-08/2.7146 | 0/0 | 2.7146 | 1.405e-10 |
| oblong | 2e-08 | 1e-08 | 18 | mean | 1 | 1.82e-09 | 0.1979 | 0.1462 | 76.4 | 100.00 | 1.2326e-07/27.662 | 0/64 | 27.662 | 1.117e-09 |
| oblong | 2e-08 | 1e-08 | 18 | both | 2 | 6.56e-16 | 0.0939 | 0.0745 | 76.8 | 100.00 | 8.7947e-13/6.6412e-05 | 0/0 | 7.636e-05 | 1.352e-14 |
| strip | 2e-08 | 1e-08 | 18 | base | 1 | 2.47e-09 | 0.2822 | 0.2212 | 73.5 | 100.00 | 1.9827e-07/15.011 | 0/63 | 15.011 | 2.153e-09 |
| strip | 2e-08 | 1e-08 | 18 | tight | 2 | 5.62e-16 | 0.1959 | 0.1530 | 73.9 | 100.00 | 2.9768e-08/24.521 | 0/1 | 24.521 | 3.364e-10 |
| strip | 2e-08 | 1e-08 | 18 | mean | 1 | 2.72e-09 | 0.0913 | 0.0694 | 74.2 | 100.00 | 1.9934e-07/15.011 | 0/63 | 15.011 | 2.153e-09 |
| strip | 2e-08 | 1e-08 | 18 | both | 2 | 2.77e-16 | 0.3389 | 0.0971 | 74.2 | 100.00 | 5.6702e-12/0.0014886 | 0/0 | 0.0015443 | 6.859e-14 |
| bar | 2e-08 | 1e-08 | 18 | base | 1 | 2.2e-09 | 0.1038 | 0.0884 | 76.3 | 100.00 | 1.7621e-07/54.304 | 0/64 | 54.304 | 1.802e-09 |
| bar | 2e-08 | 1e-08 | 18 | tight | 2 | 1.71e-15 | 0.0947 | 0.0713 | 76.3 | 100.00 | 9.8314e-09/1.4951 | 0/0 | 1.4951 | 1.416e-10 |
| bar | 2e-08 | 1e-08 | 18 | mean | 1 | 2.31e-09 | 0.1113 | 0.0918 | 76.5 | 100.00 | 1.7627e-07/54.304 | 0/64 | 54.304 | 1.802e-09 |
| bar | 2e-08 | 1e-08 | 18 | both | 2 | 2.04e-15 | 0.1735 | 0.1387 | 76.9 | 100.00 | 3.3462e-12/0.00013902 | 0/0 | 0.00014273 | 3.341e-14 |
| oblong | 2e-08 | 0.0001 | 18 | solver | 3 | 9.19e-15 | 0.2530 | 0.2045 | 76.3 | 100.00 | 1.3685e-07/0.00078326 | 0/0 | 0.040616 | 3.244e-09 |
| strip | 2e-08 | 0.0001 | 18 | solver | 3 | 7.28e-15 | 0.4972 | 0.4162 | 74.1 | 100.00 | 2.4279e-07/0.001456 | 0/0 | 0.19176 | 4.054e-09 |
| bar | 2e-08 | 0.0001 | 18 | solver | 3 | 9.27e-15 | 0.3039 | 0.2511 | 76.7 | 100.00 | 1.5089e-07/0.00057163 | 0/0 | 0.029738 | 2.135e-09 |
| oblong | 2e-08 | 1e-06 | 18 | solver | 2 | 3.82e-14 | 0.1594 | 0.1284 | 76.4 | 100.00 | 1.0062e-10/7.3156e-05 | 0/0 | 0.00042446 | 1.547e-12 |
| strip | 2e-08 | 1e-06 | 18 | solver | 2 | 4.29e-14 | 0.3766 | 0.2630 | 74.0 | 100.00 | 1.7329e-11/1.6197e-05 | 0/0 | 0.0019347 | 3.425e-13 |
| bar | 2e-08 | 1e-06 | 18 | solver | 2 | 4.02e-14 | 0.5210 | 0.3187 | 76.5 | 100.00 | 2.0369e-11/7.9718e-06 | 0/0 | 0.00030562 | 2.606e-13 |
| oblong | 2e-08 | 1e-08 | 18 | solver | 2 | 6.56e-16 | 0.2505 | 0.2014 | 76.3 | 100.00 | 8.7947e-13/6.6412e-05 | 0/0 | 7.636e-05 | 1.352e-14 |
| strip | 2e-08 | 1e-08 | 18 | solver | 2 | 3.04e-16 | 0.0922 | 0.0765 | 74.0 | 100.00 | 8.4861e-14/1.4409e-05 | 0/0 | 7.0131e-05 | 1.364e-15 |
| bar | 2e-08 | 1e-08 | 18 | solver | 2 | 2.07e-15 | 0.1787 | 0.1445 | 76.6 | 100.00 | 5.4002e-14/2.9008e-06 | 0/0 | 1.0342e-05 | 3.169e-15 |

## Finite-frequency second variation

Increase kD and keep s = 1e−6. Integrate the full second variation in the displacement box. Let u = x−y, C₀(u) = ∏ᵢ(1−|uᵢ|/wᵢ) and A = k(r+sᵣ)/2, B = k(sᵣ−r)/2 where r and sᵣ are the transmitter and receiver look directions. All vectors here are in the local box axes. Define T(u) = cos(B·u) ∏ᵢ sinc(Aᵢ(wᵢ−|uᵢ|)), with sinc(z) = sin(z)/z. The product is the exact integral over all box midpoints compatible with the displacement, divided by overlap volume. The sine term in the difference phase integrates to zero by central symmetry.

```text
B₂ = −T(0) N + ∫ C₀(u) [ (T(u)−T(0)) H₀(u) + T(u)(Hₖ(u)−H₀(u)) ] du .
```

The static subtraction includes the delta contribution. Split the difference box at the coordinate planes. Within each octant use the largest normalized displacement t, then two fractions of t. Include the t² Jacobian. Stretch each fraction toward zero using a hyperbolic sine of its width ratio. Repeat at four tensor Gauss orders. Report the change in second-order field divided by k²V|δ|²/(4π). The full first term is identical for every order. Use the highest order below. Add the last absolute field change to the analytic remainder as an allowance. Quadrature convergence is empirical.

One process per body and size, one worker. Give total time over all four orders and peak MiB. The dB margin uses the smallest individual reference magnitude on the entire cut.

| shape | kD | 8 to 12 | 12 to 18 | 18 to 26 | margin dB | wall s | CPU s | MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| oblong | 0.04 | 2.071e-13 | 2.22e-16 | 2.776e-16 | 0.0004021 | 5.073 | 4.081 | 104.8 |
| strip | 0.04 | 7.415e-12 | 5.107e-15 | 1.665e-16 | 0.001885 | 3.440 | 2.773 | 104.8 |
| bar | 0.04 | 6.476e-12 | 3.886e-16 | 2.22e-16 | 0.0002926 | 3.555 | 2.836 | 105.2 |
| oblong | 0.18 | 4.191e-12 | 5.551e-16 | 2.776e-16 | 0.0004145 | 4.936 | 3.927 | 105.2 |
| strip | 0.18 | 1.5e-10 | 1.014e-13 | 1.665e-16 | 0.00195 | 5.809 | 4.721 | 105.3 |
| bar | 0.18 | 1.309e-10 | 6.467e-15 | 2.776e-16 | 0.0003019 | 3.895 | 3.111 | 104.4 |
| oblong | 0.46 | 2.73e-11 | 3.164e-15 | 2.498e-16 | 0.0004904 | 2.913 | 2.445 | 104.5 |
| strip | 0.46 | 9.761e-10 | 6.59e-13 | 1.943e-16 | 0.002355 | 3.998 | 3.192 | 105.2 |
| bar | 0.46 | 8.473e-10 | 4.197e-14 | 2.637e-16 | 0.0003592 | 5.974 | 4.666 | 105.2 |

The finite-frequency trials compare tight iteration on its own with the same iteration and the static correction. One process covers both methods at each grid size, with cumulative peak RSS.

| shape | kD | s | grid | method | steps | residual | wall s | CPU s | peak MiB | main % in 1 dB | worst dB | over 3 dB | incl. remainder dB | ΔF |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| oblong | 0.04 | 1e-06 | 18 | tight | 2 | 3.68e-14 | 0.6774 | 0.2949 | 78.5 | 100.00 | 1.0781e-05/2.7145 | 0/0 | 2.7148 | 1.142e-06 |
| oblong | 0.04 | 1e-06 | 18 | both | 2 | 3.82e-14 | 0.5976 | 0.2400 | 79.9 | 100.00 | 9.8732e-06/0.00010996 | 0/0 | 0.00044644 | 1.137e-06 |
| strip | 0.04 | 1e-06 | 18 | tight | 2 | 3.9e-14 | 0.1521 | 0.0892 | 76.1 | 100.00 | 1.1058e-05/24.536 | 0/1 | 24.538 | 1.067e-06 |
| strip | 0.04 | 1e-06 | 18 | both | 2 | 4.29e-14 | 0.0977 | 0.0791 | 78.2 | 100.00 | 9.0874e-06/0.0018755 | 0/0 | 0.0037608 | 1.046e-06 |
| bar | 0.04 | 1e-06 | 18 | tight | 2 | 3.89e-14 | 0.6769 | 0.5229 | 78.5 | 100.00 | 1.0253e-05/1.4951 | 0/0 | 1.4953 | 1.143e-06 |
| bar | 0.04 | 1e-06 | 18 | both | 2 | 4.02e-14 | 0.4274 | 0.3076 | 79.9 | 100.00 | 9.8965e-06/0.00023357 | 0/0 | 0.00052619 | 1.139e-06 |
| oblong | 0.18 | 1e-06 | 18 | tight | 2 | 3.69e-14 | 0.2498 | 0.2092 | 78.4 | 100.00 | 0.00019998/2.7117 | 0/0 | 2.7121 | 2.299e-05 |
| oblong | 0.18 | 1e-06 | 18 | both | 2 | 3.82e-14 | 0.2265 | 0.1660 | 79.8 | 100.00 | 0.00019993/0.0011199 | 0/0 | 0.0012385 | 2.299e-05 |
| strip | 0.18 | 1e-06 | 18 | tight | 2 | 3.9e-14 | 0.3035 | 0.2368 | 76.2 | 100.00 | 0.0001842/24.828 | 0/1 | 24.83 | 2.119e-05 |
| strip | 0.18 | 1e-06 | 18 | both | 2 | 4.29e-14 | 0.1992 | 0.1437 | 78.2 | 100.00 | 0.00018402/0.0093327 | 0/0 | 0.011283 | 2.117e-05 |
| bar | 0.18 | 1e-06 | 18 | tight | 2 | 3.9e-14 | 0.7958 | 0.3109 | 78.6 | 100.00 | 0.00020043/1.4951 | 0/0 | 1.4953 | 2.304e-05 |
| bar | 0.18 | 1e-06 | 18 | both | 2 | 4.02e-14 | 1.5860 | 0.5579 | 80.0 | 100.00 | 0.0002004/0.0023499 | 0/0 | 0.0026519 | 2.303e-05 |
| oblong | 0.46 | 1e-06 | 18 | tight | 2 | 3.72e-14 | 0.2583 | 0.1898 | 78.3 | 100.00 | 0.0013057/2.6959 | 0/0 | 2.6964 | 0.000149 |
| oblong | 0.46 | 1e-06 | 18 | both | 2 | 3.86e-14 | 1.6866 | 0.6605 | 79.6 | 100.00 | 0.0013057/0.0071061 | 0/0 | 0.0072474 | 0.000149 |
| strip | 0.46 | 1e-06 | 18 | tight | 2 | 3.91e-14 | 0.1857 | 0.1484 | 76.5 | 100.00 | 0.001202/26.792 | 0/1 | 26.794 | 0.0001378 |
| strip | 0.46 | 1e-06 | 18 | both | 2 | 4.3e-14 | 0.3495 | 0.2549 | 78.1 | 100.00 | 0.0012018/0.053511 | 0/0 | 0.055866 | 0.0001378 |
| bar | 0.46 | 1e-06 | 18 | tight | 2 | 3.91e-14 | 0.4590 | 0.1831 | 78.6 | 100.00 | 0.0013088/1.495 | 0/0 | 1.4952 | 0.000149 |
| bar | 0.46 | 1e-06 | 18 | both | 2 | 4.03e-14 | 0.6018 | 0.2102 | 79.9 | 100.00 | 0.0013088/0.014668 | 0/0 | 0.015028 | 0.000149 |
| oblong | 0.04 | 1e-06 | 29 | tight | 2 | 3.55e-14 | 1.6532 | 1.2910 | 96.1 | 100.00 | 4.4248e-06/1.7799 | 0/0 | 1.7802 | 4.393e-07 |
| oblong | 0.04 | 1e-06 | 29 | both | 2 | 3.64e-14 | 0.9821 | 0.7545 | 98.5 | 100.00 | 3.7889e-06/9.6577e-05 | 0/0 | 0.00043729 | 4.362e-07 |
| strip | 0.04 | 1e-06 | 29 | tight | 2 | 4.5e-14 | 0.6820 | 0.5509 | 87.0 | 100.00 | 4.9496e-06/15.021 | 0/1 | 15.023 | 4.135e-07 |
| strip | 0.04 | 1e-06 | 29 | both | 2 | 4.76e-14 | 0.3891 | 0.3123 | 87.8 | 100.00 | 3.4865e-06/0.0017895 | 0/0 | 0.0036749 | 4.014e-07 |
| bar | 0.04 | 1e-06 | 29 | tight | 2 | 3.94e-14 | 0.3030 | 0.2450 | 91.7 | 100.00 | 4.2807e-06/0.94415 | 0/0 | 0.94431 | 4.546e-07 |
| bar | 0.04 | 1e-06 | 29 | both | 2 | 4.02e-14 | 0.2590 | 0.2164 | 95.4 | 100.00 | 3.927e-06/0.00018952 | 0/0 | 0.00048215 | 4.521e-07 |
| oblong | 0.18 | 1e-06 | 29 | tight | 2 | 3.56e-14 | 0.3816 | 0.2986 | 95.8 | 100.00 | 7.6752e-05/1.7782 | 0/0 | 1.7785 | 8.824e-06 |
| oblong | 0.18 | 1e-06 | 29 | both | 2 | 3.65e-14 | 0.3986 | 0.3212 | 98.2 | 100.00 | 7.6725e-05/0.00054568 | 0/0 | 0.00089237 | 8.821e-06 |
| strip | 0.18 | 1e-06 | 29 | tight | 2 | 4.5e-14 | 0.9297 | 0.7477 | 86.6 | 100.00 | 7.0995e-05/15.11 | 0/1 | 15.112 | 8.135e-06 |
| strip | 0.18 | 1e-06 | 29 | both | 2 | 4.76e-14 | 0.4741 | 0.3733 | 87.5 | 100.00 | 7.0602e-05/0.0076484 | 0/0 | 0.0095986 | 8.123e-06 |
| bar | 0.18 | 1e-06 | 29 | tight | 2 | 3.94e-14 | 0.6223 | 0.5025 | 91.9 | 100.00 | 7.9543e-05/0.94415 | 0/0 | 0.94431 | 9.142e-06 |
| bar | 0.18 | 1e-06 | 29 | both | 2 | 4.02e-14 | 0.3676 | 0.2933 | 95.3 | 100.00 | 7.9521e-05/0.001458 | 0/0 | 0.0017599 | 9.139e-06 |
| oblong | 0.46 | 1e-06 | 29 | tight | 2 | 3.6e-14 | 0.9325 | 0.7212 | 96.2 | 100.00 | 0.00050111/1.7682 | 0/0 | 1.7686 | 5.717e-05 |
| oblong | 0.46 | 1e-06 | 29 | both | 2 | 3.69e-14 | 0.5834 | 0.4611 | 98.4 | 100.00 | 0.00050108/0.0031437 | 0/0 | 0.0035527 | 5.717e-05 |
| strip | 0.46 | 1e-06 | 29 | tight | 2 | 4.51e-14 | 0.3076 | 0.2488 | 86.8 | 100.00 | 0.0004612/15.653 | 0/1 | 15.655 | 5.288e-05 |
| strip | 0.46 | 1e-06 | 29 | both | 2 | 4.77e-14 | 0.6484 | 0.5071 | 87.8 | 100.00 | 0.00046109/0.042375 | 0/0 | 0.04473 | 5.286e-05 |
| bar | 0.46 | 1e-06 | 29 | tight | 2 | 3.95e-14 | 0.7525 | 0.6130 | 91.9 | 100.00 | 0.00051933/0.9441 | 0/0 | 0.94429 | 5.911e-05 |
| bar | 0.46 | 1e-06 | 29 | both | 2 | 4.03e-14 | 1.0793 | 0.8005 | 95.3 | 100.00 | 0.00051931/0.0088354 | 0/0 | 0.0091946 | 5.911e-05 |
| oblong | 0.04 | 1e-06 | 18 | solver | 2 | 3.82e-14 | 0.1181 | 0.0947 | 78.7 | 100.00 | 9.8732e-06/0.00010996 | 0/0 | 0.00044644 | 1.137e-06 |
| strip | 0.04 | 1e-06 | 18 | solver | 2 | 4.29e-14 | 1.0940 | 0.1075 | 76.2 | 100.00 | 9.0873e-06/0.00036998 | 0/0 | 0.0022553 | 1.046e-06 |
| bar | 0.04 | 1e-06 | 18 | solver | 2 | 4.02e-14 | 0.2390 | 0.1874 | 78.9 | 100.00 | 9.8965e-06/0.0001177 | 0/0 | 0.00041033 | 1.139e-06 |
| oblong | 0.18 | 1e-06 | 18 | solver | 2 | 3.82e-14 | 0.4874 | 0.3827 | 78.6 | 100.00 | 0.00019993/0.0011199 | 0/0 | 0.0012385 | 2.299e-05 |
| strip | 0.18 | 1e-06 | 18 | solver | 2 | 4.29e-14 | 0.1859 | 0.1468 | 76.5 | 100.00 | 0.00018402/0.0078243 | 0/0 | 0.0097746 | 2.117e-05 |
| bar | 0.18 | 1e-06 | 18 | solver | 2 | 4.02e-14 | 0.1569 | 0.1308 | 78.8 | 100.00 | 0.0002004/0.0022341 | 0/0 | 0.002536 | 2.303e-05 |
| oblong | 0.46 | 1e-06 | 18 | solver | 2 | 3.86e-14 | 0.2367 | 0.1628 | 78.4 | 100.00 | 0.0013057/0.0071061 | 0/0 | 0.0072474 | 0.000149 |
| strip | 0.46 | 1e-06 | 18 | solver | 2 | 4.3e-14 | 0.2640 | 0.2024 | 76.4 | 100.00 | 0.0012018/0.051983 | 0/0 | 0.054338 | 0.0001378 |
| bar | 0.46 | 1e-06 | 18 | solver | 2 | 4.03e-14 | 0.4391 | 0.3339 | 79.0 | 100.00 | 0.0013088/0.014552 | 0/0 | 0.014912 | 0.000149 |
| oblong | 0.04 | 1e-06 | 29 | solver | 2 | 3.64e-14 | 2.0273 | 1.6112 | 96.0 | 100.00 | 3.7889e-06/9.6577e-05 | 0/0 | 0.00043729 | 4.362e-07 |
| strip | 0.04 | 1e-06 | 29 | solver | 2 | 4.76e-14 | 0.7627 | 0.6111 | 86.1 | 100.00 | 3.4865e-06/0.00028415 | 0/0 | 0.0021695 | 4.014e-07 |
| bar | 0.04 | 1e-06 | 29 | solver | 2 | 4.02e-14 | 0.5248 | 0.4512 | 92.2 | 100.00 | 3.927e-06/7.3653e-05 | 0/0 | 0.00036628 | 4.521e-07 |
| oblong | 0.18 | 1e-06 | 29 | solver | 2 | 3.65e-14 | 1.9719 | 1.2899 | 96.2 | 100.00 | 7.6725e-05/0.00054568 | 0/0 | 0.00089237 | 8.821e-06 |
| strip | 0.18 | 1e-06 | 29 | solver | 2 | 4.76e-14 | 0.2883 | 0.2773 | 86.3 | 100.00 | 7.0602e-05/0.0061396 | 0/0 | 0.0080899 | 8.123e-06 |
| bar | 0.18 | 1e-06 | 29 | solver | 2 | 4.02e-14 | 1.0873 | 0.4244 | 91.6 | 100.00 | 7.9521e-05/0.0013421 | 0/0 | 0.0016441 | 9.139e-06 |
| oblong | 0.46 | 1e-06 | 29 | solver | 2 | 3.69e-14 | 0.9662 | 0.8464 | 96.2 | 100.00 | 0.00050108/0.0031437 | 0/0 | 0.0035527 | 5.717e-05 |
| strip | 0.46 | 1e-06 | 29 | solver | 2 | 4.77e-14 | 0.3338 | 0.2556 | 87.3 | 100.00 | 0.00046109/0.040846 | 0/0 | 0.043201 | 5.286e-05 |
| bar | 0.46 | 1e-06 | 29 | solver | 2 | 4.03e-14 | 0.9848 | 0.8105 | 91.9 | 100.00 | 0.00051931/0.0087195 | 0/0 | 0.0090787 | 5.911e-05 |

## Repeat from the tool directory

Prepare `scratch/depolarization.so` using the [static experiment](STATIC_CHARGE.md#repeat-from-the-tool-directory). Use the volume code from `1059fb6` for the controlled changes.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/gradient_control
git archive 1059fb6 -- fullwave | tar -xf - -C scratch/gradient_control
export PYTHONPATH="$PWD/scratch/gradient_control:$PWD"
for i in {0..8}; do nice -n 19 python -P -m checks.weak_boxes "$i" || exit; done >results/weak_boxes.jsonl
for i in {0..8}; do nice -n 19 python -P -m checks.box_dynamic "$i" || exit; done >results/box_dynamic.jsonl
for n in 18 29; do
  for i in {0..8}; do nice -n 19 python -P -m checks.box_sweep "$i" "$n" || exit; done
done >results/box_sweep.jsonl
unset PYTHONPATH
for i in {0..8}; do nice -n 19 python -m checks.weak_boxes "$i" solver || exit; done >results/weak_boxes_public.jsonl
for n in 18 29; do
  for i in {0..8}; do nice -n 19 python -m checks.box_sweep "$i" "$n" solver || exit; done
done >results/box_sweep_public.jsonl
python -m checks.weak_box_report --public
```
