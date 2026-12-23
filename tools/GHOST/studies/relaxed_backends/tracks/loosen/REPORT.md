# Track "loosen": relaxing the production H-matrix backend

## Conclusion

"Best" is `tol=1e-8`, leaf 64, angle batch 64, 64 exact sample rows, refinement and RHS thresholds 1e-12, preconditioner as in production.

1. Best against production, both at 4 threads: airfoil:10 3148 -> 1709 MiB, blob:34 3900 -> 2568 MiB, airfoil:3 930 -> 622, slabs4 785 -> 540,
   kite:8 690 -> 517, airfoil:1 374 -> 276. That is 25 to 46 % less peak RSS, but only a part of it comes from the tolerance:
   - blob:34: 3464 -> 2568 MiB (26 %) with everything except the tolerance (and what derives from it) held fixed. Batch 64 alone gave nothing (4016 against 3900 MiB).
   - airfoil:10: 3148 -> 2665 from batch 64, -> 2227 from keeping 64 instead of one sample row per leaf, -> 1709 (23 %) from tolerance and leaf 64 together.
   - medium cases at batch 64, leaf 64 and 1 thread: 16 % (airfoil:3), 12 % (slabs4), 10 % (blob:12), 9 % (kite:8), 3 % (trap), 1 % (sheet40).
     These include the smaller sample rows. Batch 64 alone, without any loss of accuracy, gives 797 -> 644 MiB on airfoil:3 and 575 -> 416 on kite:8 (1 thread).
   - tolerance alone at the default leaf and batch: 1 to 13 % on the seven cases of the sweep.
2. The 1e-4 dB target is met at `tol=1e-8` on all nine cases, over all angles. The margin is small on slabs4 (8.9e-5 dB with the
   default leaf, 7.2e-5 dB with leaf 64). The next worst is airfoil:10 with 5.2e-5 dB over all angles and 1.0e-5 dB inside 40 dB.
   `tol=1e-9` gives slabs4 4.8e-6 dB and costs 6 % more RSS (680 against 643 MiB, default leaf and batch; not run with the best setting).
3. `tol=1e-7` is not safe: slabs4 is wrong by 2.1e-3 dB, airfoil:3 by 1.6e-4 dB at a -47 dB null (4.6e-5 dB within 40 dB), and
   sheet40 is rejected by its correction gate. `tol=1e-6` misses the target on every case that ran except kite:8.
4. The solver's own quality gate does not detect a missed dB target. slabs4 at 1e-6 passes it with an error of 6.4e-2 dB.
   The gates bound residuals; the ratio of field error to tolerance is about 1 on kite and blob and about 240 on slabs4 (tol 1e-7).
5. Time: coefficient evaluations, which the host load cannot affect, fall by 21 to 33 % (4-thread table). CPU seconds fall from 391 to 302 on airfoil:10
   and from 764 to 538 on blob:34, and do not fall on kite:8 and slabs4. All timings were taken on a shared host with a load average of 7 to 50 on 4 cores,
   including the ones taken under the lock (the lock does not stop unlocked jobs). They have to be repeated on a quiet machine. No wall time is quoted.

## Method

`plug.py` derives every accuracy constant of the hierarchical path from `tol` by monkeypatching; nothing in the repository was
changed. Its docstring lists the names, defaults and overrides: list tolerance = tol, operator gate = 10 tol, solve gate = tol,
refinement target = .01 tol, preconditioner = max(1e-8, 10 tol) without upgrade, RHS basis threshold = .01 tol, rank floors .01 tol,
64 sample rows. `tol=prod` patches nothing. `tol=1e-12` returned bitwise identical fields to production on airfoil:1 and equal bytes,
ranks and errors on airfoil:1, trap, sheet40 and slabs4 (not run on airfoil:3, kite:8, blob:12).

References are the dense solves in `ref/`, except airfoil:10 and blob:34, where no dense solve exists and the reference is the
production compressed solve: there the error is the difference from production, not from an independent solution.

The setting called "best" changes the default derivation in three places, found necessary during the work:
refinement and RHS thresholds 1e-4 tol instead of 1e-2 tol (with batch 64 the recombination of the RHS basis amplifies the solve error;
airfoil:1 HH was 1.7e-4 dB before, with the default leaf, and 1.5e-6 dB after, with leaf 32 and thresholds 1e-11, both at tol 1e-7), and the production preconditioner 1e-8 with its upgrade to 1e-10
allowed (with 1e-7 and no upgrade trap needed 722 GMRES columns at leaf 32).

## Commands

Run from `tools/GHOST`; `S=/tmp/scratch`, `T=$S/tracks/loosen`.

    # sweep (2 threads): all cases and tolerances, runs/<case>.s.<tol>.json
    $S/venv/bin/python studies/relaxed_backends/harness.py CASE compressed --threads 2 --verbose --plugin $T/plug.py:install \
        --param tol=TOL --ref $S/ref/CASE.361.npz --json $T/runs/CASE.s.TOL.json --save $T/runs/CASE.s.TOL.npz
    # best setting (the runs in locked/ are the same with flock $S/bench.lock and --threads 4)
    $S/venv/bin/python studies/relaxed_backends/harness.py CASE compressed --threads 1 --verbose --plugin $T/plug.py:install \
        --batch 64 --param tol=1e-8 --param leaf=64 --param rhs=1e-12 --param refine=1e-12 --param pre=1e-8 --param upgrade=1e-10 \
        --ref $S/ref/CASE.361.npz --json $T/runs2/CASE.best8.l64.json
    # controls: --batch 64 --param tol=prod, and --batch 64 --param tol=1e-12 --param leaf=64 [--param srows=64]
    # queues as run: stream.sh, x1.sh ... x16.sh, lane.sh, locked.sh; tables: tables.py, split.py, extra_tables.py

`peak_mib` is void for runs with `trace` (they reset VmHWM); the tables use the maximum over the traced phases for those.
Peak RSS depends on the thread count (airfoil:3 best: 538 MiB at 1 thread, 622 at 4), so compare rows with equal threads only.

