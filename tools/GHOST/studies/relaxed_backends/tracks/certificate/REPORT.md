# Track "certificate": proving the dB error of a relaxed solve

Working directory: /tmp/scratch/tracks/certificate (T below). Nothing in the repository was edited.
Target: max |delta dB| < 1e-4 (relative amplitude 1.15e-5). "40 dB" = angles within 40 dB of the channel peak; "all" = all 361 angles.

## 1. Conclusion

A check that is cheap in coefficients exists. For errors spread over the matrix its bound covered the true error in at least 97.5 % of the draws with 64 rows
and 99.5 % with 128, and in all 36 end-to-end runs x polarizations. It costs one adjoint sweep and
~128 exact rows, or no new coefficient at all if the validation rows production already stores are reused.
Its price is looseness: the bound is typically 5 to 10 times the true error, so it can only certify a solve that is about
one digit better than 1e-4 dB.

Recommended default for a relaxed hierarchical backend:

1. Refine x~ AND the adjoint y~ on the retained operator until the free term y~^T (b - A~ x~) is below 1e-5 dB; add it to the field.
2. Bound the rest, y~^T (A~ - A) x~, with exact rows: |signed estimate| + 3 standard errors, two draws per stratum along the cluster tree.
   Start with the stored validation rows (0 new coefficients); if that fails draw 128 fresh rows (128/N of N^2).
3. Run the operator at 1e-8 without correction, or at 1e-7 with step 4.
4. If the bound fails: continue each compressed list by ~16 ranks (`remainder_skeleton`, two rounds; 3 to 9 % of N^2 here, not
   stored in the operator), add its dual sum to the field and use it as control variate for the same rows.
5. Last resort: stream the exact residual (N^2 coefficients, nothing stored). This gives the signed error itself.

What does NOT work as a certificate: the backward error, the reciprocity check, the incoherent (root-sum-square) level, and
random angle combinations in place of the adjoint. A single corrupted row or entry is missed with probability of roughly 1 - m/N.

## 2. Method

Solver field F_j = g_j^T x_j. With A^T y_j = g_j the error is exactly y_j^T (b_j - A x~_j). Using the backend's own y~ leaves the
second order term (g - A^T y~)^T (x - x~). The residual splits into

    b - A x~ = (b - A~ x~)  +  (A~ - A) x~
               free            needs exact coefficients

Only the second part is sampled. `certificate.py` (numpy/scipy only, no package import) offers

    sample   = sample_rows(n, 128, order=tree_order, weight=rms(y)*row_norm)     # or existing_rows(stored, order, n)
    cert     = FieldCertificate(sample, exact_rows)                              # exact_rows = A[sample.rows]
    cert.add(fields, x, y, rhs, retained_residual=b - A~ x[, operator_estimate=...])   # per angle batch
    report   = cert.report(depth=40, target=1e-4); decision, rows = verdict(report)
    P, R, used = remainder_skeleton(fetch, u, v, 16, rng, rounds=2, row_weight=rms_y, column_weight=rms_x)
    dual_correction(y, residual);  rounding_level(y, abs2_operator, x)

G (the g_j) comes from the package's incident moments and density maps; the projection rebuilt from it equals the solver field to 1e-12 or better.

## 3. Facts about the adjoint (T/basics.py, basics.json)

| case | pol | n | reciprocity defect of the exact solve (peak-rel.) | max distance of y from a multiple of x | rank of G |
|---|---|---|---|---|---|
| sheet40 | TE / TM | 1571 | 1.2e-6 / 1.3e-6 | 1.00 / 0.88 | 29 |
| trap | TE / TM | 2210 | 1.2e-5 / 1.1e-5 | 1.00 / 1.00 | 115 |
| airfoil:1 | TE / TM | 2996 | 1.1e-7 / 8e-8 | 0.88 / 0.997 | 29 |
| blob3 | TE / TM | 2359 | 8.1e-5 / 1.3e-6 | 0.87 / 0.72 | 261 |

* Reciprocity does not give a free adjoint: y is not proportional to x in these indirect/combined formulations.
  The adjoint costs one transposed sweep of width rank(G), which was 31 to 256 per angle batch.
