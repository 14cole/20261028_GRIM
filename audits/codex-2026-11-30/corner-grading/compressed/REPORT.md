# Compressed on strongly nonuniform corner panels

A matched-size experiment found that stronger corner grading made a larger fraction of the geometry admissible for far-block compression, while increasing the retained operator, peak process memory and typical rank. A geometric admissibility win alone is insufficient evidence of an efficiency win. Grading did improve field agreement on this synthetic dielectric. Moderate and strong grading both met the recorded accuracy target and their tiny relative ordering is unresolved.

## Method

The new literal dielectric has eight unequal polygon sides and two reentrant turns defining a recessed side. Its extent is 148 × 101 mm. Relative permittivity is 3.4 − 0.19i and relative permeability is 1.06 − 0.018i. The input is in metres. The runs requested both polarizations at 4 GHz and all 180 monostatic angles 0°, 2°, …, 358°. The same exact straight boundaries and material appeared in all meshes. A standalone check projects the segment endpoints and midpoints onto the original sides and verifies loop closure, winding, area and perimeter at roundoff.

The main comparison uses 64 intervals on each original edge, P2 functions, and three geometric end layers at each physical vertex. On a side the interior intervals have weight 1. The three end intervals nearest each physical vertex have weights r³, r², r, respectively, normalized so all interval lengths on a side sum to the original side length. r=1 gives uniform intervals on each edge. With r=0.25 the shortest input interval is 7.67 µm and the longest is 2.28 mm. The input does not grade around added collinear break points. The shipping mesh planner still adds some subdivisions. With equal inputs of 512 primitives the production mesh reached 524, 534 or 543 panels; a separate uniform input with 530 primitives produces exactly 543 panels (2,172 unknowns), matching the strong graded system. The mesh-count calibration observed only the native mesh before matrix construction.

All jobs ran in separate Linux x86-64 processes on one pinned CPU and one BLAS thread with the shipping 2-D public solver, its discrete quality and condition checks, and specified geometry. Time starts before reading and parsing the .geo file and ends after GHOST writes the .grim result. Peak RSS includes imports; wall time excludes imports. The physical fields and full native metadata accompany each run. The compressed hierarchy's bounding boxes are enlarged by maximum basis support in each cluster; eta was 1.0 and the leaf size 256 in all main cases. A separate untimed-for-analysis diagnostic wrapped the native partition to count real far and near cluster pairs and their dense-equivalent entry coverage. Resource timings in the tables exclude the instrumented runs.

## Equal matrix size

For 2,172 unknowns and locked physical geometry, the 0.25 graded and matched uniform runs both built genuine H-matrices. All angular solves passed the production gate. The geometry was shared across the two polarizations. The geometry-query coefficient count includes near and far sampling effort. Admissible area is the number of original matrix positions belonging to geometrically far pairs divided by n². It is independent of whether the implementation stores a far interaction list densely or at low rank.

| Diagnostic | Uniform | Grade 0.25 |
|---|---:|---:|
| Geometrically far / near pairs | 112 / 114 | 120 / 106 |
| Geometrically admissible area | 55.46% | 58.59% |
| Coefficients queried / n² | 71.27% | 72.00% |
| Retained low-rank / dense far interaction lists, per polarization | 20 / 2 | 15 / 7 |
| Mean retained far rank, TE / TM | 25.95 / 25.20 | 27.53 / 26.93 |
| Maximum retained far rank, TE / TM | 38 / 38 | 40 / 39 |
| Retained H-matrix, TE / TM, MiB | 43.64 / 43.41 | 46.57 / 46.40 |
| Shipping maximum condition estimate | 12,544 | 23,933 |
| Relative complex-field discrepancy, TE / TM | 1.30e−5 / 6.48e−6 | 2.69e−6 / 1.24e−6 |

At fixed n, ~6.7% more operator memory and a near-doubling of the estimated condition were observed with strong grading. Fewer interactions in the geometrically near set did not translate into lower storage. More far lists ended up dense, and the retained low-rank lists needed higher ranks. All runs reported zero dense preconditioner fallbacks and zero GMRES columns at this size. An inverse preconditioner upgrade was possible and its separate stage bytes and actual max ranks are archived. The samples verify the numerical operator on selected exact rows. The angular field comparisons independently test the complete candidate against the reference.

## Angle-wise results and reference uncertainty