## What remains

Payload columns are exact byte counts in MiB: near, far and samples for both polarizations, one inverse. The sweep-array column is an
estimate from the code (about seven complex arrays of n by batch). The rest is the difference to the measured peak. At the start of assembly
the process already has 117 to 125 MiB (airfoil:3, kite:8), which is most of the rest on the medium cases. Where the peak falls into the assembly
(blob:34 at the production tolerance) no inverse exists yet, so the rest is then underestimated by that column.
Every row is a single run; two runs of blob:34 with the production operator gave 3900 and 4016 MiB, so differences of a few per cent are not significant there.

| run | threads | batch | near | far | samples | one inverse | payload | sweep arrays 7*16*n*batch | rest (base, workspaces, allocator) | peak RSS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| airfoil:3 prod (trace) | 1 | 256 | 134 | 168 | 17 | 97 | 415 | 237 | 145 | 797 |
| airfoil:3 prod, batch 64 | 1 | 64 | 134 | 168 | 17 | 97 | 415 | 59 | 170 | 644 |
| airfoil:3 best | 1 | 64 | 73 | 120 | 17 | 97 | 306 | 59 | 172 | 538 |
| kite:8 prod (trace) | 1 | 256 | 42 | 120 | 11 | 60 | 233 | 147 | 195 | 575 |
| kite:8 prod, batch 64 | 1 | 64 | 42 | 120 | 11 | 60 | 233 | 37 | 146 | 416 |
| kite:8 best | 1 | 64 | 21 | 100 | 11 | 64 | 195 | 37 | 149 | 381 |
| blob:12 prod, batch 64 | 1 | 64 | 101 | 228 | 16 | 117 | 461 | 55 | 167 | 683 |
| blob:12 best | 1 | 64 | 49 | 193 | 16 | 119 | 376 | 55 | 174 | 605 |
| airfoil:10 prod, batch 64 | 4 | 64 | 399 | 726 | 222 | 365 | 1712 | 195 | 759 | 2665 |
| airfoil:10 best | 4 | 64 | 194 | 517 | 56 | 366 | 1133 | 195 | 382 | 1709 |
| blob:34 prod, batch 64 | 4 | 64 | 183 | 1308 | 172 | 650 | 2312 | 150 | 1554 | 4016 |
| blob:34 prod tol, leaf 64, 64 rows, batch 64 (trace) | 4 | 64 | 90 | 1369 | 43 | 646 | 2149 | 150 | 1165 | 3464 |
| blob:34 best (trace) | 4 | 64 | 90 | 1091 | 43 | 680 | 1904 | 150 | 513 | 2568 |

| case | production, 4 threads | best, 4 threads | ratio | CPU s | Mcoef |
|---|---:|---:|---:|---|---|
| airfoil:1 | 374 | 276 | 0.74 | 21 -> 19 | 10.6 -> 7.5 |
| airfoil:3 | 930 | 622 | 0.67 | 82 -> 81 | 43.9 -> 29.6 |
| kite:8 | 690 | 517 | 0.75 | 55 -> 63 | 22.8 -> 17.9 |
| slabs4 | 785 | 540 | 0.69 | 53 -> 61 | 31.8 -> 22.1 |
| airfoil:10 | 3148 | 1709 | 0.54 | 391 -> 302 | 193.2 -> 128.5 |
| blob:34 | 3900 | 2568 | 0.66 | 764 -> 538 | 284.1 -> 197.9 |

| step, 4 threads | airfoil:10 | blob:34 |
|---|---:|---:|
| production (batch 256) | 3148 | 3900 |
| batch 64 | 2665 | 4016 |
| batch 64, 64 sample rows | 2227 | not run |
| batch 64, leaf 64, one sample row per leaf | 2567 | not run |
| batch 64, leaf 64, 64 sample rows | not run | 3464 |
| batch 64, leaf 64, 64 sample rows, tol 1e-8 (best) | 1709 | 2568 |

- Medium cases peak in the first sweep (traces): base, both operators, one inverse, sweep arrays. Batch 64 cuts the last.
- blob:34 peaks during assembly at the production tolerance: 3464 MiB, 1.2 GiB above what is retained afterwards. At `tol=1e-8` that
  transient is 0.6 GiB and the sweep sets the peak. Bounding the assembly transient is therefore a lever of its own on large PEC bodies.
- Exact sample rows are one per leaf above 64 leaves, so they grow as n squared over the leaf size, up to 256 MiB per polarization: 222 MiB for airfoil:10
  with the default leaf, 445 MiB with leaf 64, 56 MiB with 64 rows. The fields are unchanged, but fewer rows are a weaker operator check: not every leaf is sampled.
- Near blocks do not depend on `tol` (except for a small step on airfoil:1 and slabs4). Leaf 64 halves them, but at the production tolerance the far lists grow by about as much.
- Far lists shrink with `tol` by 43 % on the coated airfoil:3 (1e-12 -> 1e-8) but only by 21 % on the large PEC blob:12, where the rank is set by
  the electrical size (118 -> 104).
- The inverse is already built at 1e-8 in production, so relaxing to 1e-8 does not touch it. On blob:12 and airfoil:3 a preconditioner of 1e-7 or 1e-6 saves
  8 to 27 % of it and 22 to 40 MiB of peak RSS without a change in the error.

## Error, bytes, RSS and time against tol

2 threads, default leaf and batch 256, default derivation. RSS in MiB, bytes in MiB. Missing sheet40 rows (1e-7, 1e-6, 1e-5) are failed runs.

**airfoil:1** (2996 unknowns)

