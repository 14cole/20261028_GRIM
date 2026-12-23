# New backends for the 2D solver at a relaxed tolerance

**Question.** The 2D solver holds its matrix to about 1e-12. If the answer only has to be within 0.0001 dB, how much
memory and time can a looser tolerance or another backend save?

**Answer.**

* **The tolerance is much tighter than 0.0001 dB needs, but loosening it saves little by itself.** At 1e-8 the present
  backend still meets the target on all eleven test cases, though with little margin (7e-5 dB on two of them) and
  without an estimate that would show a miss. Its peak memory falls by 1 to 13 % on most cases and by a quarter on the
  two largest. The time does not fall reliably.
* **A new backend that stores no matrix saves much more.** With four threads and more than 1,500 unknowns the *skeleton
  solver* takes 1.1 to 3.9 times less memory than the default backend and up to 3.1 times less time. Large scenes gain
  most: 2,957 → 913 MiB and 165 → 90 s for a coated airfoil with 28,000 unknowns, 4,044 → 1,037 MiB and 231 → 74 s for a
  smooth conductor with 22,000. With one thread it saves more memory still, but often no time.
* **Where it returns an answer, it keeps the target.** The largest error against dense LU on the same mesh was 3e-7 dB
  on the benchmark and 1.3e-5 dB on 1,539 random scenes. The solver estimates its own error. If the estimate is too
  large it solves again, and then leaves the scene to the default backend, whose own errors then apply.
* **It is worse for crowded scenes.** With many thin walls close together it is 1.2 to 10 times slower than the default
  backend and can need twice its memory (414 instead of 197 MiB for eight thin plates with 832 unknowns). Dense LU was
  faster on all six such scenes. Tiny scenes take more memory too (273 instead of 176 MiB with 586 unknowns).
* **The best change to the present backend is single precision**, a prototype that is not part of the solver code. It
  needs 1.4 to 2.2 times less memory than the default on ten of eleven cases, about as little as the skeleton solver on
  most cases up to 6,000 unknowns and 1.1 to 2.1 times more above. It is slower than the skeleton solver and has no
  error estimate.

**Recommendation.** Keep the skeleton solver opt-in, and use it for compressed runs above about 8,000 unknowns, except for
stacks of thin plates, combs and multiple coats. Below that, dense LU is as fast or faster if its matrix fits. One
setting of the present backend is worth changing in any case: 64 instead of 256 angles at a time saves 13 to 24 % of the
memory on nine of eleven cases, for about the same time and with the same fields.

**Status.** The 94 tests of `tests/test_twod_skeleton.py` and the 21 existing 2D test modules pass on Linux. Not tested:
Windows, the CI job (it is limited to 20 minutes, and these tests need a large part of them), and more than four
threads. All reviews were made by AI agents. No person has reviewed the code yet.

"Default backend" on this page means the present compressed backend, an H-matrix. It is not what the Automatic setting of
GHOST picks for most cases below, which is dense LU.

## How to use it

```text
GHOST_COMPRESSED_FORMAT=skeleton      # use it, when the factorization is Compressed
GHOST_SKELETON_TARGET_DB=1e-4         # accepted error estimate, for fields within 60 dB of the peak
GHOST_SKELETON_TOLERANCE=1e-10        # interpolation tolerance of the first attempt
```

Choose the Compressed factorization explicitly: in the GUI, with `FACTORIZATION = "compressed"` in the run scripts, or
with `factorization='compressed'` in the execution options. Automatic, the default, takes dense LU below 10,000 unknowns
if it fits, whether or not the first variable is set, and no message says so. A result has `linear_backend:
cpu_skeleton` in its metadata if the solver served it. After a hand-over the reason is in the information notes of the
run. Without the variable the default backends give the same bits as before.

A looser target alone does not make a cheaper solve. A solve is also refused if its sampled residual exceeds 5e-7, half
the limit of the quality gate. At a tolerance of 1e-6 this happened on all three scenes of the tolerance table below,
and the scene is then solved a second time at 1e-8.

## Results

![Peak memory and wall time](results/cost.png)

*Ordinary scenes only. The crowded ones are in the second table.*

361 monostatic angles, both polarizations, P1 elements at the default 20 panels per wavelength. The number after the
colon is the frequency in GHz. The shapes are

* `airfoil`: a coated airfoil with sheets, up to 10 wavelengths long (`ghost_backend/airfoil.geo`); `foil`: the same,
  slightly bent
* `kite`, `blob`: one smooth conductor, 80 to 350 wavelengths
* `trap`: a magnetic dielectric, 8 wavelengths
* `slabs4`: four stacked dielectric slabs, 0.7 wavelengths
* `sheet40`: two dielectric bodies with a sheet, 0.8 wavelengths

All but `airfoil` come from `scripts/benchmark_twod_asymmetric.py`, the crowded scenes from `harness.py`.

