# Scalar TM candidate at matched complex-field tolerances

A scalar Nyström discretization of the exact straight-edged PEC geometry was faster on both tested shapes at 0.01% and 0.001% of peak complex-field amplitude. The measured numerical-stage advantage ranged from **1.36× to 4.52×**, depending on geometry, requested error and choice of mesh. The strongest tight-tolerance comparisons attained nearly identical actual field error. These are fixed-frequency, single-polarization timings after choosing the mesh using reference results. A user-facing automatic method would also spend time choosing and verifying that mesh.

At 4 GHz we solved every monostatic incidence angle from 0 to 359° on the same two literal polygon boundaries as the original experiment. The first has 24 unequal edges and the second has nine edges and a narrow concave slot. Both codes read the same coordinates. GHOST used single-polarization TM, specified P1 meshing, Dense, double precision, RHS compression off, 128-column batches, condition estimation and its strict quality gate. Nyström used the scalar combined-field operator from `../alternative/panelized.py`, LAPACK LU, condition estimation, 128-column batches, original-equation residuals and far-field projection. A single process ran per trial, pinned to CPU 0 with one numerical thread. Inputs, matrix assembly, solve, field computation and error checks were freshly computed each time.

## Matched observations

Error is the maximum over 360 angles of the complex-amplitude difference, divided by the peak reference amplitude. The table quotes the largest error against all the references listed below. It does not measure relative error at each angular null. Times are medians of three fresh processes. “Numerical” measures the formulation call in GHOST and assembly through final field and residual in Nyström. “File to field” begins after the shared module imports, before reading the geometry. It includes the public GHOST input and validation path. The prototype supports only this class of scalar single-body problem. Whole-process peak RSS includes Python and scientific modules in both arms. Measurements were taken on a Linux AMD EPYC 7763 host.

| Geometry, maximum error | GHOST panels / Nyström nodes | Observed error, GHOST / Nyström | Numerical seconds, GHOST / Nyström | GHOST time ÷ Nyström | File to field, s | Peak RSS, MiB |
|---|---:|---:|---:|---:|---:|---:|
| Unequal polygon, 1e−4 | 86 / 144 | 9.88e−5 / 9.56e−5 | 0.222 / 0.049 | 4.52× | 0.476 / 0.050 | 97.2 / 58.9 |
| Unequal polygon, 1e−5 | 254 / 312 | 9.41e−6 / 9.32e−6 | 0.451 / 0.149 | 3.03× | 0.669 / 0.149 | 98.3 / 63.1 |
| Sharp slot, 1e−4 | 350 / 540 | 9.62e−5 / 5.48e−5 | 0.666 / 0.490 | 1.36× | 0.920 / 0.491 | 99.7 / 71.8 |
| Sharp slot, 1e−5 | 1,115 / 756 | 9.15e−6 / 8.41e−6 | 3.187 / 0.869 | 3.67× | 3.547 / 0.870 | 142.7 / 82.6 |

The numerical time ranges across the three trials did not overlap for any of these four choices. On the closest timing comparison, the slot at 1e−4, GHOST took 0.648–0.685 s and Nyström took 0.436–0.500 s. Both still build a fully populated matrix in this study. Smaller resident sets in these small trials do not establish an asymptotic memory improvement.

## Why the mesh search changes the conclusion

First we chose the smallest GHOST and Nyström configurations on the original experiment grid whose fields met the same target against every reference. Repeating these pre-existing configurations in alternating order gave the following results.

| Geometry, target | GHOST input subdivision / Nyström order, grading depth | Numerical seconds, GHOST / Nyström | Time ratio |
|---|---|---:|---:|
| Unequal polygon, 1e−4 | 4 / 6, 0 | 0.233 / 0.049 | 4.73× |
| Unequal polygon, 1e−5 | 16 / 6, 3 | 0.724 / 1.095 | 0.66× |
| Slot, 1e−4 | 64 / 6, 5 | 1.256 / 0.490 | 2.56× |
| Slot, 1e−5 | 128 / 6, 7 | 3.275 / 0.869 | 3.77× |

On the tight unequal polygon the archived 576-node variants just missed the threshold. That left an 864-node candidate, and GHOST won. On the same boundary an ungraded Nyström order of 12 still misses at 1.20e−5, whereas order 13 passes at 9.32e−6 with 312 nodes. GHOST input subdivision 9 misses at 1.14e−5; subdivision 10 passes at 9.41e−6. Matching these settings removes the artificial reversal. For the slot at 1e−4, a jump from GHOST subdivision 32 straight to 64 inflated the advantage. Subdivision 36 passes at 9.62e−5 and nearly halves GHOST's elapsed time relative to subdivision 64. Subdivision 35 was borderline by the uncertainty test below. For the slot at 1e−5, GHOST subdivision 120 meets the target against all four references. These are the tested configurations, not lower bounds on the work either method could take after further tuning. An automatic selector that wastes effort on the wrong refinement can readily erase the advantage.

## Reference uncertainty

There is no analytic plane-wave answer for these two polygons. Accuracy classification uses numerical agreement across discretizations; it does not prove an error bound. For the unequal polygon we added a 1,558-panel GHOST reference at subdivision 64 and an independently discretized 1,920-node Nyström reference at order 8, grading depth 5. Their maximum difference was 6.48e−8; the previous GHOST subdivision 32 differed from subdivision 64 by 5.38e−7. Every chosen mesh met its target against all three.

For the slot we used the cross-check's 2,349-panel GHOST reference at subdivision 256 and 972-node Nyström reference at order 6, depth 9. Those happened to agree to 1.59e−7. Refining again to order 6 depth 11 (1,188 nodes) and separately increasing order to 10 at depth 9 (1,620 nodes) moved the answer. The latter two differ by 1.61e−7, and the depth-11 result differs from GHOST subdivision 256 by 1.27e−6. This directly demonstrates why the earlier 1.59e−7 cross-method agreement should not be quoted as reference accuracy. All chosen meshes passed against all four, including those two further refinements. GHOST slot subdivision 112 at the 1e−5 target is **unresolved**: 8.78e−6 against GHOST 256, 9.89e−6 against order 10, and 1.005e−5 against order 6 depth 11. At 1e−4, subdivision 35 has only 1.76e−7 margin against the most demanding reference, comparable to the latest 1.61e−7 change; subdivision 36 gives appreciably more margin. There is no claim below the 1e−5 target.

## Reproduction

Run in this directory with the adjacent `alternative` and `nystrom-crosscheck` evidence directories present. `main` was at `0ebf02758a37f65237cc5fbadea7dda5f31b1892`. Python dependencies were NumPy 2.3.5 and SciPy 1.17.0. Numerical scripts use CPU 0. The archived source and reference files are only read.

```bash
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
bash refs.sh /path/to/main
python candidates.py
bash repeats.sh /path/to/main
python analyze.py
bash mesh_spacing.sh /path/to/main
bash quantize.sh /path/to/main
python summarize_spacing.py
```

`selection.json` gives every original configuration against all the finer references. `summary.json` gives the repeated comparisons on the original mesh grids. `spacing_results.json` includes all added controls, timings and reference discrepancies. Each fresh run has its 360 complex field values in a corresponding NumPy file. Every repeat of an original-grid setting reproduced its archived field within 3e−14 of peak amplitude. The experiments do not cover TE, dielectrics, transmission interfaces, 3-D, other frequencies, electrically large objects or independent hardware.