| tol | peak-norm. error VV/HH | dB error, 40 dB range VV/HH | dB error, all angles VV/HH | near MiB | far MiB | sample MiB | inverse MiB (one pol) | far/inverse max rank | refinements/GMRES cols | peak RSS MiB | CPU s | Mcoef |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| prod | 8.6e-13 / 9.9e-13 | 1.2e-10 / 2.6e-11 | 1.2e-10 / 2.6e-11 | 58 | 31 | 6 | 29 | 61/69 | 2/0 | 354 | 19 | 10.6 |
| 1e-12 | 8.6e-13 / 9.9e-13 | 1.2e-10 / 2.6e-11 | 1.2e-10 / 2.6e-11 | 58 | 31 | 6 | 29 | 61/69 | 2/0 | 363 | 18 | 10.6 |
| 1e-10 | 9.2e-11 / 8.0e-11 | 2.4e-08 / 3.1e-09 | 2.4e-08 / 3.1e-09 | 49 | 26 | 6 | 29 | 50/69 | 1/0 | 333 | 17 | 8.3 |
| 1e-9 | 4.6e-10 / 6.6e-10 | 1.3e-07 / 1.6e-08 | 1.3e-07 / 1.6e-08 | 49 | 23 | 6 | 29 | 44/69 | 1/0 | 327 | 16 | 8.2 |
| 1e-8 | 8.6e-09 / 5.9e-09 | 1.5e-06 / 9.7e-08 | 1.5e-06 / 9.7e-08 | 49 | 19 | 6 | 26 | 38/61 | 1/0 | 318 | 15 | 7.7 |
| 1e-7 | 1.2e-07 / 2.1e-07 | 3.0e-05 / 2.7e-06 | 3.0e-05 / 2.7e-06 | 49 | 16 | 6 | 23 | 33/53 | 2/0 | 315 | 16 | 6.9 |
| 1e-6 | 3.8e-06 / 2.1e-06 | 3.8e-04 / 7.5e-05 | 3.8e-04 / 7.5e-05 | 49 | 13 | 6 | 21 | 28/46 | 3/0 | 306 | 15 | 6.8 |
| 1e-5 | 3.7e-05 / 3.0e-05 | 7.2e-03 / 1.0e-03 | 7.2e-03 / 1.0e-03 | 49 | 10 | 6 | 18 | 21/37 | 6/0 | 295 | 15 | 6.5 |

**airfoil:3** (8666 unknowns)

| tol | peak-norm. error VV/HH | dB error, 40 dB range VV/HH | dB error, all angles VV/HH | near MiB | far MiB | sample MiB | inverse MiB (one pol) | far/inverse max rank | refinements/GMRES cols | peak RSS MiB | CPU s | Mcoef |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| prod | 8.5e-13 / 2.0e-12 | 2.4e-10 / 1.4e-10 | 8.4e-10 / 1.4e-10 | 134 | 168 | 17 | 97 | 61/83 | 2/0 | 879 | 75 | 43.9 |
| 1e-10 | 1.0e-10 / 2.1e-10 | 3.2e-08 / 1.5e-08 | 5.6e-08 / 1.5e-08 | 134 | 130 | 17 | 97 | 49/83 | 1/0 | 821 | 83 | 35.5 |
| 1e-9 | 2.8e-09 / 1.0e-09 | 1.1e-06 / 4.4e-08 | 2.3e-06 / 4.4e-08 | 134 | 112 | 17 | 97 | 45/83 | 1/0 | 801 | 85 | 34.0 |
| 1e-8 | 3.0e-08 / 2.2e-08 | 6.5e-06 / 1.9e-06 | 8.3e-06 / 1.9e-06 | 134 | 96 | 17 | 86 | 39/73 | 2/0 | 764 | 59 | 30.6 |
| 1e-7 | 1.4e-07 / 3.3e-07 | 4.6e-05 / 1.4e-05 | 1.6e-04 / 1.4e-05 | 134 | 76 | 17 | 74 | 34/62 | 2/0 | 718 | 58 | 25.8 |
| 1e-6 | 5.1e-06 / 3.4e-06 | 1.5e-03 / 1.7e-04 | 5.8e-03 / 1.7e-04 | 134 | 64 | 17 | 63 | 28/61 | 5/0 | 702 | 53 | 24.4 |
| 1e-5 | 1.1e-04 / 1.1e-04 | 1.6e-02 / 5.0e-03 | 1.9e-02 / 5.0e-03 | 134 | 50 | 17 | 53 | 24/60 | 9/0 | 677 | 71 | 22.6 |

**kite:8** (5390 unknowns)

| tol | peak-norm. error VV/HH | dB error, 40 dB range VV/HH | dB error, all angles VV/HH | near MiB | far MiB | sample MiB | inverse MiB (one pol) | far/inverse max rank | refinements/GMRES cols | peak RSS MiB | CPU s | Mcoef |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| prod | 5.2e-13 / 8.3e-13 | 3.9e-11 / 3.4e-11 | 3.9e-11 / 3.4e-11 | 42 | 120 | 11 | 60 | 72/147 | 1/0 | 633 | 52 | 22.8 |
| 1e-10 | 7.9e-11 / 1.1e-10 | 4.0e-09 / 4.6e-09 | 4.0e-09 / 4.6e-09 | 42 | 107 | 11 | 60 | 69/147 | 1/0 | 624 | 70 | 20.0 |
| 1e-9 | 9.5e-10 / 1.0e-09 | 4.3e-08 / 6.8e-08 | 4.3e-08 / 6.8e-08 | 42 | 100 | 11 | 61 | 67/147 | 1/0 | 617 | 66 | 18.7 |
| 1e-8 | 9.2e-09 / 8.3e-09 | 5.2e-07 / 4.5e-07 | 5.2e-07 / 4.5e-07 | 42 | 93 | 11 | 57 | 65/143 | 1/0 | 619 | 54 | 17.8 |
| 1e-7 | 8.4e-08 / 6.9e-08 | 4.6e-06 / 3.9e-06 | 4.6e-06 / 3.9e-06 | 42 | 87 | 11 | 54 | 63/139 | 1/0 | 620 | 51 | 17.1 |
| 1e-6 | 9.0e-07 / 9.6e-07 | 5.3e-05 / 5.3e-05 | 5.3e-05 / 5.3e-05 | 42 | 81 | 11 | 51 | 61/135 | 1/0 | 587 | 41 | 16.3 |
| 1e-5 | 9.2e-06 / 8.8e-06 | 5.7e-04 / 4.2e-04 | 5.7e-04 / 4.2e-04 | 42 | 74 | 11 | 49 | 58/131 | 1/0 | 591 | 58 | 15.5 |

