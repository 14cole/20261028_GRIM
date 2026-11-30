# Phase-enriched collocation for many incident angles

**Pursue as a geometry-specific research lead.** A wave basis shared across 180 angles reduced both wall time and peak memory on a long, isolated scalar screen. Moving a second screen into its shadow made the same approximation severely wrong. Tests on a closed rectangular PEC contour confirm that the idea reaches GHOST's HH channel, but they also produce a missed accuracy target. This prototype does not support VV, dielectrics, general occlusion or a release accuracy policy.

## Where the gain came from

The ordinary discretization resolves every oscillation of the current on each straight edge. In the enriched version, the incident-field contribution on a lit face is known explicitly. Two waves carrying diffraction away from its ends multiply slowly varying amplitudes. GHOST's sweep can in principle use the same amplitude basis, operator and factorization for every incoming direction. The known physical-optics current and its right-hand side still change with incidence.

The research solver enforces the 2D scalar Dirichlet single-layer equation by least-squares collocation. It uses 16 mapped Chebyshev functions per travelling phase on each edge, three collocation equations per coefficient and an SVD cutoff of 1e−12. The physical experiment on an open line uses 180 incident directions at 1° steps from 0° to 179°, with a monostatic observation for each incoming direction. These directions have distinct tangential incident wavenumbers. No reflection symmetry or reciprocal-angle shortcuts were used. The reported complex far field has its common outgoing Green function prefactor removed. Its normalization and conversion on the closed PEC check are given below.