* The reciprocity defect of the EXACT discrete solution is already 1e-7 to 8e-5, so reciprocity cannot certify 1.15e-5.

## 4. Controlled perturbations on dense systems (gen.py, design.py, guard.py, need.py)

8 systems (sheet40, trap, airfoil:1, blob3; TE and TM), 24 perturbations each: hierarchical truncation 1e-3..1e-8, the same with a coarse
inverse used once without refinement, complex64 LU, independent entry errors 1e-4..1e-8, equal-phase far errors, one bad list, one bad row,
one bad entry. Full per-system numbers: gen.*.json. Ranges over the 8 systems:

| perturbation | backward error | true dB (40) | dB left after the complete dual correction | true RMS / incoherent model |
|---|---|---|---|---|
| truncation 1e-4 | 4e-9..3e-5 | 4e-3..5e-2 | 4e-6..2e-4 | 1.6..8.0 |
| truncation 1e-5 | 3e-10..2e-6 | 9e-4..1e-2 | 4e-8..1e-5 | 1.9..9.2 |
| truncation 1e-6 | 2e-11..3e-7 | 4e-5..7e-4 | 5e-10..2e-8 | 0.4..4.4 |
| truncation 1e-7 | 2e-12..4e-8 | 6e-6..2e-4 | 3e-12..3e-9 | 1.4..4.6 |
| truncation 1e-8 | 1e-13..2e-9 | 5e-7..8e-6 | 9e-14..2e-12 | 1.1..3.5 |
| complex64 LU, unrefined | 1e-11..1e-3 | 4e-5..2 | 4e-10..6e-3 | 2.4..5e3 |
| truncation 1e-4 + inverse 1e-2, unrefined | 7e-8..7e-4 | 0.3..30 | 2e-3..3e2 (fails) | 2..3e3 |
| truncation 1e-6 + inverse 1e-6, unrefined | 3e-9..3e-7 | 1e-4..20 | 5e-10..6 (fails) | 0.4..1e4 |
| independent entries 1e-6 | 9e-12..2e-7 | 1e-5..6e-4 | 5e-11..5e-9 | 0.7..1.0 |
| independent entries 1e-7 | 9e-13..2e-8 | 2e-6..6e-5 | 8e-13..8e-11 | 0.9..1.3 |
| equal-phase far 1e-6 | 1e-11..5e-8 | 6e-6..1e-4 | 8e-12..2e-10 | 0.8..12 |

* Backward error is not a dB certificate: dB error per unit backward error spans 8e1 to 4e8 over the non-localized perturbations.
* Truncation 1e-7 still misses 1e-4 dB on some systems (sheet40 TM 1.9e-4 within 40 dB; trap TE 7e-5 within 40 dB but 1.2e-4 over all angles); 1e-8 met it on all 8.
* Independent relative entry errors must be 1e-7 for 1e-4 dB on all 8 systems; 1e-6 gives up to 6e-4.

### Guard (guard.txt)

Of 192 cases, 136 have a free term below 1e-5 dB. Among those with an operator part below 1e-4 dB (47), the second order term missed
by the dual estimate is at most 6.5e-7 dB and the worst true error is 9.3e-5 dB. Every badly wrong dual estimate from an unrefined inverse
had a free term above 1e-5 dB, so step 1 catches it. This is an observation on these 192 cases, not a proof.

### Row sampling (need.txt; 100 draws per setting on airfoil:1, 200 elsewhere; tree strata, half importance weight)

| error family | settings | bound/true at 128 rows, median range | lowest coverage at 64 / 128 rows | 3 x incoherent / true, median range (lowest coverage) |
|---|---|---|---|---|
| truncation (with and without coarse inverse) | 60 | 1.7..28 | 0.985 / 0.995 | 0.25..6.6 (0.00) |
| complex64 rounding of A | 8 | 1.3..19 | 1.00 / 1.00 | 0.25..3.7 (0.00) |
| independent entries | 16 | 7.1..14 | 1.00 / 1.00 | 1.7..3.2 (1.00) |
| equal-phase far | 10 | 1.8..15 | 0.975 / 1.00 | 0.25..2.7 (0.00) |
| one bad list | 16 | 7.2..24 | 0.90 / 0.96 | 1.3..5.5 (0.84) |
| one bad row | 8 | 0 (missed) | 0.010 / 0.015 | missed |
| one bad entry | 8 | 0 (missed) | 0.010 / 0.030 | missed |