**blob:12** (8028 unknowns)

| tol | peak-norm. error VV/HH | dB error, 40 dB range VV/HH | dB error, all angles VV/HH | near MiB | far MiB | sample MiB | inverse MiB (one pol) | far/inverse max rank | refinements/GMRES cols | peak RSS MiB | CPU s | Mcoef |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| prod | 4.4e-13 / 3.9e-13 | 1.9e-10 / 1.4e-10 | 2.1e-10 / 1.4e-10 | 101 | 228 | 16 | 117 | 118/194 | 1/0 | 963 | 100 | 43.9 |
| 1e-10 | 5.7e-11 / 8.6e-11 | 2.5e-08 / 1.9e-08 | 2.5e-08 / 1.9e-08 | 101 | 204 | 16 | 117 | 111/194 | 1/0 | 989 | 111 | 39.7 |
| 1e-9 | 6.5e-10 / 7.5e-10 | 3.5e-07 / 3.1e-07 | 3.5e-07 / 3.1e-07 | 101 | 192 | 16 | 117 | 108/194 | 1/0 | 965 | 120 | 38.3 |
| 1e-8 | 9.4e-09 / 5.6e-09 | 3.6e-06 / 2.2e-06 | 3.7e-06 / 2.2e-06 | 101 | 180 | 16 | 112 | 104/190 | 1/0 | 922 | 114 | 36.7 |
| 1e-7 | 5.9e-08 / 6.2e-08 | 3.2e-05 / 2.8e-05 | 3.2e-05 / 2.8e-05 | 101 | 169 | 16 | 107 | 101/185 | 1/0 | 938 | 78 | 35.2 |
| 1e-6 | 6.0e-07 / 6.4e-07 | 3.3e-04 / 2.2e-04 | 3.3e-04 / 2.2e-04 | 101 | 157 | 16 | 102 | 97/181 | 1/0 | 923 | 68 | 33.4 |
| 1e-5 | 1.1e-05 / 5.7e-06 | 5.6e-03 / 2.2e-03 | 5.6e-03 / 2.2e-03 | 101 | 145 | 16 | 98 | 93/176 | 1/0 | 905 | 100 | 31.9 |

**trap** (2210 unknowns)

| tol | peak-norm. error VV/HH | dB error, 40 dB range VV/HH | dB error, all angles VV/HH | near MiB | far MiB | sample MiB | inverse MiB (one pol) | far/inverse max rank | refinements/GMRES cols | peak RSS MiB | CPU s | Mcoef |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| prod | 1.0e-12 / 7.7e-13 | 2.2e-10 / 1.7e-10 | 3.6e-10 / 3.7e-10 | 33 | 29 | 4 | 19 | 55/91 | 3/0 | 297 | 17 | 6.1 |
| 1e-12 | 1.0e-12 / 7.7e-13 | 2.2e-10 / 1.7e-10 | 3.6e-10 / 3.7e-10 | 33 | 29 | 4 | 19 | 55/91 | 3/0 | 293 | 12 | 6.1 |
| 1e-10 | 9.0e-11 / 1.0e-10 | 4.5e-08 / 2.7e-08 | 9.4e-08 / 6.7e-08 | 33 | 26 | 4 | 17 | 50/78 | 5/0 | 262 | 12 | 5.6 |
| 1e-9 | 1.4e-09 / 9.6e-10 | 3.2e-07 / 1.8e-07 | 3.2e-07 / 3.6e-07 | 33 | 24 | 4 | 17 | 48/78 | 4/0 | 261 | 12 | 5.4 |
| 1e-8 | 1.3e-08 / 1.2e-08 | 4.9e-06 / 3.1e-06 | 6.7e-06 / 5.5e-06 | 33 | 22 | 4 | 15 | 45/71 | 0/40 | 261 | 14 | 5.5 |
| 1e-7 | 1.4e-07 / 1.5e-07 | 5.4e-05 / 6.0e-05 | 8.6e-05 / 6.9e-05 | 33 | 21 | 4 | 13 | 42/57 | 0/218 | 253 | 20 | 5.0 |
| 1e-6 | 2.5e-06 / 1.9e-06 | 4.7e-04 / 2.7e-04 | 9.5e-04 / 8.0e-04 | 33 | 19 | 4 | 12 | 39/49 | 0/208 | 248 | 17 | 4.9 |
| 1e-5 | 2.5e-05 / 1.9e-05 | 9.4e-03 / 5.8e-03 | 9.4e-03 / 2.0e-02 | 33 | 17 | 4 | 10 | 36/41 | 0/198 | 244 | 26 | 4.9 |

**sheet40** (1571 unknowns)

| tol | peak-norm. error VV/HH | dB error, 40 dB range VV/HH | dB error, all angles VV/HH | near MiB | far MiB | sample MiB | inverse MiB (one pol) | far/inverse max rank | refinements/GMRES cols | peak RSS MiB | CPU s | Mcoef |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| prod | 1.3e-11 / 6.1e-12 | 1.5e-10 / 1.0e-10 | 1.5e-10 / 1.0e-10 | 33 | 6 | 3 | 12 | 32/62 | 2/0 | 204 | 11 | 3.8 |
| 1e-12 | 1.3e-11 / 6.1e-12 | 1.5e-10 / 1.0e-10 | 1.5e-10 / 1.0e-10 | 33 | 6 | 3 | 12 | 32/62 | 2/0 | 208 | 14 | 3.8 |
| 1e-10 | 1.8e-09 / 5.8e-10 | 2.8e-08 / 2.0e-08 | 2.8e-08 / 2.0e-08 | 33 | 5 | 3 | 12 | 26/62 | 1/0 | 203 | 13 | 3.5 |
| 1e-9 | 9.9e-09 / 9.3e-09 | 1.5e-07 / 8.1e-07 | 1.5e-07 / 8.1e-07 | 33 | 4 | 3 | 12 | 24/62 | 1/0 | 201 | 11 | 3.4 |
| 1e-8 | 3.1e-07 / 2.7e-07 | 2.7e-06 / 7.6e-06 | 2.7e-06 / 7.6e-06 | 33 | 4 | 3 | 11 | 21/60 | 1/0 | 202 | 11 | 3.4 |