Every run is a fresh process, one at a time on a 4-core machine. MiB is the peak memory of the whole process. dB is the
largest level error against dense LU within 60 dB of the peak. Where dense LU does not fit, the default H-matrix is the
reference. Dense LU is shown as the package runs it, with its split for symmetric scenes. The last two columns say how
many times less memory and time the skeleton solver takes than the default backend.

Eight cases ran more than once with four threads, and the tables show the smaller time and the smaller peak. Everything
else is a single run. Repeated runs differed by up to 9 % in memory and 30 % in time, so time factors below about 1.3
show no difference. `airfoil:0.05` and `plates:1` are too small for the H-matrix. The older tile operator is the default
there.

### Four threads

| case | unknowns | Dense LU: MiB / s / dB | H-matrix (default): MiB / s / dB | H-matrix, 64 angles at a time: MiB / s / dB | Skeleton: MiB / s / dB | RAM | time |
|---|---:|---:|---:|---:|---:|---:|---:|
| airfoil:0.05 | 586 | 205 / 2 / reference | 176 / 7 / 1e-10 | 177 / 6 / 4e-10 | 273 / 4 / 6e-11 | 0.6× | 1.9× |
| sheet40 | 1,571 | 240 / 4 / reference | 222 / 7 / 2e-10 | 210 / 7 / 2e-10 | 204 / 3 / 2e-10 | 1.1× | 2.1× |
| trap | 2,210 | 329 / 4 / reference | 325 / 7 / 4e-10 | 258 / 7 / 4e-10 | 241 / 4 / 2e-07 | 1.3× | 1.6× |
| airfoil:1 | 2,996 | 603 / 6 / reference | 373 / 10 / 1e-10 | 325 / 11 / 1e-10 | 308 / 9 / 1e-10 | 1.2× | 1.1× |
| slabs4 | 5,276 | 1,088 / 9 / reference | 766 / 26 / 2e-08 | 654 / 27 / 2e-08 | 412 / 13 / 9e-09 | 1.9× | 2.1× |
| kite:8 | 5,390 | 1,451 / 13 / reference | 677 / 18 / 4e-11 | 555 / 18 / 4e-11 | 310 / 13 / 6e-09 | 2.2× | 1.4× |
| foil:2 | 5,801 | 1,808 / 13 / reference | 623 / 19 / 5e-10 | 528 / 23 / 5e-10 | 376 / 17 / 2e-09 | 1.7× | 1.1× |
| blob:12 | 8,028 | 3,380 / 31 / reference | 1,152 / 32 / 2e-10 | 881 / 31 / 2e-10 | 441 / 21 / 6e-08 | 2.6× | 1.5× |
| airfoil:3 | 8,666 | 3,323 / 26 / reference | 943 / 33 / 8e-10 | 792 / 36 / 1e-09 | 413 / 25 / 5e-10 | 2.3× | 1.4× |
| airfoil:5 | 14,346 | 8,515 / 79 / reference | 1,571 / 72 / 3e-09 | 1,321 / 74 / 3e-09 | 456 / 39 / 5e-09 | 3.4× | 1.9× |
| blob:34 | 22,007 | – | 4,044 / 231 / reference | 3,810 / 232 / 1e-12 | 1,037 / 74 / 5e-08 | 3.9× | 3.1× |
| airfoil:10 | 28,466 | – | 2,957 / 165 / reference | 2,431 / 171 / 4e-10 | 913 / 90 / 3e-08 | 3.2× | 1.8× |

"64 angles at a time" is the default backend with `angle_batch_size=64` instead of 256. It is the fairer comparison for
memory, because the skeleton solver never takes more than 128. From 1,500 unknowns up the factors against it are 1.0 to 3.7.

### Crowded scenes, four threads

Eight thin plates side by side (`plates`), a body under three coats (`layers`) and a comb of twenty teeth (`comb`). They were
made to be hard for this solver: most of the contour faces another part of it at a small distance.

| case | unknowns | Dense LU: MiB / s / dB | H-matrix (default): MiB / s / dB | H-matrix, 64 angles at a time: MiB / s / dB | Skeleton: MiB / s / dB | RAM | time |
|---|---:|---:|---:|---:|---:|---:|---:|
| plates:1 | 832 | 198 / 2 / reference | 197 / 5 / 6e-13 | 202 / 8 / 8e-13 | 414 / 46 / 2e-10 | 0.5× | 0.1× |
| comb:1 | 2,671 | 554 / 5 / reference | 382 / 9 / 7e-10 | 308 / 9 / 7e-10 | 331 / 17 / 3e-08 | 1.2× | 0.5× |
| plates:4 | 2,720 | 554 / 6 / reference | 394 / 9 / 7e-10 | 322 / 10 / 7e-10 | 407 / 51 / 1e-08 | 1.0× | 0.2× |
| layers:1 | 3,038 | 609 / 5 / reference | 536 / 14 / 1e-08 | 496 / 15 / 1e-08 | 289 / 22 / 6e-08 | 1.9× | 0.6× |
| layers:2 | 6,042 | 1,734 / 15 / reference | 1,157 / 32 / 3e-08 | 1,036 / 35 / 3e-08 | 646 / 89 / 2e-08 | 1.8× | 0.4× |
| comb:3 | 7,637 | 2,666 / 25 / reference | 1,139 / 31 / 2e-09 | 880 / 32 / 2e-09 | 493 / 38 / 5e-08 | 2.3× | 0.8× |

