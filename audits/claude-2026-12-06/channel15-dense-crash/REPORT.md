# 15 GHz forced-Dense process failure, 5.65 m asymmetric channel — independent investigation

Plan: `PLAN.md` (committed in 0814e5b before any run of mine). Subject: baseline 414bb11 and current main b541b71.
Host: Linux x86-64, glibc 2.39, 4 logical = 4 physical CPUs (Intel Xeon, AVX-512), ~15 GiB container,
Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1. Windows, macOS and a 32 GB desktop were not available and are untested.

## Verdict

**The crash is real, reproducible on demand, and is not in GHOST's own code.** It is a segmentation fault inside
the OpenBLAS library that SciPy ships, in its multi-threaded LU factorization (`zgetrf`), when three things coincide:

1. OpenBLAS selects its **"Haswell" kernel family** (AMD EPYC 7763 does; newer Intel and AMD CPUs select "SkylakeX"),
2. the factorization runs on **exactly two BLAS threads**, and
3. the matrix order is **about 22,000 or more**.

GHOST meets all three on the hosted runner: the Base-mesh reference solve has 23,319 unknowns, and GHOST limits
BLAS to the number of physical cores, which is 2 there. The run therefore dies at the first Base-mesh LU,
about 25 minutes in. On machines with other CPUs, or with 3 or 4 BLAS threads, the same request ends in an ordinary,
correctly reported memory refusal instead.

- It is **not caused by PR #33** and not by the 414bb11 baseline: the files on the crash path are unchanged between
  them, and current main crashes identically.
- A newer OpenBLAS does not help: NumPy's bundled 0.3.31 crashes at the same place.
- **Smallest fix found:** factor the Dense matrix in column blocks of 2,048 instead of handing the whole matrix to
  one `zgetrf` call. Same pivots, same answers, no crash in any test (witness and full product run), and the
  same speed where I could compare directly. It is a
  research prototype (overlay), not applied to main. Section 5.

**Automatic trace (Part B): skipping the repeat is sound.** Nothing material changed between the two Compressed
attempts on the 35,586-unknown mesh. Section 6.

One correction to my own interim reading, kept visible: I first counted the hosted product crashes as "4 in 10,
intermittent". That was wrong. GitHub hands out different CPU models at random; sorted by CPU the result is
4 of 4 on EPYC 7763 and 0 of 6 on the others. The crash is deterministic for a given machine.

## 1. What the forced-Dense request does (Part A outcome)

Request: certified entry, factorization=dense, 15 GHz, 13 GiB grant, 180 angles, both polarizations, fresh process.

| Where | Code | CPU / OpenBLAS kernels | BLAS threads | Outcome | Time | Peak process tree |
|---|---|---|---|---|---|---|
| Here, run 1 | 414bb11 | Xeon / SkylakeX | 4 | ordinary refusal (MemoryError), return code 0 | 1,427 s | 10.31 GiB |
| Here, run 3 | 414bb11 | Xeon / Haswell forced | 4 | same refusal, return code 0 | 1,806 s | 10.33 GiB |
| Hosted, 6 runs | 0b893dc (= 414bb11 product) | Xeon 6975P-C ×5, EPYC 9V74 ×1 / SkylakeX | 2 | ordinary refusal | 1,482–1,556 s | — |
| Hosted, 4 runs | same | **EPYC 7763 / Haswell** | **2** | **SIGSEGV, wrapper exit 245** | 1,543–1,564 s | 11.08 GiB |
| Here, 2 CPUs | **b541b71 (current main)** | Xeon / Haswell forced | **2** | **SIGSEGV, return code −11** | 2,032 s | 10.24 GiB |
| Here, 2 CPUs | b541b71 + LU prototype | Xeon / Haswell forced | 2 | ordinary refusal, return code 0 | 3,304 s | 10.24 GiB |