**slabs4** (5276 unknowns)

| tol | peak-norm. error VV/HH | dB error, 40 dB range VV/HH | dB error, all angles VV/HH | near MiB | far MiB | sample MiB | inverse MiB (one pol) | far/inverse max rank | refinements/GMRES cols | peak RSS MiB | CPU s | Mcoef |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| prod | 1.7e-10 / 1.9e-11 | 1.9e-08 / 9.6e-10 | 1.9e-08 / 9.6e-10 | 181 | 114 | 10 | 97 | 75/151 | 2/0 | 723 | 68 | 31.8 |
| 1e-12 | 1.7e-10 / 1.9e-11 | 1.9e-08 / 9.6e-10 | 1.9e-08 / 9.6e-10 | 181 | 114 | 10 | 97 | 75/151 | 2/0 | 734 | 69 | 31.8 |
| 1e-10 | 4.4e-08 / 2.3e-09 | 4.6e-06 / 2.5e-07 | 4.6e-06 / 2.5e-07 | 181 | 93 | 10 | 97 | 61/151 | 1/0 | 682 | 64 | 26.3 |
| 1e-9 | 1.2e-07 / 1.3e-08 | 4.8e-06 / 7.6e-07 | 4.8e-06 / 7.6e-07 | 178 | 83 | 10 | 97 | 55/151 | 1/0 | 680 | 66 | 26.7 |
| 1e-8 | 1.6e-06 / 3.0e-07 | 8.9e-05 / 3.1e-05 | 8.9e-05 / 3.1e-05 | 178 | 72 | 10 | 88 | 48/143 | 1/0 | 643 | 59 | 22.9 |
| 1e-7 | 2.4e-05 / 3.4e-06 | 2.1e-03 / 3.9e-04 | 2.1e-03 / 3.9e-04 | 178 | 62 | 10 | 80 | 41/135 | 1/0 | 623 | 43 | 22.7 |
| 1e-6 | 6.6e-04 / 7.9e-05 | 6.4e-02 / 8.0e-03 | 6.4e-02 / 8.0e-03 | 178 | 51 | 10 | 71 | 34/127 | 2/0 | 599 | 53 | 20.8 |
| 1e-5 | 1.1e-02 / 1.9e-03 | 8.5e-01 / 9.1e-02 | 8.5e-01 / 9.1e-02 | 178 | 40 | 10 | 62 | 28/119 | 6/0 | 578 | 53 | 20.2 |

## Controls, leaf size, eta, preconditioner, large cases, traces

Error columns are the worse of the two polarizations.
Leaf size acts through powers of two only: on airfoil:1, 64 and 96 give the same partition, and so do 128 and 192.

**controls, airfoil:1**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| prod | 2 | 9.9e-13 | 1.2e-10 | 1.2e-10 | 58 | 31 | 6 | 29 | 354 | 19 | 10.6 |
| tol 1e-8 only | 2 | 8.6e-09 | 1.5e-06 | 1.5e-06 | 49 | 19 | 6 | 26 | 318 | 15 | 7.7 |
| prod + batch 64 | 1 | 8.9e-12 | 1.3e-10 | 1.3e-10 | 58 | 31 | 6 | 29 | 271 | 21 | 10.6 |
| prod tol + leaf 64 + batch 64 | 1 | 1.0e-11 | 1.6e-10 | 1.6e-10 | 37 | 40 | 6 | 29 | 258 | 23 | 10.1 |
| tol 1e-8 + leaf 32 + batch 64 | 1 | 2.3e-08 | 4.3e-06 | 4.3e-06 | 21 | 34 | 6 | 26 | 231 | 27 | 7.6 |
| same, 4 threads, locked | 4 | 5.2e-09 | 1.3e-06 | 1.3e-06 | 37 | 24 | 6 | 29 | 276 | 19 | 7.5 |
| leaf 32 + complex64 storage | 1 | 2.0e-07 | 2.8e-05 | 2.8e-05 | 11 | 17 | 3 | 16 | 189 | 25 | 7.6 |

**controls, airfoil:3**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| prod | 2 | 2.0e-12 | 2.4e-10 | 8.4e-10 | 134 | 168 | 17 | 97 | 879 | 75 | 43.9 |
| tol 1e-8 only | 2 | 3.0e-08 | 6.5e-06 | 8.3e-06 | 134 | 96 | 17 | 86 | 764 | 59 | 30.6 |
| prod + batch 64 | 1 | 4.7e-12 | 1.1e-09 | 1.1e-09 | 134 | 168 | 17 | 97 | 644 | 63 | 43.9 |
| prod tol + leaf 64 + batch 64 | 1 | 5.4e-12 | 7.9e-10 | 9.8e-10 | 74 | 204 | 34 | 96 | 639 | 97 | 44.7 |
| tol 1e-8 + leaf 64 + batch 64 | 1 | 1.5e-08 | 7.5e-06 | 1.8e-05 | 73 | 120 | 17 | 97 | 538 | 86 | 29.6 |
| same, 4 threads, locked | 4 | 1.5e-08 | 7.5e-06 | 1.8e-05 | 73 | 120 | 17 | 97 | 622 | 81 | 29.6 |
| same + complex64 storage | 1 | 2.5e-07 | 4.1e-05 | 1.0e-04 | 37 | 61 | 8 | 50 | 388 | 82 | 29.6 |

