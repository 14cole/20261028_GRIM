# New backends for the 2D solver at a relaxed tolerance

> **Draft.** The benchmarks are being repeated with the current code. Sections marked *pending* have no numbers yet, and
> the charts follow with them.

**Question.** The 2D solver holds its matrix to about 1e-12. If the answer only has to be within 0.0001 dB, how much
memory and time can a looser tolerance or another backend save?

**Answer.**

*Pending: answer.*

`GHOST_COMPRESSED_FORMAT=skeleton` selects the new solver when the factorization is `compressed` (or Automatic picks it).
It is opt-in. Without the variable the results are bitwise the same as before.

```text
GHOST_COMPRESSED_FORMAT=skeleton      # use it
GHOST_SKELETON_TARGET_DB=1e-4         # accepted error estimate, for fields within 60 dB of the peak
GHOST_SKELETON_TOLERANCE=1e-10        # interpolation tolerance of the first attempt
```

## Results

*Pending chart: peak memory and wall time.*

361 monostatic angles, both polarizations, P1 elements at the default 20 panels per wavelength. `airfoil:3` is
`ghost_backend/airfoil.geo` at 3 GHz. The shapes in the first tables come from `scripts/benchmark_twod_asymmetric.py`, the crowded ones
from `harness.py`. Every run is a fresh process, one at a time on a 4-core machine. MiB is the peak memory of the whole
process, of which Python, NumPy and the geometry take about 110. dB is the largest level error against dense LU within
60 dB of the peak. Where dense LU does not fit, the default H-matrix is the reference. The factors compare the skeleton
solver with the default backend, at one thread with 64 angles at a time.

*Pending: tables.*

"64 angles at a time" is the default backend with `angle_batch_size=64` instead of 256. That is the fair comparison,
because the skeleton solver never takes more than 128. "Loosened" also has its tolerance at 1e-8 and four other constants
changed (`loosened.py`). "Single precision" is the prototype of [`tracks/single`](tracks/single/REPORT.md).

## What a looser tolerance gives the present backend

Little on its own. From 1e-12 to 1e-8 the peak falls by 1 to 16 % at equal batch size on six cases, because the near
field and the workspaces do not depend on the tolerance. `blob:34` is the exception (26 %). Other gains came from the
memory plan, not from the accuracy:

* Smaller angle batches (64 instead of 256) save 15 to 30 % on several cases and nothing on `blob:34`. The fields do not
  change. **This could be adopted for the default backend independently of this study.**
* One exact sample row per leaf grows with the square of the unknowns: 222 MiB per polarization on `airfoil:10`, where
  64 rows take 56 MiB. Fewer rows are a weaker check.
* At 1e-7 the target is missed: 2.1e-3 dB on `slabs4`, 1.6e-4 dB on `airfoil:3`. The quality gate does not notice,
  because it bounds residuals and not levels.
* Single precision with a tolerance of 1e-9 is the strongest variant of this backend. It misses 1e-4 dB in some nulls
  deeper than 60 dB (1.6e-4 dB on `airfoil:5` with 1801 angles), and it has no estimate of its error.

So the tolerance is indeed tighter than the answer needs, but it is not what costs the memory. Storing the operator is.

## The skeleton solver

The code is in `ghost_backend/compressed/skeleton.py` (solver), `skeleton_functionals.py` (what an unknown radiates and
receives) and `skeleton_fields.py` (settings, acceptance, memory plan, fallback).

1. Every coefficient between separated panels is a sum over the media of `R G C`: Green function between Gauss points,
   with a receiving and a radiating functional per unknown. This holds for all formulations of the 2D solver that are
   built from coefficients.
2. The unknowns are divided into a tree of clusters. The field that everything else can produce inside a cluster is
   smooth. Its values and slopes at a few *skeleton points* determine it. A pivoted QR picks the points, tested against
   a circle of sources around the cluster and the panels inside that circle. The points depend on geometry and
   wavenumber only, so both polarizations, rows and columns share them.
3. The size of a cluster's description depends on where the tree cuts. Two panels of lengths a and b that face each other
   across a medium at distance d cost about ab/d² functionals when a cut separates them. Every cut is the cheapest of six
   directions near the median. A coated body is cut across its layers and not between them. This halved memory and time
   for coated bodies, stacks and combs, and made the cost independent of the orientation of the scene.
4. A cluster is reduced to a relation between the field `f` arriving at its points and the sources `q` that replace it.
   The obvious form `q = S f` breaks down when a cluster is close to a resonance of its own. The solver keeps
   `A q + B f = 0` as `[I X]`, with the pivoting free to choose which of `q` and `f` it solves for.
