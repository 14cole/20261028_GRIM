# Corner grading on a notched conductor, open sheet and faceted circle

**Local grading paid when applied to the singular corners of the physical field domain.** A tight, reentrant cut in a solid conductor was a counterexample to treating a large unsigned boundary turn as sufficient. Grading just that cut used more panels and raised the condition estimate without improving the complex far field. Retaining the other six vertices and omitting the cut achieved almost all the improvement. A finite-impedance sheet benefited at its two free ends, especially in TE. On a polygonal approximation to a circle, corner-aware grading correctly produced the original fixed mesh. Forcing grading at all 48 vertices had no practical benefit at the two registered accuracy targets.

## Conditions and references

The predeclared geometries, algorithm, metric and criteria are in PREREGISTRATION.md. All numerical controls were constructed independently before opening Claude’s report, scripts or raw arrays. All trials used 3 GHz, metres, both polarizations, and 180 distinct monostatic directions at 2° increments. GHOST main at 0ebf02758a37f65237cc5fbadea7dda5f31b1892 provided the complete packing, assembly, factorization, solve and radiation calculation. Each .geo uses its literal coordinates. A source file accompanies every configuration. The GHOST execution profile requested a single assembly and BLAS thread, Dense or Compressed as listed, and direct right-hand sides. A fresh Linux process was pinned to CPU 1 per trial. All successful solves passed shipping's discrete quality check. The timer runs from reading the source file through return of both native channel fields, after imports and before writing the research archive. Peak RSS denotes the entire fresh process.

The explicit candidate meshes use one panel per input subedge and disable the shipping mesh's additional automatic corner treatment to isolate the effect being tested. In each end panel the inserted locations are fractions q, q², …, qʟ of its length from the vertex. When the sole base panel on an edge has both ends selected, the scale is half the edge length. Thus L counts inserted locations, not the final number of panels. Coarse fixed-mesh tests use six panels per free-space wavelength as an upper bound on the base panel length. Stock automatic panel-assignment controls retain native grading. Refinement references specify the same number of uniform panels on each **original** primitive, include no inserted grading, and vary both polynomial degree and resolution independently of the graded results. The reference uncertainty is an empirical mesh-change check. The reported metric is maximum absolute phase-sensitive field difference over 180 angles divided by that reference channel's peak. Deep nulls have no pointwise relative-error guarantee.

| Literal fixture | Finest independent uniform reference | Last same-order mesh change, TE / TM | Alternate P2 to finest P3 change, TE / TM |
|---|---|---:|---:|
| Asymmetric seven-edge PEC with a deep notch | 192 panels/edge, P3, 1,344 panels and 4,032 unknowns | 9.15e−6 / 5.99e−6 (128→192) | 4.21e−5 / 2.42e−5 (128 per edge, P2) |
| Oblique open 95 − 12i ohm sheet | 1,024 uniform panels, P3, 3,073 coefficients | 4.86e−5 / 2.75e−11 (512→1,024) | 4.77e−5 / 2.37e−11 (1,024 P2) |
| Translated 48-sided PEC circle | 8 panels per facet, P3, 384 panels | 3.34e−7 / 2.14e−8 (4→8) | 3.48e−7 / 1.78e−8 (8 P2) |

P1 references and all corresponding raw fields are included. Six paired settings with the far-quadrature execution option set to 24 gave bit-identical fields to the standard setting. That result measures these routing paths, rather than an independent continuous-space quadrature error. The reference change for the open-sheet TE makes comparisons below several times 1e−5 unresolved.

## Geometry, accuracy and conditioning

| P3 fixture and selected vertices | Panels | TE field error | TM field error | Estimated condition, TE / TM |
|---|---:|---:|---:|---:|
| Notch, uniform | 32 | 1.56e−3 | 7.12e−4 | 125 / 159 |
| Notch, grade only the cut apex, L=4, q=.18 | 40 | 1.56e−3 | 7.12e−4 | 696 / 195 |
| Notch, six projecting vertices, L=2, q=.35 | 56 | 7.59e−5 | 3.49e−5 | 171 / 309 |
| Notch, all seven vertices, L=2, q=.35 | 60 | 7.62e−5 | 3.49e−5 | 294 / 276 |
| Notch, six projecting vertices, L=4, q=.18 | 80 | 1.05e−5 | 7.16e−6 | 315 / 352 |
| Notch, all seven vertices, L=4, q=.18 | 88 | 1.02e−5 | 7.16e−6 | 774 / 438 |
| Sheet, uniform | 7 | 7.23e−3 | 1.91e−5 | 19 / 20 |
| Sheet, both endpoints, L=2, q=.35 | 11 | 8.27e−4 | 4.10e−8 | 45 / 32 |
| Sheet, both endpoints, L=4, q=.18 | 15 | 3.37e−5 | 4.62e−7 | 88 / 50 |
| Circle polygon, thresholded or uniform | 48 | 3.62e−6 | 3.66e−7 | 65 / 43 |
| Circle polygon, force every vertex, L=2, q=.35 | 240 | 8.47e−8 | 6.29e−9 | 311 / 356 |

