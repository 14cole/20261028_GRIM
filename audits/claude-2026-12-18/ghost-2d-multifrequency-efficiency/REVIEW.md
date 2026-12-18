# GHOST 2-D — multifrequency computational efficiency (independent investigation)

Baseline: `9031e3af37857db4cd78c330b57722d0f03885a4` (main), read and run from a detached worktree.
Nothing in the product was changed. Every behaviour change below is an in-memory wrapper inside my own
scripts (`scripts/`). Host: Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1.
Windows and macOS: not run.

Field differences are `max |a − b| / max |b|` over all angles and both polarisations at one frequency.

## Verdicts

| # | Question | Answer |
|---|---|---|
| 1 | Can completed frequencies be kept when a later one fails? | Yes, and on the desktop path they already are, when a recovery folder is in use. A direct multi-frequency call to the solver loses them, and replays the whole request on every retry. |
| 2 | Is selective replay numerically safe? | Yes. In every test the frequencies that were not replayed were bit-identical to a clean sweep. |
| 3 | Is there worthwhile frequency-independent reuse? | No. Mesh, quadrature, clustering and distances together are 1–7% of the work. The cost is the frequency-dependent kernel. |
| 4 | Previous-frequency factorisation as preconditioner? | Not worthwhile. It is valid only for very small frequency steps and still needs the full matrix. |
| 5 | One top-frequency mesh, or bands, instead of one mesh per frequency? | No. Per-frequency meshes (today's default) were fastest in every case: single mesh 1.5–2.4× slower, bands 1.05–1.9× slower, with no accuracy benefit that matters and worse conditioning. |
| 6 | Largest measured gain | Running several frequencies at once: 959 s → 566 s on the airfoil. Four threads inside one frequency gave only 1,132 s → 959 s. The limit on going further is a memory reservation about four times larger than what was used. |

## Ranked recommendations

| Rank | Recommendation | Measured benefit | Complexity | Numerical risk | Counterexample / limit | Applies to |
|---|---|---|---|---|---|---|
| 1 | Let more frequencies run concurrently: tighten the per-frequency memory forecast for hierarchical solves, and prefer one thread per frequency worker over many threads in one frequency when the sweep has at least as many frequencies as cores | Airfoil 1–10 GHz: sequential, 4 threads 959 s; 3 concurrent workers 566–572 s (1.7×). Lower bound with 4 concurrent: about 283 s (another 2×). Reservation peaked at 13.68 GiB while the largest process used about 3.5 GiB | Low to medium (forecast calibration, scheduling rule) | None to the fields (identical to ≤ 3e-12; one frequency changed backend). Real risk is memory over-commit if the forecast is cut too far | A sweep whose largest frequency needs most of the RAM gains nothing; dense frequencies do scale with threads (2.2× at 5.8k unknowns) | Any sweep with several frequencies that fit in memory together — most practical sweeps |
| 2 | Make retry frequency-local on direct multi-frequency solver calls (route them through the per-frequency driver, or move the retry loop inside the frequency loop) | Failure at frequency 1 / 3 / 5 of 5: direct call 61 / 81 / 106 s, per-frequency path 62 / 61 / 64 s (clean: 52 s). One dense failure turned the whole direct sweep hierarchical: 72–87 s against 48 s (clean 39 s) | Low | None found: untouched frequencies bit-identical | If the failure cause is shared by all frequencies (a shared reference mesh, basis order, precision) every frequency must be redone anyway | Scripts, tests, batch tools; the desktop path already behaves this way |
| 3 | Do not stop the sweep at the first frequency that cannot be solved: finish the others, mark the failed one, and return the partial result to API callers as well | A failure at frequency 3 of 5 discarded two later frequencies that solve in 10 s each; without a recovery folder the caller receives nothing at all, including the two finished ones | Low to medium | None if the failed frequency is clearly marked and never filled in | Memory exhaustion from retained results should still stop the run | All sweeps |
| 4 | Keep one mesh per frequency as the default; do not use a reference mesh to "stabilise" a sweep | See mesh table: single top mesh costs 1.5–2.4× and raised the condition estimate 1.3–47× at the lowest frequency; banding costs 1.05–1.9× | None (no change) | — | A user who wants one mesh for every frequency for other reasons still can | All geometries tested |
| 5 | Hand the airfoil 5 GHz on the 7 GHz mesh case to the hierarchical weighting work | Hierarchical solve rejected its own operator ("sampled hierarchical operator error exceeds the release limit") and fell back to tiled: 385 s and 8.0 GiB retained, against 81 s and 0.66 GiB on its own mesh | — | — | Not seen on the 10 GHz mesh at any frequency, so it is erratic | Over-meshed frequencies |
| 6 | Rational interpolation of the solved fields across frequency, for finely stepped sweeps only | With the step well below c/(2D): 2–4× fewer solves at 1e-3 or better (airfoil 1–2 GHz: 12 of 41; PEC body: 25 of 101) | Medium to high | High: interpolated values have no residual check; my error indicator under-reported once (6e-4 shown, 6e-2 true); a lossless dielectric with sharp resonances needed 45 of 101 and uniform thinning failed outright | Useless when the step is near or above c/(2D): the required airfoil sweep (1 GHz steps, c/(2D) ≈ 0.5 GHz) gains nothing | Only dense sweeps of smooth, lossy or PEC targets. Not recommended for the automatic solver; at most a clearly labelled preview |
| 7 | Rank forecast for hierarchical blocks from a neighbouring frequency | Upper bound 15–30% of one hierarchical frequency: sampling is 33–48% of the solve and a perfect forecast would cut the sampled entries to 33–49%. For a 5% step (airfoil 3.8 → 4.0 GHz, same mesh) 96% of block groups were within 2 of the earlier rank; for a 50% step 87% were under-forecast | Medium | Medium: the extra samples are also the error check, so the real saving is smaller than the bound | Needs a shared mesh, which rank 4 says costs more than this saves; block lists changed between 2 and 4 GHz | Hierarchical solves in finely stepped sweeps on one mesh only |
| 8 | Reuse of mesh, quadrature, clustering, distances and normals across frequencies | 1–7% at most; clustering and partition 0.1% | Medium | Low | A distance cache needs 16 bytes per point pair, more than the matrix | Not worth doing |
| 9 | Previous-frequency LU as preconditioner, or polynomial interpolation of the matrix in frequency | Negative | High | Medium to high | See section 2 | Not recommended |

## 1. Frequency-local recovery

How the baseline works (read from the code, then confirmed by runs):

- The desktop path calls `execution/fresh_sweep.run_fresh`, which calls the solver once per frequency.
  The Automatic retry wrapper (`execution/options.py`) therefore sees one frequency at a time.
- A direct call `solve_monostatic_rcs_2d(..., frequencies_ghz=[many])` puts the same wrapper around the
  whole request, so one failure replays every frequency.
- Completed frequencies are written to disk only when a `RecoveryRun` is supplied. Without it they live in
  memory and are lost to the caller when a later frequency raises. A later solve never reads an earlier
  run's folder (deliberate: "A new solve never opens a previous run").
- At this baseline Automatic retries a hierarchical failure in tiled mode only for a sheet-correction
  rejection or an operator-integrity error. A memory error or a hierarchical rejection is retried only if
  another mode is admitted by the memory plan.

Test: nested dielectric `n5_cw_m100`, 5 frequencies 1.0–1.2 GHz, 3,320 unknowns, 37 angles, failures
injected in memory at a chosen frequency. Budget 0.7 GiB makes Automatic choose hierarchical; without the
budget it chooses dense.

| Case | Path | Wall | What was replayed | Completed frequencies vs clean sweep |
|---|---|---|---|---|
| Clean, hierarchical | per-frequency | 52.6 s | — | — |
| Clean, hierarchical | direct | 51.8 s | — | — |
| Sheet rejection at frequency 1 | per-frequency | 62.0 s | frequency 1 only | all 0 |
| Sheet rejection at frequency 3 | per-frequency | 60.5 s | frequency 3 only | all 0 |
| Sheet rejection at frequency 5 | per-frequency | 63.8 s | frequency 5 only | all 0 |
| Sheet rejection at frequency 1 | direct | 61.4 s | frequency 1 | all 0 |
| Sheet rejection at frequency 3 | direct | 80.8 s | frequencies 1–3 | all 0 |
| Sheet rejection at frequency 5 | direct | 106.4 s | frequencies 1–5 | all 0 |
| Integrity error at frequency 3 | per-frequency | 72.2 s | frequency 3, in tiled mode | others 0; frequency 3 differs 2.2e-9 (different backend) |
| Sheet rejection twice at frequency 3 (unrecoverable) | per-frequency | 40.1 s | — | run stops; frequencies 1–2 exist only in the recovery folder; 4–5 never attempted |
| Same | direct | 61.4 s | — | nothing returned |
| Memory error / hierarchical rejection at frequency 3, dense not admitted | per-frequency | 31.6 / 32.7 s | none (no admitted alternative) | run stops after 1–2 |
| Clean, dense | per-frequency | 39.3 s | — | — |
| Dense fails at frequency 3 (memory, linear-algebra, sheet or integrity error) | per-frequency | 47.7–48.2 s | frequency 3 only, hierarchical | others 0; frequency 3 differs 2e-9 |
| Dense fails at frequency 3 | direct | 71.7 s | whole sweep, all hierarchical | all five differ 7e-10 to 2e-9 |
| Dense fails at frequency 5 | direct | 86.9 s | whole sweep, all hierarchical | same |
| Forced tiled (not Automatic), any failure | either | — | none: a forced mode has no retry | run stops |

When complete replay is still required for integrity:

- The failure changes something every frequency shares: a common reference mesh, the basis order, the
  precision, or the material library. Then every frequency must be redone for a consistent result.
- Within one frequency the two polarisations share the operator and must be replayed together. That is
  already how the wrapper behaves.
- Nothing numerical is carried from one frequency to the next on the per-frequency path. The only
  cross-frequency items are caches of inputs (materials, validated geometry, mesh sizing) and a
  pay/no-pay hint for right-hand-side compression. The bit-identical results above confirm this.

Not tested: failure injection inside spawned frequency workers (my in-memory wrappers do not reach a
spawned process), and real (not injected) failures.

## 2. Frequency-independent reuse

What does not depend on frequency: panel end points, lengths, normals, quadrature nodes and weights (for a
shared mesh), the cluster tree and block partition, distances and normal projections between point pairs.
What does: the Hankel kernels, every matrix entry, block ranks, factors, right-hand sides, and material
values where a table is used. With per-frequency meshes even the first group changes.

Measured shares:

| Item | Measurement | Share |
|---|---|---|
| Everything outside the timed solver stages (meshing, planning, validation) | 0.27 s of 6.6 s at 2.9k unknowns; 2 s of 199 s at 28k | 1–4% |
| Cluster tree + partition | 0.012 s of 12–13 s (3,358 unknowns); 0.05 s of 47–54 s (airfoil, 11,452 unknowns) | 0.1% |
| Distances and normal projections against kernel evaluation | 0.031 s against 0.19 s (product Hankel) or 0.40 s (SciPy) per 2.25 million point pairs | 4–7% of kernel work, and caching costs 16 bytes per pair |
| Hierarchical matrix fill | 130 s of 199 s at 10 GHz | 65%, all frequency-dependent |

Previous-frequency LU reused for the next frequency (fixed mesh, GMRES to 1e-12, `scripts/pre.py`):

| Body | Frequency step | Change in k·D | GMRES iterations per right-hand side | Plain refinement with the old factor |
|---|---|---|---|---|
| Dielectric, 0.7 wavelengths | 0.1% | 0.004 | 6 | converges, 7 passes |
| | 1% | 0.04 | 11 | converges, 21 passes |
| | 3% | 0.13 | 18 | stalls |
| | 10% | 0.43 | 30 | diverges |
| Multi-body, 15 wavelengths | 0.1% | 0.1 | 8–9 | converges, 8 passes |
| | 1% | 1.0 | 21 | converges, 35 passes |
| | 3% | 2.9 | 51 | fails |
| | 10% | 9.6 | no convergence in 270+ | fails |

The new matrix must still be assembled (the largest stage), each iteration costs a full matrix product per
right-hand side, and a monostatic sweep has hundreds of right-hand sides. One LU of 2,488 unknowns took
0.62 s; one preconditioned solve took 0.18–0.64 s per right-hand side. It loses in every case measured.

Polynomial interpolation of matrix entries in frequency: five nodes reproduce the matrix to 1e-9 over a
band of k·D = 0.4, but the solution error is the matrix error times the condition number (1.8e-5 there,
3.7e-3 over k·D = 4.8, 0.09 over 9.6). It needs five stored matrices and still one factorisation per
frequency. Not competitive.

The second prototype run stopped with a product memory-budget error at its last band (my script held
several matrices). Its log is kept; the rows above were complete before that.

## 3. Multifrequency discretisation

Sweeps of four frequencies at 0.25, 0.5, 0.75 and 1 × top frequency, 20 panels per wavelength, 361 angles.
"own" = one mesh per frequency (default), "band2" = two bands each meshed for its top, "top" = one mesh
for the highest frequency. Times in this table were taken with up to three runs in parallel, so use the
ratios; timed-alone figures follow.

| Geometry | Type | Dense: own, band2/own, top/own | Compressed: own, band2/own, top/own | Condition top/own at lowest f | Error vs 40-per-wavelength mesh at lowest f: own → top |
|---|---|---|---|---|---|
| pec800 | PEC | 22 s, 1.24, 2.04 | 28 s, 1.23, 1.63 | 1.3 | 1.6e-4 → 1.4e-5 |
| rotated80 | asymmetric dielectric bodies | 22 s, 1.34, 2.02 | 38 s, 1.22, 1.63 | 3.8 | 2.2e-3 → 1.7e-4 |
| tilted60 | asymmetric dielectric | 31 s, 1.30, 1.67 | 47 s, 1.25, 1.51 | 4.6 | — |
| bodies600 | several dielectric bodies | 19 s, 1.86, 2.32 | 35 s, 1.83, 2.44 | 3.8 | 1.6e-3 → 1.4e-4 |
| coatLarge | coated | 30 s, 1.39, 2.16 | 46 s, 1.30, 1.73 | 3.8 | — |
| egg_coat | coated, lossy | 96 s, 1.05, 1.68 | 101 s, 0.95, 1.20 | 3.0 | — |
| rt_mag | magnetic | 32 s, 1.35, 2.03 | 50 s, 1.14, 1.53 | 4.2 | 6.7e-4 → 5.4e-5 |
| sheet100 | impedance card | 32 s, 1.37, 2.00 | 49 s, 1.10, 1.50 | 3.8 | 2.2e-4 → 2.6e-5 |
| rt_g2e-5 | near contact (2e-5 gap) | 24 s, 1.43, 2.16 | 41 s, 1.31, 1.81 | 3.9 | — |
| csv | tabulated (frequency-dependent) dielectric, ±20% band | 18 s, —, 1.40 | 25 s, —, 1.24 | 2.0 | — |

Timed alone:

| Sweep | Threads | own | band | top |
|---|---|---|---|---|
| rotated80 | 1 | 23.0 s | 28.1 s | 44.5 s |
| rotated80 | 4 | 13.7 s | 15.5 s | 21.4 s |
| egg_coat | 1 | 77.8 s | 101.3 s | 151.9 s |
| egg_coat | 4 | 35.4 s | 45 s | 63.4 s |
| airfoil 1–10 GHz | 4 | 959 s | 1,483 s (3 bands) | 2,083 s |

Does over-meshing at low frequency cause harm?

- Conditioning: yes, steadily. The condition estimate rose 1.3–4.6× at a quarter of the top frequency and
  47× on the airfoil at one tenth (9.8e5 against 2.1e4).
- Cancellation or loss of accuracy: none found. On a fixed mesh of two concentric cylinders taken from
  1 GHz down to 0.001 GHz (366 to 366,000 panels per free-space wavelength) dense and compressed solves
  both stayed within 1.1e-5 to 8.4e-5 of an independent series, and the condition estimate stayed below
  5e5. The finer mesh was, as expected, more accurate at low frequency.
- Unnecessary rank and storage: yes. On the airfoil's 10 GHz mesh the 1 GHz solve retained 1.78 GB and
  evaluated 2.2e8 coefficients, more than the 10 GHz solve (1.42 GB, 1.9e8). On its own mesh 1 GHz is a
  144 MB dense matrix solved in 6 s. Cost per frequency on a shared mesh is flat, so the cheap low
  frequencies are lost.
- A real failure: airfoil 5 GHz on the 7 GHz mesh, described in recommendation 5.
- Compressed against dense on the identical mesh stayed at 2e-9 or better everywhere, including the
  over-meshed cases.

Physical mesh convergence, assessed independently: at 20 panels per wavelength the fixtures sit 1e-4 to
3e-3 from a mesh twice as fine, at every frequency of the sweep (so per-frequency meshes hold a constant
error, as intended). The airfoil at its default density differs from the finer banded and top meshes by
1e-5 at 1 GHz falling to 3e-7 at 9 GHz.

Per-frequency meshes do not roughen a fine sweep: over 101 frequencies the difference between own-mesh
and fixed-mesh results changed by at most 5e-5 from one frequency to the next.

Electrically small and frequency-dependent materials: per-frequency meshing handled both without issue in
these tests. A geometry meshed with a fixed panel count per primitive does not shrink at low frequency;
that is the user's explicit choice and was accurate down to 0.001 GHz.

## 4. Airfoil benchmark, 1–10 GHz in 1 GHz steps, 361 azimuths, Automatic

Unknowns 2,996 at 1 GHz to 28,466 at 10 GHz. Dense at 1–3 GHz, hierarchical from 4 GHz.

| Configuration | Wall | CPU | Peak RSS (largest process) | Max retained | Coefficients | Max condition estimate | Fields vs sequential 4-thread run |
|---|---|---|---|---|---|---|---|
| own mesh, 1 thread | 1,132 s | 1,131 s | 3.7 GiB | 1.42 GB | 9.0e8 | 9.3e4 | ≤ 2e-14 |
| own mesh, 4 threads | 959 s | 1,628 s | 3.8 GiB | 1.42 GB | 9.0e8 | 9.3e4 | reference |
| own mesh, automatic workers (3 active) | 572 s | 1,205 s | 3.5 GiB | 1.42 GB | 9.2e8 | 9.3e4 | ≤ 3e-12 |
| own mesh, 4 workers × 1 thread (3 active) | 566 s | 1,198 s | 3.5 GiB | 1.42 GB | 9.2e8 | 9.3e4 | ≤ 3e-12 |
| own mesh, 4 workers × 4 threads (3 active) | 569 s | 1,199 s | 3.6 GiB | 1.42 GB | 9.2e8 | 9.3e4 | ≤ 3e-12 |
| 3 bands, 4 threads | 1,483 s | 2,927 s | 5.7 GiB | 8.03 GB | 2.0e9 | 1.9e5 | 1e-5 … 2e-7 (finer meshes) |
| top mesh, 4 threads | 2,083 s | 3,487 s | 3.3 GiB | 1.78 GB | 2.0e9 | 9.8e5 | 1e-5 … 3e-7 (finer meshes) |
| dense, own mesh, 1–4 GHz only, 4 threads | 126 s | 395 s | 6.4 GiB | — | — | 4.3e4 | Automatic matches to ≤ 1e-11 at all four |

Stage seconds at 10 GHz (1 thread / 4 threads): hierarchical fill 138 / 130, solve for 361 angles 32 / 24,
factorisation 16 / 19, condition estimate 36 / 18. The fill, which is two thirds of the time, does not
speed up with threads. That is why frequency-level parallelism wins, and why the workers gave the same
time with one or four threads each.

Same-mesh dense comparison was feasible to 4 GHz (11,452 unknowns). Above that the dense matrix does not
fit this host alongside its residual copy; the 5–10 GHz results are supported by the 1e-5 to 3e-7
agreement between three independent meshes, not by a dense reference.

Per-worker peak is the largest single process; I did not record the sum over concurrent workers.

## 5. Frequency interpolation of results (research only)

`scripts/fint.py`: solve a subset of a fine sweep, rebuild the rest, score against the solved truth.
One rational function with common poles for all angles and both polarisations, against a cubic spline.

| Sweep (fixed mesh) | Points | Band ÷ c/(2D) | Fewest solves for ≤ 1e-3: spline | rational, uniform | rational, adaptive |
|---|---|---|---|---|---|
| airfoil 1–2 GHz | 41 | 2 | 21 | 11 | 12 |
| pec800 40–46.6 GHz | 101 | 6 | 35 | 18 | 25 |
| rt_mag 8–10 GHz | 101 | 4 | 35 | 35 | 25 |
| rotated80 12.8–16 GHz | 101 | 4 | 51 | 51 | 42 |
| d_unequal 0.5–1.5 GHz (lossless, resonant) | 101 | 1.4 | fails | fails | 45 |

Roughly three to ten solves per c/(2D) of bandwidth are needed, more for multi-body and resonant targets.
A first attempt with a PEC sweep sampled at 1.7 points per c/(2D) failed completely and is kept in the raw
data. The adaptive indicator was wrong by a factor of 100 once (rt_mag, 23 solves).

## Side observations (single-frequency; passed on, not investigated)

- With 361 angles the solve stage is as large as the dense factorisation at 2–4k unknowns
  (for example PEC, 2,152 unknowns: solve 6.7 s, factorisation 2.1 s over four frequencies).
- The condition estimate took 8–12% of the airfoil sweep.
- At 2 GHz on the airfoil about a quarter of the wall time was outside the named solver stages.

## Weaknesses of this investigation

- One host, 4 cores, 15 GiB. The parallel-frequency result depends on core count and memory; the
  projected 283 s is a bound from per-frequency times, not a measurement.
- Thread counts were set through my harness options, not through the desktop defaults.
- The sweeps in the first mesh table shared the machine with other runs; only ratios are quoted from it.
  The one-thread airfoil run overlapped short recovery tests during its first minutes.
- Failures were injected, at the solve call, in the parent process only.
- The rank-forecast bound comes from two geometries (22–24 and 74–91 block groups) and counts entries,
  not time; no forecast was actually implemented.
- Process times on this host occasionally disagreed with the wall clock between my commands (the machine
  appears to pause when idle). All quoted times are measured inside the runs themselves.
- Interpolation was scored on 37 angles and on fixed meshes.
- No Windows or macOS run. No product tests were re-run; nothing in the product changed.

## Reproduce

```
git worktree add --detach W 9031e3af37857db4cd78c330b57722d0f03885a4 ; T=W/tools/GHOST
# recovery, mesh strategies, fine sweeps (lists hold the exact arguments; replace paths)
bash scripts/trun.sh scripts/la.txt 3 OUT scripts/mf.py ; bash scripts/trun.sh scripts/ld.txt 2 OUT scripts/mf.py
bash scripts/tb.sh scripts/lb.txt OUTB                     # timed chain, one run at a time
python scripts/recsum.py OUT NPZ ; python scripts/mmsum.py OUT NPZ ; python scripts/afsum.py OUTB NPZB
python scripts/pre.py $T geo/d_unequal.geo meters o.json f0=1
python scripts/fint.py raw/fields/fine_airfoil.npz o.json 0.303
python scripts/part.py $T geo/rotated80.geo 12.8,19.2,24.3,25.6 meters o.json ppw=20 ; python scripts/part.py $T geo/airfoil.geo 2,3.8,4 inches o.json
python scripts/lowc.py scripts/cser.py raw/sweeps raw/fields
```

Raw data: `raw/sweeps` (per-run JSON), `raw/timed` (timed chain), `raw/fields*` (amplitudes),
`raw/prototypes` (tables, prototype outputs, logs).
