# New backends for the 2D solver at a relaxed tolerance

> **Draft.** The measurements are final. An independent review of this page is still to come.

**Question.** The 2D solver holds its matrix to about 1e-12. If the answer only has to be within 0.0001 dB, how much
memory and time can a looser tolerance or another backend save?

**Answer.**

* **The tolerance is indeed much tighter than 0.0001 dB needs, but loosening it saves little by itself.** The present
  backend is still safe at 1e-8. Its peak memory then falls by 1 to 16 % on six cases and by 26 % on the largest one, and
  the time does not fall reliably. Most of the memory is the stored matrix, whatever its tolerance.
* **A new backend that stores no matrix saves much more.** The *skeleton solver* takes 1.1 to 3.9 times less memory than
  the default backend and 1.1 to 3.1 times less time (four threads, eleven shapes). Large scenes gain most:
  1,571 → 460 MiB and 74 → 39 s with 14,000 unknowns, 4,044 → 1,037 MiB and 231 → 74 s with 22,000.
* **It keeps the target.** The largest error was 2e-7 dB on the benchmark and 7e-6 dB on 1,096 random scenes compared with
  dense LU. The solver estimates its own error. If the estimate is too large it solves again, and then leaves the scene
  to the default backend.
* **It is not always better.** With many thin walls close together it is 1.2 to 10 times slower. Below about 2,000 unknowns there is
  little memory to save, and tiny scenes take more (277 instead of 176 MiB with 586 unknowns). Dense LU is still as fast or
  faster up to about 6,000 unknowns, if its matrix fits.

`GHOST_COMPRESSED_FORMAT=skeleton` selects the new solver when the factorization is `compressed` (or Automatic picks it).
It is opt-in. Without the variable the default backends give the same bits as before.

```text
GHOST_COMPRESSED_FORMAT=skeleton      # use it
GHOST_SKELETON_TARGET_DB=1e-4         # accepted error estimate, for fields within 60 dB of the peak
GHOST_SKELETON_TOLERANCE=1e-10        # interpolation tolerance of the first attempt
```

## Results

![Peak memory and wall time](results/cost.png)

361 monostatic angles, both polarizations, P1 elements at the default 20 panels per wavelength. `airfoil:3` is
`ghost_backend/airfoil.geo` at 3 GHz. The shapes in the first tables come from `scripts/benchmark_twod_asymmetric.py`, the crowded ones
from `harness.py`. Every run is a fresh process, one at a time on a 4-core machine. MiB is the peak memory of the whole
process; a scene of 586 unknowns already takes 180 with the default backend at four threads. dB is the largest level error
against dense LU within 60 dB of the peak. Where dense LU does not fit, the default H-matrix is the reference. The last two
columns say how many times less memory and time the skeleton solver takes than the default backend. Repeated runs agreed
within 9 % in memory and 30 % in time, so small differences in time mean nothing.

### Four threads

| case | unknowns | Dense LU: MiB / s / dB | H-matrix (default): MiB / s / dB | H-matrix, 64 angles at a time: MiB / s / dB | Skeleton: MiB / s / dB | RAM | time |
|---|---:|---:|---:|---:|---:|---:|---:|
| sheet40 | 1,571 | 242 / 3 / reference | 222 / 7 / 2e-10 | 210 / 7 / 2e-10 | 204 / 3 / 2e-10 | 1.1× | 2.1× |
| trap | 2,210 | 329 / 3 / reference | 325 / 7 / 4e-10 | 258 / 7 / 4e-10 | 241 / 4 / 2e-07 | 1.3× | 1.6× |
| airfoil:1 | 2,996 | 600 / 7 / reference | 373 / 10 / 1e-10 | 325 / 11 / 1e-10 | 308 / 9 / 1e-10 | 1.2× | 1.1× |
| slabs4 | 5,276 | 1,090 / 10 / reference | 766 / 26 / 2e-08 | 654 / 27 / 2e-08 | 412 / 13 / 9e-09 | 1.9× | 2.1× |
| kite:8 | 5,390 | 1,656 / 14 / reference | 677 / 18 / 4e-11 | 555 / 18 / 4e-11 | 310 / 13 / 6e-09 | 2.2× | 1.4× |
| foil:2 | 5,801 | 1,808 / 13 / reference | 623 / 19 / 5e-10 | 528 / 23 / 5e-10 | 376 / 17 / 2e-09 | 1.7× | 1.1× |
| blob:12 | 8,028 | 3,379 / 34 / reference | 1,152 / 32 / 2e-10 | 881 / 31 / 2e-10 | 441 / 21 / 6e-08 | 2.6× | 1.5× |
| airfoil:3 | 8,666 | 3,803 / 28 / reference | 949 / 37 / 8e-10 | 792 / 36 / 1e-09 | 413 / 25 / 5e-10 | 2.3× | 1.5× |
| airfoil:5 | 14,346 | 9,892 / 87 / reference | 1,571 / 74 / 3e-09 | 1,321 / 74 / 3e-09 | 460 / 39 / 5e-09 | 3.4× | 1.9× |
| blob:34 | 22,007 | – | 4,044 / 231 / reference | 3,810 / 232 / 1e-12 | 1,037 / 74 / 5e-08 | 3.9× | 3.1× |
| airfoil:10 | 28,466 | – | 2,957 / 165 / reference | 2,431 / 171 / 4e-10 | 913 / 90 / 3e-08 | 3.2× | 1.8× |