The selected sheet material is a transmitting TYPE 1 sheet. A naked open TYPE 2 PEC/IBC contour is a different boundary condition. The shipping solver correctly rejected the latter for TE on both ungraded and graded inputs, before reporting any dual-polarization output. Unsupported open conductors should remain a rejection. In the supported sheet case, strong grading improved TE while making TM more than eleven times less accurate than moderate grading. Absolute TM error was small. The fine uniform TM reference spread was much smaller than that change.

For the Dirichlet or Neumann scalar field near a corner bounded by PEC faces, the first nonconstant separated Laplace power is r raised to π divided by the angular width of the field sector. In this notch the metal's cut apex angle is 316.31°, leaving only 43.69° for the exterior field and a predicted exponent 4.12 there. The metal's six projecting tips give exterior exponents 0.65–0.71. These are field exponents; a differentiated trace can have exponent one lower. Incidence or symmetry can cancel a leading coefficient. The TE and TM far fields and the ablation above support prioritizing the projecting vertices on this geometry. A material transmission junction or finite-impedance sheet requires its own local model.

At 3 GHz this drawing's circle is a 48-gon, and adjacent segments turn 7.5°. Thresholding at 25° leaves the generated .geo bytes and fields identical to uniform. Even perfect numerical integration on the polygon would leave geometric faceting error. The finest polygon output differs from the actual translated smooth-circle PEC series by 0.746% TE and 0.879% TM. Forcing grading everywhere increases the number of panels fivefold and substantially improves an already satisfactory discretization of the polygon; it cannot address the smooth-circle discrepancy.

## Matched field budgets, Dense

Fresh-process trials in two opposite orders for each shape gave the following medians. These input meshes were chosen retrospectively using the independent references, so timings measure specified meshes and exclude any mesh-search cost.

| Error budget and fixture | Uniform P3 | Graded P3, L=2, q=.35 | Field errors, worst channel, uniform / graded |
|---|---|---|---:|
| 1e−4, notched PEC | 295 panels, 2.654 s, 133.8 MiB | 60 panels, 0.688 s, 98.5 MiB | 6.29e−5 / 7.62e−5 |
| 1e−3, open TYPE 1 sheet | 75 panels, 0.900 s, 100.1 MiB | 11 panels, 0.454 s, 81.0 MiB | 6.17e−4 / 8.27e−4 |

On the same notch, the strongly graded 88-panel P1 trial failed to finish in a 30 s window and again after 15 s. Monitoring in the latter trial recorded 104.3 MiB peak RSS before termination. Identical geometry finished at P2 and P3. The separate P1 quadrature patch from this investigation also completed this case at P1 in 0.849 s using 94.6 MiB, with both algebraic checks passed. Relative to the fine P3 reference, that P1 field still missed by 0.455% TE and 0.0491% TM. This trial is in patched/. All comparative measurements above used production code.

## Compressed at matched number of unknowns

On the notched conductor we compared 643 uniform P3 panels (1,929 unknowns) and 642 strongly graded panels (1,926 unknowns). These genuinely exercised the hierarchical operator in both polarizations. The uniform/graded maximum complex discrepancies against the fine uniform reference were 1.37e−5 / 1.28e−5; this difference is below the reference uncertainty. Both routes had 23 far interaction lists and zero dense far lists. The two polarizations' maximum retained operator ranks decreased from 20/20 to 18/19, mean ranks from 13.13/13.52 to 12.96/13.39, and forward operator storage from 24.86/24.99 to 23.98/24.14 MiB. Queried coefficient fraction fell from 52.98% to 51.76%. Conversely, inverse ranks increased from 46/45 to 48/46. The rank and storage pairs follow the order of the two native factor records. Raw fields use the public VV/HH mapping.

The two uniform runs took 22.00 and 11.64 s, and the two strongly graded runs took 20.91 and 19.29 s. Their intervals overlap on this shared host. Whole-process peak RSS medians were 183.9 and 183.7 MiB. This is a counterexample to expecting a large RAM gain merely by moving an approximately fixed number of unknowns. The storage advantage observed for the given field-error targets came primarily from reducing the unknown count.

## Reproduce

Set CHECKOUT to GHOST main at 0ebf027 and select an available CPU with the CPU environment variable. Run from this folder in a working copy. The output files in results/ and the paired folders are overwritten. The P1 run is intentionally bounded.

```bash
bash suite.sh "$CHECKOUT"
bash extend.sh "$CHECKOUT"
bash coverage.sh "$CHECKOUT"
bash quadrature.sh "$CHECKOUT"
OPENBLAS_NUM_THREADS=1 taskset -c "${CPU:-1}" python case.py "$CHECKOUT" circle ref 4 2
python timed.py "$CHECKOUT"
bash matched.sh "$CHECKOUT"
bash compressed.sh "$CHECKOUT"
python review.py
python verify.py
```

For the optional P1 fix comparison, apply the sibling p1/candidate.patch to a separate checkout and pass that checkout to case.py with arguments `notch graded 6 1 --layers 4 --ratio .18 --out patched`. The exact geometry files, TE/TM complex fields, per-angle residuals, timing, peak RSS and native factor diagnostics are retained. The tests used one Linux host; Windows and a 32 GB desktop were untested.