5. Two children merge through one kernel evaluation per pair of points. Surplus sources are eliminated by LU.
6. Panels that touch or nearly touch across a cut use true Galerkin coefficients. These, the leaf blocks and the couplings
   between the sampled unknowns (below) are the only coefficients that are ever computed.
7. Plane waves and far fields are a field and a source of the exterior medium, so they are known at the skeleton points.
   The amplitudes come out of the last merge. Nothing goes back down the tree, and no matrix, factor or density is kept.
   The tree is processed depth first, so the memory is that of one path plus the last merge.

A cluster needs about as many points as its size in wavelengths demands, and few more for accuracy. That is why the
default tolerance is 1e-10 although 1e-4 dB would allow much less: a decade costs only a few percent of the memory.
**So the loose target is not where the savings come from.** They come from never storing the operator. The loose target is
what makes a solver without a stored operator and without refinement acceptable.

*Pending chart: error and memory against the tolerance.*

*Pending: sweep.*

## How the error is controlled

The solver keeps 64 of the unknowns ("tracers") through all merges, and up to 64 more at junctions of three or more
contours and at the ends of sheets. For these it compares what the skeleton points represent with true coefficients and true
plane-wave moments. Two first-order estimates turn the differences into an error for every field:

* The **sampled** estimate adds up the effect of the differences with their signs.
* The estimate **from norms** does not count on cancellation. It is about the largest effect that errors without any order
  can have on a field: the root of the number of unknowns times the root of the sum of the squared products. (The plain
  sum of the magnitudes would be 10 to 20 times larger.) A sharp resonator may hold no tracer, so four random loads and
  four random sums over *all* unknowns are carried through the merges as well. They tell the norms of the solution and of
  its adjoint. The part of these norms that the tracers do not account for meets errors of average size. An allowance for
  rounding is included.

A solve is accepted if ten times the first and five times the second estimate are below 1e-4 dB, the inverse changes by
less than a tenth (by norms from the same sums), the sampled residual passes the quality gate and no elimination has a backward error above
1e-11. Otherwise it is repeated once with more Gauss points and a tolerance of 1e-11. If that is not enough, the default
backend takes over and the run says so. The same happens if a requested condition number comes within a factor of four of
the limit of the quality gate, because that number is sampled too.

Both are estimates and not bounds. The factors come from the random scenes below. The second estimate was added after a
reviewer had built a resonator that the first one missed by a factor of 1,200.

*Pending chart: true error against the estimate.*

| family | scenes | compared with dense LU | served by the skeleton solver | median error, dB | 99 % | largest | above 1e-4 dB | above the estimate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| bodies of all kinds | 300 | 278 | 298 | 1e-09 | 7e-08 | 2e-07 | 0 | 0 |
| arrays of small bodies | 120 | 115 | 120 | 5e-10 | 5e-09 | 1e-08 | 0 | 0 |
| uneven panels | 300 | 295 | 295 | 2e-10 | 6e-09 | 5e-08 | 0 | 0 |
| walls about one panel thick | 300 | 292 | 285 | 1e-09 | 3e-06 | 6e-06 | 0 | 0 |
| weak foam tubes and tiny bodies | 200 | 194 | 123 | 3e-07 | 6e-06 | 7e-06 | 0 | 0 |
| near a resonance (seed 150) | 9 | 9 | 9 | 8e-09 | 1e-08 | 1e-08 | 0 | 0 |

The errors are those of the scenes that the skeleton solver served. It served 1,130 of 1,229 scenes, 38 of them with the
second solve. 1,096 were small enough (2,600 unknowns) to compare with dense LU. Where the error exceeded 1e-9 dB it was at
most 0.44 times the solver's own estimate with its safety factors, and usually a few percent of it. 91 scenes went to the
default backend. 8 failed: two are not valid input, and six are tiny dielectric bodies on which the default compressed
backend does not converge, with or without this solver in front of it. The sampled condition number was 0.27 to 3.4 times
the exact one, with a median of 1.00.

`fuzz.py` draws the scenes: up to three conductors, impedance bodies, dielectrics, layered and coated bodies and sheets
with random corners, materials, gaps down to 0.002 wavelengths and elements P1 to P3; arrays of small bodies; bodies
whose sides have stretches of panels up to 40 times shorter than their neighbours; walls and slots about one panel thick;
and scatterers so weak that rounding counts. `results/random.jsonl` has one line per scene.

Two things to know when using it:

* **The mesh is a larger error source than the solver.** P1 at 20 panels per wavelength differs from a fine P3 solution by
  7e-5 to 1.4e-2 dB on the test cases. All errors on this page are against dense LU on the same mesh. They say how well the
  discrete equations are solved, not how close the result is to physics.