**controls, kite:8**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| prod | 2 | 8.3e-13 | 3.9e-11 | 3.9e-11 | 42 | 120 | 11 | 60 | 633 | 52 | 22.8 |
| tol 1e-8 only | 2 | 9.2e-09 | 5.2e-07 | 5.2e-07 | 42 | 93 | 11 | 57 | 619 | 54 | 17.8 |
| prod + batch 64 | 1 | 8.3e-13 | 3.9e-11 | 3.9e-11 | 42 | 120 | 11 | 60 | 416 | 50 | 22.8 |
| prod tol + leaf 64 + batch 64 | 1 | 8.1e-13 | 5.2e-11 | 5.2e-11 | 21 | 132 | 21 | 60 | 419 | 55 | 24.4 |
| tol 1e-8 + leaf 64 + batch 64 | 1 | 9.8e-09 | 6.1e-07 | 6.1e-07 | 21 | 100 | 11 | 64 | 381 | 44 | 17.9 |
| same, 4 threads, locked | 4 | 9.8e-09 | 6.1e-07 | 6.1e-07 | 21 | 100 | 11 | 64 | 517 | 63 | 17.9 |
| same + complex64 storage | 1 | 5.5e-15 | 2.2e-13 | 2.2e-13 | - | - | - | - | 703 | 109 | 78.9 |

**controls, blob:12**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| prod | 2 | 4.4e-13 | 1.9e-10 | 2.1e-10 | 101 | 228 | 16 | 117 | 963 | 100 | 43.9 |
| tol 1e-8 only | 2 | 9.4e-09 | 3.6e-06 | 3.7e-06 | 101 | 180 | 16 | 112 | 922 | 114 | 36.7 |
| prod + batch 64 | 1 | 4.4e-13 | 1.9e-10 | 2.1e-10 | 101 | 228 | 16 | 117 | 683 | 86 | 43.9 |
| prod tol + leaf 64 + batch 64 | 1 | 5.6e-13 | 2.3e-10 | 2.3e-10 | 49 | 249 | 31 | 113 | 670 | 105 | 47.0 |
| tol 1e-8 + leaf 64 + batch 64 | 1 | 1.0e-08 | 3.5e-06 | 4.5e-06 | 49 | 193 | 16 | 119 | 605 | 96 | 36.6 |
| same + complex64 storage | 1 | 1.5e-13 | 4.7e-11 | 4.7e-11 | - | - | - | - | 1359 | 245 | 172.5 |

**controls, slabs4**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| prod | 2 | 1.7e-10 | 1.9e-08 | 1.9e-08 | 181 | 114 | 10 | 97 | 723 | 68 | 31.8 |
| tol 1e-8 only | 2 | 1.6e-06 | 8.9e-05 | 8.9e-05 | 178 | 72 | 10 | 88 | 643 | 59 | 22.9 |
| prod tol + leaf 64 + batch 64 | 1 | 8.7e-11 | 1.9e-09 | 1.9e-09 | 105 | 151 | 10 | 96 | 537 | 60 | 31.5 |
| tol 1e-8 + leaf 64 + batch 64 | 1 | 2.3e-06 | 7.2e-05 | 7.2e-05 | 102 | 96 | 10 | 97 | 475 | 52 | 22.1 |
| tol 1e-8 + leaf 32 + batch 64 | 1 | 7.8e-07 | 2.8e-05 | 2.8e-05 | 49 | 121 | 10 | 86 | 434 | 75 | 22.5 |
| same, 4 threads, locked | 4 | 2.3e-06 | 7.2e-05 | 7.2e-05 | 102 | 96 | 10 | 97 | 540 | 61 | 22.1 |

**controls, trap**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| prod | 2 | 1.0e-12 | 2.2e-10 | 3.7e-10 | 33 | 29 | 4 | 19 | 297 | 17 | 6.1 |
| tol 1e-8 only | 2 | 1.3e-08 | 4.9e-06 | 6.7e-06 | 33 | 22 | 4 | 15 | 261 | 14 | 5.5 |
| prod tol + leaf 64 + batch 64 | 1 | 1.1e-12 | 2.9e-10 | 5.1e-10 | 17 | 37 | 4 | 19 | 213 | 15 | 6.0 |
| tol 1e-8 + leaf 64 + batch 64 | 1 | 1.4e-08 | 5.3e-06 | 1.3e-05 | 17 | 28 | 4 | 21 | 206 | 15 | 5.4 |
| tol 1e-8 + leaf 32 + batch 64 | 1 | 1.2e-08 | 5.0e-06 | 8.3e-06 | 7 | 34 | 4 | 14 | 186 | 35 | 5.5 |

**controls, sheet40**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| prod | 2 | 1.3e-11 | 1.5e-10 | 1.5e-10 | 33 | 6 | 3 | 12 | 204 | 11 | 3.8 |
| tol 1e-8 only | 2 | 3.1e-07 | 7.6e-06 | 7.6e-06 | 33 | 4 | 3 | 11 | 202 | 11 | 3.4 |
| prod tol + leaf 64 + batch 64 | 1 | 1.3e-11 | 1.6e-10 | 1.6e-10 | 22 | 10 | 3 | 11 | 152 | 13 | 3.7 |
| tol 1e-8 + leaf 64 + batch 64 | 1 | 1.7e-07 | 3.9e-06 | 3.9e-06 | 22 | 6 | 3 | 11 | 151 | 13 | 3.2 |
| tol 1e-8 + leaf 32 + batch 64 | 1 | 2.5e-07 | 1.0e-05 | 1.0e-05 | 12 | 10 | 3 | 10 | 148 | 19 | 3.2 |