Classification under the plan: on the hosted EPYC 7763 the outcome is **abnormal termination, SIGSEGV** — not a
memory kill (peak 11.08 GiB on a 15.6 GiB machine, no OOM line, core file written). Everywhere else it is an
**ordinary refusal**. Exit 245 is the Python wrapper passing on child return code −11.

The ordinary path, stage by stage (run 1; mesh digests equal Codex's):

| Stage | Unknowns | Result |
|---|---|---|
| quadratic, 4,228 panels, both pols | 8,456 | solved |
| cubic, 4,228 panels, both pols | 12,684 | solved |
| cubic, 5,933 panels | 17,799 | TE solved; TM stopped by the conditioning gate (1.434e6 > 1e6) |
| quadratic and cubic, 5,826 panels | 11,652 / 17,478 | solved |
| cubic, 11,862 panels | 35,586 | Dense refused: needs 20.61 GiB |
| linear Base mesh, both pols | 23,319 | solved here (327 s and 357 s). **This is where the hosted run dies.** |
| linear fine mesh | 34,966 | Dense refused: needs 18.85 GiB against the 13 GiB grant → final MemoryError |

So even where it does not crash, forced Dense cannot publish this case at 13 GiB. The peak tree stays under the grant.
Numerical agreement: my cubic 4,228-panel TE Dense field against Codex's hosted one, 1.85e-15; run 1 against run 3
(different kernels), at most 3.2e-15.

## 2. Where it crashes

All four hosted core files and the local reproduction show the same place.

- Python stack (main thread): `reference_solve` (adaptivity.py:141) → Base-mesh solve → `fields.py:56` →
  `linalg/dense.py:129 __init__` → `dense.py:208 _factor_double` → `scipy.linalg.lu_factor`.
- Native stack (faulting thread, an OpenBLAS worker): `zgemm_oncopy_HASWELL` ← `inner_advanced_thread` ←
  `exec_threads` ← `blas_thread_server`. Main thread: `scipy_zgetrf_` → `zgetrf_parallel` → `inner_basic_thread`.
- Timing: seconds after the LU starts (the residual spool file had just been written). In the local reproduction it
  is the first Base-mesh polarization (last progress line "Base mesh: VV … Assembled"); the hosted logs do not
  record which polarization.

Why two threads: `execution/options.py blas_core_budget()` is `min(allocated CPUs, physical cores)`. The hosted
runner has 4 logical CPUs on 2 physical cores, so BLAS gets 2. This host has 4 physical cores, so BLAS gets 4, which
is why my first runs did not crash.

## 3. Smallest failing stage: one library call, no GHOST code

`lu_witness.py` factors a random complex matrix with `scipy.linalg.lu_factor` in a fresh process. Nothing from GHOST
is imported. Counts are crashes / runs. "Haswell" rows are hosted jobs with `OPENBLAS_CORETYPE=Haswell` set (plus
native EPYC 7763 jobs) and local runs with the same setting; the crash site in the core files is the one in section 2.

| OpenBLAS kernels | Threads | Order n | SciPy `lu_factor` | Blocked LU (prototype) |
|---|---|---|---|---|
| Haswell | 2 | 10,000 – 20,000 (6 sizes) | 0 / 6 | — |
| Haswell | 2 | 22,000 | **1 / 1** | — |
| Haswell | 2 | 23,100 – 23,400 (5 sizes) | **10 / 10** | 0 / 1 (23,400) |
| Haswell | 2 | 23,319 (the Base-mesh size) | **9 / 9** (7 hosted, 2 local) | 0 / 5 (4 hosted, 1 local) |
| Haswell | 2 | 24,000, 25,000, 27,000 | **3 / 3** | 0 / 1 (27,000) |
| Haswell | 2, NumPy's OpenBLAS 0.3.31 instead of SciPy's 0.3.30 | 23,319 | **5 / 5** (3 hosted, 2 local) | — |
| Haswell | 1 | 23,319 | 0 / 1 | — |
| Haswell | 3 | 23,319; 28,300; 28,450 | 0 / 5 | — |
| Haswell | 4 | 23,319; 27,000 | 0 / 6 | 0 / 2 |
| SkylakeX | 2 | 10,000 – 23,319 (12 sizes) | 0 / 16 | 0 / 4 |
| SkylakeX | 4 | 17,799 – 27,000 | 0 / 40 | 0 / 5 |
| SkylakeX | 1 and 3 | 23,319; 28,300; 28,450 | 0 / 4 | 0 / 1 |

Reading:
- On Haswell kernels with 2 threads the crash is deterministic from somewhere between n = 20,000 and 22,000 upward.
  It crashes about 45 s into the factorization every time.
- One, three and four threads did not crash at the sizes that fit in 16 GB. Whether more threads only move the
  threshold to larger matrices is **not known**; a size that would test it for 4 threads does not fit in these machines.
- The earlier Dense solves in the same request (up to 17,799 unknowns) are below the threshold, which is why the
  run always gets as far as the Base mesh.
- Root cause inside OpenBLAS: not established. An idea I had (a 32-bit size overflow at n²/threads = 2^28) was
  tested and is **wrong**: n = 23,100 and 23,160 crash, below that boundary. I have not found a matching upstream
  report. The 0.3.34 release notes mention a "potential race condition in GETRF"; I could not test that version.

## 4. Current main

- PR #33 (414bb11..b541b71) changes `adaptivity.py`, `failure.py`, tests and docs. `linalg/dense.py` and
  `execution/options.py` are byte-identical. Codex's fixture branch has the 414bb11 product tree.
- Direct check: current main b541b71, this host restricted to 2 CPUs with Haswell kernels, same request →
  SIGSEGV at 2,032 s with the stack of section 2 (`results/t2_mainb5/`).

## 5. Smallest supported fix (research prototype, not on main)

`blocked_lu.py` — a standard right-looking blocked LU in place: `zgetrf` on a tall panel of 2,048 columns, then
`zlaswp`, `ztrsm`, `zgemm`, all from the BLAS/LAPACK SciPy already ships, with no extra copy of the matrix. Returns
the same `(lu, piv)` as `scipy.linalg.lu_factor`, so `lu_solve` is unchanged. `build_lu_overlay.py` applies it to a
copy of the product: one new file plus two call sites in `linalg/dense.py DenseFactor._factor_double`; matrices of
order ≤ 2,048, or not complex128 Fortran-ordered, still go to SciPy.

Evidence:

| Check | Result |
|---|---|
| Same factors as SciPy (n = 3,000, 512-column blocks) | pivots identical, factor difference at rounding level |
| Witness, Haswell, 2 threads, n = 23,319 / 23,400 / 27,000 | 0 crashes in 7; solve error 3e-11 to 3e-10, same as SciPy where SciPy survives |
| Witness, Haswell, 4 threads, n = 23,319 | 0 / 2 |
| **Product run, current main, 2 CPUs, Haswell kernels — stock** | SIGSEGV at the first Base-mesh LU (2,032 s) |
| **Same run with the prototype** | both Base-mesh solves complete (condition 9.906e4 and 2.447e5, residual 3e-15); run ends in the same ordinary MemoryError refusal as run 1 (fine mesh needs 18.85 GiB), return code 0 |
| Fields of the patched run against run 1 (unpatched 414bb11, 4 threads, SkylakeX), all 11 solved stages | largest relative difference 2.6e-15 |
| `tests/test_dense_residual_capacity.py`, `tests/test_dense_angle_workspace.py` on the patched copy | 10 passed. These use small matrices, so they mostly exercise the unchanged SciPy route; they show nothing was broken, not that the new route is covered |

Speed (LU seconds). Same machine, same kernels, one run each — this host, SkylakeX, 4 threads:

| Order n | SciPy `lu_factor` | Blocked |
|---|---|---|
| 17,799 | 76.6 s | 77.8 s |
| 23,319 | 169.5 s | 167.7 s |

Pivot checksums are identical in both rows. On the failing configuration (Haswell kernels, 2 threads, n = 23,319,
hosted Xeon 6975P-C) the blocked LU takes 288 s; the only SciPy setting that survives there, one thread, takes 573 s.
Hosted timings across jobs are not comparable with each other because the CPU model is assigned at random
(one such unlike pair, n = 27,000 on SkylakeX: SciPy 350 s on a Xeon, blocked 491 s on an EPYC).
Fair statement: no measurable cost at these sizes on the one machine where I could compare directly; not measured
on other CPUs or at larger sizes.

Alternatives considered:
- Force one BLAS thread for large LU: avoids the crash (1 run) but is about twice as slow as blocked.
- Use more BLAS threads than physical cores: 3 and 4 threads did not crash, but this is unproven as a guarantee and
  reverses a deliberate GHOST choice.
- Upgrade the library: 0.3.31 crashes too.

What the prototype does not cover, and what should be reviewed before adopting it:
- Other whole-matrix LU calls in the product are untouched and untested: `linalg/workspace.py strict_lu_factor`
  (used by `refined_lu.py`, `hierarchical.py`, `compressed/inverse.py`), `twod/solver.py:694`, `bor/factor.py`.
  Whether single-precision (`cgetrf`) or real (`dgetrf`) factorizations crash the same way was not tested.
- It reaches LAPACK through `scipy.linalg.cython_lapack` function pointers called with ctypes. That works on these
  wheels; it is not a documented calling route, and it is untested on Windows and macOS.
- The GHOST test suite was not run on the overlay beyond the two Dense test files noted in the table.
- The product-level before/after pair is one run each, on this host emulating the hosted condition; the patched
  product was not run on a native EPYC 7763.
- It also changes behaviour where nothing was broken (all CPUs, all thread counts). Restricting it to the failing
  condition is possible but would leave the untested combinations exposed.

## 6. Part B — the archived Automatic trace (read, not rerun)

The second Compressed attempt on the 35,586-unknown mesh is a **whole-request replay**:
`execution/options.py configured_execution.invoke()` catches the failure and reruns the entire request with the next
mode in its list, Dense. Inside that replay the adaptive controller chooses the backend per mesh again; on a refined
mesh the request-level "dense" preference no longer applies, so it selects Compressed on that mesh again.

| Item | First attempt | Second attempt |
|---|---|---|
| Mesh endpoint digest | f336bb99… | same |
| Degree, polarization | cubic, TE | same |
| Compressed refinement readings | first 0.026548091883710753, last 2.6078614698827467e-14 | bit-identical |
| Dense forecast for this mesh | 20.61 GiB | 20.61 GiB |
| RAM allowance | 12.30 GiB | 12.17 GiB |
| Same-mesh Dense retry | priced, declined | priced, declined |
| Fallback available afterwards | none | none |

Against the plan's rule: (1) identical mesh, degree, polarization, settings — yes; (2) nothing the Compressed build
depends on changed — the allowance moved by 0.13 GiB, and the failure is not a memory refusal; the readings are
bit-identical; (3) the first failure is a deterministic numerical stall — yes; (4) no new fallback — yes.
**Skipping the repeat is sound.** In the archive the whole request took 3,606 s, of which the replay was about 1,591 s.

Witness on current main b541b71 (my runs, this host): stock 3,431 s; with a narrow skip rule 1,752 s (−49%);
same refusal text apart from the allowance figure (11.91 vs 11.88 GiB); Dense rejections counted 2 vs 1.
The rule (`build_replay_overlay.py`) skips the Dense replay only when the failure is a Compressed probe stall on a
refined mesh whose same-mesh Dense retry was already priced and declined.

Limits: one geometry; the first attempt's exception object is not in Codex's archive, so "ultimately refused with
the same text" rests on my reruns; the rule has not been run through the test suite.

## 7. Weaknesses and disclosures

- **My own instrumentation crashed one run.** Run 2 died at 85 s with SIGSEGV in `faulthandler`'s periodic
  all-thread dump (it reads other threads' frames without the interpreter lock). I disabled the periodic dump and
  repeated the run as run 3. Fatal-signal tracing and core dumps stayed on. Run 2 is archived, not counted.
- **Steps added after the plan:** forcing Haswell kernels, the hosted workflows, the pure-SciPy witness, the blocked
  LU, the replay-skip overlay runs, the two-CPU product runs.
- **Hosted runs used this repository's GitHub Actions minutes**: two workflow files on my branch only
  (`.github/workflows/claude-channel15-crash.yml`, `claude-channel15-lu-witness.yml`), each triggered only by a push
  that edits that file. Roughly 10 product runs of ~27 min and ~45 witness jobs. They can be deleted after review.
- **A step I attempted and was refused:** a helper workflow to print another run's artifacts into a job log was
  blocked by the session's permission check and was never pushed. Hosted evidence here comes from job logs only.
  The core-file artifacts of run 47672490651 still exist on GitHub for anyone with access.
- Most of my first two witness rounds landed on SkylakeX machines and said nothing about the failing path; round 4
  forces the kernels. The tables above label every row by kernel family.
- Codex's original failing job does not record its CPU model; that it was an EPYC 7763 is an inference.
- Which OpenBLAS source line faults, and why two threads, are not established.

## 8. Not checked

Windows, macOS, a 32 GB desktop; AMD Zen CPUs other than through the Haswell-kernel setting and native EPYC 7763;
matrices larger than 28,450; thread counts above 4; single-precision and real LU; OpenBLAS 0.3.34 or MKL;
the other product LU call sites; the full GHOST test suite on either overlay.

## 9. Reproduce

```
A=audits/claude-2026-12-06/channel15-dense-crash

# the crash in ~1 minute, no GHOST code (needs ~9 GiB; any x86-64 CPU with AVX2)
OPENBLAS_CORETYPE=Haswell python $A/lu_witness.py scipy   23319 2 1     # expect returncode -11
OPENBLAS_CORETYPE=Haswell python $A/lu_witness.py blocked 23319 2 1     # expect ok

# the product crash on current main and the patched run (~35 min each; S = scratch dir holding
# `git archive b541b71` extracted as $S/mainb5 and a copy as $S/ov_lu)
python $A/build_lu_overlay.py $S/ov_lu
S=$S $A/run_lu_product.sh

# the plain forced-Dense run with full tracing
python $A/launch.py OUT/dense python $A/inner.py $S/main41 $A/results/case.geo 15 OUT/dense --budget 13 --mode dense --dump-every 0
python $A/timeline.py OUT/dense

# Part B witness (stock, then replay-skip overlay; ~1 h and ~30 min)
python $A/build_replay_overlay.py $S/ov_replay && S=$S $A/run_replay.sh
```

## 10. Raw data (`results/`)

| Path | Content |
|---|---|
| `case.geo` | Codex's geometry, byte copy (sha256 d1b820a1…) |
| `run1/`, `run3/` | forced-Dense runs on 414bb11: events, fault file, RSS trace, fields, launch record |
| `run2/` | the run my own tracing crashed, with its gdb backtrace |
| `t2_mainb5/`, `t2_ov_lu/` | current main with 2 CPUs and Haswell kernels: stock (crash) and patched |
| `hosted/round1_…`, `round2_…` | job logs of the 10 hosted product runs, with gdb backtraces |
| `hosted/lu_round1…4_…` | job logs of the pure-SciPy witness (round 4 = Haswell forced) |
| `lu_local/` | local witness output |
| `codex_archive/` | the four files of Codex's archived Automatic trace that Part B reads |
| `auto_mainb5/`, `auto_ov_replay/` | Part B witness runs |