"64 angles at a time" is the default backend with `angle_batch_size=64` instead of 256. It is the fairer comparison for
memory, because the skeleton solver never takes more than 128. Against it the factors are 1.0 to 3.7.

### Crowded scenes, four threads

Eight thin plates side by side (`plates`), a body under three coats (`layers`) and a comb of twenty teeth (`comb`). They were
made to be hard for this solver: most of the contour faces another part of it at a small distance.

| case | unknowns | Dense LU: MiB / s / dB | H-matrix (default): MiB / s / dB | H-matrix, 64 angles at a time: MiB / s / dB | Skeleton: MiB / s / dB | RAM | time |
|---|---:|---:|---:|---:|---:|---:|---:|
| plates:1 | 832 | 202 / 2 / reference | 197 / 5 / 6e-13 | 202 / 8 / 8e-13 | 414 / 46 / 2e-10 | 0.5× | 0.1× |
| comb:1 | 2,671 | 549 / 5 / reference | 382 / 9 / 7e-10 | 308 / 9 / 7e-10 | 331 / 17 / 3e-08 | 1.2× | 0.5× |
| plates:4 | 2,720 | 555 / 5 / reference | 394 / 9 / 7e-10 | 322 / 10 / 7e-10 | 407 / 51 / 1e-08 | 1.0× | 0.2× |
| layers:1 | 3,038 | 609 / 4 / reference | 536 / 14 / 1e-08 | 496 / 15 / 1e-08 | 289 / 22 / 6e-08 | 1.9× | 0.6× |
| layers:2 | 6,042 | 1,924 / 11 / reference | 1,157 / 32 / 3e-08 | 1,036 / 35 / 3e-08 | 646 / 89 / 2e-08 | 1.8× | 0.4× |
| comb:3 | 7,637 | 3,088 / 27 / reference | 1,139 / 31 / 2e-09 | 880 / 32 / 2e-09 | 493 / 38 / 5e-08 | 2.3× | 0.8× |