**leaf and eta at tol 1e-8, batch 64, kite:8**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| leaf 32 | 1 | 9.4e-09 | 6.5e-07 | 6.5e-07 | 11 | 106 | 11 | 67 | 380 | 58 | 17.7 |
| leaf 64 | 1 | 9.8e-09 | 6.1e-07 | 6.1e-07 | 21 | 100 | 11 | 64 | 381 | 44 | 17.9 |
| leaf 128 | 1 | 9.2e-09 | 5.2e-07 | 5.2e-07 | 42 | 93 | 11 | 62 | 393 | 57 | 17.8 |
| leaf 192 | 1 | 8.6e-09 | 7.8e-07 | 7.8e-07 | 83 | 86 | 11 | 65 | 429 | 41 | 19.2 |
| leaf 64, eta 1 | 1 | 1.9e-08 | 8.5e-07 | 8.5e-07 | 33 | 102 | 11 | 65 | 396 | 56 | 19.5 |
| leaf 64, eta 4 | 1 | 9.8e-09 | 6.1e-07 | 6.1e-07 | 21 | 100 | 11 | 64 | 379 | 55 | 17.9 |
| leaf 64, eta 4, ext 8192 | 1 | 9.8e-09 | 6.1e-07 | 6.1e-07 | 21 | 100 | 11 | 64 | 381 | 54 | 17.9 |

**leaf and eta at tol 1e-8, batch 64, airfoil:3**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| leaf 32 | 1 | 2.4e-08 | 9.6e-06 | 2.4e-05 | 38 | 145 | 17 | 97 | 531 | 71 | 30.0 |
| leaf 64 | 1 | 1.5e-08 | 7.5e-06 | 1.8e-05 | 73 | 120 | 17 | 97 | 538 | 86 | 29.6 |
| leaf 128 | 1 | 3.0e-08 | 6.3e-06 | 8.5e-06 | 134 | 96 | 17 | 98 | 573 | 61 | 30.6 |

**leaf and eta at tol 1e-7, airfoil:1**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| leaf32 | 1 | 2.7e-07 | 2.9e-05 | 2.9e-05 | 21 | 29 | 6 | 22 | 269 | 16 | 7.2 |
| leaf64 | 1 | 7.9e-07 | 1.8e-04 | 1.8e-04 | 37 | 21 | 6 | 22 | 276 | 15 | 7.1 |
| leaf96 | 1 | 7.9e-07 | 1.8e-04 | 1.8e-04 | 37 | 21 | 6 | 22 | 276 | 14 | 7.1 |
| leaf192 | 1 | 2.1e-07 | 3.0e-05 | 3.0e-05 | 49 | 16 | 6 | 23 | 286 | 16 | 6.9 |
| eta4 | 1 | 2.1e-07 | 3.0e-05 | 3.0e-05 | 49 | 16 | 6 | 23 | 285 | 14 | 6.9 |
| leaf64eta4 | 1 | 7.8e-07 | 1.8e-04 | 1.8e-04 | 35 | 21 | 6 | 22 | 276 | 16 | 7.0 |
| svd5 | 1 | 6.0e-07 | 4.2e-05 | 4.2e-05 | 49 | 14 | 6 | 23 | 283 | 15 | 7.1 |
| cut | 1 | 2.1e-07 | 3.0e-05 | 3.0e-05 | 49 | 16 | 6 | 23 | 286 | 15 | 6.9 |
| pair0 | 1 | 3.8e-07 | 2.7e-05 | 2.7e-05 | 49 | 16 | 6 | 23 | 252 | 26 | 7.3 |
| batch64 | 1 | 4.5e-06 | 1.7e-04 | 1.7e-04 | 49 | 16 | 6 | 23 | 234 | 17 | 6.9 |
| b64r11 | 1 | 2.5e-06 | 9.0e-05 | 9.0e-05 | 49 | 16 | 6 | 23 | 234 | 15 | 6.9 |
| leaf16b | 1 | 9.3e-07 | 3.4e-05 | 3.4e-05 | 13 | 36 | 6 | 22 | 218 | 18 | 7.1 |
| leaf32b | 1 | 5.9e-07 | 2.9e-05 | 2.9e-05 | 21 | 29 | 6 | 22 | 218 | 18 | 7.2 |
| leaf32b.eta1 | 1 | 6.2e-07 | 2.5e-05 | 2.5e-05 | 30 | 26 | 6 | 22 | 223 | 17 | 7.3 |
| leaf32b.eta4 | 1 | 5.9e-07 | 3.0e-05 | 3.0e-05 | 19 | 31 | 6 | 22 | 217 | 15 | 7.2 |
| leaf32c | 1 | 2.7e-07 | 2.9e-05 | 2.9e-05 | 21 | 29 | 6 | 22 | 218 | 24 | 7.2 |
| leaf32c.pre7 | 1 | 2.7e-07 | 2.8e-05 | 2.8e-05 | 21 | 29 | 6 | 26 | 223 | 26 | 7.2 |
| leaf32c.pre5 | 1 | 2.7e-07 | 2.9e-05 | 2.9e-05 | 21 | 29 | 6 | 19 | 215 | 29 | 7.2 |
| leaf32c.pre4 | 1 | 4.9e-07 | 2.9e-05 | 2.9e-05 | 21 | 29 | 6 | 15 | 211 | 30 | 7.2 |
| leaf32c.mmap | 1 | 2.7e-07 | 2.9e-05 | 2.9e-05 | 21 | 29 | 6 | 22 | 213 | 24 | 7.2 |
| prod.mmap | 1 | 9.9e-13 | 1.2e-10 | 1.2e-10 | 58 | 31 | 6 | 29 | 312 | 28 | 10.6 |

**preconditioner tolerance at tol 1e-8, leaf 64, batch 64, blob:12**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| pre 1e-8 | 1 | 1.0e-08 | 3.5e-06 | 4.5e-06 | 49 | 193 | 16 | 119 | 605 | 96 | 36.6 |
| pre 1e-7 | 1 | 1.0e-08 | 3.5e-06 | 4.5e-06 | 49 | 193 | 16 | 109 | 565 | 99 | 36.6 |
| pre 1e-6 | 1 | 1.0e-08 | 3.5e-06 | 4.5e-06 | 49 | 193 | 16 | 102 | 584 | 96 | 36.6 |

