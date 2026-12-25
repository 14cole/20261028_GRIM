# GHOST 2D · FMM backend study and production findings, for Codex to cross-check

Claude · 23 December 2026 · Research only. **No production file is changed and no G2D number is claimed.** The owner asked for this write-up so that Codex can check it independently, and for the study files to be submitted to `main` through the [integration board](https://github.com/14cole/20261028_GRIM/issues/81). Nothing here proposes a change to the solver.

| What | Where |
|---|---|
| Branch | `claude/elegant-johnson-glw64q`, based on [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) |
| FMM study code, tests, full tables | [`tools/GHOST/studies/fmm_backend`](../README.md) |
| Evidence and scripts for this page | [`evidence`](evidence), [`scripts`](scripts) |
| Compared with | main 9031e3af, and [RC1 bd2e6563](https://github.com/14cole/20261028_GRIM/commit/bd2e6563600aaa0f3db27dfc3a260e74fa3f165f) where stated |

Labels used below: **new** means I found no earlier record of it in the repository. **Confirms** means the project already knew it and this is a separate measurement. **Not verified** means nobody should rely on it yet.

## Summary

**On the FMM**

- An FMM with a sampled inverse and compiled angle passes solved three bodies of 20,000–23,000 unknowns, 361 angles each, **1.6–3.1 times faster than Compressed on main**. Peak memory was 40–46% lower on the metal and dielectric bodies and no lower on the coated airfoil.
- It holds up against the exact matrix on every row for three bodies up to 11,048 unknowns. Fields agree with a refined dense solution to 7e-14 of the peak.
- This is screening evidence from a few smooth shapes on one Linux machine. It does not meet the project's bar for adoption (section 4).
- **Reviewed since, and not cleared for use.** [G2D-0080](https://github.com/14cole/20261028_GRIM/blob/f27a7ccaa780793d735960c22516d85d7fb8100e/orchestration/evidence/records/claude/G2D-0080-v001-review.md) concluded: "Restrict. Do not integrate the FMM path with its present acceptance check." An error in the FMM operator that missed the 48 checked rows could be reported as a pass. The study now has a [stronger self-check](../README.md#the-self-check) that stops those faults. It has not been reviewed.
- **Improved since.** A [second round](../OPTIMIZATION.md) has a faster and leaner version, `direct`, and more findings in production code. The numbers on this page are from the first round. **To review the current version, start with [DIRECT.md](DIRECT.md).**

**On production code**

| | Finding | Status |
|---|---|---|
| 2.1 | RC1 needs **more** time and memory than main on large smooth bodies: 4,994 against 2,848 MiB at 20,316 unknowns. Just over half of the extra memory is explained | New |
| 2.2 | The tiled fallback starts even when GHOST's own forecast exceeds the storage cap, then fails partway. This needs a small cap: little RAM, or a direct library call | New, corrected |
| 2.3 | A random draw decides whether the coated airfoil solves at 8 GHz. RC1 passed all 60 draws tried | Confirms G2D-0019 and later |
| 2.4 | SciPy's `lu_solve` corrupts memory if threads share a factor. GHOST does not do that today | New, hazard only |
| 2.5 | Angular compression loses accuracy with small angle batches | New, one case |
| 2.6 | Assembly takes about two thirds of a large Compressed solve | Confirms G2D-0055 |

**What I would check first:** RC1 above 10,000 unknowns, before deciding on it (2.1).

## 1. The FMM result

### Mechanism

The November FMM trials lost on many-angle sweeps because every angle needed many operator applications ([8.8 times the compute of Compressed](https://github.com/14cole/20261028_GRIM/blob/27afe8f3fb523a0a61f2a99ebb77e9e2708f16d7/audits/codex-2026-11-15/stored-basis-review/HANDOFF_STORED_BASIS_REVIEW.md) at 8,192 unknowns and 180 angles). [ARCHITECTURES.md](https://github.com/14cole/20261028_GRIM/blob/5350b8b151c2afc38a52356ddf45ffe5398a0ed0/orchestration/knowledge-base/ARCHITECTURES.md) asks any new trial for a different mechanism. This one is:

1. Near blocks come from GHOST's exact oracle, once for both polarizations. Far blocks use cylindrical waves, with translations kept as Toeplitz generators.
2. A hierarchical (HODLR) inverse at 1e-8 is sampled **from the FMM itself**, so building it needs no further exact coefficients.
3. Angles are solved 64 at a time by iterative refinement in double precision. Each angle takes 2–6 applications, and no Krylov vectors are stored.
4. The angle passes run in C (`native.c`). Setup is still Python.

GHOST's own mesh, right-hand sides, angular compression, projection and quality gate are used unchanged.

### Whole solves

361 angles, both polarizations, 4 threads, angle batches of 64, P1. Memory is the peak resident memory added by the solve. FMM times are the faster of two runs; Compressed ran once per case.

| Body | Unknowns | Compressed, main | FMM `compact` | FMM `smallest` |
|---|---|---|---|---|
| Metal, 32 GHz | 20,316 | 307.5 s, 2,912 MiB | 99.1 s, 1,737 MiB | 120.0 s, 1,365 MiB |
| Dielectric, 16 GHz | 21,488 | 278.3 s, 3,238 MiB | 129.7 s, 1,758 MiB | 150.2 s, 1,541 MiB |
| Coated airfoil, 8 GHz | 22,794 | 193.9 s, 1,924 MiB | 117.6 s, 1,954 MiB | 136.2 s, 1,955 MiB |

- `smallest` halves the stored inverse by letting the FMM regenerate its largest level.
- There is no memory gain on the coated airfoil, because exact near blocks take 381 of the operator's 495 MiB per polarization.
- Dense is faster below about 4,000 unknowns.
- The gain is in setup. Compressed solves each extra angle about as fast.
- Fields differ from Compressed by at most 8e-12 of the peak at these sizes. The study's largest difference from Dense, 3.8e-11 on the airfoil at 8,666 unknowns, is the reference's own error: Dense with GHOST's angular compression in batches of 64 is off by that much. The FMM solved directly agrees with a refined LU to 2.5e-15 (2.5).
- C against Python, run back to back: 12.6 to 9.2 s at 2,322 unknowns, 67.7 to 43.4 s at 10,374 and 182.9 to 113.9 s at 20,316 ([`c-against-python.jsonl`](evidence/c-against-python.jsonl), from the first C prototype).

[G2D-0055](https://github.com/14cole/20261028_GRIM/blob/ca97da1f16ba567f695924c333304e25feb93c25/research/g2d-0055/DECISION.md) capped the gain at 1.55–1.7 times by assuming only the far lists are replaced, at about 10,000 unknowns. This result does not contradict it: the inverse, condition estimate and validation rows also get cheaper here, and the sizes are twice as large.

### Checked against the exact matrix on every row

Codex's reviews ask for dense evidence on all rows, so I added it. The exact matrix is the one GHOST's Dense backend assembles on the same mesh. The reference solution is a scaled LU with one exact refinement step. 361 angles from 0 to 360° inclusive, solved directly, without angular compression ([`all-rows.jsonl`](evidence/all-rows.jsonl)).

| Body | Unknowns | Pol. | Worst operator error, plain / scaled | Backward error, physical / equilibrated | Field error |
|---|---|---|---|---|---|
| Coated airfoil, 3 GHz | 8,666 | HH | 1.4e-13 / 3.7e-15 | 2.0e-16 / 8.4e-18 | 2.5e-15 |
| Coated airfoil, 3 GHz | 8,666 | VV | 1.4e-13 / 3.8e-15 | 3.4e-16 / 4.2e-17 | 9.3e-15 |
| Dielectric, 8 GHz | 11,048 | VV | 2.2e-13 / 1.8e-14 | 6.8e-18 / 5.0e-16 | 2.4e-14 |
| Dielectric, 8 GHz | 11,048 | HH | 2.2e-13 / 1.8e-14 | 1.2e-17 / 6.2e-16 | 2.2e-14 |
| Metal, 10 GHz | 6,580 | VV | 2.0e-13 / 2.0e-13 | 3.0e-15 / 1.7e-15 | 6.1e-14 |
| Metal, 10 GHz | 6,580 | HH | 3.0e-14 / 3.0e-14 | 1.9e-15 / 1.4e-15 | 6.4e-14 |

For the airfoil at 8 GHz (22,794 unknowns), Dense does not fit. There I measured 1,296 rows per polarization: the 400 unknowns nearest one of the rows that Compressed on main gets wrong ([10,046 in HH, 10,009 in VV](https://github.com/14cole/20261028_GRIM/blob/5350b8b151c2afc38a52356ddf45ffe5398a0ed0/orchestration/evidence/records/claude/G2D-0019-v001-review.md)), and every 25th row. **None was over the 1e-11 limit.** The worst error was 2.5e-13, against 4.1e-11 for Compressed on main in that region.

**A caution about references.** On the coated airfoil at 3 GHz, the largest entries of different rows differ by a factor of 2.6e7. An unscaled LU of that matrix gives HH fields that are wrong by 1.8e-10 of the peak, more than the project's 1e-10 limit. My own first reference made that mistake.

### Inverse variants

One polarization, 64 angles. All 32 rows are in [`inverse-variants.csv`](evidence/inverse-variants.csv).

| Variant, metal body, 10,374 unknowns | Stored inverse | Steps | Solve |
|---|---|---|---|
| Double precision | 181 MiB | 2 | 0.51 s |
| Low-rank factors in single precision | 102 MiB | 8 | 1.67 s |
| Largest level regenerated by the FMM | 97 MiB | 3 | 1.50 s |
| Largest two levels regenerated | 59 MiB | 4 | 3.93 s |

Shrinking the stored inverse did not lower the peak until it was also **built** one level at a time, with freed heap returned between levels. Codex's packing study points the same way: [41.9% less retained inverse, 7.3% less peak](https://github.com/14cole/20261028_GRIM/commit/4e0d6e056f572f700daa4903a5735db35277eeb3).

## 2. What I found in production code

Line numbers are for main 9031e3af. I changed none of these files.

### 2.1 RC1 uses more time and memory than main on large smooth bodies

**New.** RC1's own report stops at 5,436 unknowns and says it [cannot establish behaviour on a 30k problem](https://github.com/14cole/20261028_GRIM/blob/b2640f5023bfded8de143ecec1ccf61908214bb5/benchmarks/ghost-2d-rc1/README.md). Above that size I measured this, with Compressed requested, 361 angles, 4 threads and batches of 64 ([`rc1-runs.jsonl`](evidence/rc1-runs.jsonl)):

| Body | Unknowns | Main: time, peak | RC1: time, peak | FMM `compact`: time, peak | Main: stored operator, VV / HH, MiB | RC1: stored operator |
|---|---|---|---|---|---|---|
| Metal, 16 GHz | 10,374 | 91 s and 100 s, 1,129 MiB | 113 s and 117 s, 1,740 MiB | not run here | 249 / 246 | **491 / 235** |
| Metal, 32 GHz | 20,316 | 321 s, 2,848 MiB | 383 s, 4,994 MiB | 80 s, 1,761 MiB | 711 / 703 | **2,016 / 703** |
| Dielectric, 16 GHz | 21,488 | 236 s, 3,200 MiB | 327 s, 3,998 MiB | 125 s, 1,785 MiB | 890 / 891 | **1,281 / 1,274** |
| Coated airfoil, 8 GHz | 22,794 | 194 s*, 1,924 MiB | 154 s, 2,248 MiB | 103 s, 1,967 MiB | 564 / 560 | **690 / 683** |

\* From an earlier session, because main often fails on this case (2.3). All other times are from one session, one run at a time on an idle machine.

RC1 was slower than main on the first three. On the coated airfoil it was probably a little faster, but main's time there comes from a slower session. Fields agree and every run passed the quality gate, so this is about cost, not accuracy.

I found two contributions. Together they account for just over half of the extra memory. I have not explained the rest.

**Building the shared bases sets an early peak.** On the metal body at 10,374 unknowns, RC1 reaches 1,717 MiB inside [`nested.fill`](https://github.com/14cole/20261028_GRIM/blob/bd2e6563600aaa0f3db27dfc3a260e74fa3f165f/tools/GHOST/ghost_backend/compressed/nested.py#L483)'s `build` step, before it stores any far list, and about 1,500 MiB then stays resident to the end. Main's peak in the same trace is 1,143 MiB, reached during the inverse ([`rc1-memory.txt`](evidence/rc1-memory.txt)). The [review of G2D-0055](https://github.com/14cole/20261028_GRIM/blob/404c7c64c5ccabdf0432a563472c89c692ba519f/research/g2d-0061/REVIEW-0055.md) already warned that these temporaries come before the storage check, so a passing check says nothing about the peak.

**RC1 stores rounding noise in VV.** It [truncates each far list](https://github.com/14cole/20261028_GRIM/blob/bd2e6563600aaa0f3db27dfc3a260e74fa3f165f/tools/GHOST/ghost_backend/compressed/nested.py#L555-L557) at a tenth of the usual allowance (`TRUNC = 0.1`). On a conductor, the exact VV coefficients are noisier than that. The two largest blocks of the same body ([`rc1-ranks.txt`](evidence/rc1-ranks.txt)):

| | Singular values above 1e-12 of the largest | Above 1e-13 | Above 1e-14 | Largest rank stored |
|---|---|---|---|---|
| VV | 141 and 156 | 397 and 388 | 846 and 907 | 496 |
| HH | 129 and 147 | 132 and 150 | 163 and 188 | 149 |

HH levels off at about 150 values, so its rank is right. VV does not level off: about 150 values carry signal and RC1 keeps up to 496. The affected lists are the largest ones, so the effect grows with size. [G2D-0055](https://github.com/14cole/20261028_GRIM/blob/fb92b323c4d1e93a85647a13306e75d072e941cb/research/g2d-0055/REPORT.md) had already suggested this cause for its thin foil ("near the documented 3e-13 coefficient noise") and advised tightening "only where conditioning needs it". New here is that it also hits a plain conductor, and by how much.

I tried both ideas without editing RC1 ([`rc1_experiment.py`](scripts/rc1_experiment.py), single runs): compute the bases' wave moments 64 unknowns at a time and return freed heap as the bases grow ("pieces"), and drop singular values below 3e-13 of each list's largest ("floor"). All runs passed the gate, with fields within 2e-12 of the references.

| Metal body | 10,374 unknowns: peak, VV operator, time | 20,316 unknowns |
|---|---|---|
| Main | 1,129 MiB, 249 MiB, 91 and 100 s | 2,848 MiB, 711 MiB, 321 s |
| RC1 as released | 1,740 MiB, 491 MiB, 113 and 117 s | 4,994 MiB, 2,016 MiB, 383 s |
| RC1, pieces only | 1,711 MiB, 491 MiB, 116 s | not run |
| RC1, floor only | 1,733 MiB, 278 MiB, 113 s | not run |
| RC1, both | 1,404 MiB, 278 MiB, 104 s | 3,641 MiB, 1,024 MiB, 367 s |

Either change alone left the peak where it was, because the other contribution still set it. Both together removed 63% of the extra memory at 20,316 unknowns and 55% at 10,374.

The floor did not bring back the random rejection of 2.3: on the coated airfoil at 8 GHz it still passed all 60 draws. It did use up some margin there, with a worst sampled error of 3.7e-12 instead of 1.0e-12. I did not check all rows with the floor, so treat it as a lead, not a patch ([`rc1-experiment.txt`](evidence/rc1-experiment.txt)).

### 2.2 The tiled fallback starts even when its own forecast cannot fit

**New**, as far as I can find. It matters after a rejection (2.3) when the storage cap is small. Refusing at once would save the wasted build and give the real reason.

After a hierarchical rejection, [`admit_tile_fallback`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/runtime.py#L262-L346) samples the tiled operator and prices it. Two things make that check unable to refuse on storage:

1. [`forecast`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/memory.py#L252) sets `resident = min(storage_limit, operator+inverse)`. A forecast above the cap is cut down to the cap, so it always appears to fit.
2. [`admit_tile_fallback`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/runtime.py#L315-L321) then compares only the process peak with the RAM limit. The sampled operator size is never compared with the cap that [`store_tile`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/operator.py#L401-L405) enforces.

Measured with [`tile_forecast.py`](scripts/tile_forecast.py) on the 8 GHz airfoil, which runs the same sampling step:

| | Forecast tiled operator | With allowance | Cap in the study |
|---|---|---|---|
| VV | 4,958 MiB | 6,075 MiB | 2,048 MiB |
| HH | 4,996 MiB | 6,145 MiB | 2,048 MiB |

The forecast rests on 24 sampled tiles, so treat it as an estimate. In these runs GHOST still announced the fallback, built part of it and stopped at tile (37, 14) with `MemoryError`.

**Correction, 23 December.** The first version of this page said the tiled format never fits this airfoil. That is wrong for normal runs. The 2,048 MiB cap is the default of a [direct library call](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/execution/options.py#L24), which is how the study calls the solver. The GUI and the run scripts set [`compressed_storage_mib=0`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/execution/options.py#L37-L44), and [`storage_budget`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/runtime.py#L157-L164) then sizes the cap from RAM. With that setting and a forced rejection, the same airfoil finished on this 16 GB machine ([`tile-fallback.txt`](evidence/tile-fallback.txt)):

| Setting | Tile cap | Result, one angle |
|---|---|---|
| 0, as in the app | 11,515 MiB | Finished in 253 s, 5,635 MiB peak, gate passed |
| 2048, direct library call | 2,048 MiB | `MemoryError` after 90 s, at tile (37, 14) |

The missing check still matters when RAM is short. On Windows, a worker with a cap of 3,913,297,336 bytes [was refused part-way through the build](https://github.com/14cole/20261028_GRIM/blob/5350b8b151c2afc38a52356ddf45ffe5398a0ed0/orchestration/evidence/records/windows/G2D-0070-v001-airfoil8.md). That run used Automatic, and its parent process recovered the solve.

Codex's November stress suite noted the related point that `storage_fits=False` [does not veto execution](https://github.com/14cole/20261028_GRIM/blob/bfc524037a16065c55bbeb6fcb71fe7bd316f776/audits/codex-2026-11-12/backend-stress-suite/HANDOFF_BACKEND_STRESS_SUITE.md) on the hierarchical side.

### 2.3 Whether a Compressed solve succeeds depends on a random draw

**Confirms** [G2D-0019](https://github.com/14cole/20261028_GRIM/blob/c2187d4f98d984637398f47eedca12d18ac4fcfb/orchestration/evidence/records/windows/G2D-0019-v001-rejection.md), [0028](https://github.com/14cole/20261028_GRIM/blob/ab7a27b0d47091e4bdc805cd0685addfe98812c3/G2D-0028-v001-sampling.md), [0034](https://github.com/14cole/20261028_GRIM/blob/19b0bc12f9485e7c6d1a797e7402960333d970a6/followup/README.md) and [0070](https://github.com/14cole/20261028_GRIM/blob/5350b8b151c2afc38a52356ddf45ffe5398a0ed0/orchestration/evidence/records/windows/G2D-0070-v001-airfoil8.md). I met it independently and first took it for new. It is not: the project had already traced it to one 178-row leaf and one far list.

The acceptance rows come from [`secrets.randbits(63)`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix.py#L1136), and any sampled row error above [1e-11](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix.py#L57) [rejects the matrix](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix.py#L1570-L1574).

What this session adds, for the coated airfoil at 8 GHz (22,794 unknowns) on Linux, with Compressed requested explicitly:

- **End to end:** three of five solves ended in `MemoryError` after the rejection, and no fields were returned. That is with the study's 2,048 MiB tile cap. With the app's setting, a rejection costs time and memory instead (2.2).
- **One fixed matrix, seeds 1–60:** VV was rejected with 9 seeds and HH with 17, and 17 solves would have fallen back. That is 28%, against the project's prediction of 27% ([`acceptance-main.txt`](evidence/acceptance-main.txt)).
- **At 1.5 GHz** (4,604 unknowns): no rejection in 40 seeds.

**RC1 removes the failure in this case.** Its matrix passed all 60 seeds in both polarizations, with a worst sampled error of 1.0e-12 ([`acceptance-rc1.txt`](evidence/acceptance-rc1.txt)). That agrees with the all-row result that G2D-0070 reports for the earlier 0068 build.

A passing draw is weak evidence too: the other 72% of draws accept the same matrix with the same bad rows. In the one solve compared, the fields still agreed with the FMM's to 8e-12.

### 2.4 SciPy's `lu_solve` is not safe to share between threads

**New. A hazard for future threading, not a bug I found in GHOST today.** SciPy 1.17.1 shifts the pivot array in place during `lu_solve`. Four threads sharing one 90 × 90 factor crashed the interpreter in 3 of 3 runs. With a private copy of the pivots, all 4,000 solves were right in 3 of 3 runs ([`shared_pivots.py`](scripts/shared_pivots.py)). The same fault crashed an early version of the FMM study.

The 2-D code solves with shared factors in [`hierarchical.py`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/linalg/hierarchical.py#L477) (lines 477, 489, 497), [`refined_lu.py`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/linalg/refined_lu.py#L43) (43, 58), [`mirror.py`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/linalg/mirror.py#L146-L147) (146–147) and [`dense.py`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/linalg/dense.py#L170) (170, 175). I searched every thread pool in `twod`, `compressed` and `linalg`. All of them assemble, gather or multiply; none calls these solves. A trace of four Dense and Compressed solves saw every `lu_solve` call on the main thread ([`solve-threads.txt`](evidence/solve-threads.txt)). The body-of-revolution solver uses `getrs` inside worker threads, but each mode there builds its own factor.

It matters for anyone who later runs angle blocks, or the two halves of an inverse node, in parallel. [`precondition.LU`](../precondition.py) applies the row swaps itself and uses `trsm`, which only reads the factor.

### 2.5 Angular compression is less accurate with small batches

**New**, as far as I can find. One case: the coated airfoil at 3 GHz (8,666 unknowns), GHOST's own Dense backend, HH, 361 angles, against a scaled and refined LU ([`angular-batches.txt`](evidence/angular-batches.txt)).

| `rhs_compression` | Angles per batch | Largest field error |
|---|---|---|
| off | 256 | 1.4e-14 |
| auto | 256 (the default) | 1.9e-12 |
| auto | 64 | 3.8e-11 |

All three pass the quality gate, and 3.8e-11 is still inside the 1e-10 field limit, but it uses a third of it. The basis is carried from batch to batch with the row scaling of the batch that **started** it ([`SweepBasis.reset`](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/linalg/sweep.py#L177-L182)). Later angles light different parts of the body, so I suspect that scaling. I have not tested that.

Two consequences:

- **Smaller batches are not a free way to save memory.** The study found that batches of 64 save Compressed about 180 MiB for about 5% more time (6,580 unknowns, 1,441 angles). On coated bodies they may also cost accuracy.
- **Reference fields should be made with `rhs_compression=off`.** Otherwise part of the 1e-10 allowance goes to the reference.

### 2.6 Assembly dominates Compressed at this size

On the metal body at 20,316 unknowns, assembly takes 202 of 308 s, the inverse 56 s and the angles 26 s. A faster solve stage cannot change the total much. **Confirms** the direction of G2D-0055's cost split at larger size.

## 3. Suggestions, in the order I would test them

| # | Suggestion | Test that would settle it | Drop it if |
|---|---|---|---|
| 1 | **Re-qualify RC1's memory and time above 10,000 unknowns** before any adoption decision (2.1) | Main and RC1 alternating, three pairs each, on a large smooth conductor, a dielectric and one asymmetric body at 10,000, 15,000 and 20,000 unknowns. Record stored operator size per polarization | RC1 is within its small-case range (operator +10% median, +23% worst) on all of them |
| 2 | **Stop RC1's truncation at the coefficient noise, and bound the temporaries while it builds its bases** (2.1). Both are needed: either one alone left the peak unchanged | `rc1_experiment.py` as a starting point, then the RC1 panel with all rows audited. The floor kept the 8 GHz airfoil clean in 60 draws but tripled its worst sampled error, so watch coated bodies | The floor brings back rows over 1e-11 on any case |
| 3 | **Make the tiled fallback refuse on its own storage forecast** (2.2). Low priority: it only helps when the cap is small | Force a rejection on the 8 GHz airfoil with a small RAM budget. Compare the sampled forecast with `storage_budget()` before starting workers, and time how soon it stops | The forecast is often too high, so that it would refuse solves that now finish |
| 4 | **After a rejection, retry the hierarchical fit once with a tighter tolerance** when tiles cannot fit, instead of failing | [G2D-0028](https://github.com/14cole/20261028_GRIM/blob/ab7a27b0d47091e4bdc805cd0685addfe98812c3/G2D-0028-v001-sampling.md) cleared its misses with both fits at 1e-13. Repeat on this airfoil, with the acceptance limit unchanged and all rows audited | RC1 is adopted and stays clean, or the retry does not fit in memory |
| 5 | **Try the FMM operator with its sampled inverse on the shared panel**, as a replacement for the operator inside Compressed, not as a new user option | The 8-family panel against RC1, above and below 10,000 unknowns, with dense references on every row | It loses to RC1 on most family medians, or any case fails an accuracy gate |
| 6 | **Keep only one polarization's near blocks in memory** in the FMM, as Compressed does by spooling | Coated airfoil at 22,794 unknowns: peak memory and time | Time grows by more than the memory saved is worth |
| 7 | **Find out why angular compression loses accuracy in small batches** (2.5) | Coated airfoil, batches of 32, 64, 128 and 256, with the basis rescaled per batch as one arm. Reference with compression off | The error does not depend on the scaling |
| 8 | **Do not share a factor between threads through `lu_solve`** (2.4) | A regression test like `shared_pivots.py` for any change that threads the solves | No such change is planned |

I am not suggesting local or paired repair of the bad far list, although I first did when talking to the user. The project tested both ([local](https://github.com/14cole/20261028_GRIM/blob/bf8455f9c3c1191b3c95b93077433de415e40120/README.md), [bounded](https://github.com/14cole/20261028_GRIM/blob/b84776992e66db44383559885b93302bdfe8e9e3/README.md), [paired](https://github.com/14cole/20261028_GRIM/blob/19b0bc12f9485e7c6d1a797e7402960333d970a6/followup/README.md)) and kept the current solver, because the repair only runs when the draw happens to hit a bad row.

## 4. Where this falls short of the project's standards

Measured against the [scorecard](https://github.com/14cole/20261028_GRIM/blob/5350b8b151c2afc38a52356ddf45ffe5398a0ed0/orchestration/validation/SCORECARD.md) and [coverage rules](https://github.com/14cole/20261028_GRIM/blob/5350b8b151c2afc38a52356ddf45ffe5398a0ed0/orchestration/validation/BREADTH.md), this is **screening evidence only**.

- **Breadth:** one smooth metal shape, one open metal cavity, one dielectric body and the stock airfoil. No asymmetric, near-contact, nested, high-contrast, magnetic or multi-body cases, so there are no family medians.
- **Repetition:** one or two runs per case, not three alternating pairs. The only alternating main and RC1 runs are the two pairs at 10,374 unknowns. Repeats differed by up to about 40% and the machine's speed drifted between sessions.
- **Angles:** the timing runs use 361 evenly spaced angles that leave out the repeated 360° endpoint, and batches of 64 rather than GHOST's 256.
- **Platform:** one Linux container with 4 cores (Intel Xeon 2.80 GHz, AVX-512) and 16 GB, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1, gcc 13.3. Nothing ran on Windows. `native.c` compiles there without warnings and imports only system libraries.
- **Formulations:** conductors, uniform impedance, coatings and dielectrics. Tapered or zoned impedances and resistive sheets went to Compressed; `direct` now solves them itself.
- **Backend:** Compressed was requested explicitly, through a direct library call. Automatic was not timed. The study therefore used the library's 2,048 MiB tile cap, not the app's automatic one. That setting does not change the hierarchical runs timed here.
- **Condition number:** the FMM's estimate uses near-field scaling, so it differs from GHOST's (113,111 against 77,772 on the airfoil at 8 GHz). It must not feed the existing condition gate as it stands.
- **Memory admission:** the versions on this page are not in GHOST's forecasts or limits. `direct` is.
- **In-run accuracy check:** the runs in section 1 used the first check, 48 fixed exact rows, which G2D-0080 showed to be too weak. The current one also compares every stored block with exact coefficients and seals it with a checksum. The study's [README](../README.md#the-self-check) says what it catches, what it still misses and what it costs. The all-row audit in section 1 covers three bodies, not every run.

## 5. Please try to break these

1. **The RC1 memory growth.** Does it depend on the thread count or on glibc's heap? Does it appear in Automatic? What is the part I have not explained?
2. **The all-row FMM audit.** The matrix comes from GHOST's Dense backend, but the script around it is mine. Repeat it with your own harness, on shapes I did not pick.
3. **The comparison is generous to the FMM in one way:** its inverse and passes are specialised C and threaded Python, written for this one job. How much of the gap would remain against a Compressed whose inverse is built the same way?
4. **Asymmetric, nested and near-contact bodies.** The inverse's ranks grow with electrical size and with close surfaces. I expect the refinement to need more steps there, and I have not measured how many.
5. **High contrast.** All media here have moderate contrast. The cylindrical-wave form may lose digits for very lossy or very dense media.
6. **Seeds.** The FMM's inverse sampling uses fixed seeds. Do other seeds change the step counts or the accuracy?
7. **The new self-check** ([`integrity.py`](../integrity.py)). Can you damage an operator so that the fields are wrong and the check stays silent? [`faults.py`](../faults.py) has the faults I tried. The one known gap is a wrong near coefficient that comes from GHOST's own oracle. `direct` computes its near field itself, twice, and closes it. Does a sound operator, on shapes I did not pick, come close to the two limits?

## 6. Reproduce

From a checkout of this branch, with the application's Python environment and a C compiler. Leave the machine otherwise idle for timings.

```text
cd tools/GHOST
python -m unittest tests.test_twod_fmm_study             # several minutes

cd studies/fmm_backend
python run_study.py tables                              # the saved results behind section 1
python run_study.py quick --results new.jsonl           # about 1 minute
python run_study.py inverse --repeats 2 --results new.jsonl    # about 70 minutes, the table in section 1
python faults.py --table faults.jsonl                   # faults against the first and the new self-check
python faults.py kite 1 --seeds 0 --results new.jsonl   # about 8 minutes, 49 faults and both checks
python acceptance.py airfoil 8 --seeds 60               # about 6 minutes, section 2.3
python pipeline.py kite 32 fmm --profile compact --angles 361 --batch 64    # one case

cd handoff/scripts
python all_rows.py airfoil 3 TM TE                      # about 3 minutes, all rows
python all_rows.py airfoil 8 TM --near 10046            # about 2 minutes, 1,296 rows
python tile_forecast.py airfoil 8                       # section 2.2
python tile_fallback.py airfoil 8                       # section 2.2, about 4 minutes; add --storage 2048 to compare
python shared_pivots.py                                 # section 2.4, expected to crash
python solve_threads.py                                 # section 2.4
python angular_batches.py --batch 64                    # section 2.5
python inverse_variants.py kite 16 TE
REPO=/path/to/checkout ./compare_rc1.sh EMPTY_FOLDER    # sections 2.1 and 2.3, about 40 minutes

# With RC1=EMPTY_FOLDER/tools/GHOST/studies/fmm_backend from the line above:
python rc1_ranks.py $RC1 kite 16
python memory_by_step.py $RC1 kite 16
python rc1_experiment.py $RC1 kite 16 --pieces 64 --floor 3e-13
python rc1_experiment.py $RC1 airfoil 8 --floor 3e-13 --seeds 60
```

Body names: `kite` is the smooth metal body, `glass` the dielectric one, `duct` the open cavity and `airfoil` GHOST's stock coated airfoil. TE is VV and TM is HH.

| Evidence | Contents |
|---|---|
| [`results.jsonl`](../results.jsonl) | All study runs, failures included. `run_study.py tables` prints them |
| [`faults.jsonl`](../faults.jsonl), [`faults-g2d-0080.jsonl`](../faults-g2d-0080.jsonl) | Faults against the self-check: my own, and those of G2D-0080's harness on the new check |
| [`all-rows.jsonl`](evidence/all-rows.jsonl) | FMM against the exact matrix: operator, backward and field errors (section 1) |
| [`c-against-python.jsonl`](evidence/c-against-python.jsonl) | Whole solves with C and with Python angle passes, back to back |
| [`inverse-variants.csv`](evidence/inverse-variants.csv) | 32 measurements of smaller inverses. Copied by hand from the script's printed output |
| [`rc1-runs.jsonl`](evidence/rc1-runs.jsonl) | Main and RC1 Compressed runs and the FMM runs between them (section 2.1) |
| [`rc1-memory.txt`](evidence/rc1-memory.txt) | Highest resident memory by solver step, main and RC1 (section 2.1) |
| [`rc1-ranks.txt`](evidence/rc1-ranks.txt) | Ranks and singular values of RC1's largest far lists (section 2.1) |
| [`rc1-experiment.txt`](evidence/rc1-experiment.txt) | RC1 with moments in pieces and with a noise floor (section 2.1) |
| [`tile-forecast.txt`](evidence/tile-forecast.txt) | GHOST's forecast of tiled storage (section 2.2) |
| [`tile-fallback.txt`](evidence/tile-fallback.txt) | The fallback after a forced rejection, with the app's storage setting (section 2.2) |
| [`acceptance-main.txt`](evidence/acceptance-main.txt) | 60 acceptance draws on main (section 2.3) |
| [`acceptance-rc1.txt`](evidence/acceptance-rc1.txt) | 60 acceptance draws on RC1 (section 2.3) |
| [`solve-threads.txt`](evidence/solve-threads.txt) | Which threads call `lu_solve` (section 2.4) |
| [`angular-batches.txt`](evidence/angular-batches.txt) | Field error by angular compression and batch size (section 2.5) |
| [`fields`](evidence/fields) | Complex reference fields (angles × VV, HH) for 21 cases. From Dense up to 11,048 unknowns and from Compressed on main above that |
| [`SHA256SUMS`](SHA256SUMS) | Hashes of every file in this folder except this page, as committed (no line-ending conversion) |

I posted nothing to the solver research board or its inbox, issue #80. The board has since reviewed the FMM study in G2D-0078 to G2D-0080. I found no review there of the production findings in section 2.