A separate, uniformly subdivided P3 Dense reference family used 1,992, 3,144 and 4,326 unknowns and independent unsegmented input sides. The last change was 3.72e−6 TE / 1.42e−6 TM of peak amplitude over 180 angles. The metric uses the maximum magnitude of complex difference per polarization divided by the peak reference amplitude for that polarization. Every mandatory production run met the registered 1e−4 target against the finest reference. GHOST's automatic mesh certification was outside this experiment.

With an identical count of submitted subedges per edge, uniform, 0.5 and 0.25 grading gave TE/TM discrepancies of 9.78e−6 / 5.87e−6, 2.66e−6 / 1.29e−6 and 2.69e−6 / 1.24e−6. The graded errors are on the scale of the reference convergence change. These data cannot establish that 0.25 improves on 0.5. Dense and Compressed on exactly the same P2 mesh agreed to 3.36e−12 of channel peak or better. A separate degree of freedom calibration giving the uniform method as many unknowns as the strong graded method also satisfied the requested target.

## Time, memory and second hierarchy size

The balanced equal-size rotation ran strong, uniform, uniform, strong with a fresh process for every solve. The wall-time ranges overlap and switch order. Median file-to-field time differed by only 2.4% and median CPU time by 2.5%, below the preregistered 10% timing threshold. Peak RSS was reproducibly 8.4 MiB (3.4%) higher on the strongly graded mesh. Four earlier timed samples in two homogeneous blocks had larger wall-time variation; they are archived separately. All repeats produced the same complex fields within roundoff. These small tests do not yield a general wall-time benefit from grading.

| Ordered comparison | Unknowns per polarization | Wall samples, s | CPU samples, s | Peak RSS samples, MiB |
|---|---:|---|---|---|
| Matched uniform | 2,172 | 13.88, 14.38 | 11.88, 11.66 | 247.8, 247.6 |
| Matched 0.25, three layers | 2,172 | 12.06, 15.53 | 10.95, 11.99 | 256.0, 256.1 |
| Larger uniform | 3,652 | 35.98, 26.55 | 19.48, 20.34 | 439.9, 439.8 |
| Larger 0.25, four layers | 3,744 | 41.17, 29.80 | 20.48, 22.12 | 454.4, 461.9 |

In the second size pair each original side produced 112 input intervals. Four end layers at 0.25 brought the smallest input interval down to 1.07 µm. Input geometry count was held fixed, but shipping produced 913 vs 936 panels. The maximum far rank **fell** from 41 / 40 to 38 / 38 for TE / TM. Geometrically admissible fraction fell from 57.8% to 57.0%, queried coefficient fraction was 58.6% for both, and retained TE operator size went from 105.1 to 110.8 MiB. The largest condition estimate rose from 29,431 to 55,829. CPU and memory both increased, with 2.5% more final unknowns; the timing ranges overlap. This second experiment cannot attribute all differences to grading alone. All larger fields passed the 1e−4 target, with differences on the scale of the remaining reference drift. Every timed Compressed solve in this study used the hierarchical operator, ran the configured discrete checks, and reported zero dense preconditioner fallbacks and zero GMRES columns.

For this geometry and a 1e−4 target, even the reference-family P3 level with 1,992 unknowns finished in 5.31 s / 234 MiB and agreed within 1.05e−5 of the finest field. This is an observed fixed-mesh run on one host. Neither its mesh selection nor an Automatic convergence search was charged here. Native geometry parsing and field export were included in every timed run.

**Decision.** Use corner grading where field convergence demonstrates a benefit. A ratio of 0.5 with three geometric layers was enough on this dielectric. The stronger rule improved neither measured target compliance nor resolved relative accuracy. Its cost and even the direction of the rank change depended on the resulting cluster tree. Retain both the original-equation checks and independent physical mesh refinement, and compare the actual admissible area, sampled entries, low-rank ranks and dense far lists together when reviewing Compressed.

## Reproduction

Use code from main at 0ebf02758a37f65237cc5fbadea7dda5f31b1892. From this folder in a working copy with fresh raw output folders, run the commands below. Existing completed runs are skipped.

```bash
export CHECKOUT=/path/to/20261028_GRIM
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python fixtures.py
CPU=3 bash run.sh "$CHECKOUT"
CPU=3 bash extra.sh "$CHECKOUT"
CPU=3 bash larger.sh "$CHECKOUT"
CPU=3 bash interleave.sh "$CHECKOUT"
python summarize.py
python verify.py
```

The input files, raw complex fields, native hierarchy diagnostics, reference decisions, per-run resource records and independent partition counts are included. The measured sizes only establish behavior on one compact homogeneous dielectric boundary, one host and this range of cluster trees. A 32 GB desktop and Windows were not tested.