Coverage = share of draws whose bound is at least the true maximum. Over all 126 settings without localized errors (including those
after the skeleton correction) mean coverage is 0.9996 at 64 rows and 0.9999 at 128. The signed estimate is unbiased by construction; measured rms bias/noise
is at most 2.3 over several hundred settings (angles are strongly correlated, so a few values near 2 are expected) and up to 4.9 for the localized cases,
whose distribution is extremely skewed. Importance weighting gains only 1.1x in the median
(0.9 to 1.7) over uniform strata.

How many rows prove "max dB error < 1e-4" in 95 % of the draws (8 systems):

| operator | 64 rows | 128 rows | 256 rows |
|---|---|---|---|
| 1e-7 | 1 of 8 (worst bound 1.2e-3) | 1 of 8 (8.3e-4) | 3 of 8 (5.5e-4) |
| 1e-8 | 8 of 8 (9.9e-5) | 8 of 8 (6.5e-5) | 8 of 8 (4.2e-5) |
| 1e-6 + skeleton 16, 1 round | 4 of 8 (1.4e-3) | 5 of 8 (9.2e-4) | 7 of 8 (5.6e-4) |
| 1e-6 + skeleton 16, 2 rounds | 7 of 8 (2.1e-4) | 7 of 8 (1.3e-4) | 8 of 8 (8.4e-5) |
| 1e-5 + skeleton 16, 2 rounds | 1 of 8 (1.4e-3) | 2 of 8 (9.1e-4) | 4 of 8 (6.2e-4) |

The standard error is about sqrt(N/m) times the incoherent level, so at fixed error level the rows needed grow like N and the cost
fraction m/N stays constant; at a fixed 128 rows the bound loosens like sqrt(N).

### Complex64 storage (embedded.log): refined solves on A rounded to complex64

True error 6e-7 to 3.9e-5 dB on the 8 systems, below target. The coefficient-free model 3u sqrt(|y|^2^T |A|^2 |x|^2) covers it in
7 of 8 and fails on sheet40 TE (true 2.7e-5, model 9.0e-6): equal panels repeat the same coefficient and its rounding error, so the
errors are not independent. Use it as an indication, not as a certificate.

### Random angle combinations instead of the adjoint basis (probing.py)

airfoil:1 TE and trap TM at 1e-5 and 1e-7, exact residuals: the bound is 20 to 34 times the true error with 16 combinations and 10 to 17
times with 64. The exact basis has rank 27 and 109. Negative: no gain.

## 5. End to end with the real coefficient oracle (cert_plug.py, check.py; run.sh, queue.sh, queueb.sh)

Relaxed backend = copy of the loosened production H-matrix plugin (loosen_plug.py), certified inside the run; truth = dense reference.
"pass" = bound <= 1e-4 dB. airfoil:1 rows with "-" were run before the stored-row variant existed.

