# Plan, committed before opening Codex's FINDINGS.md, any REPORT.md, result JSON or the evidence archive

Read so far from `codex/ghost-discretization-frontier-2026-11-30` (bbbccc0): HANDOFF_TO_CLAUDE.txt, PLAN.md,
REPRODUCE.md, and source code only of `localcorner/{experiment,transmission,run,run_gap}.py`,
`multipole/{fixtures.py, proxy/direct_moments.py, proxy/sweep.py (run list), local/shapes.py}`.
Production baseline: main 394f782. Everything here stays on `claude/stoic-johnson-3i6k4f`.

Common to both tests: 180 monostatic angles (0, 2, ..., 358 degrees), both polarizations, complex amplitude.
Error = max over angles |F - F_ref| / max |F_ref| per polarization. Targets 1e-3 and 1e-4.
Reference refinement spread = largest disagreement among the reference solves; a reference is admissible for a
target only if the spread is at most 0.2 x target. Outcomes: refused / correct (error + spread <= target) /
wrong (error - spread > target) / undecided.
Cost charged per attempt: wall time from interpreter start to written field, and process-tree peak resident
memory sampled from /proc over the whole tree (parent plus children summed), every retry and every refused
attempt included. Mesh/setup time reported separately where the code exposes it.

## Test 1: connected mixed-material body

Fixture `held` (metres; mine, not used before):
- conductor core, counter-clockwise: (-0.030,-0.012) (0.028,-0.016) (0.034,0.010) (-0.022,0.018)
- outer contour, counter-clockwise: (-0.042,-0.022) Oa Ob (0.044,-0.024) (0.046,0.016) (-0.030,0.028), where Oa
  and Ob lie 0.4 mm below the core's bottom edge at x = -0.002 and x = 0.026: the coating is 0.4 mm thick over
  28 mm of that 58 mm edge (partial close gap) and 4 to 10 mm elsewhere
- the coating is cut by the line x = -0.012 into medium 1 (left, eps 2.8-0.2j, mu 1) and medium 2 (right,
  containing the close gap, eps 4.5-0.3j, mu 1.3-0.15j): four junctions, two where air and both media meet,
  two where both media meet the conductor
Frequencies: 3.0 GHz; control f* = the lowest interior Dirichlet mode of the outer contour at the air wavenumber,
located with my Nyström single-layer matrix (smallest singular value) before any field is computed; and
f*(1 + 1e-3).

Reference: shipping solver at fixed third order on meshes the Automatic search never builds: corner-graded
(lambda/5, 8 layers) and (lambda/8, 12 layers), and uniform 160 points per wavelength. Single code: neither my
Nyström solver nor (from its source) Codex's corner-compressed solver accepts two media, a conductor core and
a junction. Stated as a limitation, not hidden.

Runs:
- current certified GHOST: shipping Automatic at the Standard policy and with the six limits at 1e-3 and 1e-4,
  20 points per wavelength, at all three frequencies;
- Codex's unmodified readers on the literal `held.geo`: expected to refuse (recorded verbatim);
- one-dimension refinement, grid fixed now: shipping solver, fixed third order, element size h in
  {lambda/5, lambda/8}, corner layers in {0, 4, 8, 12}, close-gap faces refined by {1, 2, 4} on both faces or on
  the outer face only (at h = lambda/5, 8 layers). For every pair that differs in exactly one dimension:
  change between the two fields and true error of the finer. "Disguised" = change <= target and error > target.
- Codex's own unmodified cases that their code does run, against my independent Nyström reference: `twin`
  (two conductors 0.4 mm apart) and `square` at its interior mode, every configuration in their `run.py` and
  `run_gap.py` lists for those cases. Same one-dimension pair analysis on their fields.

A prospective controller is started only if (a) a second code exists for `held`, or (b) the single-code
reference spread is at most 2e-5 and the method under test has no wrong publication on `held` and both controls.

## Test 2: separated polygons through per-body maps

Conductors, 5 GHz (and the cluster also at 10 GHz). Shapes (metres, counter-clockwise, before placement):
Q (0,0) (0.030,0.004) (0.026,0.022) (-0.004,0.016);  T (0,0) (0.034,-0.006) (0.012,0.024);
P (0,0) (0.022,-0.004) (0.032,0.012) (0.014,0.028) (-0.006,0.014);  B rectangle 0.050 x 0.008.
Cases:
- `rep3`: Q at offsets (0,0), (0.060,0.010), (0.020,0.055) (identical copies)
- `uniq3`: Q, T, P at the same offsets
- `mix5`: Q, Q, T, P, Q at those offsets plus (0.085,0.060), (-0.045,0.040)
- `near`: B rotated +25 degrees at the origin and B rotated -35 degrees, centres 2r x 1.02 apart along 10
  degrees (r = half diagonal): enclosing disks separated by 2% of their diameter
- `overlap`: B and B both rotated 15 degrees, second centre at (0.006, 0.020): bodies 12 mm apart, enclosing
  disks overlapping. Expected: refusal. Then charged with explicit grouping (the pair as one monolithic group).
- `cluster7`: seven non-repeating polygons from numpy seed 20261130 (4 to 6 vertices at sorted random angles,
  radii 8 to 14 mm) on a jittered 45 mm grid, at 5 and 10 GHz

Methods:
- Codex's `multipole/proxy/direct_moments.py`, unmodified, on my literal .geo files; ladder (L, sub) =
  (8,12), (12,24), (16,48);
- my fresh implementation: per-body maps from my Nyström solver (regular-wave incidence scaled by |H_n(kr)|,
  outgoing coefficients from boundary moments), Graf translations, dense coupled solve; ladder
  (L, order, depth) = (8,6,6), (12,8,8), (16,8,12);
- acceptance rule for both ladders, fixed now: publish level i if its change from level i-1 is at most
  target/2 in both polarizations; otherwise retry at the next level; refuse after the last. All levels run are
  charged. Reported per case: distinct local maps, local assembly time, number of translations, coupled solve
  time, retries.
- comparators: my monolithic Nyström at (8,12) and (12,16) (reference and its spread), and shipping Automatic
  with the six limits on the same literal input (current certified GHOST).

## Decision rules

A compact internal implementation is warranted for a test only if on my fixtures the method has zero wrong
publications at 1e-3, qualifies (publishes correctly) on at least two thirds of the non-refusal-by-design cases,
and its complete charged cost is below certified GHOST's on those cases. The counterexample that most changes
the decision is reported whichever way it points.

Host: Linux container, 4 cores, about 15 GiB. Windows and a physical 32 GB desktop untested.