[More measurements](#more-measurements) has one thread, 1801 angles, P3 elements and the changed default backend.

## What a looser tolerance gives the present backend

Little on its own. From 1e-12 to 1e-8 the peak falls by 1 to 16 % at equal batch size on six cases, because the near
field and the workspaces do not depend on the tolerance. `blob:34` is the exception (26 %). Other gains came from the
memory plan, not from the accuracy:

* Smaller angle batches (64 instead of 256) save 13 to 24 % on eight of eleven cases and 5 or 6 % on two others, for about
  the same time. The fields do not change. **This could be adopted for the default backend independently of this study.**
* One exact sample row per leaf grows with the square of the unknowns: 222 MiB per polarization on `airfoil:10`, where
  64 rows take 56 MiB. Fewer rows are a weaker check.
* At 1e-7 the target is missed: 2.1e-3 dB on `slabs4`, 1.6e-4 dB on `airfoil:3`. A quality gate loosened along with
  the tolerance does not notice, because it bounds residuals and not levels.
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
default tolerance is 1e-10 although 1e-4 dB would allow much less: below 1e-7 a decade costs 1 to 12 % more
memory and 4 to 28 % more time. **So the loose target is not where the savings come from.** They come from never storing the operator. The loose
target is what makes a solver without a stored operator and without refinement acceptable.

![Error and memory against the tolerance](results/tolerance.png)

One solve at each tolerance, returned whatever its error estimate, one thread:

| case | | 1e-04 | 1e-05 | 1e-06 | 1e-07 | 1e-08 | 1e-09 | 1e-10 | 1e-11 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| airfoil:3 | dB | 5e-03 | 2e-04 | 3e-05 | 1e-06 | 2e-07 | 2e-08 | 5e-10 | 6e-10 |
|  | MiB | 193 | 200 | 199 | 211 | 224 | 240 | 263 | 276 |
|  | s | 19 | 20 | 20 | 22 | 26 | 29 | 37 | 44 |
| slabs4 | dB | 3e-03 | 7e-04 | 8e-05 | 2e-06 | 1e-07 | 2e-08 | 9e-09 | 3e-10 |
|  | MiB | 173 | 178 | 179 | 186 | 198 | 212 | 238 | 247 |
|  | s | 10 | 12 | 12 | 13 | 15 | 18 | 20 | 25 |
| kite:8 | dB | 1e-02 | 1e-03 | 9e-05 | 1e-05 | 9e-07 | 6e-08 | 6e-09 | 8e-10 |
|  | MiB | 207 | 200 | 195 | 197 | 204 | 207 | 214 | 218 |
|  | s | 14 | 13 | 15 | 14 | 16 | 17 | 18 | 22 |

A tolerance of 1e-6 would already meet the target here, but only just, and the solver has to know that it does. Its error
estimate with the safety factors is 70 to 5,300 times the true error in this table, so a solve at 1e-8 is often rejected and
repeated although it was good. That is why a looser *first attempt* does not pay (17 scenes, 1 and 4 threads, geometric means):

| first attempt | runs | solved twice or more | wall time | CPU time | peak memory |
|---:|---:|---:|---:|---:|---:|
| 1e-10 | 34 | 2 | 1.00× | 1.00× | 1.00× |
| 1e-09 | 34 | 8 | 1.08× | 1.08× | 0.99× |
| 1e-08 | 34 | 26 | 1.56× | 1.54× | 1.03× |

*Pending: the random scenes with first attempts at 1e-8 and 1e-9.*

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

![True error against the estimate](results/random.png)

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
their contours, wavenumbers and distances. The plan is revised before any merge that turns out larger. On the 17
benchmark scenes with one and four threads the plan was 1.12 to 1.85 times the measured peak, in the median 1.44 times.

If the plan does not fit the reservation, or exceeds that of the default backend, the solver uses fewer threads. Threads
also wait for each other when a merge turns out larger than planned. If one thread does not fit either, the default
backend takes the job. A submission forecast still prices the default backend.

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

| Review | Main findings, all fixed |
|---|---|
| 1 | Failures did not always reach the default backend. Corners, open ends and junctions were missing from the error sample. |
| 2 | Stretches of panels 15 to 30 times shorter than their neighbours gave errors up to 5e-3 dB that the estimate did not show. |
| 3 | Random scenes showed the sampled estimate up to ten times too small. It now counts tenfold, and leaves check their skeleton points. |
| 4 | Memory plans were too small for crowded scenes. Plans now use the real tree and are revised before every merge. |
| 5 | A sharp resonator without a sampled unknown escaped the estimate by a factor of 1,200. The second estimate finds it. |
| 6 | Rounding put a weak foam tube at 2e-4 dB. The condition number was up to 100 times too large or 22 times too small. |

## Open points

* Both error estimates and the condition number are samples. No proof bounds them.
* The estimate is far too cautious on ordinary scenes. A sharper one would allow 1e-8, worth 12 to 31 % of the time and 5 to 16 % of
  the memory on the three scenes above.
* Crowded scenes need another way of merging. Their clusters keep hundreds of sources on every pair of facing walls.
* The solver returns fields only. A request for densities uses the default backend.
* A submission forecast prices the default backend, so a queue does not see the saving in advance.
* Only the 2D solver was touched.

## More measurements

### One thread

| case | unknowns | H-matrix, 64 angles at a time: MiB / s / dB | Skeleton: MiB / s / dB | RAM | time |
|---|---:|---:|---:|---:|---:|
| sheet40 | 1,571 | 156 / 7 / 2e-10 | 149 / 4 / 2e-10 | 1.0× | 1.9× |
| trap | 2,210 | 220 / 7 / 4e-10 | 159 / 5 / 2e-07 | 1.4× | 1.6× |
| airfoil:1 | 2,996 | 272 / 10 / 1e-10 | 201 / 13 / 1e-10 | 1.4× | 0.8× |
| slabs4 | 5,276 | 585 / 28 / 2e-08 | 223 / 19 / 9e-09 | 2.6× | 1.5× |
| kite:8 | 5,390 | 417 / 25 / 4e-11 | 229 / 17 / 6e-09 | 1.8× | 1.4× |
| foil:2 | 5,801 | 468 / 21 / 5e-10 | 222 / 22 / 2e-09 | 2.1× | 1.0× |
| blob:12 | 8,028 | 685 / 53 / 2e-10 | 266 / 27 / 6e-08 | 2.6× | 1.9× |
| airfoil:3 | 8,666 | 646 / 40 / 1e-09 | 257 / 35 / 5e-10 | 2.5× | 1.1× |
| airfoil:5 | 14,346 | 1,110 / 87 / 3e-09 | 292 / 56 / 5e-09 | 3.8× | 1.5× |
| blob:34 | 22,007 | 2,956 / 385 / 1e-12 | 649 / 148 / 4e-08 | 4.6× | 2.6× |
| airfoil:10 | 28,466 | 2,225 / 205 / 4e-10 | 492 / 201 / 3e-08 | 4.5× | 1.0× |
| plates:1 | 832 | 154 / 3 / 7e-13 | 414 / 48 / 2e-10 | 0.4× | 0.1× |
| comb:1 | 2,671 | 270 / 13 / 7e-10 | 221 / 30 / 3e-08 | 1.2× | 0.4× |
| plates:4 | 2,720 | 268 / 13 / 7e-10 | 383 / 51 / 1e-08 | 0.7× | 0.2× |
| layers:1 | 3,038 | 385 / 16 / 1e-08 | 285 / 21 / 6e-08 | 1.4× | 0.7× |
| layers:2 | 6,042 | 796 / 45 / 3e-08 | 429 / 115 / 1e-08 | 1.9× | 0.4× |
| comb:3 | 7,637 | 786 / 55 / 2e-09 | 238 / 103 / 5e-08 | 3.3× | 0.5× |

### 1801 angles, four threads

The time of the skeleton solver hardly depends on the number of angles.

| case | unknowns | Dense LU: MiB / s / dB | Skeleton: MiB / s / dB | loosened to 1e-8: MiB / s / dB | single precision: MiB / s / dB |
|---|---:|---:|---:|---:|---:|
| trap | 2,210 | 332 / 9 / reference | 235 / 8 / 3e-07 | 245 / 14 / 2e-05 | 220 / 16 / 3e-05 |
| airfoil:1 | 2,996 | 602 / 8 / reference | 309 / 11 / 1e-10 | 273 / 16 / 1e-06 | 236 / 17 / 3e-06 |
| slabs4 | 5,276 | 1,090 / 18 / reference | 427 / 20 / 9e-09 | 551 / 51 / 7e-05 | 401 / 57 / 3e-05 |
| kite:8 | 5,390 | 1,656 / 39 / reference | 346 / 16 / 2e-08 | 504 / 49 / 7e-07 | 487 / 67 / 2e-06 |
| airfoil:3 | 8,666 | 3,802 / 45 / reference | 426 / 25 / 5e-10 | 602 / 59 / 2e-05 | 466 / 61 / 7e-06 |
| airfoil:5 | 14,346 | 9,896 / 126 / reference | 467 / 47 / 8e-09 | 1,014 / 137 / 7e-05 | 731 / 162 / 7e-05 |

### P3 elements, four threads

| case | unknowns | Dense LU: MiB / s / dB | H-matrix (default): MiB / s / dB | H-matrix, 64 angles at a time: MiB / s / dB | Skeleton: MiB / s / dB | RAM | time |
|---|---:|---:|---:|---:|---:|---:|---:|
| trap | 6,630 | 1,623 / 13 / reference | 755 / 15 / 2e-09 | 636 / 19 / 2e-09 | 272 / 10 / 6e-08 | 2.8× | 1.6× |
| kite:4 | 8,604 | 3,892 / 35 / reference | 977 / 35 / 7e-11 | 726 / 31 / 7e-11 | 268 / 14 / 9e-09 | 3.6× | 2.5× |
| airfoil:1 | 8,968 | 4,088 / 29 / reference | 1,033 / 38 / 3e-09 | 881 / 42 / 3e-09 | 492 / 23 / 3e-10 | 2.1× | 1.6× |

### The default backend changed, four threads

"Loosened" has its tolerance at 1e-8 and four other constants changed (`loosened.py`), so its savings are more than those of
the tolerance alone. "Single precision" is the prototype of [`tracks/single`](tracks/single/REPORT.md). All take 64 angles at
a time.

| case | unknowns | as it is, 64 angles at a time: MiB / s / dB | loosened to 1e-8: MiB / s / dB | single precision: MiB / s / dB |
|---|---:|---:|---:|---:|
| sheet40 | 1,571 | 210 / 7 / 2e-10 | 194 / 7 / 4e-06 | 224 / 7 / 7e-06 |
| trap | 2,210 | 258 / 7 / 4e-10 | 243 / 8 / 1e-05 | 209 / 6 / 3e-05 |
| airfoil:1 | 2,996 | 325 / 11 / 1e-10 | 270 / 13 / 1e-06 | 248 / 11 / 3e-06 |
| slabs4 | 5,276 | 654 / 27 / 2e-08 | 536 / 34 / 7e-05 | 408 / 31 / 3e-05 |
| kite:8 | 5,390 | 555 / 18 / 4e-11 | 495 / 23 / 6e-07 | 479 / 23 / 1e-06 |
| foil:2 | 5,801 | 528 / 23 / 5e-10 | 441 / 23 / 5e-06 | 347 / 20 / 1e-05 |
| blob:12 | 8,028 | 881 / 31 / 2e-10 | 827 / 34 / 5e-06 | 674 / 38 / 4e-06 |
| airfoil:3 | 8,666 | 792 / 36 / 1e-09 | 619 / 43 / 2e-05 | 453 / 38 / 7e-06 |
| airfoil:5 | 14,346 | 1,321 / 74 / 3e-09 | 961 / 96 / 4e-05 | 712 / 80 / 2e-05 |
| blob:34 | 22,007 | 3,810 / 232 / 1e-12 | 2,781 / 196 / 6e-06 | 2,171 / 214 / 4e-06 |
| airfoil:10 | 28,466 | 2,431 / 171 / 4e-10 | 1,904 / 173 / 5e-05 | 1,531 / 178 / 5e-05 |

## Credits

The solver combines published ideas: recursive skeletonization (Martinsson and Rokhlin 2005; Ho and Greengard 2012),
scattering matrices of corners and clusters (Bremer 2012; Bremer, Gillman and Martinsson 2015) and the recursive T-matrix
algorithms of Chew. The papers were not available in full, so none of their tables were used. The implicit relation, the
points shared by polarizations, rows and columns, and the elimination of far fields without a downward pass were worked
out here. Describing each unknown by its functionals on Gauss points was suggested by the earlier nested-proxy experiment
on branch `claude/brave-fermat-f82x29`.

## Changed files

New: `ghost_backend/compressed/skeleton.py`, `skeleton_functionals.py`, `skeleton_fields.py`, `tests/test_twod_skeleton.py` and
this directory. The hooks in `compressed/runtime.py`, `compressed/memory.py`, `compressed/operator.py`, `twod/fields.py`,
`twod/solver.py`, `twod/adaptivity.py`, `twod/checkpoints.py`, `twod/formulations/sheet_dielectric.py` and
`execution/provenance.py` act only if the solver is selected. `NUMERICAL_METHODS.md` has a section on it.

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

The cases are those of the tables; P3 is `--degree 3` and the fine grid `--angles 1801`. The random scenes are the seeds 0 to 299,
10000 to 10119, 20000 to 20299, 30000 to 30299 and 40000 to 40199, and seed 150 with `--frequency` 0.990, 0.992, 0.994 to 0.999
and 1.001.

| File | Purpose |
|---|---|
| `matrix.py` | Runs cases and backends in fresh processes and records memory, time and error. |
| `harness.py` | One such run, and the crowded scenes. |
| `fuzz.py` | Random scenes against dense LU. |
| `tuned.py`, `loosened.py` | Change parameters of the skeleton solver and of the default backend for one run. |
| `report.py` | Tables and charts of this page. |
