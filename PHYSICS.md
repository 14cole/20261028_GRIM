# Independent physical checks

## Two-interface cylinder

I evaluated a separate partial-wave solution in SciPy using field and flux continuity at the two interfaces. The radii were 0.100 and 0.045 m. From outside to inside the relative permittivities were 1, 3.4 − 0.08i and either 100 or 400 at 1 GHz. Relative permeability was one throughout. The analytic calculation uses no GHOST assembly.

For each order n, use k = (2π × 10⁹ / 299792458) √ε in each region. For a Bessel or Hankel function Z use the boundary vector (Zₙ(kr), (k/β) Z′ₙ(kr)). Use β = ε for VV and 1 for HH. Denote the two-entry determinant by det. Select the core J solution u at the inner radius. The shell weights at that radius are det(u, Y) and det(J, u). Form z from the weighted shell J and Y at the outer radius and normalize it. Then the outgoing coefficient is −det(J, z) / det(H⁽²⁾, z) with exterior J and H⁽²⁾. Sum the backscatter coefficients with alternating signs, multiplicity two for n > 0, and the −4i field factor. The largest absolute change from cutoff 24 to 32 was 0.

Maximum |numerical / series − 1| across 361 angles and the two thread budgets follows. The last column gives the largest |f(360°) − f(0°)| divided by the magnitude of the series. See [all channels](results/series.csv) for the exact complex reference, channel, angle, cutoff variation and means, including forced tiles.

| Case | Arm | Core εr | Sides | VV | HH | 0° vs 360° |
|---|---|---|---|---|---|---|
| cyl384 | ref | 100 | 384 | 0.000297 | 0.000336 | 2.91e-15 |
| cyl384 | old | 100 | 384 | 0.000297 | 0.000336 | 1.67e-15 |
| cyl384 | new | 100 | 384 | 0.000297 | 0.000336 | 2.49e-15 |
| cyl768 | ref | 100 | 768 | 7.42e-5 | 8.45e-5 | 1.66e-15 |
| cyl768 | old | 100 | 768 | 7.42e-5 | 8.45e-5 | 9.47e-16 |
| cyl768 | new | 100 | 768 | 7.42e-5 | 8.45e-5 | 8.66e-16 |
| extreme | ref | 400 | 768 | 8.29e-5 | 7.51e-5 | 7.32e-15 |
| extreme | old | 400 | 768 | 8.29e-5 | 7.51e-5 | 1.19e-15 |
| extreme | new | 400 | 768 | 8.29e-5 | 7.51e-5 | 7.51e-16 |

For the core of 100, doubling the side count on each interface gave observed orders 1.9914 to 2.0007, computed as log₂(coarse peak / fine peak). [Convergence by channel](results/convergence.csv). The core of 400 has one mesh here. No separate rate can be inferred for it. The discretization discrepancy is much larger than the difference between two solvers on one mesh. A pass against dense LU establishes algebraic agreement on the specified discretization.

## Source and receiver interchange

The monostatic sweep alone cannot test interchange. I ran a separate bounded bistatic observation on the asymmetric nested `insert` and the high-contrast `extreme`. The stock dense reference, frozen research build and candidate each ran in a fresh one-thread child with RHS compression off. The mesh and excitation digests were matched. Each channel has 24 source angles (0° to 345° by 15°) and all 360 integer observation angles. The comparison uses all original rows on each source column and the complex field at all 8,640 angular pairs per channel. The normalized field denominator is the maximum magnitude in that dense channel's entire grid.

For reciprocity restrict both axes to the 24 incident directions and divide max |F − Fᵀ| by max |F| for that same arm and channel. Change is the absolute difference from the dense defect. For each incident direction the kit computes a scattering-to-extinction diagnostic as the mean of |F|² over receivers divided by four times the imaginary part of the forward amplitude at incident angle + 180° modulo 360. The range is over incident directions. These physical observations carry no additional pass threshold.

| Case | Arm | Pol. | Q misses | Field misses | Field peak | Reciprocity | Change | Ratio range |
|---|---|---|---|---|---|---|---|---|
| insert | ref | VV | 0 | 0 | 0 | 2.91e-5 | 0 | 0.924560–0.943769 |
| insert | ref | HH | 0 | 0 | 0 | 1.34e-5 | 0 | 0.921202–0.958156 |
| insert | old | VV | 0 | 0 | 5.57e-13 | 2.91e-5 | 9.52e-14 | 0.924560–0.943769 |
| insert | old | HH | 0 | 0 | 1.29e-13 | 1.34e-5 | 3.9e-14 | 0.921202–0.958156 |
| insert | new | VV | 0 | 0 | 5.5e-13 | 2.91e-5 | 2.03e-14 | 0.924560–0.943769 |
| insert | new | HH | 0 | 0 | 1.05e-13 | 1.34e-5 | 1.16e-14 | 0.921202–0.958156 |
| extreme | ref | VV | 0 | 0 | 0 | 3.92e-14 | 0 | 0.939601–0.939601 |
| extreme | ref | HH | 0 | 0 | 0 | 4.04e-14 | 0 | 0.899975–0.899975 |
| extreme | old | VV | 24 | 294 | 1.28e-10 | 1.51e-10 | 1.51e-10 | 0.939601–0.939601 |
| extreme | old | HH | 16 | 0 | 3.55e-13 | 1.66e-13 | 1.25e-13 | 0.899975–0.899975 |
| extreme | new | VV | 0 | 0 | 1.91e-13 | 2.69e-13 | 2.3e-13 | 0.939601–0.939601 |
| extreme | new | HH | 0 | 0 | 3.85e-13 | 5.11e-13 | 4.7e-13 | 0.899975–0.899975 |

Frozen `extreme` exceeded the equilibrated bound on 24 VV and 16 HH right-hand sides. Its 294 field misses were VV observation samples. The candidate cleared them. Both candidate cases passed every physical, equilibrated and complex-field test, with a worst complex discrepancy of 5.5e-13. The asymmetric dense system already has a reciprocity defect. The candidate changed it by at most 2.03e-14. The largest candidate change in the ratio at any source angle was 3.49e-13. The [incidence rows](results/bistatic-cols6.csv) identify per-incidence residuals and field peaks and counts. The [channel table](results/bistatic6.csv) contains grid fingerprints, CPU and memory. Each process's costs are repeated on its two polarization rows. These instrumented checks are separate from clean timing.
