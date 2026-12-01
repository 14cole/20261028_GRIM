# A real coordinate-conditioning defect behind the 5-PPW quadrature refusal

**Keep the 1e−9 quadrature tolerance. Repair the arithmetic on nearly collinear panel pairs.** On main `394f782`, Claude's exact 3 GHz, 5-PPW, 8-layer, fixed-P3 job refused on the same pair, at the same reported estimate, after 94.9 s and 2,229 MiB. A source-only candidate completed the same job in 11.5 s and 412 MiB, with the existing linear-system quality gate satisfied. Applying the supplied patch to a clean source copy reproduced the instrumented trial’s complex fields bit for bit. The times are single, pinned-core observations on a shared Linux machine. The practical difference is the original refusal followed by a valid solution with the repaired integrator. [Unapplied patch](compensated-frame.patch) · [Field comparisons](summary.json)

## Which guard tripped?

The shipping thin-gap path integrates the singular part of two Green-function layer potentials analytically along the longer segment. An adaptive outer Gauss rule bisects the shorter segment. Each accepted subinterval must satisfy the shipping parent/child change test for both channels. The tolerances for this P3 job were 1e−9 and a depth cap of 24; the floating-point scale floor was 2.220446e−16. This is a local integration quality check. Mesh-convergence targets for the radiated field have a different meaning.

The rejected panels are 50.163 and 102.046 micrometres long. A third small panel occupies the **0.860264 µm** gap between their closest endpoints. These two disjoint segments lie along nominally the same straight boundary. Their perpendicular offsets from the longer panel’s line are only 3.87e−18 and 1.65e−18 metres. This differs geometrically from integrating opposite faces of the 0.4 mm coating gap.

In the first failing depth-24 subinterval, S changed by 7.80e−31 and passed. The nearly zero normal-derivative (K) block changed by 2.2273e−25, against an allowed 2.2204e−25. Its child norms summed to 5.12e−25. Shipping reconstructed a world point from coordinates of order 0.02 m and then subtracted the inner origin to recover the perpendicular distance. The lost precision corrupts that tiny distance as the outer quadrature nodes move. Subdividing further repeatedly samples this noise. At the limit, **95,850 of 364,960 active intervals** still failed, with a maximum ratio of 4.64e−9. Tolerating only the first reported overshoot, or increasing the recursion cap, would address the symptom. The quadrature guard acted as designed given the supplied estimate.

## Why a converging patch alone was insufficient

A separately written 512 × 512 Gauss integration evaluates the *unsplit* physical Hankel kernel. It computes the affine normal-dot coefficients from the exact input floats with 80-decimal-digit scalar arithmetic before evaluating the kernel at quadrature nodes. The K block's Frobenius norm is 1.01008e−18. Increasing independent quadrature from 256 to 512 changes it by 1.79e−30. The test compares all 16 coefficients of each S and K monomial block.

| Computation on the exact rejected pair | S discrepancy | K discrepancy |
|---|---:|---:|
| Compute x relative to the inner origin in ordinary double | 7.08e−23 | 1.12e−22 |
| Interpolate panel foot and height using ordinary double | 7.00e−23 | 9.30e−22 |
| Compensated panel frame | 6.99e−23 | **1.31e−28** |

Both ordinary-double changes ended the false recursion. Neither reached the physical K accuracy implied by the floor at 1e−9 (2.22e−25). Using a full integral from a separate code caught this error. The compensated result has discrepancies 1.24e−14 and 5.90e−13, normalized by the physical block norm or the floor. It passes the original adaptive test at depth **two**.

The candidate prepares an inner-panel coordinate system once per cancellation-prone pair. It computes projections of the outer origin, edge vector and supplied kernel normal using Python's standard-library Decimal at 70 digits, then evaluates each Gauss node by interpolating the accurate foot and height in double precision. All integrals, tolerances and depth limits otherwise follow main. Other pairs use the existing arithmetic. The selection threshold chooses the numerical representation only. There is no new compiled-library dependency. [Independent reference](reference.py) · [Bounded regression](regression.py)