**preconditioner tolerance at tol 1e-8, leaf 64, batch 64, airfoil:3**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| pre 1e-8 | 1 | 1.5e-08 | 7.5e-06 | 1.8e-05 | 73 | 120 | 17 | 97 | 538 | 86 | 29.6 |
| pre 1e-6 | 1 | 1.4e-08 | 7.7e-06 | 1.8e-05 | 73 | 120 | 17 | 71 | 512 | 90 | 29.6 |

**large cases, airfoil:10 (error against the production compressed solve)**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| prod, batch 64 | 4 | 3.2e-12 | 4.2e-10 | 4.2e-10 | 399 | 726 | 222 | 365 | 2665 | 470 | 193.2 |
| prod tol, batch 64, 64 rows | 4 | 3.2e-12 | 4.2e-10 | 4.2e-10 | 399 | 726 | 56 | 365 | 2227 | 402 | 171.3 |
| prod tol, batch 64, leaf 64 | 4 | 3.4e-12 | 1.3e-09 | 4.1e-09 | 194 | 925 | 445 | 363 | 2567 | 522 | 237.5 |
| best | 2 | 3.0e-08 | 1.0e-05 | 5.2e-05 | 194 | 517 | 56 | 366 | 1748 | 369 | 128.5 |
| best, 4 threads, locked | 4 | 3.0e-08 | 1.0e-05 | 5.2e-05 | 194 | 517 | 56 | 366 | 1709 | 302 | 128.5 |

**large cases, blob:34 (error against the production compressed solve)**

| run | threads | peak-norm. | dB 40 | dB all | near | far | sample | inverse (one pol) | peak RSS MiB | CPU s | Mcoef |
|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| prod, batch 64 | 4 | 1.6e-14 | 1.0e-12 | 1.0e-12 | 183 | 1308 | 172 | 650 | 4016 | 758 | 284.1 |
| prod tol, batch 64, leaf 64, 64 rows | 4 | 9.4e-13 | 4.3e-10 | 4.3e-10 | 90 | 1369 | 43 | 646 | 3464 | 775 | 265.6 |
| best | 2 | 2.3e-08 | 6.2e-06 | 6.2e-06 | 90 | 1091 | 43 | 680 | 2403 | 499 | 197.9 |
| best, 4 threads | 4 | 2.3e-08 | 6.2e-06 | 6.2e-06 | 90 | 1091 | 43 | 680 | 2568 | 538 | 197.9 |

**traces: RSS peaks by phase in MiB (1 thread; blob:34 4 threads)**

| run | start of assembly | assembly peak | after assembly | inverse 1 peak | sweep 1 peak | sweep 2 peak | overall |
|---|---:|---:|---:|---:|---:|---:|---:|
| airfoil:3.prod | 125 | 524 | 489 | 580 | 797 | 725 | 797 |
| airfoil:3.leaf32c | 125 | 360 | 319 | 406 | 475 | 427 | 475 |
| airfoil:3.best8s2 | 126 | 307 | 271 | 325 | 388 | 350 | 388 |
| kite:8.prod | 117 | 366 | 344 | 377 | 575 | 556 | 575 |
| kite:8.leaf64c | 117 | 314 | 272 | 321 | 362 | 339 | 362 |
| kite:8.leaf32c | 118 | 310 | 291 | 318 | 357 | 338 | 357 |
| blob:34.c.prod.b64.l64.s64 | 191 | 3464 | 2291 | 2723 | 2744 | 2471 | 3464 |
| blob:34.best8.l64.t4 | 191 | 2453 | 1872 | 2519 | 2568 | 2305 | 2568 |

## Failures and negative results

- sheet40 with tol 1e-7, 1e-6 and 1e-5 raises `SheetCorrectionRejected` in the default derivation. With refinement and RHS thresholds
  of 1e-12, leaf 32 and batch 64, tol 1e-7 passes, with an HH error of 1.0e-4 dB: at the target, no margin.
- eta: 4 instead of 2.25 changes nothing on kite:8 (identical partition, also with EXTENDED_CLUSTER_LIMIT 8192) and saves about 1 MiB on airfoil:1. eta 1 is worse on both.
- Leaf 32 saves at most a few MiB of peak RSS against leaf 64 on airfoil:3 and kite:8, and 41 MiB on slabs4; leaf 192 is worse (kite:8 429 against 381 MiB).
- SVD fraction .5 (airfoil:1): 3 MiB, twice the error. Shorter attenuation cut-off: no change.
- Assembling the polarizations one after the other (`pair=0`, airfoil:1): 286 -> 252 MiB, CPU 15 -> 26 s because the paired evaluation is lost.
- Complex64 storage at tol 1e-8 (`single=2`, side experiment) saves another 28 % on airfoil:3 (538 -> 388 MiB), with 4.1e-5 dB within 40 dB and an all-angle error of 1.0e-4 dB, at the limit.
  On kite:8 and blob:12 the operator gate of 1e-7 rejects the rounded operator and the solve silently falls back to the tile backend:
  703 and 1359 MiB, more than production. It needs a looser gate, which was not tested here.
- The first attempts at airfoil:10 and blob:34 were refused by the solver's memory admission check while other jobs used the machine; they were
  repeated when memory was free, without changing the check. The check reads only the root cgroup files. The shell cgroup here is limited
  to 13674 MiB, which it does not see, and one process on this host was killed at that limit.
- Dropped to save machine time: the eta and leaf 192 runs on airfoil:3 and the preconditioners 1e-5 and 1e-4 at tol 1e-8 (1e-4 to 1e-7 were run on airfoil:1 at tol 1e-7).

## Recommendation

`--batch 64` and the cap of 64 sample rows need no loosening of the accuracy; the first helps the cases that peak in the sweep, the second large n.
Then `tol=1e-8`, leaf 64, refinement and RHS thresholds 1e-12, preconditioner 1e-8 with upgrade 1e-10, operator gate 1e-7.
Use `tol=1e-9` when a margin below 1e-4 dB is wanted on thin-slab geometries. Do not go to 1e-7.
Larger savings have to come from elsewhere: the storage format (complex64), holding one operator at a time, the assembly transient, or the inverse.
