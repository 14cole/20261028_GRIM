# Replacing Galerkin testing with Nyström collocation on the supplied edges

**The panel-based variant is worth a second implementation and independent benchmarking.** This study reproduced the monostatic complex field of GHOST's refined Galerkin solver on two literal polygonal inputs. The numerical portion of a fresh single-frequency solve took about one quarter of the GHOST time on one polygon and one half on a more demanding open-slot polygon. Both comparisons cover all 360 incident directions. The measured scope is one closed, perfectly conducting body, TM polarization, on one Linux machine. The results do not establish a speedup for GHOST's complete two-polarization workflow, dielectric interfaces or large cases. The supplied airfoil contains TYPE 2, 3, 4 and 5 boundaries and falls outside these scalar prototypes.

## What changed mathematically

GHOST's Galerkin formulation integrates source basis functions and tests the result against functions on the observing boundary. The alternative enforces the boundary equation at selected points. For far-separated panels a point kernel times the integration weight fills one entry. Nearby and singular interactions use a dedicated quadrature. Dense storage still grows quadratically, dense direct factorization cubically, and a fixed-frequency factorization serves all angles in both approaches. A reduction in the assembly work per entry can pay even when collocation needs more nodes. Combining such a discretization with existing compression would require a new operator implementation and separate tests.

The first prototype uses global periodic Kress logarithmic product integration on a parametrized smooth curve. The second uses Gauss–Legendre nodes and polynomial densities on each literal straight edge, with optional graded subdivision near the ends. For close interactions it interpolates the density to auxiliary integration nodes clustered about the closest point. The exterior representation is the double layer plus i k times the single layer, using GHOST's outgoing Hankel-of-the-second-kind sign. Full angular fields use one factorization, plane-wave right-hand sides, and matched-direction far-field projections. Neither algorithm uses reflection or rotational symmetry. The circle supplies an exact control. For related work on quadrature and established methods for corner singularities, see [Hao et al.](https://arxiv.org/abs/1112.6262) and [Helsing and Karlsson](https://arxiv.org/abs/1211.2467).

## Independent field checks

Each error below is the maximum absolute complex-field difference across all 360 angles divided by the peak reference amplitude. This metric detects phase errors and stays finite in nulls. It does not bound relative error or dB at each null. All fields used the same physical phase origin and the native bare amplitude B, with scattering width |B|²/(4k). No scaling or phase fitting was used.

* **Exact cylinder.** For a 55 mm-radius circle, the periodic method agreed with the independent Bessel/Hankel series in GHOST's validation module. At 4 GHz the fractional errors were 5.70e−7 with 24 nodes and 3.60e−12 with 32. At 15 GHz, 32 nodes failed with 109% error, 64 nodes gave 8.41e−7 and 96 gave 8.13e−15.
* **Analytic asymmetric curve.** For a translated, stretched contour with three nonsymmetric radial harmonics, 48 nodes at 4 GHz gave 6.80e−8 against 384-node plane-wave scattering. A separate physical check prescribed the exact boundary values from two unequal, displaced interior point sources and compared the resulting exterior amplitude to their closed-form far field. It gave 2.78e−8. At 15 GHz and 128 nodes the two errors were 2.24e−9 and 1.29e−8 respectively. The independent source problem checks the operator and projection. It uses different boundary data from the monostatic plane-wave problem.
* **Resonance.** At the first zero of J0, the first-kind single-layer circle matrix had condition number 4.86e15. The combined-field matrix gave 2.24. Both produced an accurate far field on these particular compatible incident data, illustrating why a small field residual alone cannot qualify a formulation.
* **Literal 24-edge contour.** Replacing the polygon by its smooth generating curve changed the 4 GHz monostatic field by 5.75%. The global periodic formula on the actual polygon still erred by 0.0945% at 768 nodes. The panel-local method on the same edges gave 0.0312% with 96 nodes, 0.00403% with 192 and 0.000305% with 864 graded nodes. The last GHOST refinement, 401 to 788 P1 panels, moved the field by 0.000235%. Errors versus the independent manufactured source at 96 and 192 collocation nodes were 0.00124% and 0.0000496%.
* **Sharp concave 9-edge polygon and 10 mm open slot.** Ungraded 36-node collocation gave 33.1% scattering error and 41.1% manufactured-source error, despite a 4e−16 linear residual. Applying order-six polynomials and two levels of panel grading gave 0.0908% scattering error at 216 nodes. Six levels, or 648 nodes, brought this to 0.00132%. The last GHOST P1 refinement, 609 to 1,187 panels, shifted its result by 0.00130%. Independent manufactured-source error at 648 nodes was 8.94e−8 as a fraction of peak. Increasing the near quadrature order from 24 to 40 changed the scattering error against GHOST from 1.3175e−5 to 1.3177e−5. At finer grading both solvers' own remaining discretization error matters. For example, the difference against the fixed GHOST reference was smaller at 756 nodes than at 864.