### With a condition number, four threads

The runs above did not ask for a condition number. The GUI, survey runs and certified runs always do. The skeleton
solver samples it, and hands the scene over if three times its number exceeds the limit of the quality gate (1e6). This
happened to two of the 20 cases, marked by a star: `layers:2` exceeds the limit itself, and `layers:1` comes within a
factor of two of it. They cost the time of both solvers and save nothing. The others keep their savings, and the number
costs a few seconds at most.

| case | elements | H-matrix (default): MiB / s / condition | Skeleton: MiB / s / condition | RAM | time |
|---|---|---:|---:|---:|---:|
| plates:1 | P1 | 203 / 6 / 9.3e+03 | 417 / 53 / 8.4e+03 | 0.5× | 0.1× |
| sheet40 | P1 | 213 / 7 / 4.1e+04 | 213 / 5 / 3.5e+04 | 1.0× | 1.6× |
| trap | P1 | 317 / 7 / 1.0e+03 | 251 / 6 / 2.1e+03 | 1.3× | 1.2× |
| comb:1 | P1 | 383 / 9 / 4.6e+03 | 322 / 18 / 6.1e+03 | 1.2× | 0.5× |
| plates:4 | P1 | 390 / 9 / 4.2e+03 | 397 / 48 / 5.2e+03 | 1.0× | 0.2× |
| airfoil:1 | P1 | 376 / 11 / 2.1e+04 | 303 / 11 / 1.3e+04 | 1.2× | 0.9× |
| layers:1 | P1 | 536 / 15 / 6.5e+05 | 540 / 39 / 6.5e+05* | 1.0× | 0.4× |
| slabs4 | P1 | 767 / 30 / 4.2e+05 | 446 / 15 / 3.3e+05 | 1.7× | 2.1× |
| kite:8 | P1 | 707 / 22 / 1.1e+03 | 340 / 15 / 1.7e+03 | 2.1× | 1.5× |
| foil:2 | P1 | 639 / 23 / 2.8e+04 | 354 / 22 / 1.6e+04 | 1.8× | 1.1× |
| layers:2 | P1 | 1,172 / 38 / 1.6e+06 | 1,208 / 146 / 1.6e+06* | 1.0× | 0.3× |
| comb:3 | P1 | 1,126 / 39 / 3.6e+03 | 480 / 44 / 5.6e+03 | 2.3× | 0.9× |
| blob:12 | P1 | 1,135 / 35 / 1.4e+03 | 446 / 21 / 1.9e+03 | 2.5× | 1.7× |
| airfoil:3 | P1 | 933 / 37 / 3.5e+04 | 442 / 27 / 6.1e+04 | 2.1× | 1.4× |
| airfoil:5 | P1 | 1,616 / 73 / 5.2e+04 | 452 / 40 / 3.0e+04 | 3.6× | 1.8× |
| blob:34 | P1 | 3,900 / 250 / 3.5e+03 | 1,028 / 80 / 5.4e+03 | 3.8× | 3.1× |
| airfoil:10 | P1 | 3,051 / 163 / 9.3e+04 | 978 / 93 / 1.5e+05 | 3.1× | 1.8× |
| trap | P3 | 781 / 17 / 7.5e+03 | 299 / 10 / 1.8e+04 | 2.6× | 1.7× |
| kite:4 | P3 | 1,018 / 32 / 1.1e+03 | 302 / 15 / 1.6e+03 | 3.4× | 2.2× |
| airfoil:1 | P3 | 1,046 / 35 / 1.1e+05 | 506 / 24 / 9.1e+04 | 2.1× | 1.5× |