Previous HNA results for collinear screens derive a slowly growing degree requirement for graded hp Galerkin approximation. An oversampled collocation implementation also demonstrated frequency-independent assembly using specialized numerical steepest descent quadrature. Our logarithmic product quadrature still requires integration nodes proportional to frequency. At 305.6 wavelengths, 32 coefficients require 2,020 integration nodes. Computing and integrating the incident contribution at these nodes is real work for each right-hand side. [Hewett, Langdon and Chandler-Wilde](https://doi.org/10.1093/imanum/dru043) · [Gibbs, Hewett, Huybrechs and Parolin](https://arxiv.org/abs/1912.09916)

## Single isolated screen

The comparison required peak-normalized complex error at most 1e−4 and relative complex error at most 1% at **every** view, including near minima. Independent reference 1 uses cosine logarithmic product integration. Reference 2 uses composite Gauss–Legendre collocation, cardinal-polynomial interpolation and split fourth-power quadrature at singular target panels. Both solve the same boundary equation. They agree within 3e−10 of peak at all six sizes and within 1e−7 relative at every view. A separate elliptic-coordinate Mathieu expansion agrees at 2.55 wavelengths within 8.2e−10 of peak. Its boundary reconstruction failed at 10.19 wavelengths and it was excluded there. The metric, choices and pilot exposure are in STUDY_PLAN.md.

These are medians of five fresh one-thread Linux processes per arm. Both timing arms write the exact same output columns. The conventional comparison uses a grid selected after the reference study to achieve similar accuracy economically. The rule was k + ceil(2 k^(1/3)) grid points, with unit half-length. File-read-to-export includes operator construction, solution for 180 incidences and compressed complex-field output. Full-process time also includes interpreter and import startup.

| Screen length in wavelengths | Conventional / enriched coefficients | Read-to-export seconds, conventional / enriched | Process launch-to-exit seconds, same order | Peak RSS MiB, same order | Enriched maximum error, % of peak / % per view |
|---:|---:|---:|---:|---:|---:|
| 61.1 | 204 / 32 | 0.018 / 0.027 | 0.536 / 0.625 | 59.8 / 62.4 | 0.000626 / 0.232 |
| 159.2 | 516 / 32 | 0.111 / 0.041 | 0.660 / 0.502 | 83.7 / 70.4 | 0.000465 / 0.434 |
| 305.6 | 980 / 32 | 0.289 / 0.121 | 0.657 / 0.518 | 160.0 / 87.8 | 0.000559 / 0.985 |

At 305.6 wavelengths the corresponding ordinary errors were 0.000348% of peak and 0.668% per view. The reduced solve saved 58% of read-to-export time, 21% of process lifetime and 45% of peak RSS in this pair. The full-process differences include import and scheduling variability on a shared host, so timings should be reproduced on the intended hardware. At 61.1 wavelengths the ordinary solve was faster and smaller.

Removing the known current from the enriched basis gave 99.1% peak error at 305.6 wavelengths. Physical optics alone gave 100% relative error at grazing. Keeping physical optics but replacing the two travelling envelopes by 32 ordinary polynomial coefficients gave 0.326% peak error and 227% per-view error. A second integration using composite Gauss rules evaluated the boundary residual at 43 unused points for all 180 illuminations. Its maximum reached 0.534% of incident field at the largest size. Agreement of the far-field integral to 0.000559% of peak is not an equally small boundary error.

## Two screens and a closed PEC rectangle

Putting a shorter second collinear segment beyond a 0.15-unit gap passed both far-field targets at k=32 and 192, but missed the per-view limit at k=96 (1.27%). Translating that segment above the first face, with 0.23-unit separation and 1.2-unit overlap, increased the enriched peak errors to **21.5%, 52.5% and 56.8%** at k=32, 96 and 192. Two dense grid refinements agreed to better than 1e−11 of peak on those pairs. The equation includes interactions between all faces. The assumed amplitude/phase representation omitted shadow and reflected-ray contributions. This is an observed failure of the naive transfer; the individual contributions of shadowing and repeated reflection were not separated.

The closed PEC transfer uses incident physical optics on illuminated faces, four corner singularities of order r^(−1/3) and two travelling phases per face. The system has 128 coefficients and 384 equations. Two independent quadrature-grid and grading choices for the ordinary formulation agreed within 2.3e−11 of peak. These two references use the same formulation and are supplemented by shipping GHOST's Galerkin solver on literal, centered .geo rectangles. The scalar exterior Dirichlet field corresponds to HH/TM. Converting the outgoing first-kind Hankel convention here to GHOST's convention for the centered inversion-symmetric rectangle gives minus the complex conjugate; no scale or phase was fitted. GHOST also exported its normal VV/TE channel, for which we have no enriched solution.

| Physical rectangle / frequency | Long side, wavelengths | Enriched peak error | Enriched worst per-view error | GHOST HH difference from refined field, % of peak |
|---|---:|---:|---:|---:|
| 0.40 × 0.16 m / 1.909 GHz | 2.55 | 5.4e−8% | 5.9e−7% | 0.00443% |
| 0.40 × 0.16 m / 7.634 GHz | 10.19 | 0.00291% | 0.138% | 0.00256% |
| 0.40 × 0.16 m / 15.268 GHz | 20.37 | **0.01047%** | 0.860% | 0.000197% |
| 0.80 × 0.32 m / 15.268 GHz | 40.74 | 0.00474% | 0.832% | 0.000114% |

At 20.37 wavelengths, 160 coefficients increased the error to 0.0188% of peak and 1.68% at the worst view; the cheap order increase did not fix the missed target. An ordinary 544-node grid passed in 0.119 s and 79 MiB, against 0.171 s and 83 MiB for the failed 128-coefficient run. At 40.74 wavelengths the reduced method passed. The ordinary 992-node control there still missed the target; a 1,318-node control passed in 0.776 s using 174 MiB versus 0.159 s and 96 MiB on the reduced method. The 1,318-node result is far more accurate, and the crossover between these ordinary grids was not optimized. Rectangle timings are single observations. The raw GHOST runs include both polarizations and Automatic mesh search, so dividing their wall times by scalar prototype times would not give an equivalent product speedup.

The prototype's scalar first-kind representation also retains the potential for interior irregular frequencies on closed contours. This study did not qualify it near resonances. No material interfaces, coating junctions, nonconvex closed shapes or absolute power under loss were tested.

## Next experiment

Test a long convex PEC polygon with an asymmetric corner and a second partially occluding body. Preregister held-out directions, edge residuals and matched per-channel and per-view limits. Run both polarizations, building the missing sound-hard/Neumann formulation with an independently checked resonance treatment. A second face 0.23 units away from the simple screen is the first negative control. Cost the independent residual/route selection, any fallback and the angle-dependent known term. At least one case should be long enough that the regular discretization burns real resources.

For a dielectric, there is a distinct, higher-risk route. Published convex transmission work traces reflected and refracted beams and represents outgoing diffraction in both interior and exterior media. Its single convex homogeneous material examples support a specialty investigation. GHOST's mixed PEC, multilayer, near-touching and material-junction cases would need additional ray paths and boundary formulations. Nonconvex polygon results in the literature also depend on explicit treatment of shadow boundaries. [Groth, Hewett and Langdon](https://arxiv.org/abs/1704.07745) · [Hewett, shadow-boundary analysis](https://arxiv.org/abs/1409.3776)

## Reproduction

Use Python 3.12, NumPy 2.4.6 and SciPy 1.17.1. From this directory, run the following in order. Each run script creates exact inputs under cases/ and outputs under results/. The ancillary GHOST tests used the source checkout at 394f782 and its pinned environment.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python run_suite.py
python run_matched.py
python run_transfer.py
python run_rectangle.py
python rectangle_sensitivity.py
for k in 8 32 64 128; do python ghost_rectangle.py /path/to/GRIM "$k"; done
python heldout.py
python mathieu_low.py
python summarize.py
```

Fresh OS process peak RSS comes from Linux getrusage. Results store complex fields and signed angles for each distinct solve and record wall/RSS for individual processes. Repeated timing jobs verify bit-identical fields before keeping one array per configuration. Windows, a physical 32 GB machine, and geometry load or export through GHOST's GUI were untested in these prototype timings.
