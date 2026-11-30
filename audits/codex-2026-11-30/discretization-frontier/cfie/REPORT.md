# Combined-field Nyström for a closed coating and PEC core

**Continue only as a research alternative for separated closed contours.** The tested combined-field representation crossed the original core and outer-contour frequencies without the earlier direct-trace solver's narrow field-error spike. Enforcing a simple static identity made literal polygons materially more accurate. A facing-surface gap inside a reentrant polygon still produced a large wrong field, even after refining the cross-surface integration to convergence. Both the representation and its qualification would need more work before serving general GHOST inputs.

## Equations and discretization

This experiment solves 2D Helmholtz transmission across a material contour surrounding a PEC boundary. It uses (e^{+i\omega t}), outgoing Hankel functions of the second kind and each curve's outward geometric normal. The exterior scattered potential uses (D+i kS). The finite annulus uses two indirect combined layers, with outward-from-shell orientations and opposite imaginary coupling. We impose field continuity and continuity of the scaled normal flux at the outer contour. TE has the Neumann conductor condition and flux factor (1/\epsilon_r). TM has the Dirichlet conductor condition and factor (1/\mu_r). One LU factorization per polarization serves 180 monostatic directions spanning 0–358° in 2° steps. Every quantitative field comparison uses max absolute complex difference divided by the reference channel's peak, with no rescaling or phase fitting.

The new discretization directly collocates at periodic nodes. It splits the logarithmic singularity of the outgoing Green function, integrates the periodic log factor against Fourier interpolants, and uses Maue's tangential-derivative identity for the hypersingular trace. Core and exterior traces include their jumps. Crossing a nearby interface can require extra integration nodes even when the density needs few unknowns. The experimental correction targets a specific inconsistency on literal corners. For a constant density and the static double layer on a closed curve, the principal-value answer at each noncorner target is exactly −½. We add its discrete row defect to the diagonal and apply the same correction to the adjoint operator. Plane-facet targets stay inside their original edges. Fourier interpolation and direct dense LU still limit scalability. [Kress, hypersingular scattering equations](https://www.sciencedirect.com/science/article/pii/0377042794000737) · [Domínguez and Turc, high-order transmission Nyström](https://digitalcommons.njit.edu/fac_pubs/10767/)