[More measurements](#more-measurements) has one thread, 1801 angles, P3 elements and the changed default backend.

## What a looser tolerance gives the present backend

Little on its own. From 1e-12 to 1e-8 the peak falls by 1 to 13 % at equal batch size on seven cases up to 8,700
unknowns, because the near field and the workspaces do not depend on the tolerance. On the two largest it falls by 26 %
(`blob:34`) and by 23 % (`airfoil:10`, together with smaller leaves). These figures are from
[`tracks/loosen`](tracks/loosen/REPORT.md); its raw runs are not in `results/`. Other gains came from the memory plan,
not from the accuracy:

* Smaller angle batches (64 instead of 256) save 13 to 24 % on nine of eleven cases and 5 or 6 % on the other two
  (`sheet40`, `blob:34`), for about the same time. The fields do not change. **This could be adopted for the default
  backend independently of this study.**
* One exact sample row per leaf grows with the square of the unknowns: 222 MiB for both polarizations on `airfoil:10`,
  where 64 rows take 56 MiB. Fewer rows are a weaker check.
* At 1e-7 the target is missed: 2.1e-3 dB on `slabs4`, 1.6e-4 dB on `airfoil:3`. A quality gate loosened along with the
  tolerance does not notice, because it bounds residuals and not levels. At 1e-8 one variant missed on `slabs4` (1.2e-4
  dB), and with 1801 angles the deepest null of `airfoil:5`, more than 60 dB down, is off by 3.3e-4 dB.
* Single precision with a tolerance of 1e-9 is the strongest variant of this backend. At equal batch size it takes 1.2
  to 1.9 times less memory on ten of eleven cases. It misses 1e-4 dB in some nulls deeper than 60 dB (1.6e-4 dB on
  `airfoil:5` with 1801 angles), and it has no estimate of its error.

So the tolerance is indeed tighter than the answer needs, but it is not what costs the memory. Above 5,000 unknowns, 42 to
73 % of the peak is the stored matrix together with its stored inverse, and the tolerance shrinks only the far blocks of the
matrix.

## The skeleton solver

The code is in `ghost_backend/compressed/`: `skeleton.py` (solver), `skeleton_functionals.py` (what an unknown radiates
and receives), `skeleton_fields.py` (settings, acceptance, memory plan, hand-over) and `skeleton_condition.py`
(condition number).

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
default tolerance is 1e-10 although 1e-4 dB would allow much less: below 1e-7 a decade costs 1 to 12 % more memory and 4
to 28 % more time. **So the loose target is not where the savings come from.** They come from never storing the
operator. The loose target is what makes a solver without a stored operator and without refinement acceptable.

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

A tolerance of 1e-6 would already meet the target here, but only just, and the solver has to know that it does. Its
error estimate with the safety factors is 70 to 5,300 times the true error in this table, so a solve at 1e-8 is often
rejected and repeated although it was good. That is why a looser *first attempt* does not pay (17 scenes, 1 and 4
threads, geometric means):

| first attempt | runs | solved twice or more | wall time | CPU time | peak memory |
|---:|---:|---:|---:|---:|---:|
| 1e-10 | 34 | 2 | 1.00× | 1.00× | 1.00× |
| 1e-09 | 34 | 8 | 1.08× | 1.08× | 0.99× |
| 1e-08 | 34 | 26 | 1.56× | 1.54× | 1.03× |

The accuracy does not suffer. On the random scenes of the next section the check caught every looser solve that was not good
enough:

| first attempt | scenes | solved twice or more | compared with dense LU | largest error, dB | largest error over estimate |
|---:|---:|---:|---:|---:|---:|
| 1e-10 | 1229 | 38 | 1097 | 7e-06 | 0.44 |
| 1e-09 | 1229 | 97 | 1096 | 7e-06 | 0.43 |
| 1e-08 | 1229 | 202 | 1097 | 7e-06 | 0.44 |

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
less than a tenth (by norms from the same sums), the sampled residual passes the quality gate and no elimination has a
backward error above 1e-11. Otherwise it is repeated with more Gauss points and a tolerance 100 times smaller, but at
least 1e-11, until it is accepted or has failed at 1e-11. With the default tolerance that is one repeat. After the last
failure the default backend takes over and the run says so.

Both are estimates and not bounds. The factors were set on the same seeds as in the first four rows and the last row below,
so the zeros there are no independent test. The foam tubes and tiny bodies were added after the factors had been fixed.
The second estimate was added after a reviewer had built a resonator that the first one missed by a factor of 1,200.

![True error against the estimate](results/random.png)

| family | scenes | compared with dense LU | served by the skeleton solver | median error, dB | 99 % | largest | above 1e-4 dB | above the estimate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| bodies of all kinds | 300 | 278 | 297 | 1e-09 | 7e-08 | 2e-07 | 0 | 0 |
| arrays of small bodies | 120 | 115 | 120 | 5e-10 | 5e-09 | 1e-08 | 0 | 0 |
| uneven panels | 300 | 295 | 298 | 2e-10 | 6e-09 | 5e-08 | 0 | 0 |
| walls about one panel thick | 300 | 292 | 285 | 1e-09 | 3e-06 | 6e-06 | 0 | 0 |
| weak foam tubes and tiny bodies | 200 | 194 | 123 | 3e-07 | 6e-06 | 7e-06 | 0 | 0 |
| near a resonance (seed 150) | 9 | 9 | 9 | 8e-09 | 1e-08 | 1e-08 | 0 | 0 |

The errors are those of the scenes that the skeleton solver served. It served 1,132 of 1,229 scenes, 38 of them with the
second solve. Another 80 were solved twice and then handed over, so one scene in ten needed the second solve, nearly all
of them thin walls, weak tubes or tiny bodies. 1,183 scenes were small enough (up to 2,600 unknowns) to compare with
dense LU, and the skeleton solver had served 1,097 of them. Where the error exceeded 1e-9 dB it was at most 0.44 times
the solver's own estimate with its safety factors, and usually a few percent of it. 89 scenes went to the default
backend: 80 for the estimated error, 8 for the condition number and one that the solver does not support. 8 scenes
failed: two are not valid input, and six are tiny dielectric bodies on which the default compressed backend does not
converge, with or without this solver in front of it. The sampled condition number was 0.27 to 2.2 times that of dense
LU (90 % between 0.62 and 1.8).

A second set of 500 scenes was drawn after the last change of the solver, so it had no part in any setting. The solver
served 453 of them, 19 with the second solve. 442 of these were compared with dense LU. The largest error was 1.3e-5 dB,
and at most 0.33 times the estimate where it exceeded 1e-9 dB. 47 scenes were handed over: 39 for the estimated error
and 8 for the condition number. Four of the 43 compared, all tiny bodies, then missed the target by up to 0.009 dB. The
condition number was 0.20 to 2.9 times that of dense LU (90 % between 0.64 and 1.6).

| family | scenes | compared with dense LU | served by the skeleton solver | median error, dB | 99 % | largest | above 1e-4 dB | above the estimate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| bodies of all kinds | 100 | 93 | 96 | 8e-10 | 7e-08 | 1e-07 | 0 | 0 |
| arrays of small bodies | 100 | 98 | 100 | 6e-10 | 7e-09 | 1e-08 | 0 | 0 |
| uneven panels | 100 | 100 | 100 | 2e-10 | 7e-09 | 2e-08 | 0 | 0 |
| walls about one panel thick | 100 | 94 | 95 | 9e-10 | 1e-06 | 2e-06 | 0 | 0 |
| weak foam tubes and tiny bodies | 100 | 100 | 62 | 5e-07 | 8e-06 | 1e-05 | 0 | 0 |

`fuzz.py` draws the scenes: up to three conductors, impedance bodies, dielectrics, layered and coated bodies and sheets
with random corners, materials, gaps down to 0.002 wavelengths and elements P1 to P3; arrays of small bodies; bodies
whose sides have stretches of panels up to 40 times shorter than their neighbours; walls and slots about one panel
thick; and scatterers so weak that rounding counts. They are small: half have fewer than 550 unknowns, and the largest
compared has 2,598. They ran with the H-matrix disabled (`GHOST_HMATRIX_MIN_UNKNOWNS=0`), so the package's older tile
operator took over the scenes handed over. Above 1,024 unknowns, for 37 of the 89 scenes handed over, the H-matrix would
normally do so. `results/random.jsonl` and `results/random_new.jsonl` have one line per scene.

Four things to know when using it:

* **The mesh is a larger error source than the solver.** P1 at 20 panels per wavelength differs from a fine P3 solution
  by 7e-5 to 1.4e-2 dB on three test cases. All errors on this page are against dense LU on the same mesh. They say how
  well the discrete equations are solved, not how close the result is to physics. A result within 0.0001 dB of the true
  field also needs a finer mesh or a higher order.
* **A hand-over costs the time of both solvers.** It happens at sharp resonances, for thin lossless walls many
  wavelengths long whose fields react strongly to small errors, and for a large condition number if one was requested. A
  double coating 0.05 wavelengths thick around a body of 20 wavelengths was solved twice and then handed over (280 s
  instead of 80 s).
* **A hand-over does not guarantee the target.** Of the 89 random scenes handed over, 86 were compared with dense LU.
  Eight differ from it by 1e-4 to 0.11 dB: seven with bodies of 1e-5 to 1.4e-4 wavelengths radius and one weak foam
  tube. The default backend gives the same errors without this solver, and its quality gate passes six of the eight. Use
  dense LU for bodies that small.
* **Refining a mesh costs part of the saving.** The automatic mesh search needs densities if its first comparison fails,
  and the default backend solves that mesh once more. A reviewer measured 509 instead of 643 MiB for `airfoil:3` and 705
  instead of 925 MiB for `blob:12` with one forced refinement, against 382 and 428 MiB without. Most shapes on this page
  needed none.

## Memory plan

The solver has its own plan (`skeleton_v1`): it builds the tree and predicts the functionals of every pair of clusters from
their contours, wavenumbers and distances. The plan is revised before any merge that turns out larger. On the 18
benchmark scenes with one and four threads the plan was 1.12 to 1.85 times the measured peak, in the median 1.45 times.

Before anything is assembled, the default backend takes the job if the plan for one thread does not fit the memory
reservation, or if it exceeds both 300 MiB and the plan of the default backend. Times are not compared. Once the solve
runs, a plan that grows beyond that of the default backend only costs threads: they wait for each other. Only the
reservation can still end the solve. A small crowded scene can therefore take twice the memory of the default backend,
as `plates:1` does. A submission forecast still prices the default backend.

## What did not work

| Idea | Outcome |
|---|---|
| Single precision inside the skeleton solver | Relations in complex64 miss the target near nulls. |
| Single precision for the dense matrix | A matrix rounded to complex64 but factored in double stays within 7e-5 dB on three cases and fails on others. It halves the matrix only. |
| Block low-rank LU in mixed precision | 3 to 31 % less memory than the default backend at equal batch size and threads. No setting met the target on every case, and its residual did not reveal the misses. |
| Looser quadrature | Saves no memory and little time. The rules are finer than needed (800 points for touching pairs), but near pairs are few. |
| Compiled block engine for the coefficients | 3 to 12 times less CPU time for the coefficients, 1.05 to 1.9 times less in total. Not adopted, as it needs a C compiler. |
| A certificate for relaxed H-matrix solves (128 exact rows) | Covered the true error in all 36 fields tested, but was 1.4 to 21.5 times too large (median 8.5). It could not certify `slabs4` at 1e-8, and costs 26 to 49 % more CPU time, 51 to 88 % on `trap`. |
| Butterfly and directional methods | Rejected after a literature survey. They pay off at electrical sizes far above these. |
| Characteristic-basis methods | Rejected after a literature survey. They have no error control at this accuracy. |
| Scattering matrices `q = S f` | Lose digits near resonances of a cluster. Replaced by the relation in step 4. |
| Fewer Gauss points as candidates for skeleton points, without a check | Broke the accuracy of leaves with short panels. The solver now takes three per distant panel, and all of them where three do not determine its moments. |
| Smaller leaves, narrower sketches, more cut directions, a wider choice of cuts, allocator settings, threaded BLAS in the last merges | No gain, or less memory for more time. |

Each track kept a report in [`tracks/`](tracks/). They are laboratory notes: paths in them point to a scratch directory
that no longer exists, and their timings were taken on a busy machine. Two agents who had not taken part repeated the runs
and corrected several claims in [`tracks/VERDICTS.md`](tracks/VERDICTS.md). Where a report and a verdict differ, the
verdict counts.

## Reviews

Independent agents reviewed the work seven times. Other agents tried to refute every finding. What stood was
fixed or is stated on this page, and `tests/test_twod_skeleton.py` covers the fixes.

| Review | Main findings, all fixed |
|---|---|
| 1 | Failures did not always reach the default backend. Corners, open ends and junctions were missing from the error sample. |
| 2 | Stretches of panels 15 to 30 times shorter than their neighbours gave errors up to 5e-3 dB that the estimate did not show. |
| 3 | Random scenes showed the sampled estimate up to ten times too small. It now counts tenfold, and leaves check their skeleton points. |
| 4 | Memory plans were too small for crowded scenes. Plans now use the real tree and are revised before every merge. |
| 5 | A sharp resonator without a sampled unknown escaped the estimate by a factor of 1,200. The second estimate finds it. |
| 6 | Rounding put a weak foam tube at 2e-4 dB. The condition number was up to 100 times too large or 22 times too small. |
| 7 | The condition number was up to 100 times too large on coated airfoils, so runs that asked for one, as the GUI does, were handed over after a good solve. This page did not say that some scenes miss the target after a hand-over, and several of its figures were wrong. |

## Open points

* Both error estimates and the condition number are samples. No proof bounds them.
* The estimate is far too cautious on ordinary scenes. A sharper one would allow 1e-8, worth 12 to 31 % of the time and
  5 to 16 % of the memory on the three scenes above.
* Crowded scenes need another way of merging. Their clusters keep hundreds of sources on every pair of facing walls.
* The solver returns fields only. A request for densities uses the default backend.
* A submission forecast prices the default backend, so a queue does not see the saving in advance.
* Only the 2D solver was touched.

## More measurements

### One thread

The factors here are against the H-matrix with 64 angles at a time.

| case | unknowns | H-matrix, 64 angles at a time: MiB / s / dB | Skeleton: MiB / s / dB | RAM | time |
|---|---:|---:|---:|---:|---:|
| airfoil:0.05 | 586 | 135 / 4 / 1e-10 | 172 / 5 / 7e-11 | 0.8× | 0.7× |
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

| case | unknowns | H-matrix, 64 angles at a time: MiB / s / dB | Skeleton: MiB / s / dB | RAM | time |
|---|---:|---:|---:|---:|---:|
| plates:1 | 832 | 154 / 3 / 7e-13 | 414 / 48 / 2e-10 | 0.4× | 0.1× |
| comb:1 | 2,671 | 270 / 13 / 7e-10 | 221 / 30 / 3e-08 | 1.2× | 0.4× |
| plates:4 | 2,720 | 268 / 13 / 7e-10 | 383 / 51 / 1e-08 | 0.7× | 0.2× |
| layers:1 | 3,038 | 385 / 16 / 1e-08 | 285 / 21 / 6e-08 | 1.4× | 0.7× |
| layers:2 | 6,042 | 796 / 45 / 3e-08 | 429 / 115 / 1e-08 | 1.9× | 0.4× |
| comb:3 | 7,637 | 786 / 55 / 2e-09 | 238 / 103 / 5e-08 | 3.3× | 0.5× |

From one to four threads the peak of the skeleton solver grows 1.4 to 1.9 times, and that of the H-matrix 1.1 to 1.4
times. With one thread the solver therefore saves more memory (2.5 instead of 1.8 times in the median, both against 64
angles at a time), but less time.

### 1801 angles, four threads

Five times as many angles cost the skeleton solver 1 to 21 % more time on four cases, but about half more on `slabs4` and
80 % more on `trap`, where the angles are a large part of a short run. The default H-matrix was not run with this grid.

| case | unknowns | Dense LU: MiB / s / dB | Skeleton: MiB / s / dB | loosened to 1e-8: MiB / s / dB | single precision: MiB / s / dB |
|---|---:|---:|---:|---:|---:|
| trap | 2,210 | 333 / 9 / reference | 235 / 8 / 3e-07 | 245 / 14 / 2e-05 | 220 / 16 / 3e-05 |
| airfoil:1 | 2,996 | 605 / 8 / reference | 309 / 11 / 1e-10 | 273 / 16 / 1e-06 | 236 / 17 / 3e-06 |
| slabs4 | 5,276 | 1,087 / 18 / reference | 427 / 20 / 9e-09 | 551 / 51 / 7e-05 | 401 / 57 / 3e-05 |
| kite:8 | 5,390 | 1,453 / 29 / reference | 346 / 16 / 2e-08 | 504 / 49 / 7e-07 | 487 / 67 / 2e-06 |
| airfoil:3 | 8,666 | 3,318 / 58 / reference | 426 / 25 / 5e-10 | 602 / 59 / 2e-05 | 466 / 61 / 7e-06 |
| airfoil:5 | 14,346 | 8,511 / 139 / reference | 467 / 47 / 8e-09 | 1,014 / 137 / 7e-05 | 731 / 162 / 7e-05 |

### P3 elements, four threads

| case | unknowns | Dense LU: MiB / s / dB | H-matrix (default): MiB / s / dB | H-matrix, 64 angles at a time: MiB / s / dB | Skeleton: MiB / s / dB | RAM | time |
|---|---:|---:|---:|---:|---:|---:|---:|
| trap | 6,630 | 1,623 / 14 / reference | 755 / 15 / 2e-09 | 636 / 19 / 2e-09 | 272 / 10 / 6e-08 | 2.8× | 1.6× |
| kite:4 | 8,604 | 3,896 / 34 / reference | 977 / 35 / 7e-11 | 726 / 31 / 7e-11 | 268 / 14 / 9e-09 | 3.6× | 2.5× |
| airfoil:1 | 8,968 | 4,064 / 28 / reference | 1,033 / 38 / 3e-09 | 881 / 42 / 3e-09 | 492 / 23 / 3e-10 | 2.1× | 1.6× |

### The default backend changed, four threads

"Loosened" has its tolerance at 1e-8 and four other constants changed (`loosened.py`), so its savings are more than
those of the tolerance alone. "Single precision" is the prototype of [`tracks/single`](tracks/single/REPORT.md) with a
tolerance of 1e-9. All take 64 angles at a time.

| case | unknowns | as it is, 64 angles at a time: MiB / s / dB | loosened to 1e-8: MiB / s / dB | single precision: MiB / s / dB | Skeleton: MiB / s / dB |
|---|---:|---:|---:|---:|---:|
| sheet40 | 1,571 | 210 / 7 / 2e-10 | 194 / 7 / 4e-06 | 224 / 7 / 7e-06 | 204 / 3 / 2e-10 |
| trap | 2,210 | 258 / 7 / 4e-10 | 243 / 8 / 1e-05 | 209 / 6 / 3e-05 | 241 / 4 / 2e-07 |
| airfoil:1 | 2,996 | 325 / 11 / 1e-10 | 270 / 13 / 1e-06 | 248 / 11 / 3e-06 | 308 / 9 / 1e-10 |
| slabs4 | 5,276 | 654 / 27 / 2e-08 | 536 / 34 / 7e-05 | 408 / 31 / 3e-05 | 412 / 13 / 9e-09 |
| kite:8 | 5,390 | 555 / 18 / 4e-11 | 495 / 23 / 6e-07 | 479 / 23 / 1e-06 | 310 / 13 / 6e-09 |
| foil:2 | 5,801 | 528 / 23 / 5e-10 | 441 / 23 / 5e-06 | 347 / 20 / 1e-05 | 376 / 17 / 2e-09 |
| blob:12 | 8,028 | 881 / 31 / 2e-10 | 827 / 34 / 5e-06 | 674 / 38 / 4e-06 | 441 / 21 / 6e-08 |
| airfoil:3 | 8,666 | 792 / 36 / 1e-09 | 619 / 43 / 2e-05 | 453 / 38 / 7e-06 | 413 / 25 / 5e-10 |
| airfoil:5 | 14,346 | 1,321 / 74 / 3e-09 | 961 / 96 / 4e-05 | 712 / 80 / 2e-05 | 456 / 39 / 5e-09 |
| blob:34 | 22,007 | 3,810 / 232 / 1e-12 | 2,781 / 196 / 6e-06 | 2,171 / 214 / 4e-06 | 1,037 / 74 / 5e-08 |
| airfoil:10 | 28,466 | 2,431 / 171 / 4e-10 | 1,904 / 173 / 5e-05 | 1,531 / 178 / 5e-05 | 913 / 90 / 3e-08 |

## Credits

The solver combines published ideas: recursive skeletonization (Martinsson and Rokhlin 2005; Ho and Greengard 2012),
scattering matrices of corners and clusters (Bremer 2012; Bremer, Gillman and Martinsson 2015) and the recursive
T-matrix algorithms of Chew. Eliminating loads during the factorization is known from sparse direct solvers (MUMPS), and
skeletonization for 2D scenes of several materials is an active field (Matsumoto). The implicit relation, the points
shared by polarizations, rows and columns, and the elimination of far fields together with the loads were worked out
here without a published source. No paper was read in full, so whether they are new is an open question. Describing each
unknown by its functionals on Gauss points was suggested by the earlier nested-proxy experiment on branch
`claude/brave-fermat-f82x29`.

## Changed files

New: `ghost_backend/compressed/skeleton.py`, `skeleton_functionals.py`, `skeleton_fields.py`, `skeleton_condition.py`,
`tests/test_twod_skeleton.py` and this directory. The hooks in `compressed/runtime.py`, `compressed/memory.py`,
`compressed/operator.py`, `twod/fields.py`, `twod/solver.py`, `twod/adaptivity.py`, `twod/checkpoints.py`,
`twod/formulations/sheet_dielectric.py` and `execution/provenance.py` act only if the solver is selected.
`NUMERICAL_METHODS.md` has a section on it.

## Reproduce

From `tools/GHOST`, on a quiet machine:

```text
cd studies/relaxed_backends
python matrix.py --out /tmp/new/matrix.jsonl --refs /tmp/refs --threads 4 \
    --cases airfoil:1 airfoil:3 --methods dense dense-mirror hmatrix hmatrix-batch64 skeleton
python matrix.py --out /tmp/new/condition.jsonl --refs /tmp/refs --threads 4 \
    --cases airfoil:1 airfoil:3 --methods hmatrix+condition skeleton+condition
python matrix.py --out /tmp/new/sweep.jsonl --refs /tmp/refs --threads 1 \
    --cases airfoil:3 --methods dense skeleton@1e-4 skeleton@1e-6 skeleton@1e-10
GHOST_SKELETON_TOLERANCE=1e-8 python matrix.py --out /tmp/new/first.jsonl --refs /tmp/refs --threads 4 \
    --cases airfoil:1 airfoil:3 --methods skeleton
python fuzz.py 0 300 --out /tmp/new/random.jsonl
GHOST_SKELETON_TOLERANCE=1e-8 python fuzz.py 0 300 --out /tmp/new/random_first.jsonl
python report.py --charts           # reads results/
```

Both scripts skip runs that the output file already holds, so writing to the files in `results/` does nothing.

The cases are those of the tables; P3 is `--degree 3` and the fine grid `--angles 1801`. The random scenes are the seeds
0 to 299, 10000 to 10119, 20000 to 20299, 30000 to 30299 and 40000 to 40199, and seed 150 with `--frequency` 0.990,
0.992, 0.994 to 0.999 and 1.001. The new ones are 300 to 399, 10120 to 10219, 20300 to 20399, 30300 to 30399 and 40200
to 40299.

| File | Purpose |
|---|---|
| `matrix.py` | Runs cases and backends in fresh processes and records memory, time and error. |
| `harness.py` | One such run, and the crowded scenes. |
| `fuzz.py` | Random scenes against dense LU. |
| `tuned.py`, `loosened.py` | Change parameters of the skeleton solver and of the default backend for one run. |
| `report.py` | Tables and charts of this page. |