| case | pol | n | tol | true dB (40 dB) | true dB (all) | peak-rel. error | bound, 64 stored rows | bound, ~128 new rows | rows % N^2 | after correction (40 dB) | (all) | bound after correction | skeleton % N^2 | assembly % N^2 | angle coverage |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| trap | TE | 2210 | 1e-05 | 9.4e-03 | 9.4e-03 | 2.5e-05 | 8.2e-02 | 5.6e-02 | 5.7 | 5.6e-05 | 5.6e-05 | 4.6e-04 | 8.5 | 50.4 | 0.997 |
| trap | TM | 2210 | 1e-05 | 5.8e-03 | 2.0e-02 | 1.9e-05 | 6.3e-02 | 3.6e-02 | 5.8 | 1.1e-04 | 3.4e-04 | 6.3e-04 | 8.2 | 50.4 | 1.000 |
| trap | TE | 2210 | 1e-06 | 4.7e-04 | 9.5e-04 | 2.5e-06 | 5.9e-03 | 4.5e-03 | 5.7 | 8.0e-06 | 1.6e-05 | 9.9e-05 pass | 8.2 | 50.2 | 1.000 |
| trap | TM | 2210 | 1e-06 | 2.7e-04 | 8.0e-04 | 1.9e-06 | 5.0e-03 | 4.4e-03 | 5.8 | 5.3e-06 | 6.6e-06 | 8.2e-05 pass | 8.2 | 50.2 | 1.000 |
| trap | TE | 2210 | 1e-07 | 5.4e-05 | 8.6e-05 | 1.4e-07 | 7.0e-04 | 5.3e-04 | 5.7 | 1.1e-06 | 1.9e-06 | 2.4e-05 pass | 7.8 | 50.9 | 1.000 |
| trap | TM | 2210 | 1e-07 | 6.0e-05 | 6.9e-05 | 1.5e-07 | 6.7e-04 | 4.0e-04 | 5.8 | 1.3e-06 | 1.3e-06 | 3.8e-06 pass | 7.8 | 50.9 | 1.000 |
| trap | TE | 2210 | 1e-08 | 4.9e-06 | 6.7e-06 | 1.3e-08 | 8.8e-05 pass | 4.7e-05 pass | 5.7 | 2.8e-08 | 6.6e-08 | 3.8e-07 pass | 8.0 | 56.6 | 0.997 |
| trap | TM | 2210 | 1e-08 | 3.1e-06 | 5.5e-06 | 1.2e-08 | 5.2e-05 pass | 5.4e-05 pass | 5.8 | 4.1e-08 | 6.0e-08 | 3.2e-07 pass | 7.9 | 56.6 | 1.000 |
| blob3 | TE | 2359 | 1e-05 | 2.3e-03 | 2.4e-03 | 6.1e-06 | 4.5e-02 | 2.6e-02 | 5.3 | 1.7e-05 | 2.1e-05 | 9.4e-05 pass | 9.1 | 40.5 | 1.000 |
| blob3 | TM | 2359 | 1e-05 | 1.2e-03 | 1.2e-03 | 4.5e-06 | 1.2e-02 | 7.5e-03 | 5.4 | 3.6e-06 | 3.6e-06 | 7.8e-05 pass | 8.5 | 40.5 | 1.000 |
| blob3 | TE | 2359 | 1e-06 | 2.5e-04 | 2.5e-04 | 5.1e-07 | 4.2e-03 | 2.2e-03 | 5.3 | 1.7e-06 | 2.0e-06 | 9.7e-06 pass | 9.1 | 42.9 | 1.000 |
| blob3 | TM | 2359 | 1e-06 | 1.1e-04 | 1.1e-04 | 5.3e-07 | 1.6e-03 | 9.8e-04 | 5.4 | 5.0e-07 | 5.0e-07 | 1.3e-05 pass | 8.6 | 42.9 | 1.000 |
| blob3 | TE | 2359 | 1e-07 | 3.2e-05 | 3.2e-05 | 4.5e-08 | 3.5e-04 | 2.9e-04 | 5.3 | 2.3e-07 | 3.0e-07 | 1.2e-06 pass | 9.2 | 45.2 | 1.000 |
| blob3 | TM | 2359 | 1e-07 | 1.3e-05 | 1.3e-05 | 4.2e-08 | 1.6e-04 | 8.8e-05 pass | 5.4 | 5.1e-08 | 5.1e-08 | 4.0e-07 pass | 8.8 | 45.2 | 0.997 |
| blob3 | TE | 2359 | 1e-08 | 2.5e-06 | 2.5e-06 | 4.2e-09 | 3.8e-05 pass | 2.1e-05 pass | 5.3 | 2.1e-08 | 2.2e-08 | 2.4e-07 pass | 9.2 | 47.1 | 0.997 |
| blob3 | TM | 2359 | 1e-08 | 1.3e-06 | 1.3e-06 | 4.2e-09 | 1.2e-05 pass | 8.5e-06 pass | 5.4 | 5.0e-09 | 5.0e-09 | 7.9e-08 pass | 9.0 | 47.1 | 1.000 |
| airfoil:1 | TE | 2996 | 1e-05 | 7.2e-03 | 7.2e-03 | 3.7e-05 | - | 3.2e-02 | 4.2 | 2.8e-05 | 2.8e-05 | 4.5e-04 | 5.0 | 36.2 | 1.000 |
| airfoil:1 | TM | 2996 | 1e-05 | 1.0e-03 | 1.0e-03 | 3.0e-05 | - | 2.5e-03 | 4.2 | 9.6e-06 | 9.6e-06 | 2.2e-05 pass | 5.5 | 36.2 | 1.000 |
| airfoil:1 | TE | 2996 | 1e-06 | 3.8e-04 | 3.8e-04 | 3.8e-06 | - | 5.3e-03 | 4.2 | 2.5e-06 | 2.5e-06 | 5.0e-05 pass | 5.0 | 38.0 | 1.000 |
| airfoil:1 | TM | 2996 | 1e-06 | 7.5e-05 | 7.5e-05 | 2.1e-06 | - | 1.0e-04 | 4.2 | 1.5e-07 | 1.5e-07 | 1.1e-06 pass | 5.3 | 38.0 | 1.000 |
| airfoil:1 | TE | 2996 | 1e-07 | 3.0e-05 | 3.0e-05 | 1.2e-07 | - | 1.7e-04 | 4.2 | 3.7e-07 | 3.7e-07 | 2.5e-06 pass | 5.4 | 38.2 | 1.000 |
| airfoil:1 | TM | 2996 | 1e-07 | 2.7e-06 | 2.7e-06 | 2.1e-07 | - | 9.1e-06 pass | 4.2 | 1.6e-08 | 1.6e-08 | 1.6e-07 pass | 5.9 | 38.2 | 1.000 |
| airfoil:1 | TE | 2996 | 1e-08 | 1.5e-06 | 1.5e-06 | 8.6e-09 | 8.5e-06 pass | 8.4e-06 pass | 4.2 | 4.7e-08 | 4.7e-08 | 8.5e-07 pass | 5.7 | 42.8 | 1.000 |
| airfoil:1 | TM | 2996 | 1e-08 | 9.7e-08 | 9.7e-08 | 5.9e-09 | 9.9e-07 pass | 7.9e-07 pass | 4.2 | 4.3e-09 | 4.3e-09 | 2.1e-08 pass | 5.9 | 42.8 | 1.000 |
| kite:8 | TE | 5390 | 1e-06 | 5.3e-05 | 5.3e-05 | 9.0e-07 | 2.2e-03 | 1.1e-03 | 2.4 | 3.8e-07 | 3.8e-07 | 4.0e-06 pass | 5.5 | 28.1 | 1.000 |
| kite:8 | TM | 5390 | 1e-06 | 5.3e-05 | 5.3e-05 | 9.6e-07 | 1.2e-03 | 6.6e-04 | 2.4 | 3.2e-07 | 3.2e-07 | 3.2e-06 pass | 5.0 | 28.1 | 1.000 |
| kite:8 | TE | 5390 | 1e-07 | 4.6e-06 | 4.6e-06 | 8.4e-08 | 1.2e-04 | 9.0e-05 pass | 2.4 | 1.6e-07 | 1.6e-07 | 7.2e-07 pass | 5.6 | 29.5 | 1.000 |
| kite:8 | TM | 5390 | 1e-07 | 3.9e-06 | 3.9e-06 | 6.9e-08 | 9.1e-05 pass | 6.1e-05 pass | 2.4 | 3.4e-08 | 3.4e-08 | 2.9e-07 pass | 5.3 | 29.5 | 1.000 |
| blob:12 | TE | 8028 | 1e-06 | 3.3e-04 | 3.3e-04 | 6.0e-07 | 8.6e-03 | 4.6e-03 | 1.6 | 2.7e-06 | 3.0e-06 | 6.7e-05 pass | 4.2 | 25.9 | 1.000 |
| blob:12 | TM | 8028 | 1e-06 | 2.2e-04 | 2.2e-04 | 6.4e-07 | 4.5e-03 | 2.3e-03 | 1.6 | 2.3e-06 | 2.3e-06 | 2.2e-05 pass | 3.9 | 25.9 | 1.000 |
| airfoil:3 | TE | 8666 | 1e-06 | 1.5e-03 | 5.8e-03 | 5.1e-06 | 1.7e-02 | 2.0e-02 | 1.5 | 1.2e-05 | 3.9e-05 | 1.4e-04 | 3.1 | 16.3 | 1.000 |
| airfoil:3 | TM | 8666 | 1e-06 | 1.7e-04 | 1.7e-04 | 3.4e-06 | 2.7e-03 | 1.1e-03 | 1.5 | 7.9e-06 | 7.9e-06 | 1.6e-05 pass | 3.3 | 16.3 | 1.000 |
| airfoil:3 | TE | 8666 | 1e-07 | 4.6e-05 | 1.6e-04 | 1.4e-07 | 6.3e-04 | 4.4e-04 | 1.5 | 1.7e-06 | 3.7e-06 | 1.3e-05 pass | 3.3 | 17.2 | 0.971 |
| airfoil:3 | TM | 8666 | 1e-07 | 1.4e-05 | 1.4e-05 | 3.3e-07 | 6.9e-05 pass | 6.6e-05 pass | 1.5 | 1.6e-07 | 1.6e-07 | 6.9e-06 pass | 3.3 | 17.2 | 1.000 |
| airfoil:3 | TE | 8666 | 1e-08 | 6.5e-06 | 8.3e-06 | 3.0e-08 | 8.6e-05 pass | 3.2e-05 pass | 1.5 | 1.9e-07 | 2.8e-07 | 1.3e-06 pass | 3.1 | 20.3 | 1.000 |
| airfoil:3 | TM | 8666 | 1e-08 | 1.9e-06 | 1.9e-06 | 2.2e-08 | 1.2e-05 pass | 1.2e-05 pass | 1.5 | 1.4e-08 | 1.4e-08 | 1.4e-07 pass | 3.3 | 20.3 | 1.000 |