* Some scenes are left to the default backend: sharp resonances, and thin lossless walls many wavelengths long whose
  fields react strongly to small errors. A double coating 0.05 wavelengths thick around a body of 20 wavelengths was
  solved twice and then handed over, which costs the time of both solvers. `layers:2` below needs the second solve.

## Memory plan

The solver has its own plan (`skeleton_v1`): it builds the tree and predicts the functionals of every pair of clusters from
their contours, wavenumbers and distances. The plan is revised before any merge that turns out larger. *Pending: plan.*

If the plan does not fit the reservation, or exceeds that of the default backend, the solver uses fewer threads. Threads
also wait for each other when a merge turns out larger than planned. If one thread does not fit either, the default
backend takes the job. A submission forecast still prices the default backend.

*Pending: crowded.*

## What did not work

| Idea | Outcome |
|---|---|
| Single precision inside the skeleton solver | Relations in complex64 miss the target near nulls. |
| Single precision for the dense matrix | A matrix rounded to complex64 but factored in double stays within 7e-5 dB on three cases and fails on others. It halves the matrix only. |
| Block low-rank LU in mixed precision | 3 to 31 % less memory than the default backend at equal batch size and threads. No setting met the target on every case, and its residual did not reveal the misses. |
| Looser quadrature | Saves no memory and little time. The rules are finer than needed (800 points for touching pairs), but near pairs are few. |
| Compiled block engine for the coefficients | 3 to 12 times less CPU time for the coefficients, 1.05 to 1.9 times less in total. Not adopted, as it needs a C compiler. |
| A certificate for relaxed H-matrix solves (128 exact rows) | Covered the true error in all 36 runs, but up to 28 times too large. It could not certify `slabs4` at 1e-8, and costs 27 to 60 % more CPU time. |
| Butterfly, directional and characteristic-basis methods | Rejected after a literature survey. They pay off at electrical sizes far above these. |
| Scattering matrices `q = S f` | Lose digits near resonances of a cluster. Replaced by the relation in step 4. |
| Fewer Gauss points as candidates for skeleton points, without a check | Broke the accuracy of leaves with short panels. The solver now takes three per distant panel, and all of them where three do not determine its moments. |
| Smaller leaves, narrower sketches, more cut directions, a wider choice of cuts, allocator settings, threaded BLAS in the last merges | No gain, or less memory for more time. |

Each track kept a report in [`tracks/`](tracks/). They are laboratory notes: paths in them point to a scratch directory
that no longer exists, and their timings were taken on a busy machine. Two agents who had not taken part repeated the runs
and corrected several claims in [`tracks/VERDICTS.md`](tracks/VERDICTS.md). Where a report and a verdict differ, the
verdict counts.

## Reviews

Independent agents tried to break the solver six times. A second agent tried to refute every finding. What stood was
fixed or is stated on this page, and `tests/test_twod_skeleton.py` covers the fixes.

*Pending: reviews.*

## Credits

The solver combines published ideas: recursive skeletonization (Martinsson and Rokhlin 2005; Ho and Greengard 2012),
scattering matrices of corners and clusters (Bremer 2012; Bremer, Gillman and Martinsson 2015) and the recursive T-matrix
algorithms of Chew. The papers were not available in full, so none of their tables were used. The implicit relation, the
points shared by polarizations, rows and columns, and the elimination of far fields without a downward pass were worked
out here. Describing each unknown by its functionals on Gauss points was suggested by the earlier nested-proxy experiment
on branch `claude/brave-fermat-f82x29`.

## Reproduce

From `tools/GHOST`, on a quiet machine:

```text
cd studies/relaxed_backends
python matrix.py --out results/matrix.jsonl --refs /tmp/refs --threads 4 \
    --cases airfoil:1 airfoil:3 --methods dense hmatrix hmatrix-batch64 skeleton
python matrix.py --out results/sweep.jsonl --refs /tmp/refs --threads 1 \
    --cases airfoil:3 --methods dense skeleton@1e-4 skeleton@1e-6 skeleton@1e-10
python fuzz.py 0 300 --out results/random.jsonl
python report.py --charts
```

| File | Purpose |
|---|---|
| `matrix.py` | Runs cases and backends in fresh processes and records memory, time and error. |
| `harness.py` | One such run, and the crowded scenes. |
| `fuzz.py` | Random scenes against dense LU. |
| `tuned.py`, `loosened.py` | Change parameters of the skeleton solver and of the default backend for one run. |
| `report.py` | Tables and charts of this page. |
