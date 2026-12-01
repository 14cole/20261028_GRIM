# Independent rescore and an internal conductor resonance missed by the air guard

Claude’s three Part A decisions and the observed Part B publication counts reproduce. The original probe-free ladder produced eight correct publications and four refusals on the reported 12 fixture/target combinations. The criterion is the maximum complex difference on all 180 monostatic directions, divided by the reference peak, separately for TE and TM. The main handoff’s geometry-wide assembly study and this methods-survey rebuttal are different investigations.

## What the recorded fields support

- The offset rectangles at 4.15 GHz give 0.29858% TE error for the coarse Nyström solve and 0.30699% for fixed P3. The two differ by only 0.01030%. Both within-method refinements change the bad solutions by more than 0.1% on this particular input. The fields from shipping P3 on a geometry-rule mesh and the separate refined Nyström reference agree within 3.30e−7 TE and 2.46e−9 TM.
- On the square’s (40,40) mode the 32 default extinction points yield a fitted diagnostic of 8.1e−12 on the first of the two tested meshes despite 6.32% TE error. On the finer mesh the diagnostic falls to 4.61e−14 while TE error is still over 5%. The stored U-body point-location control places 50 of 64 points in exterior air.
- At 15 GHz on the 0.060 mm gap, raising integration order 32 → 64 changes TE by 2.526e−8. Its actual error against the reference is about 4.70e−4. Adding two breakpoints reduces that discrepancy to 2.05e−6 and local grading reduces it to 6.48e−8. This misses the original 1e−8 quadrature-change criterion. The conclusion about the dominant error survives.
- On Claude’s six Part B frequency/geometry combinations, shipping with the six research limits at 1e−3 publishes six fields within target. At 1e−4 it publishes one within target and refuses five. For each target the probe-free ladder publishes four correct fields and refuses two before running a level. That counts the two targets as separate requests on the same fixtures. I reconstructed both original stopping decisions from each pair of retained fields. The exact-mode and +0.1% unguarded series are named `*_unguarded`; the older `*_noguard` records still stopped at the guard. The published table uses the corrected runs.
- Costs for the four matched publication cases range from 13.27× to **28.00×** the shipping 1e−3 wall time and 7.48× to 13.39× the sampled peak RSS. For held the raw wall times are 65.802 s and 2.350 s. The handoff’s 27× upper end reflects displayed rounded times. These measurements are per implementation, on the author’s host. The two fixed Galerkin references fail to form a pair on held because the coarser one refuses. On oblique at and just above the outer mode, the original study’s reference is from a single code family. Complete-job costs for fixed P3 do not include a second mesh or a production accuracy certificate.
- Genuine material contrast in the original Codex junction witness now has a second formulation agreeing to 9.43e−9 TE and 7.72e−10 TM. For the three-material fixture the all-air values quoted in Claude’s table use the peak of the *contrasting* reference as the denominator. Its raw absolute maxima are 3.01e−10 for multi and 4.74e−9 for shipping. Both seam deletion and reversal controls reproduce. The old Part A Nyström and new transmission code share the supplied layer quadrature routine. Native weak Galerkin and the independently built volume FEM offer distinct integration paths.

## A mode inside a lossless coating

I selected a 43 × 27 mm rectangular PEC core inside an irregular quadrilateral with lossless relative permittivity 3.2 and relative permeability 1. The outer shape, coating and core dimensions are specified in metres. The lowest interior Dirichlet rectangle frequency evaluated at the coating wavenumber is `c hypot(1/a,1/b)/(2 sqrt(3.2)) = 3.6645863102 GHz`. I also ran the same geometry 0.1% above that frequency. Both polarizations cover 180 monostatic views. There is no symmetry reduction or phase registration.

The air-side guard evaluates the weighted smallest singular value of ½I − D on the exterior contour. Its threshold is 0.01. The lossless core mode passed this check with a value of **0.17293**, essentially the same as the detuned 0.17288. The native P3 reference uses the rule’s 8-PPW, 12-layer mesh. Its 6-PPW, 8-layer alternative differs by 1.79e−6 TE and 2.63e−7 TM at the core mode. An independently assembled conforming P4 volume FEM with an outgoing exterior agrees with the fine native field to 3.59e−6 TE and 2.03e−6 TM. The corresponding detuned spreads are 1.81e−6 / 2.63e−7 and 3.63e−6 / 2.04e−6.

| Frequency and multi level | TE discrepancy | TM discrepancy | Outcome |
|---|---:|---:|---|
| Exact core mode (6,6) | 1.342 | 4.57e−6 | Passes air guard |
| Exact core mode (8,10) | 1.296 | 4.93e−8 | TE pair change 0.0538 |
| Exact core mode (10,14) | 1.022 | 1.33e−8 | TE pair change 0.807. Ladder refuses both targets |
| Core frequency × 1.001 (6,6) | 1.25e−5 | 4.57e−6 | Passes air guard |
| Core frequency × 1.001 (8,10) | 1.83e−7 | 4.93e−8 | Pair change 1.23e−5 / 4.52e−6. Ladder publishes correctly at both targets |

The error at the exact mode is comparable to or greater than the peak scattered field in TE, with a fine TE 1-norm condition estimate of 1.26e19. This is an explicit limitation of the air guard. The separate mesh-pair rule refused, so this experiment found no wrong publication. Any combined-field air equation would need a separate test at this interior coating/core mode as well as the outer-contour mode. I did not implement a new combined-field equation.

The timing comparison measures full research implementations. `multi.Problem.solve` explicitly calls the dense `np.linalg.cond(A, 1)` after solving each polarization for systems through 6,000 unknowns. The ladder uses the exterior singular value and field change for its decision. The standalone single-thread detuned (8,10) job spent 11.55 s of 20.96 s in its two condition diagnostics. Removing that instrumentation alone would still leave the rest of assembly, dense solves, air guard, further levels and verification. No speedup from dropping a diagnostic is claimed here.

## Reproduction and evidence

Run in a clean extraction and set SURVEY to Claude's `audits/claude-2026-11-30/survey-rebuttal` directory at 8a05f68, preserving its sibling studies. GRIM_ROOT is the main 394f782 GHOST export. PYTHON points to its Linux numerical environment. Set VOLUME to `audits/codex-2026-11-30/frontier-review-followup/volume` at 372d59b and use that study's separate FEM environment for its volume checks.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
"$PYTHON" rescore.py "$SURVEY" rescored.json
# Use a fresh, empty guard_fields directory to recompute all native and prototype jobs.
taskset -c 0 sh guard_jobs.sh
# Activate the volume solver environment for the next command.
taskset -c 0 sh rerun_volume.sh
python core_score.py
```

The archived A/B Nyström arrays do not store the angle axis. The generating scripts fix 0–358 degrees in two-degree increments. I checked every compared field's complex type, finiteness and 180-sample length and also checked angle metadata where the source carried it. The fresh inner-mode arrays store the angle coordinates explicitly. The separate level timings in this supplement include constructing the guard afresh per level and are diagnostic timings rather than a native vs multi performance comparison. Linux container only. Windows and a physical 32 GB desktop remain untested.
