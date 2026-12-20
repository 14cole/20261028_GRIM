# What moves the field?

[Field decomposition](src/dual.py) · [Projection checks](sensitivity.csv) · [Angle coverage](angle_probes.csv) · [Cost by paired run](paired.csv)

## Matched field decomposition

For one polarization, the reference operator is the complex dense matrix A. The retained compressed operator is H. Let b be one excitation, x the dense solution and y the delivered compressed solution. The observation row L is a linear functional on the exterior densities for the matching incidence angle. The difference measured here is L(y − x).

We calculate z from Aᵀ z = Lᵀ using the dense LU. The contraction is bilinear with an ordinary transpose, without a second conjugation. This gives the identity

    L(y − x) = zᵀ(b − Ax) − zᵀ(b − Hy) − zᵀ(H − A)y.

The three contributions separate dense solve error, retained solve error and operator approximation. The last includes all differences from the dense assembly, including the eligible direct-flux path. A solver-side correction can reduce the second term and leave the third untouched.

The harness constructs L from exterior node indices, plane-wave moments and the double-layer coupling on complete, disjoint P1 loops. It tests the exterior mapping using an index vector. It also compares L(y − x) with the actual difference in the two reported fields. The right hand sides must match byte for byte in all four batches (256 and 105 angles per channel). Matrix products and dot products round differently. The small nonzero closure discrepancy is recorded for every run and polarization.

The four row ranges are the outer flux, outer trace, inner flux and inner trace equations of the two transmitting interfaces in that order. Under the minus/plus indexing in regions.rhs_many, minus is the flux equation and plus is the trace equation. Each complex contribution is divided by the peak absolute dense field of its channel. The value ending in _aligned is the real part of the signed operator contribution divided by the actual complex field difference at the worst angle. A value of 1 means its projection along the observed error equals the full error at that angle. Contributions can cancel, be negative or exceed 1 individually. The four separate maxima may occur at different angles.

In dual/*.npy the axes are angle, channel (VV/TE then HH/TM), and contribution. Column 0 holds L(y − x). Columns 1–4 are the signed operator terms, 5–8 the signed retained terms and 9–12 the signed dense terms. The arrays retain complex amplitudes before normalization. Sensitivity is derived data. It deliberately requires a dense reference and has no role in production acceptance.

## Controls

The main mesh is the offset ellipse used in G2D-0012, despite the historical file key circle_400_2208. The outer radius is 0.10 m and the inner reference radius is 0.045 m before applying the asymmetric linear transform and the displacement (0.012, 0.006) m. Relative permittivities are 3.4 − 0.08i and 400. Frequency is 1 GHz. The 2,208 panels on each loop give 8,832 unknowns. Every solve uses both channels at 361 directions (including 0 and 360 degrees). All trials use independent processes, one BLAS and assembly thread per process, double precision, no mirror LU, a pinned validation stream and the named cross-fit seed.

The control is the previous experimental fit using weighted rows squared, first-power column weights, paired target queries, eligible complete-loop direct flux, the guarded midpoint selection and one quarter of the original list allowance. The two overlays also supply support QR and retained correction. None of this defines the production default. The dense comparison keeps the same discretization with direct RHS, without the compression hooks.

| Name | Change relative to the control |
|---|---|
| base / f | None |
| tmhalf / t | Halve the TM list allowance |
| allhalf / a | Halve both list allowances |
| tmquarter / q | Divide the TM allowance by four |
| inner / i | Double the fit weights on nested TM flux rows only. All list allowances and calibration scales stay unchanged. |

Only the additional research copies and in-memory hooks implement these contrasts. The nested inner interface is identified by absence of the incident region on both sides. The inner experiment is confined to these two-interface fixtures. Doubling a row weight changes a low-rank approximation shared with other rows. It need not halve its error, and changing a single channel can affect shared samples and work for both. No operator validation tolerance or correction gate is relaxed.

Each group uses one independent dense process. Per-case wall time includes array capture. Concurrent cells contend for the four CPUs. Dense wall time also includes all audit products and transpose solves. Report elapsed times as observations only. Shared queries are counted once and retained operator bytes are the sum across both polarizations. Peak RSS is the child high-water mark. The exploratory field thresholds are diagnostics, not alternate accuracy modes.

## Angular subsampling

For each reported HH difference, ignore the duplicate 360° endpoint, take uniformly spaced subsets of the other 360 angles and exhaust all integer offsets. A subset detects a miss if any included angle exceeds 10⁻¹⁰ of the full reference peak. This gives an optimistic retrospective bound for spot checks. A production method lacks that dense peak and the same-direction dense reference. A reliable spot check on these examples would still require validation on much narrower nulls and different electrical diameters.