runs x polarizations 36 ; 128-row bound >= true dB in 36 ; bound/true median 8.5 range 1.4..21.5
64 stored rows: covered 30 of 30
after correction covered 36 of 36 ; true error reduced by median 121 range 22..493
false pass (bound <= 1e-4 but true > 1e-4): 0 0
per-angle coverage min/mean 0.9706744868035191 0.9988728022967412
angles within 60 dB: bound >= true (all angles) 36, after correction 36 of 36

Certified (bound <= 1e-4 dB), runs x polarizations:

| tol | true error <= 1e-4 (40 dB) | 64 stored rows | 128 new rows | 128 rows + skeleton | true error after correction <= 1e-4 |
|---|---|---|---|---|---|
| 1e-05 | 0 of 6 | 0 of 4 | 0 of 6 | 3 of 6 | 5 of 6 |
| 1e-06 | 3 of 12 | 0 of 10 | 0 of 12 | 11 of 12 | 12 of 12 |
| 1e-07 | 10 of 10 | 2 of 8 | 5 of 10 | 10 of 10 | 10 of 10 |
| 1e-08 | 8 of 8 | 8 of 8 | 8 of 8 | 8 of 8 | 8 of 8 |

* No false pass, and the 128-row bound covered the true error in every run (also over all angles with depth=60).
* The size matters: at 1e-6 airfoil grows from 3.8e-4 (n 2996) to 1.5e-3 dB (n 8666), and after correction the 8666 TE case is
  not certified (bound 1.4e-4) although its true error is 1.2e-5. Hence 1e-7, not 1e-6, for the corrected mode.