The four canonical operators and their jump signs are checked by the exact concentric two-material modal solution, which uses an independent Bessel basis, three conditions per angular mode and the same absolute far-field normalization. More sophisticated density interpolation and near-evaluation schemes in the literature motivate higher-order local treatment. The code here implements a constant static correction and interpolated cross-surface oversampling. [Faria, Pérez-Arancibia and Bonnet, density interpolation](https://arxiv.org/abs/2010.04577) · [Helsing and Ojala, near-source evaluation](https://portal.research.lu.se/en/publications/on-the-evaluation-of-layer-potentials-close-to-their-sources/)

## Interior-mode tests

Smooth coated-circle controls used a 50 mm outer radius and 25 mm core radius translated off the origin. At 64 target nodes per contour (192 coefficients per polarization), the biggest complex discrepancy was about 1.1e−14 against the exact modal fields across the core Dirichlet root in the coating, the exterior Dirichlet root in air, a passive-loss shell and the ±2% frequency controls. These use exact parametric circles. The displaced square PEC core and rectangular interface retain the polygon geometry from the earlier study.

| Exact polygon mode | Corrected candidate TE / TM | Shipping Standard Automatic TE / TM |
|---|---:|---:|
| Lossless square core, 2.8264704 GHz | 0.0294% / 0.0467% | 0.0633% / 0.0515% |
| Lossy shell at the outer rectangle's air mode, 2.2403937 GHz | 0.0277% / 0.0308% | 0.0321% / 0.0394% |
| Vacuum square core, 4.2397056 GHz | 0.0315% / 0.0358% | 0.2452% / 0.2052% |

The candidate has 160 nodes per contour and 480 unknowns with quadratic corner grading in these rows. At the lossless root, raw collocation with 96 nodes per contour gave 0.205% TE and 1.772% TM. The static correction with the same 288 unknowns gave 0.0440% and 0.0923%. Self-interaction oversampling alone improved TM but left 0.217% at that count. Stronger grading alone often made conditioning much worse. The maximum of the two 1-norm condition estimates at 256 nodes per contour was about 30,800 with quadratic grading versus 6.5 million with cubic grading on that square.

References are stored in `reference/`, with provenance in `index.json`. The square vacuum comparison removes the artificial interface and uses an independently meshed bare PEC reference. The lossless square comparison uses a previously independently computed augmented trace solution. Its historical disagreement with a fine GHOST solution is about 0.03%, so the ordering of paths at similar fine errors is unresolved. The lossy outer-contour case uses a previous fixed-mesh GHOST P2 solution. The experiments show behavior at particular resonances and offsets; a mathematical uniqueness or accuracy proof for arbitrary layered polygons is outside the evidence.

## Geometry fidelity

An asymmetric, off-center PEC ellipse inside a rotated, lossy magnetic dielectric ellipse was tested at 5 GHz. The two loops have different orientations. Smooth 48-node-per-contour results differ by under 1e−5 from the 128-node smooth result. GHOST P3 solves on 48-, 96-, 192- and 384-sided inscribed contours approached that result at close to second order in geometric spacing. Richardson extrapolations from the 96/192 and 192/384 pairs differed from the smooth Nyström result by up to 1.41e−5 and 8.16e−7 respectively. This is an independent cross-code convergence check with an inferred asymptotic law.

The literal 96-facet geometry is a different physical input. Its fixed-mesh GHOST P3 fields differed from the smooth field by 0.776% TE and 0.509% TM. Repeating that same polyline with double the P3 subdivisions changed the two fields by at most 1.55e−6 relative. On the literal input, four interior nodes per facet gave plain Nyström errors of 0.437% TE and 0.391% TM. The static correction reduced them to 0.0150% TE and about 0.010% TM. Inferring an ellipse from the user's facets would introduce a larger error than the corrected numerical discretization.

## Close surfaces and held-out polygons

On a 0.5 mm smooth annular coating, 64 nodes per circle gave 212% TE error and 10.8% TM error while the equations solved to near machine precision. Keeping all 192 density unknowns, interpolating each source density onto 3,072 points only for interactions between the contours reduced the errors to 4.0e−11 TE and 8.8e−13 TM. The remaining tests used a prospective spacing rule, with four source integration intervals per gap width on the longer circle, independent of reference fields. At 2.3 and 15 GHz, with 0.25, 0.5, 1 and 2 mm annuli and 96 nodes per contour, the largest error across eight jobs was 9.20e−8. These cross integrations used tiled target rows. The rule currently requires known gap width and analytic contour geometry.

The new polygon has an irregular six-sided outer shell and a six-sided, reentrant PEC core, both literal straight edges. The second model translates the same core 5.0 mm right and 22.6 mm down. Two parallel edges then face one another over 52 mm with a 0.40 mm gap. Both cases use 5 GHz, relative permittivity 3.2−0.045i, relative permeability 1.06−0.01i, 180 monostatic angles and independent GHOST P3 reference runs with 16, 32 and 48 specified subdivisions per edge. The largest 32-to-48 reference difference was 8.5e−5 on the separated shape and 7.2e−5 on the gap. These give observed same-code refinement uncertainty, and the source and reference meshes preserve the identical polygons.

| Input and candidate | TE error | TM error |
|---|---:|---:|
| Separated reentrant, corrected, 40 nodes per edge | 0.0484% | 0.0529% |
| Separated reentrant, shipping Standard | 0.0393% | 0.0236% |
| Facing gap, corrected, 40 nodes per edge | 91.73% | 8.09% |
| Facing gap, corrected, 40 nodes per edge and 56× cross integration | 1.8313% | 0.4203% |
| Facing gap, shipping Standard | 0.0235% | 0.0167% |

For the gap, at fixed unknowns, increasing cross integration from 32× to 56× changed the displayed TE error by only 0.0001 percentage point. The expensive candidate still had a residual around 1.4e−13. Stabilizing integration cannot resolve the density around opposing tips using the existing globally distributed unknowns. Local target/source density refinement, specialized near quadrature and a tested error indicator are plausible follow-ups.

## Cost and scope

`timed/` contains three fresh process-launch-to-exit measurements per single candidate or shipping job including imports, geometry, both channels, solve and export. On the resonant lossless square the fixed candidate median was 0.85 s / 81.5 MiB versus 2.13 s / 120.2 MiB for shipping Standard. On the separated reentrant polygon it was 1.10 s / 103.5 MiB versus 4.05 s / 148.6 MiB. The candidate writes numerical arrays, while shipping runs its quality, mesh and GRIM export workflow. The fixed candidate uses counts chosen after convergence exploration.

A follow-up controller also paid for two independent fresh-worker launches. It accepted the finer result only when both maximum complex changes were at most 1e−3. The measured changes in TE/TM were 0.0246%/0.0562% on the square and 0.0791%/0.0962% on the separated notch. On the narrow gap, two independently upgraded cross integrations at both density levels gave changes of 2.766%/1.356%, and the controller refused. These research checks do not establish an error bound. Prototype fields use NPZ export. The shipping GUI and metadata/certification contracts would need additional implementation and measurement.

The final comparison in `matched/` counters this difference in work by charging for the two-density controller, its startup, its two workers, and its complex-field check, and sampling the entire live process tree identically for both approaches. Fresh jobs alternated on the same single CPU under the release-pinned Python environment. RSS is the sum of resident sets of concurrently live processes, sampled every 5 ms. It includes the comparison parent and may count shared pages twice. Timings cover process start through exit.

| Whole workflow | Research two-density pair, s / MiB | Shipping Standard, s / MiB | Outcome |
|---|---:|---:|---|
| Lossless resonant square | 1.59 / 101.8 | 2.09 / 120.0 | Both returned fields |
| Separated reentrant polygon | 2.45 / 123.8 | 3.56 / 148.8 | Both returned fields |
| 0.40 mm polygon gap | 16.86 / 256.7 | 4.27 / 149.4 | Pair refused, shipping returned fields |

The first two rows are three-run medians. The third is one run per version. Square time ranges were 1.43–1.71 s candidate and 1.93–3.47 s shipping. Reentrant time ranges were 1.85–2.70 s candidate and 3.38–4.06 s shipping. The host shared a four-core CPU quota with other work. The costs of automatic density choice, arbitrary material junctions, open ends, mixed boundary conditions, full application integration and reliable refusal would all matter for a released method. Geometries in these comparisons have 10–12 cm maximum span. This study does not establish a win at desktop RAM limits, at tens of thousands of unknowns or on Windows. No production code changed.

## Reproduction and evidence

Use `394f7826bd80e69c71cd0d749424bcf45331c0be` of 14cole/20261028_GRIM, its pinned Linux Python dependencies, and a clean copy of this study. Run the commands from this directory.

```sh
bash reproduce.sh /path/to/GRIM
```

For existing evidence, `python summarize.py` reopens the archived complex arrays, checks angle ordering, regenerates modal references, and rebuilds `summary.json`. `results/` holds root, near-coating, ablation and grading runs. `asymmetric/` holds the smooth and inscribed geometry controls. `withheld/` contains the two new literal fixtures, full complex arrays, GHOST exports and all comparisons' inputs. `matched/` contains the final end-to-end repeats. `timed/`, `paired/`, `stock-tree/` and `paired-tree/` retain the intermediate timing experiments. The main prototype numerical jobs require NumPy and SciPy. The matched timing harness also uses psutil. Each solver invocation uses one BLAS and OpenMP thread. CPU affinity in the final rerun can be chosen from the available Linux affinity set.

The recommendation would change if an independent implementation retained the separated-polygon advantage after paying for production qualification and reduced the narrow-slit field error below 0.1% at a competitive complete-job cost. Facing gaps, open or touching interfaces and literal polygon boundaries should gate further work before any release integration.
