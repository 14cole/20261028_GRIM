# Plan: can Compressed evaluate fewer panel interactions while building its matrix?

Written and committed before opening Codex's report, raw results or archive on
`codex/ghost-general-geometry-speed-2026-11-30` (33e30a5). I have read only the handoff message and shipping's own
source on main 394f782 (`ghost_backend/compressed/hmatrix.py`, `regional_coefficients.py`). Two exploratory runs of
unmodified shipping Compressed on my earlier `held` body (2,362 and 13,853 unknowns) were made to see where the
coefficients go; no candidate code existed when this was written.

## What shipping does (from source and the two probe runs)

- Near blocks: every coefficient exact.
- 64 or one-per-leaf exact full rows, kept for validation and for the residual gate.
- Far interaction lists (one row cluster against its same-level partners): batched cross approximation at 1e-12
  that evaluates whole rows and whole columns of the list. At 13,853 unknowns: 44.7 M coefficients evaluated, of
  which 33.6 M (75%) were for far lists, 9.3 M near, 1.8 M sample rows; 2.3 coefficients evaluated per retained
  far coefficient; assembly 66 of 88 s.

## Candidate (mine): nested skeleton construction

Bottom-up over shipping's own cluster tree. Each cluster gets a row skeleton and a column skeleton chosen from its
children's skeletons (all of its unknowns at a leaf) by pivoted QR against a small set of representative far
unknowns. A far list is then stored as U (expanded nested row basis) times the skeleton-by-skeleton coefficients
times the partners' column bases. Only skeleton-sized blocks are evaluated above the leaves. Near blocks, sample
rows, the stored block format, the 1e-12 tolerance, the 1e-11 sampled-row gate, the inverse, the solve and the
residual gate are shipping's, unchanged. The candidate replaces one function (`hmatrix._assemble`'s far part) by
monkeypatch from the research directory; main is not edited.

Representative far unknowns are chosen by geometry and by the partners' skeletons, never by reading fields.
Verification, enrichment (growing a skeleton when a check fails) and fallback (shipping's own cross approximation
for a list that fails) are part of the candidate and are charged to it.

## Fixtures (chosen now)

- `mixed` (new): asymmetric conductor with a two-material lossy coating on part of its boundary (two junctions on
  the conductor, one material seam), a bare conductor stretch, a reentrant notch, and a detached dielectric bar of
  a third material 0.5 mm from the coating. No symmetry. Frequency chosen so that shipping at Standard density has
  roughly 6,000 and roughly 14,000 unknowns (two sizes).
- `plain` (control): one convex conductor polygon with unequal sides, same two sizes.
- Codex's archived coated-body failure, opened only after this plan is committed. Geometry and frequency as archived.

## Measurements

1. Coefficients actually evaluated (entries returned by the coefficient oracle), split into near, sample rows,
   far construction, verification, enrichment, fallback. Also panel-pair integrations, counted at the integration
   routine, because scattered skeleton unknowns share fewer panel pairs than contiguous ranges.
2. Fresh-process end-to-end wall time and peak resident memory, 4 threads, 180 angles, both polarizations,
   shipping and candidate alternating, 3 repeats each, median reported with range. Fixed-mesh Compressed and the
   Automatic (certified, Standard target) entry point with Compressed requested; if Automatic does not reach the
   compressed operator on a fixture I will say so.
3. Operator error, exhaustive: every far list compared with exact coefficients (all rows, all columns), for
   shipping and candidate. A list is bad if its worst row-sum error exceeds 1e-11 of the operator norm (shipping's
   release limit). A miss is a bad list in an operator that shipping's sampled-row gate accepted.
4. Fields at all 180 angles, complex: candidate against shipping on the same mesh, and both against an
   independently refined reference (shipping dense third order on my geometry-rule mesh, cross-checked by my
   Nystrom `multi.py`; reference spread must be at most 0.2 of the target).
5. Detection: fault injection. Remove representative far unknowns / truncate skeletons for one list at a time and
   record whether shipping's sampled-row gate and residual gate catch it, as a function of the injected error size
   and of which rows carry the error.

## Criteria (fixed now)

- Same answer: candidate vs shipping field difference at most 1e-8 on the same mesh; candidate error against the
  reference no larger than shipping's by more than 1e-6.
- No miss in item 3 on any fixture. One miss closes the route unless a cheap detector catches it.
- Cheap detection means at most 5% of shipping's assembly coefficients on top of what shipping already evaluates.
- Worth pursuing: complete-job wall time at least 20% lower on `mixed` at the larger size, no more than 5% slower
  on `plain`, peak memory not more than 10% higher, with all gates passing. Because the candidate is Python
  around shipping's native integrator, I will also report a projection from panel-pair counts; a projection alone
  does not meet the criterion, it only says whether a native implementation is worth costing.
- Negative result: if far construction is cut by 3x or more in coefficients and the complete job still improves
  by less than 20%, the route is closed on Amdahl grounds and I will say which stage now dominates.

## Limits known in advance

Linux, 4 cores, 15 GiB; Windows and a 32 GB desktop untested. Timing on a shared 4-core host. Linear elements
unless Automatic selects otherwise. No symmetry, repeated parts or stored solves are used.