* 1e-8 with the stored rows needs fewer coefficients than 1e-7 with correction: airfoil:3 20.3 % of N^2 against 17.2 + 3.3 + 1.5 = 22.0 %.
  The looser operator saves 8 % operator memory (228.7 against 248.5 MiB) and 15 % inverse memory (138 against 162 MiB). The correction is therefore
  a repair for a failed bound rather than a better default at this size.
* The margin at 1e-8 is thin with the 64 stored rows: worst bounds 8.6e-5 (airfoil:3 TE) and 8.8e-5 (trap TE). Larger systems will need more rows.
* The 40 dB statement does not cover deep nulls: airfoil:3 TE at 1e-7 is 4.6e-5 within 40 dB but 1.6e-4 over all angles.
  `report(depth=60)` covers them and was valid in every run.

Streamed exact residual, airfoil:1 at 1e-7 (runs/a1.1e-7.*): predicted equals true complex error to about 5 digits (3.077e-5 dB TE). After
correction 8e-11 / 5e-10 dB remain. It costs N^2 coefficients, 30.4 and 20.7 CPU s for 9.0e6 coefficients (2.3 to 3.4 microseconds each).

## 6. Cost

Coefficients: rows 128/N (5.8 % at 2210, 1.5 % at 8666; 0.4 % at 32000 by the formula); stored rows 0; skeleton 5 to 9 % for n < 5400 and 3 to 4 % at 8000 to 8700.
Memory: exact rows 16*128*N bytes (17 MiB at 8666, not needed when stored rows are used), skeleton factors in the last column, x~ and y~ of one batch.