## Fields, controls and remaining scope

The repaired 5-PPW mesh has 511 panels and 2,374 unknowns, with maximum discrete residual 5.95e−13. Relative to Claude’s independently formulated top Nyström solve its maximum complex field differences over 180 angles are **8.60e−8 TE / 1.05e−6 TM**. The differences relative to shipping’s 8-PPW reference are **7.39e−8 / 1.01e−6**. On the 8-PPW, 12-layer mesh, the candidate and this host’s shipping baseline give bit-identical TE/TM fields, 621 panels and 2,953 unknowns.

Twelve ordinary parallel, inclined and staggered pair/channel combinations gave bit-identical blocks to unmodified shipping, with worst independently checked discrepancy below 3e−14. Five additional near-collinear variants exercise rotations, translations, panel order, polynomial degree, real/lossy wavenumbers and both kernel-normal choices. The native and pure-Python fallback routes each stay below 6e−13 for the normalized discrepancies against independent quadrature. A bounded regression on unmodified main fails even without running the long whole-job refusal.

**A genuinely unresolved legal pair still refuses.** A horizontal 1 mm source panel faces an overlapping 0.835912 mm outer panel. Its interior crosses the source endpoint. Stock and candidate both return at a 0.411 µm spacing. Both refuse at depth 24 for spacings of 4.11e−12, 4.11e−14 and 4.11e−15 m, with the same selected ratios. At the latter two spacings the failed subinterval's K₀₀ is wrong by 3.10% and 6.23%, respectively, against an independent closed-form electrostatic integral. This control uses k=1e−6 m⁻¹, so kL=1e−9 and the Helmholtz correction cannot explain those percent discrepancies. These extreme gaps test the refusal path, not physical manufacturing tolerances. [Control and independent primitive](hard_control.py)

Recommend the narrow repair for separate review. The issue can be triggered by the submitted, valid, heavily subdivided geometry. These measurements establish neither a universal field-accuracy claim nor a general speed gain on ordinary meshes. A distribution candidate should review the arithmetic-switch selection, batch-parallel behavior, and Windows. This study used Linux, one pinned CPU with matching release NumPy/SciPy, two polarizations and 180 monostatic angles. A physical 32 GB desktop and Windows are untested.

## Reproduce

Use GRIM_ROOT for a checkout of main at 394f782. Set SURVEY to Claude's `audits/claude-2026-11-30/survey-rebuttal` at 8a05f68 with the older audit directory layout kept intact. Use release dependencies and mpmath for the independent reference tools. Select a CPU available on the host; the original jobs used CPU 1. The repository main tree is never edited by these scripts.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python score.py
python regression.py
python regression.py --python-kernels
# Expected quick refusal on main:
python regression.py --method stock
# Rebuild the exact witness and recompute full jobs in a separate output directory:
mkdir -p rerun
taskset -c 1 python job.py stock 5 8 rerun/stock-5-8
python reference.py rerun/stock-5-8-pair.npz rerun/ref-pair
python blocks.py rerun/stock-5-8-pair.npz --out rerun/blocks
taskset -c 1 python job.py compensated 5 8 rerun/candidate-5-8
taskset -c 1 python job.py stock 8 12 rerun/stock-8-12
taskset -c 1 python job.py compensated 8 12 rerun/candidate-8-12
python hard_control.py
```

`compensated-frame.patch` can also be applied inside a disposable copy of main with `git -c core.whitespace=cr-at-eol apply /path/to/compensated-frame.patch`. There run the `--method stock` regression and `job.py stock ...` using GRIM_ROOT pointing at the patched copy. The shipped source file uses CRLF. The two original reference NPZs included under results are copied byte-for-byte from Claude's results/b directory under the names `original-ref_held_3_g8.npz` and `original-top_held_3.npz`.
