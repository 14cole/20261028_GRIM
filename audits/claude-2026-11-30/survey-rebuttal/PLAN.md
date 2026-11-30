# Plan: review of Codex's methods-survey review, and a probe-free transmission test

Written before opening `REVIEW.md`, any `REPORT.md`, result JSON or `EVIDENCE.zip` on
`codex/ghost-methods-survey-review-2026-11-30` (cb6d6dd). I have seen only the handoff message and the file list.
From Codex's tree I will read fixture *source* (geometry definitions) where a reproduction needs their exact body.

## Common rules

- Field: stored complex monostatic amplitude, TE and TM, 180 angles (0..358 deg, step 2).
- Error: max over angles |F - F_ref| / max|F_ref|, per polarization. Targets 1e-3 and 1e-4.
- Outcome: refused / correct (error + reference spread <= target) / wrong (error - spread > target) / undecided.
- A reference is admissible for a target if its spread is <= 0.2 x target. Where two method families are available
  (my Nystrom, shipping Galerkin at fixed third order on my own graded mesh) the spread is the cross-family difference.
- Cost: wall time from interpreter start and process-tree peak RSS (tree.py), every retry and refusal charged.
- Main under test: 394f782. Linux container, 4 cores, 15 GiB; one heavy job at a time.

## Part A: three reproductions

A1 Cross-method agreement as a certificate. Body: Codex's offset rectangles, gap 0.20 mm, 4.15 GHz (geometry from their
fixture source). Reference: Nystrom (12,16) and shipping third order with both gap faces refined at least 16x; the two
must agree to 2e-5 or I report the reference as inadequate. Candidates: my Nystrom (6,6); shipping fixed third order at
68 points per wavelength; shipping Standard at 95. "Confirmed" means a pair of candidates differs by <= 5e-4 in TE while
both TE errors exceed 1e-3. I also report the same pair in TM, and the pair change of each method alone.

A2 Probe-based TE repair. 0.60 m square at the (40,40) Dirichlet mode, f = c sqrt(3200)/1.2 GHz, and a control detuned by
+1e-3. Candidates: my `Bodies.solve("TE", "chief")` with its default interior points at (8,8) and (10,10).
Reference: the same equations with 200 seeded random interior points at (10,10) and (12,12), and shipping fixed third
order; cross-family agreement required to 2e-4 at this size. "Confirmed" means default-point TE error > 1e-2 at the exact
mode while the pair change is <= 1e-2 and the reported extinction is < 1e-10; and error < 1e-3 at the detuned control.
I check analytically which default points are nodal. For their U body I count default points outside the conductor
with my own point-in-polygon test.

A3 Close quadrature against breakpoints. My twin (0.30 mm) at 15 GHz and the same with 0.060 mm.
Reference: shipping third order with faces refined 16x and 32x plus Nystrom (12,16) with projected breakpoints.
Candidates at Nystrom (8,10): near-quadrature 32 and 64; plus two ungraded breakpoints at the projections of the
neighbour's tips; plus the same with local grading. "Confirmed" means doubling the quadrature moves TE by < 1e-8 while
the projected breakpoints cut the TE error by at least 10x.

## Part B: probe-free transmission with a geometry-only placement rule

### Method under test (mine, new): multi-region direct Nystrom, `multi.py`

Unknowns on every material interface: u and psi = (1/beta) du/dn, beta = mu (TM) or eps (TE), both continuous.
Conductor panels carry one unknown (psi for TM, u for TE). For each region r and each panel on its boundary the
Green identity of that region is collocated at the panel's Gauss nodes:
  1/2 u(x) - sum_p s_p ( D_r[u_p](x) - beta_r S_r[psi_p](x) ) = u_inc(x) [r = air],   s_p = +1 if the panel normal points into r.
No interior or exterior probe points, no hypersingular operator. Layer quadrature is Codex's `layers` (stated; my
earlier studies used it too). Known in advance: this system is singular at interior Dirichlet modes of the whole outer
contour at the air wavenumber. Guard, geometry only: sigma_min of (1/2 - D_0) on the outer contour; refuse if < 0.01.

### Geometry-only placement rule (fixed here)

1. Panels no longer than half the shortest wavelength of the two adjacent media.
2. Dyadic grading of depth d toward every vertex and junction (d is the ladder parameter).
3. Projection: for every vertex V and every straight edge E not containing V, if the foot P of V on E lies inside E and
   |VP| < half the local panel length, P becomes a breakpoint with dyadic grading toward P of
   ceil(log2(panel length / |VP|)) + 2 levels.
4. Facing: any panel whose distance g to a non-adjacent edge is < its length / 2 is bisected until length <= 2 g
   (at most 12 bisections).
No constant is tuned after seeing fields. Ladder (order, depth) = (6,6), (8,10), (10,14); publish level i when the
change from level i-1 is <= target/2 in both polarizations; refuse after the last level.

### Fixtures (all new)

- `oblique`: conductor quadrilateral in one lossy magnetic coating (3.2-0.25j, 1.2-0.1j). The coating's outer boundary
  has a reentrant tip 0.25 mm from the middle of a core face, and next to it an outer face inclined 4 degrees to the core
  face (gap 0.25 to about 1.5 mm), so the close region is oblique and only part of the core face is covered.
  3.0 GHz; f* of its outer contour; f*(1+1e-3) (guard must refuse); f*(1+0.03) (guard must pass, field must be right).
- `tri`: three dielectric sectors (2.5-0.1j; 4.0-0.3j; 6.0-0.5j with mu 1.2-0.1j) meeting at an interior point and at
  three points on the outer boundary; no conductor. 3.0 GHz.
- `held` from the frontier review (two-medium coated conductor, 0.4 mm gap, four junctions) at 3.0 GHz as a validation
  of `multi.py` against the existing reference (spread 1.3e-6).

### Controls on `tri` (thresholds fixed here)

- Seam deletion: materials 1 and 2 set equal; solution with the seam present vs the two-material body with the seam
  removed: difference <= 1e-5 at the reference level, in my solver and in shipping third order.
- Orientation / label reversal: every chain reversed with its side labels swapped: difference <= 1e-9 (my solver),
  <= 1e-9 (shipping).
- No contrast: all three materials set to air: max |F| <= 1e-7 x the real-contrast peak.
- Codex's `junction/witness.py` run unmodified if it runs on main 394f782; its raw numbers reported beside mine.

### Reference at real contrast

`multi.py` at (12,16) with the placement rule, and shipping fixed third order on my graded meshes (lambda/8, 12 layers;
lambda/5, 8 layers). The cross-family difference is the stated uncertainty.

### Comparators and what I will report

Shipping Automatic at Standard, 1e-3 and 1e-4 limits; `multi.py` ladder; Codex's probe-free code on my literal inputs if
its reader accepts them (refusals verbatim). For every run: outcome, error, change, wall, tree peak RSS, unknowns.
I will state the first counterexample found (in order of running), the regime, if any, where time or RAM improves over
shipping at equal outcome, and whether any production change is warranted. Decision rule for "warranted": zero wrong
publications across all fixtures and controls at 1e-3, and lower charged cost than shipping on at least one fixture
where shipping also publishes, or a publication where shipping refuses.