CPU seconds, both polarizations, measured under heavy shared load:

| run | n | adjoint rank | run cpu s (both pol., certificate included) | functionals | adjoint | retained residual | exact rows | skeleton | rows-only share of the rest | with skeleton | skeleton MiB per pol. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| airfoil:1.1e-5 | 2996 | 31/31 | 31 | 2.3 | 1.1 | 0.6 | 3.1 | 4.2 | 36 % | 58 % | 2.7 |
| airfoil:1.1e-6 | 2996 | 31/31 | 33 | 2.2 | 0.7 | 0.7 | 3.3 | 4.6 | 33 % | 54 % | 2.7 |
| airfoil:1.1e-7 | 2996 | 31/31 | 35 | 2.4 | 0.7 | 0.8 | 3.7 | 5.4 | 35 % | 60 % | 3.1 |
| airfoil:1.1e-8 | 2996 | 31/31 | 33 | 2.1 | 0.7 | 0.8 | 3.2 | 4.8 | 32 % | 55 % | 3.3 |
| airfoil:3.1e-6 | 8666 | 45/45 | 90 | 8.0 | 4.4 | 2.0 | 3.4 | 16.1 | 32 % | 61 % | 14.7 |
| airfoil:3.1e-7 | 8666 | 45/45 | 104 | 9.5 | 3.5 | 2.3 | 3.6 | 19.4 | 29 % | 59 % | 16.0 |
| airfoil:3.1e-8 | 8666 | 45/45 | 94 | 8.0 | 2.4 | 2.2 | 3.3 | 16.9 | 27 % | 54 % | 14.4 |
| blob3.1e-5 | 2359 | 201/201 | 21 | 1.9 | 1.6 | 0.4 | 1.7 | 3.7 | 49 % | 81 % | 3.2 |
| blob3.1e-6 | 2359 | 201/201 | 23 | 1.8 | 1.6 | 0.4 | 1.7 | 4.1 | 41 % | 71 % | 3.3 |
| blob3.1e-7 | 2359 | 201/201 | 21 | 1.8 | 1.5 | 0.4 | 1.5 | 3.2 | 41 % | 67 % | 3.3 |
| blob3.1e-8 | 2359 | 201/201 | 25 | 1.9 | 1.8 | 0.4 | 1.9 | 4.4 | 42 % | 73 % | 3.3 |
| blob:12.1e-6 | 8028 | 256/256 | 143 | 16.6 | 12.6 | 2.6 | 6.0 | 21.8 | 46 % | 72 % | 18.0 |
| kite:8.1e-6 | 5390 | 256/256 | 78 | 6.5 | 5.8 | 1.2 | 3.6 | 12.2 | 36 % | 61 % | 10.5 |
| kite:8.1e-7 | 5390 | 256/256 | 85 | 7.9 | 6.9 | 1.4 | 3.7 | 14.9 | 40 % | 69 % | 10.7 |
| trap.1e-5 | 2210 | 100/100 | 66 | 1.1 | 24.5 | 0.5 | 3.1 | 3.6 | 88 % | 99 % | 2.9 |
| trap.1e-6 | 2210 | 100/100 | 46 | 1.0 | 15.1 | 0.5 | 2.7 | 3.5 | 85 % | 100 % | 2.8 |
| trap.1e-7 | 2210 | 100/100 | 43 | 1.3 | 12.4 | 0.5 | 3.1 | 3.5 | 80 % | 96 % | 2.6 |
| trap.1e-8 | 2210 | 100/100 | 26 | 0.9 | 4.3 | 0.4 | 2.2 | 2.6 | 51 % | 68 % | 2.7 |

