# Physical accuracy and mesh dependence

[Report](README.md) · [Complete physical comparisons](tables/physics.md) · [Original snapshots](snapshots.json) · [Reference method](METHOD.md#physical-reference-scope) · [Algebraic audits](tables/accuracy.md)

The dense and compressed paths use the same finite geometry and discretization for an algebraic audit. They can agree closely while both differ from the continuum field. A mesh refinement study and a separate analytical reference distinguish those questions. All primary residual and field decisions still use the specified same-mesh comparison.

## Square coating with fixed materials

The original coated PEC square uses a relative permittivity of 2.8 − 0.06i and unit relative permeability. This study keeps the boundary, 1 GHz excitation and P1 order fixed. The two contours have equal requested subdivisions. The primary `coatLarge` is the 480 setting. The finest grid uses 960 per side and 11,600 solver unknowns. Each process uses four threads. The two gap columns are the maximum absolute complex difference between the dense field and the 960 dense field, divided by the latter's peak.

| Per side | VV gap | HH gap | Weighted support HH max E | HH E misses | Tight support HH max E |
|---:|---:|---:|---:|---:|---:|
| 120 | 6.529e−6 | 2.602e−6 | 2.450e−13 | 0 | 1.640e−13 |
| 160 | 4.135e−6 | 1.641e−6 | 3.374e−13 | 0 | 2.081e−13 |
| 240 | 1.952e−6 | 7.073e−7 | 3.651e−13 | 0 | 2.134e−13 |
| 320 | 1.167e−6 | 4.191e−7 | 4.371e−13 | 0 | 2.770e−13 |
| 400 | 7.562e−7 | 2.705e−7 | 4.670e−13 | 0 | 2.850e−13 |
| 440 | 6.192e−7 | 2.215e−7 | 4.556e−13 | 0 | 2.615e−13 |
| 480 | 5.103e−7 | 1.827e−7 | 5.387e−13 | 0 | 2.700e−13 |
| 520 | 4.222e−7 | 1.515e−7 | 6.206e−13 | 0 | 3.930e−13 |
| 600 | 2.893e−7 | 1.048e−7 | 8.638e−13 | 0 | 4.075e−13 |
| 640 | 2.383e−7 | 8.696e−8 | 1.00483e−12 | 21 | 4.013e−13 |
| 720 | 1.575e−7 | 5.879e−8 | 9.592e−13 | 0 | 4.505e−13 |
| 800 | 9.723e−8 | 3.776e−8 | 1.714e−12 | 361 | 4.563e−13 |
| 960 | Reference | Reference | 1.752e−12 | 361 | 4.931e−13 |

The relative dense gaps decrease along the measured refinement series. The observed orders over 120 → 240 → 480 are 1.675 VV and 1.853 HH. Over 160 → 320 → 640 they are 1.683 and 1.879. Over 240 → 480 → 960 they are 1.499 and 1.522. The changes in order argue against extrapolating a precise continuum error. The 480-to-960 gap is several orders larger than the algebraic field discrepancies of the passing compressed paths. [Dense curve changes](results/physics/refinement.csv)

The original mesh and support studies have two completely independent reference solves at each of 160, 240, 320, 400, 440, 520 and 600. Their fields and dense solution hashes agree exactly at those shared densities. The finest grid is only a comparison point. Its distance from the exact square solution is unknown.

### A finer mesh can worsen the algebraic fit

For each of 640, 720, 800 and 960, turning compression off and solving the weighted system directly gives the same HH E counts as support QR. On the 800 and 960 grids the retained-system contribution is at most 3.62e−16 with support QR. The fitted operator contribution reaches 1.714e−12 and 1.752e−12. All four P1 refinements pass P and F with weighting, and tight support passes all three gates. Neither favorable physical convergence nor a passing 480-grid audit qualifies the fitted matrices on the finer grids.

[640 audit](results/columns/dense640-lu.csv.gz) · [720 audit](results/columns/dense720-lu.csv.gz) · [800 audit](results/columns/dense800-lu.csv.gz) · [960 audit](results/columns/dense960-lu.csv.gz)

### Is the 640 crossing accumulation noise?

The weighted-support misses at 640 run from 120° through 140° inclusive. The same matrix, RHS, original solution and dense comparison were replayed for five directions around the endpoints and peak. The following E values divide by the same 1e−12 limit for readability. The second calculation recomputes all 7,752 row products with compensated summation. The original decisions are retained.

| HH angle | Ordinary audit / limit | Compensated / limit | Result |
|---:|---:|---:|---|
| 119° | 0.99955740 | 0.99955712 | Pass |
| 120° | 1.0004557 | 1.0004559 | Fail |
| 130° | 1.0048316 | 1.0048307 | Fail |
| 140° | 1.0008398 | 1.0008397 | Fail |
| 141° | 0.99996120 | 0.99996165 | Pass |

The largest absolute change in E is less than 9.5e−19, well below even the smallest distance from the limit in these probes. At 130° the compensated retained and operator magnitudes are 3.128e−16 and 1.004825e−12 with support. The off-path E is 1.004825e−12, and tight support E is 3.994e−13. The failure reflects a distributed residual. The largest 942 rows account for half of E, and 2,600 unexcited rows account for 70.2% of it. A check of the largest row alone would miss the aggregate magnitude. The [portable row data](results/refinement/probes.csv) and [85-digit verifier](scripts/verify_precision.py) cover all seven probes.

### Adjacent meshes and a second thread budget

All 722 columns were rechecked in direct weighted, support weighted and support tight runs. Only weighted HH E exceeds a limit. The two weighted paths have the same counts at each setting. The ranks and coefficient requests in this table are for weighted support.

| Per side | Unknowns | Threads | Max rank | Coefficient requests | Weighted peak E | Tight peak E | Weighted HH failing angles |
|---:|---:|---:|---:|---:|---:|---:|---|
| [620](results/columns/near620t4-lu.csv.gz) | 7,512 | 4 | 39 | 15,416,158 | 1.02608e−12 | 4.0308e−13 | 99°–144° (46) |
| [639](results/columns/near639t4-lu.csv.gz) | 7,740 | 4 | 38 | 15,844,374 | 8.77076e−13 | 4.2078e−13 | None |
| [640](results/columns/dense640-lu.csv.gz) | 7,752 | 4 | 39 | 15,818,831 | 1.00483e−12 | 4.0127e−13 | 120°–140° (21) |
| [640](results/columns/near640t1-lu.csv.gz) | 7,752 | 1 | 39 | 15,818,831 | 1.00483e−12 | 4.0127e−13 | 120°–140° (21) |
| [641](results/columns/near641t4-lu.csv.gz) | 7,764 | 4 | 38 | 17,660,137 | 8.90664e−13 | 2.8385e−13 | None |
| [660](results/columns/near660t4-lu.csv.gz) | 7,992 | 4 | 39 | 16,846,557 | 1.03289e−12 | 4.1691e−13 | 101°–157° and 291°–323° (90) |

At 640 the three compressed paths give identical coefficients, retained residuals and fields across the two thread budgets. The dense solutions have different hashes, but the peak-normalized change to the reference field is only 5.436e−15 VV and 2.165e−15 HH. No gate decision changes. Both immediately adjacent meshes pass at four threads. Neither subdivision count nor the cost of operator construction gives a monotonic measure of the error.

## Coated PEC cylinders with a known complex field

At 1 GHz the outer and inner radii are 50 and 40 mm. The coating has relative permittivity 2.8 − 0.06i. The magnetic case changes relative permeability from 1 to 1.3 − 0.02i. Independent series solutions give the complex backscatter at all directions. The solver still assembles the full polygon, excites all 361 angles and computes both polarizations. These comparisons include finite chord and P1 discretization errors.

The table shows the largest dense field error divided by the exact complex amplitude magnitude. The last row gives the observed order for the final doubling. Every compressed trace is also compared directly to the series in the [full table](tables/physics.md).

| Sides per contour | Unit μ VV | Unit μ HH | Magnetic VV | Magnetic HH |
|---:|---:|---:|---:|---:|
| 64 | 1.5005e−4 | 1.4668e−3 | 1.3316e−4 | 1.3809e−3 |
| 128 | 3.8233e−5 | 3.6875e−4 | 3.5335e−5 | 3.4769e−4 |
| 256 | 9.6448e−6 | 9.2445e−5 | 9.1258e−6 | 8.7238e−5 |
| 512 | 2.4219e−6 | 2.3144e−5 | 2.3202e−6 | 2.1850e−5 |
| 1,024 | 6.0683e−7 | 5.7899e−6 | 5.8503e−7 | 5.4675e−6 |
| Order | 1.997 | 1.999 | 1.988 | 1.999 |

The six compressed requests per mesh were standard ordinary and support, weighted off, ordinary and support, and tight support. All four improved requests pass every original same-mesh check. At 512 sides standard has 87 and 163 HH E failures on the respective materials under either QR method. At 1,024 sides it has 361 on each. The largest weighted-support F over the ten meshes is 4.242e−12 on the magnetic 512-sided mesh. At that resolution the magnetic HH error against the continuum is about 2.19e−5. Close agreement with a same-mesh solve leaves a separate physical error to assess.

**Actual backend matters.** At 64, 128 and 256 sides the factor is tiled. The first two sizes solve all 722 right-hand sides. The third uses ordinary QR for two batches, with 590 solved columns overall and zero reduced proposals even when the patch is enabled. At 512 and 1,024 sides the H-matrix path executes two and four support reductions, respectively, with 1,024 and 4,096 skipped row occurrences and 552 and 70 solved columns. No full retry occurs. Counts are per material. Only those last two sizes test the H-matrix fitting choices with active support QR.

[Complex series values](results/physics/series.csv) · [All 140 numerical curves](results/physics/polygon.csv) · [Analytic verification](scripts/verify_physics.py)
