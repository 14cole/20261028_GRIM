# Plan, written before reading Codex's FINDINGS.md or any archived result

Production base: `main` at `0ebf027`. Research commit under test: `2508753`. At the time of writing I have listed the file names in the research commit and nothing else.

## Question

Does any discretization offer a trustworthy improvement in accuracy, elapsed time or peak RAM over shipping Dense and Compressed for coated conductors?

## Fixtures (all straight edges, metres; the submitted edges are never moved)

| Name | Description |
|---|---|
| `wedge` | My asymmetric coated polygon: a five-sided PEC core with one 40° corner inside a six-sided coating boundary that is not parallel to it (coating 4 to 14 mm). Lossy coating, eps 3.2−0.15j. About 0.24 m long: 2 wavelengths at 2.5 GHz, 12 at 15 GHz. |
| `wedge_magnetic` | Same outline, eps 2.4−0.1j, mu 1.5−0.2j. |
| `gap` | Same core; one coating edge moved to 0.5 mm from the core (narrow gap), elsewhere unchanged. |
| `cylinder` | Coated circular cylinder, core 40 mm, outer 50 mm, eps 2.8−0.06j, drawn as inscribed regular polygons. Analytic series reference; the polygon's own geometry error is measured by doubling the side count and reported as the floor. |
| `shell` | The `wedge` core inside the `wedge` coating boundary with eps = mu = 1. The field must equal the bare core's. |
| `cavity` | Rectangular PEC core 60 × 40 mm inside a rectangular lossless coating (eps 4). Interior eigen-wavenumbers of the core are known exactly: k = pi·sqrt((m/a)² + (n/b)²). Tested at the frequencies where the coating wavenumber and the free-space wavenumber hit those values, at ±0.1% and ±1%, and with a lossy coating (eps 4−0.2j). |

## Polarizations and angles

TE and TM. 180 monostatic angles (0 to 358° in 2° steps) everywhere; 360 angles (1° steps) on `wedge` at 2.5 GHz.

## Accuracy metric

For each polarization, with F the complex far-field amplitude in GHOST's stored convention:

    error = max over angles |F − F_ref| / max over angles |F_ref|

This is phase-sensitive. I also record the RMS version. Errors in dB of RCS are not used for decisions.

## References and their uncertainty

- `cylinder`: analytic series. Uncertainty: the polygon floor, measured.
- `shell`: the same method's bare-core result, and independently shipping GHOST on the bare core.
- Polygons: no closed form. The reference is the best-converged result of one method, and its uncertainty is the larger of (a) its change at the last refinement and (b) its distance from the best-converged result of an independent method (boundary integral against finite elements, or Dense P3 against the Nyström prototype). A method is never scored against its own reference without the independent cross-check being reported next to it.

## Mesh stopping rule (same for every method)

Start from the method's coarsest sensible mesh. Refine (halve h, or raise the order by one) until the metric between two successive levels is below the target, or three refinements have been made. Targets: 1e-3 ("standard") and 1e-4 ("tight"). Every level that was run is charged to the method's time, including rejected ones. A run that does not meet the target in three refinements is reported as not converged.

## Acceptance criteria for "trustworthy improvement"

All of:
1. At an achieved error of at most 1e-3 against a reference whose uncertainty is at most 3e-4, on both polarizations, at both 2.5 and 15 GHz on `wedge`.
2. At least 25% less fresh-process wall time, or at least 25% less peak RSS, than shipping Automatic on the same job, without being worse than Automatic by more than 25% on the other.
3. `shell` reproduces the bare core to 1e-3; `cylinder` reaches the polygon floor plus 1e-3; `gap` converges.
4. On `cavity`, no frequency at which the complex field is wrong by more than 1e-3 while the method's own checks (mesh-to-mesh change, linear residual, any probe test) report success.

A method that fails 4 is not trustworthy regardless of 1 to 3.

## Trying to break the resonance repair

- Both formulations: the original direct-trace one, and the one with extra off-boundary field equations.
- Probe points of my own choosing, including points placed on nodal lines of the resonant mode, and a separate validation set that the solver never sees.
- For each frequency: far-field error, linear residual, mesh-to-mesh change, residual at the fitted probes, field at the validation probes. I am looking for a wrong field alongside small values of the others.
- How often the repair changes the answer on the non-resonant fixtures, and its time and memory cost when enabled.

## Alternative discretizations

1. **Corner-graded hp boundary elements**, realized with GHOST's own Galerkin code: each submitted edge is split into collinear pieces whose lengths shrink geometrically toward corners, at basis orders 1 to 3, against GHOST's uniform higher-order meshes. (GHOST cannot vary the order per element, so this is graded h with uniform p.)
2. **Finite elements with a perfectly matched layer**, written from scratch (P2 triangles, scattered-field formulation, near-to-far transform). The PML thickness and distance are varied independently of the interior mesh so the truncation error is visible on its own.

Methods that fail or cost too much are reported as such.

## Complete-job comparison

Fresh process per run; wall time from reading the geometry to the final complex fields, and peak RSS (VmHWM). All refinement levels charged. Shipping Automatic (Standard mesh convergence) is the practical baseline; Dense and Compressed are also forced. 2.5 GHz and 15 GHz. Measured memory is reported as measured; anything about a 32 GB desktop is labelled a projection.

## What I will not claim

No Windows result. No statement about geometries outside these fixtures without saying so.
