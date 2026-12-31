# R3 · Interior least squares against a full physical QR solve

**The reduced solver reproduces the direct QR result within 1.03 × 10⁻¹¹ dB on all 4,320 matched samples, but changing which surface equations must hold exactly moves 52 of 432 unit-weight levels by more than 3 dB.**

[Physical assembly and two solvers](compact.py) · [Round 18 reduced solver](reduced.py) · [Per-look levels and signed differences](levels.csv.gz) · [Depth counts](depth.csv) · [By cut](cuts.csv) · [Independent checks](diagnostics.csv)

Run `bash PO_REVIEW_18/R3/run.sh` on the review checkout. The standalone archive check is `python -B PO_REVIEW_18/R3/check.py`. Codex wrote the reduced solver for the coupled trial and separately built the physical QR control outside GRIM. Both paths use the same compact surface and integration kernels. This verifies algebra on a small real electromagnetic system. It gives no absolute error bound for a vehicle.

## Control

Reuse the [compact closed PEC target](../../PO_REVIEW_15/R2/method.md) at 10 GHz. The target is 254 mm long with two flat ends. Radius increases from 67.733 to 101.6 mm. Four swept fins repeat every quarter turn starting at 12°, each spanning 76.2 mm with a 5 mm tip thickness. The coarse grid has 96 angular cells, six meridian intervals, 2 × 2 × 1 cells per fin, 624 quadrilaterals, 1,152 physical unknowns and 24 root edges. Interaction orders are 2, 4 and 6, with order 4 for incident and outgoing fields and 5 for the interior probe field.

Azimuth goes from +x toward +y, 0° through 355° by 5°. Elevations are −60°, 0° and +60° from the waterline, VV and HH. The physical calculation solves 108 distinct columns. Quarter turns give 432 reported samples including every weak level. A level is 10 log₁₀(4π |F|²) dBsm for complex amplitude F in meters. Subtract the matched QR level. Depth uses that reference's peak at the same elevation and polarization. Ten-decibel bins include the lower endpoint. Count magnitudes strictly over 3 dB.

Fit three Cartesian components at 32 interior sites. The half-density test uses the first 16. Eight other sites stay out of every fit. Both prescribed rings and angles follow [the compact site generator](../../PO_REVIEW_15/R2/interior.py). Use the ordinary solution, weights 0.1, 1 and 10 at full density, and weight 1 at half density. Repeat the suite on each of two systems.

* **All** allows every surface residual to enter the least squares fit. The physical QR solution reproduces the [saved compact control](../../PO_REVIEW_15/R2/compact.npz), including all complex returns, interior residuals and root fluxes.
* **Caps** holds exactly the 384 equations associated with edges touching the flat end panels, including their rims. Penalize the other 768 equations. This mimics the restriction imposed by eliminating the ends before fitting the band. Here the cap equations are actual quadrilateral rows. The check isolates that restriction from any round-mode approximation.

## Independent calculation

Let Zx = B describe the complete system. D is the diagonal of positive physical test lengths in meters from the quadrilateral control. Each panel contributes half the length of its mean tangent in the basis direction. The interior residual is Hx + g, with H containing the negative integral and g the incident field.

For the physical reference, build every equation and every rotated site explicitly. Scale each retained surface row by the reciprocal of its own D entry. Stack these rows over wH, and the scaled drives over −wg. Solve the tall rectangular system by QR. For hard caps first apply a separate QR decomposition to the conjugate transpose of the scaled cap rows. Solve for a particular current satisfying those rows. Fit the remaining equations in the orthonormal null space of the cap rows. Neither calculation uses fourfold reduction or the inverse of Z. Direct SVD on the two weight-one systems agrees with QR in current norm within 1.77 × 10⁻¹⁴ relative.

For the second calculation derive signed current orbits from the panel geometry. Use a unitary four-sector surface transform. In the hard case eliminate the cap fluxes by solving their square block in each sector. This changes the fitted operator, the interior forcing, the reduced drive and the fixed outgoing field. Reconstruct all physical currents after the fit. Evaluate the reciprocal outgoing field by ordinary transpose against the **opposite** sector drive, including the fixed outgoing field. Verify it again by direct physical contraction with B.

For the resulting square system Ax = d, write r = D⁻¹(Ax − d), u = A⁻¹d, V = HA⁻¹D and e = Hu + b. Here H and b include any cap elimination. Each sector's interior field is its contribution at one site per orbit. Summing squared norms over the four physical copies gives four times the sum of the sector norms. The sector objective is

    ‖r‖² + (2w)² ‖V r + e‖².

For V = U diag(s) Wᴴ the reduced solver applies

    r = −W diag((2w)² s / (1 + (2w)² s²)) Uᴴ e
    x = solve(A, d + D r).

The factor two follows from the specified Fourier normalizations. H uses a first-copy field, while g is transformed with a divisor of four. A different normalization can change the coefficient.

## Matched results

|System|Largest level discrepancy|Relative field norm over five settings|Relative interior discrepancy|Relative current discrepancy|
|---|---:|---:|---:|---:|
|[All](all.png)|1.026 × 10⁻¹¹ dB|3.42 × 10⁻¹⁴|4.66 × 10⁻¹⁴|6.55 × 10⁻¹⁴|
|[Caps](caps.png)|5.855 × 10⁻¹² dB|2.61 × 10⁻¹⁴|3.81 × 10⁻¹⁴|5.33 × 10⁻¹⁴|