The check is cheap in coefficients, not free in CPU: on these sizes the rows-only check adds 27 to 49 % CPU to the relaxed run (51 to 88 % on trap,
whose adjoint refinement converges slowly at loose tolerance), and 54 to 100 % with the skeleton. "functionals" (rebuilding G in Python
plus a pivoted QR) is prototype overhead that a built-in version could largely share with the projection; that was not tested.

No quiet-machine timing exists. Load was 35 to 59 on 4 cores throughout. One locked run (airfoil:3, 1e-7, no certificate, 4 threads) took 637 s wall for 82 CPU s,
which shows the lock did not isolate it; the remaining locked runs were cancelled. Do not quote wall times from these JSONs.

## 7. Failure modes

1. Errors of the coefficient source (quadrature, attenuation cut) are invisible: exact rows must come from the strict oracle. Not tested, it follows from the construction.
2. One bad row or entry: seen in 1 to 8 % of the draws at 64 rows and 1.5 to 15 % at 128, roughly m/N. Only the streamed residual finds it. An error touching one whole list was
   covered in 90 % (64 rows) and 96 % (128 rows) of the draws at worst.
3. Unrefined coarse inverse: x~ and y~ are both wrong and the dual correction can diverge. The free term flags it.
4. Three standard errors from ~64 strata is a statistical statement, not a proof; heavy tails lower per-angle coverage to 0.96 at worst.
5. The incoherent level underestimates low-rank truncation errors by up to 4x because they are coherent along rows.
6. Reused stored rows must be drawn after the operator is built. Production draws a fresh validation sample; rows used to steer the compression would be biased.
   Stored rows are paired as neighbouring leaves with equal weight, which assumes balanced leaves (they differ by at most one row here).
7. sheet40 could not be certified end to end: the relaxed backend itself refused it at 1e-6 and 1e-7 (SheetCorrectionRejected, "Sheet correction failed its backward error checks").
   It is covered only by the dense experiments of section 4.
8. An early skeleton without row/column weights left 4.2e-4 of 6.9e-4 dB on trap TE at 1e-6 (embedded.trap.unweighted.log), because equations and densities
   of different units share one list. With the weights 3.5e-6 is left. The weights are essential.

## 8. Commands

PY=/tmp/scratch/venv/bin/python, run from T, OPENBLAS_NUM_THREADS=1.

    $PY capture.py CASE 2; $PY oracles.py; $PY basics.py sheet40 trap airfoil:1 blob3
    $PY gen.py airfoil:1,sheet40,trap,blob3;  python3 gsum.py;  $PY guard.py
    $PY design.py design.more.json 'trap.T?.hmat_1e-0?.npz' ...   (patterns in the log names);  $PY need.py
    $PY embedded.py airfoil:1,trap,blob3,sheet40;  $PY design.py design.cvmore.json '*.T?.cv2_1e-05.npz' '*.T?.cv2_1e-06.npz' '*.T?.cv1_1e-06.npz'
    $PY probing.py;  $PY test_certificate.py
    ./run.sh CASE TOL 1 g16 --param rows=128 --param skeleton=16 --param rounds=2
    $PY e2e.py;  python3 cost.py

design.airfoil1.json was made with an earlier version of design.py (100 draws, 32 to 256 rows, no bias column). Runs up to blob3 and kite:8 1e-7
used certificate.py before `existing_rows`/`operator_estimate` were split out; the arithmetic is the same.
runs/old holds the first skeleton version (one unweighted round, cost double counted) and is not used above.