## Fresh-process timings

Both pathways started from the same geometry text per case, with identical vertices, 4 GHz, 360 distinct monostatic incidences, one CPU and one BLAS thread. Both include a condition estimate, linear residual, batched solves of up to 128 columns and physical complex output. Four processes per method and fixture were run in two balanced blocks. The numerical interval on GHOST encloses its existing combined-region assembly/solve/projection function. The candidate interval encloses panel assembly, LAPACK factor and condition estimate, RHS construction, solve, projection and residual. File-to-field additionally includes parsing and setup, but the research prototype supports and validates far fewer geometry/material cases. Imports precede the timer on both. These are cold single-solve costs after imports.

| Literal fixture and error budget | Method | Size | Achieved error | Median numerical time (range) | File-to-field median | Process peak RSS median |
|---|---|---:|---:|---:|---:|---:|
| 24 edges, 0.05% | GHOST P1 | 62 panels | 0.0244% | 160 ms (138–221) | 388 ms | 90.5 MiB |
| 24 edges, 0.05% | Panel Nyström | 96 nodes | 0.0312% | 40 ms (30–48) | 40 ms | 57.5 MiB |
| Slotted, 0.1% | GHOST P1 | 95 panels | 0.0688% | 202 ms (171–210) | 439 ms | 96.5 MiB |
| Slotted, 0.1% | Panel Nyström | 216 nodes | 0.0908% | 101 ms (99–103) | 101 ms | 60.4 MiB |

Reference errors were measured against finer runs on the identical edges. Both GHOST configurations achieved slightly more accurate fields than the candidate settings within the selected budgets. A GHOST panel and a collocation node need not correspond to the same storage or computational work. The absolute RSS includes interpreter, shared libraries and formulation infrastructure. GHOST mapped its bundled libghost_far.so and libghost_table.so. The candidate used compiled SciPy Hankel functions and LAPACK/BLAS. These small runs do not establish that the candidate uses less memory at large system sizes. Linux reported AMD EPYC 7763, NumPy 2.3.5, SciPy 1.17.0, four cgroup CPU cores across the environment and a 16 GiB memory ceiling. Each run here was pinned to logical CPU 2.

## Decision and reproduction

Preserve all submitted line segments. Compare the panel-based method to the existing backend on sharp corners and close interfaces using field refinement as well as exact solutions. Prioritize the TE Neumann and dielectric transmission equations, two-channel angular fields, closed-geometry resonance, thin coatings and material junctions before considering production. Any efficiency decision should include a matched-accuracy large case, fresh-process peak RSS and actual end-to-end dual-channel checks. Large N can shift the bottleneck from quadrature into dense LU. No production implementation or persistent storage is required by this study.

Run the following on Linux from this directory, with CHECKOUT pointing to GHOST main at 0ebf02758a37f65237cc5fbadea7dda5f31b1892. Choose an available CPU in place of 2 when needed.

```sh
export CHECKOUT=/path/to/GRIM
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
taskset -c 2 python experiment.py "$CHECKOUT"
taskset -c 2 python test_panels.py
taskset -c 2 python sharp_control.py "$CHECKOUT"
taskset -c 2 bash run_pairs.sh "$CHECKOUT" > pairs.jsonl
```

The three JSON files contain the resolution studies. The associated NPZ files store every complex field, including exact controls. The individual GEO files retain the exact submitted vertices and subdivision requests. `pairs.jsonl` contains every fresh-process timing, peak RSS, errors and mapped GHOST native libraries. In `results.json`, a zero for the asymmetric 384-node plane-wave reference is by construction. Its manufactured-source error is independent.