Across all ten matched comparisons, [relative root discrepancies](audit.csv) stay below 9.75 × 10⁻¹⁴. The worst held-site discrepancy is 9.80 × 10⁻¹⁴. The hard-cap equations hold within 1.20 × 10⁻¹⁴ relative. At **40°/−60° VV** with hard caps and weight one, the reference gives −37.030550325319 dBsm, 25.672 dB down. The reduced calculation gives −37.030550325323 dBsm (−3.80 × 10⁻¹² dB). These extra digits show solver agreement only.

![Hard cap equations, all five weights and differences from matched physical QR](caps.png)

The held sites also detect a poor choice of weight. Raising the hard-cap weight from 1 to 10 drops RMS over fitted components from 0.261 to 0.0138, but held RMS rises from 0.729 to 0.888. Each RMS pools all columns and components relative to unit incident amplitude. In the half-density rows of the audit table, `rms_fit` always covers all 32 candidate sites.

## Deliberate perturbations

At unit weight, compare each change with its original QR control. These checks test whether the comparison can expose implementation mistakes. The last row changes the mathematical problem by allowing cap residuals. It is a formulation comparison.

|Change|All, over 3 dB / 432|Caps, over 3 dB / 432|Caps by depth 0–10 / 10–20 / 20–30 dB|Caps max, dB|
|---|---:|---:|---:|---:|
|Omit the factor two|128|112|48 / 48 / 16|18.726|
|Reverse the interior forcing|288|308|184 / 104 / 20|29.025|
|Use the same outgoing sector|336|344|212 / 112 / 20|39.491|
|Use a Hermitian outgoing product|432|432|300 / 112 / 20|43.920|
|Omit the fixed cap field in the fit|N/A|136|72 / 44 / 20|16.718|
|Allow cap residuals|N/A|52|24 / 12 / 16|13.763|

At **25°/+60° VV**, hard-cap QR gives −40.314 dBsm, 26.896 dB down. Omitting the factor two gives −21.589 dBsm (+18.726 dB). Relaxing the caps gives −26.551 dBsm (+13.763 dB). At **5°/+60° HH**, omitting the fixed cap forcing moves −20.347 to −37.065 dBsm (−16.718 dB, 10.863 dB down).

[All perturbations](all_changes.png) · [Hard cap perturbations](caps_changes.png) · [All counts and maxima](summary.csv)

## Conditioning limit

The [stress test](stress.py) uses a complex symmetric system of dimension 96 with one decreasing singular value, 24 fit and 12 held components and 20 complex drives. Its target condition number of 5.11 million matches the scale of [Round 17 T8](../../PO_REVIEW_17/R6). The singular vectors, observation rows and drives are independent synthetic choices. Compare to the tall QR solution with row scales of 0.002 to 0.018 m and unit physical weight. A second direct SVD of the tall systems checks the references to within 3.2 × 10⁻¹⁵ relative current norm.

|Square condition number|Reduced current discrepancy|Direct Gram current discrepancy|Exterior discrepancy|Held-site discrepancy|
|---|---:|---:|---:|---:|
|5.11 × 10⁶|1.64 × 10⁻⁹|2.91 × 10⁻⁴|1.20 × 10⁻⁹|9.55 × 10⁻¹⁰|
|10¹⁰|3.69 × 10⁻⁶|10.38|2.52 × 10⁻⁶|2.28 × 10⁻⁶|
|≈10¹⁴|0.0379|6.78|0.0229|0.0227|

The direct Gram test forms VVᴴ + I/4 explicitly. Its loss of precision occurs much sooner. The inverse-based SVD method also loses accuracy on these extreme cases even though replaying the prescribed scaled residual gives a relative error near 10⁻¹⁴. The stationarity residual grows to 0.0253 in the last case. Keep a stationarity check as well as the surface-equation replay. The [saved figures](stress.csv) illustrate one host and one family of singular vectors. The square condition number alone cannot set a universal acceptance threshold.

![Synthetic conditioning comparisons](stress.png)

## Cost and scope

The [one-thread timings](cost.csv) include 5.29 CPU seconds (6.49 elapsed) for shared assembly. The full physical reference took 3.54 CPU seconds for all rows and 1.86 for hard caps, including the direct SVD checks. The corresponding sector suites took 0.317 and 0.222 CPU seconds including the perturbations. Process peak memory was 262.14 MiB or less, cumulative across both suites. Compilation, plotting and the small synthetic checks are outside these timers. The timing does not isolate production savings.

Build requirements are Bash, g++ with C++17, Python, NumPy, SciPy, pandas and Matplotlib on Linux. The archive replay needs the earlier compact reference and no GRIM installation. It checks stored results and reruns the small conditioning test, allowing the unstable values to vary with LAPACK. Rebuild to recompute the full QR comparisons and all currents.

The physical controls validate the reduced algebra, signs and weights on a coarse fixed grid. They do not establish convergence or the appropriate wall, seam and fin weighting on another basis. No GRIM change follows from this audit.
