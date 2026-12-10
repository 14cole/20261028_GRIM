# PLAN — independent review of fixed-order Dense bistatic (PR #42)

Written 2026-12-10 before any solver run for this review and before opening PR #42's
description, benchmark figures, tests or Codex's report.

Product under test: main 2bba25b (product commit 195695e). Baseline: 47e4a8e.
Host: Linux x86-64, 4 cores, ~15 GiB, Python 3.13, NumPy 2.4, SciPy 1.17. No Windows/macOS.

## What I had read when writing this
- The request text (including its statement that on Codex's airfoil coarsening gave most of
  the speedup and higher order improved accuracy on the same panels).
- The product diff 47e4a8e..195695e under tools/GHOST/ghost_backend (10 files), the GUI
  worker `_SolveWorker`, `runs/controls.py`, the geometry cheat sheet, one material example.
- My own analytic cylinder series from audits/claude-2026-11-26 (monostatic; I extend it to
  bistatic here: P(phi_i,phi_s) = e^{jk(k_i+k_s).r0} * sum_n (-1)^n r_n e^{jn(phi_s-phi_i)},
  stored amplitude B = -4j P, per GHOST's documented exp(+jwt), exp(+jk.r) incident, H^(2)).
- NOT read: PR #42 body/comments/figures, Codex evidence, the PR's tests.

## Angles (all fixtures unless stated)
Incident (7):  200, 15, 90, 310.5, 45, 123, 271
Receivers (17, out of order): 310.5, 0, 180, 15, 97.25, 271, 45, 222, 135, 359, 60, 200,
123, 90, 30.5, 250, 5
All 7 incident angles also appear as receivers (diagonal + reciprocity pairs).

## Metric
For each frequency and polarization, signed complex stored amplitude F on the full 7x17 grid:
  E_peak = max|F - F_ref| / max|F_ref|      (primary)
  E_rms  = ||F - F_ref||_2 / ||F_ref||_2
Negative controls, to prove the metric sees mapping errors: score F against the reference
with (a) incident/receiver roles swapped on the 7 shared angles, (b) receivers sorted,
(c) complex conjugate. Each must give E_peak >= 10x the accepted value, otherwise the
fixture cannot detect that error and I say so.
Reference-free check: reciprocity F(a,b) = F(b,a) on the 21 shared-angle pairs.

## Fixtures (mine; metres)
F1 analytic, off-centre coated PEC circular cylinder: core a = 0.030, outer b = 0.040,
   centre (0.013, -0.021), coating eps = 3.0 - 0.2j, mu = 1 (TYPE 3 outer + TYPE 4 inner),
   360 chords per circle at equal-area radii. 3 and 5 GHz.
F1b analytic, off-centre homogeneous dielectric cylinder (TYPE 3), b = 0.040, same centre,
   eps = 2.5 - 0.1j. 3 and 5 GHz.
   Reference uncertainty u_geo: the series evaluated at inscribed and circumscribed radii of
   the polygon; u_geo = max peak-relative spread. The off-centre placement removes origin
   symmetry so the phase convention in both angles is tested.
F2 asymmetric coated fin (no symmetry, corners, non-uniform coating):
   PEC quad (-0.060,-0.012) (0.050,-0.020) (0.070,0.004) (-0.020,0.028), TYPE 4 inner;
   coating outer quad (-0.070,-0.020) (0.055,-0.030) (0.082,0.004) (-0.022,0.040), TYPE 3;
   eps = 2.6 - 0.13j. 6, 8 and 10 GHz.
   Reference: P1 Dense from the BASELINE tree 47e4a8e (code that predates the change) at 80
   and 160 panels per wavelength; u_ref = E_peak(160 vs 80). If u_ref > 1e-3 I refine once
   more (320) or report the larger uncertainty; the bar below scales with it.
   Second, independent reference on the diagonal: released certified monostatic
   ("Find converged mesh automatically") at the 7 incident angles.

## Question 1 — off-backscatter fields. Acceptance
A1. F1, F1b: P1, P2, P3 at one panel per chord (density override per primitive = 1),
    both pols, both freqs: E_peak <= max(2e-3, 3*u_geo).
A2. F2: P2 and P3 at 20 panels per wavelength, all three freqs, both pols:
    E_peak <= max(3e-3, 3*u_ref) against the baseline P1 reference on the full grid.
A3. F2 diagonal vs certified monostatic: E_peak <= 3e-3.
A4. Reciprocity residual <= 2x the E_peak accepted for that run.
A5. Every exported row's (incident, receiver) label matches the requested pair in the
    requested order; negative controls behave as stated.
A6. Released P1 bistatic == baseline P1 bistatic on F2 at 20 ppw to <= 1e-10 relative
    (the change must not move existing P1 results).
Any sign, conjugation, angle-mapping or > 3e-2 silent error => FIX URGENTLY.
A1-A6 miss by a smaller margin with no mislabelling => REVISE, with numbers.

## Question 2 — does the requested order survive real use
Route: `two_d_request(...)` -> `_SolveWorker` (the GUI's own worker, run without a window),
plus an offscreen Qt `SolverTab` to read what the widgets actually submit if it constructs
headless; if it does not, I report the GUI widgets as not exercised.
B1. P2 and P3, F2, multi-frequency (6, 8, 10 GHz) with automatic frequency workers:
    metadata polynomial degree == requested for every frequency; reported unknown count ==
    count implied by panels x order (verified against the actual factorised matrix
    dimension by instrumenting the dense factor call); fields equal the single-frequency
    runs to <= 1e-9 relative.
B2. Export, reopen from disk: receiver grid, order, both polarizations, order label and
    "uncertified" status present and correct in the reopened file.
B3. Density controls: geometry N, panels per wavelength, panels per primitive each change
    the panel count as documented and are recorded in metadata.
B4. Refusals, each must be an error that names the remedy (P1 / Solve specified mesh):
    certified + P2; "Check specified mesh" + P2; Compressed + P2; single precision + P2.
B5. Unsupported physics at P2/P3: (i) TYPE 1 sheet + TYPE 2 PEC, (ii) collapsed thin
    dielectric layer (+ PEC). Pass = an error telling the user to select P1, or a correct
    P2 answer. Fail = silent P1 labelled P2/P3, a wrong field, or an opaque traceback.
    I also run each at P1 to confirm P1 really works there.
B6. A frequency forced to run in the parent / after a worker retry keeps the order (the
    diff adds code for this); exercised by frequency_workers=1 and >1.
Any silent order downgrade or mislabelled export => FIX URGENTLY. Unclear diagnostic =>
REVISE.

## Question 3 — where higher order earns its cost (descriptive, no pass/fail)
On F2 at 20 GHz (and F1 at 10 GHz as a smooth contrast) one frequency, the 7x17 grid, each
case in a fresh process: P1 at 10/20/40/80 ppw, P2 at 5/10/20/40, P3 at 5/10/20 ppw (density
floor off where needed), corner grading on and off. Record complete wall time (process
start to exit), peak RSS, panels, unknowns, E_peak vs the tightest reference.
Reported: (a) P1 vs P2 at equal panel density; (b) for each P2/P3 run the cheapest P1 run
with E_peak within 2x. "Earns its cost" = lower wall time at matched accuracy. I will look
for and report the strongest case where it does not (corners, grading off, small problem).
Single timings; nothing else heavy running.

## Then
Only after the above is committed with results do I read PR #42's figures and CI run
48435867705 and cross-check. Review only: no change to main or Codex branches.
