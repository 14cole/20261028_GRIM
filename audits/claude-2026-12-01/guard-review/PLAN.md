# Plan: review of Codex's thin-gap quadrature repair (compensated-frame.patch)

Written before opening Codex's reviews, results or archive on `codex/ghost-transmission-placement-review-2026-12-01`
(0348727). I have read the handoff text, the patch itself and shipping's `twod/assembly/thin_gap.py` on main 394f782.

## What the patch claims to fix (my reading of the code)

`thin_gap_moments` computes the foot coordinate t and height h of each outer point from global coordinates. For
almost-collinear disjoint panels the cross product for h cancels, the noise exceeds rtol = 1e-9, and the outer
bisection hits depth 24 and raises. The patch recomputes the local frame in 70-digit decimal arithmetic for pairs whose
relative endpoint height is below 32 eps / rtol (about 7e-6) and leaves every other pair untouched. Translation
multiplies the cancellation by |coordinate| / length, which the cutoff does not see: that is the obvious thing to attack.

## Reference (mine, independent of shipping's algorithm)

For each pair: the local frame is computed exactly from the float inputs with Python fractions; the double integral
of xi^n eta^m G and xi^n eta^m (G'(r)/r) n.(x - y) is done in that frame by composite Gauss-Legendre with dyadic
refinement toward the closest points on both panels, G = (j/4) H0^(2)(kr). The reference is accepted only if two
refinement levels (orders 12 and 16, one more dyadic level) agree to 1e-11 of the block norm. Sign and index
conventions are calibrated once on three benign pairs, where the reference must match unpatched shipping to 1e-9.

## Variants under test

stock (main 394f782) | selective (Codex's patch, unmodified) | all-pair (the same local frame applied to every pair;
my own one-line variant of the patch, used as a control).

## Fixtures (pair level; called through `thin_gap_moments` directly, all qualifying under shipping's `qualifies`)

Base shapes: inner panel length L; outer length in {0.3, 0.7, 1.0} L; (a) disjoint end-to-end with along-line gap
g/L in {1e-2, 1e-3, 1e-4}; (b) overlapping parallel faces with foot offset 0.2 L.
Relative height h/L: 0, 1e-12, 1e-9, 1e-7, 3e-6, 6e-6, 8e-6, 1e-5, 1e-4, 1e-3, 1e-2, 4e-2; for (a) also a tilt of the
outer panel by {0, 1e-7, 1e-5, 1e-3} rad.
Rigid motions: translation |T|/L in {0, 1, 1e2, 1e4, 1e6} along a generic direction; rotation {0, 17, 45, 89.9} deg.
Scale: L in {1e-4, 1e-2, 1, 1e2} m with kL in {0.3, 3, 30}. Wavenumber real and lossy (k (1 - 0.1j)).
Both derivative conventions; degrees 1 and 3; native kernels and the NumPy fallback; rtol 1e-9 (shipping's).
A seeded random subset (at least 3,000 pairs) of the full product is used, plus the complete translation ladder for
every base shape at h/L in {0, 1e-7, 8e-6, 1e-5, 1e-4}.
Mixed batches: every pair is run alone and inside a shuffled batch with the others.
Should-still-refuse: gap and height at or below 1e-14 L, and panels overlapping within roundoff.
Codex's translated counterexample and archived witness are added after this plan is committed.

## Scoring

Per pair and per block (S, K): relative error = Frobenius norm of the difference over the reference block's norm; and
the worst single moment relative to that moment's own magnitude where it exceeds 1e-6 of the block norm.
Outcome: correct (block error <= 1e-8, ten times rtol) | refused (FloatingPointError) | wrong (returned, error > 1e-8)
| no-reference (my reference did not converge; excluded and counted).
K blocks whose reference norm is below shipping's own floor (eps max(1, L_inner L_outer)) are scored against the S
scale instead and listed separately, since the code cannot resolve them by design.

## Pass / fail rules for the patch

- Zero wrong outcomes that stock does not already have. Any new wrong outcome: reject.
- No refusal on a pair with a converged reference outside the should-still-refuse family. Remaining refusals: revise.
- Unselected pairs bit-identical to stock; batch result identical to single-pair result (<= 1e-13) for every variant.
- Invariance: the same pair translated/rotated must agree with its untranslated self to 1e-8 or refuse.
- Whole job: my `held` body, 3 GHz, third order, 5 panels per wavelength and 8 layers (refused on main) must run and
  agree with my independent Nystrom field (multi.py (10,14)) and with the 8-panel mesh at every angle to 1e-6; the
  8-panel control must be unchanged to 1e-10.
- Cost: fresh-process complete jobs, stock vs patched alternating, 3 repeats: `mixed` 24 GHz Compressed, Codex's finely
  faceted two-shell body, `held` Automatic. Accept if the patched median is within 2% or inside stock's range, and
  fields are identical (bitwise where no pair is selected).

Decision vocabulary: accept | revise (say what) | drop.  Linux, 4 cores, 15 GiB; Windows and a 32 GB desktop untested.
