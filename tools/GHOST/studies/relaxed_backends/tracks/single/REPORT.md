# Track `single`: complex64 storage in the production H-matrix backend

All files are in `/tmp/scratch/tracks/single/`. Nothing in the repository was
edited; everything is monkeypatching from `plug.py`, `packed.py`, `sweep_chunked.py`.

## Result in brief

- Recommended set (the defaults of `plug.py`, tag `v6`): `tol=1e-9 near=c64ra far=c64 sample=c64 inv=mixed prod=up
  itol=1e-4 equil=1 stop=x xtol=1e-10 floor=1e-9 early=0 rhstol=1e-10 sweep=chunk trim=1`, run with `--batch 64`.
- Accuracy: 1e-4 dB is met at ALL 361 angles, both polarizations, on all 13 development cases (worst 5.3e-5 dB, airfoil:10 VV)
  and on 7 sizes solved only after the settings were frozen (worst 3.9e-5 dB, trap:31 VV). On a
  1801-angle grid (six cases) it is met at every angle down to -60 dB, but MISSED at one angle each on airfoil:5 VV (1.6e-4 dB at -74.1 dB) and
  airfoil:10 VV (1.5e-4 dB at -68.6 dB). Within 40 dB of the peak the worst total error anywhere is 2.9e-5 dB (slabs4 VV).
- Memory: against production at the SAME threads and batch, operator bytes fall by 50-60%, inverse bytes by 54-66%, peak RSS by
  36-45% on the cases above 5,000 unknowns except kite:8 (25%), and by 4-26% on the small ones, where the process itself dominates.
- Of that, complex64 storage alone (tags `dbl5` and `v5`, same tolerances) halves the operator bytes and cuts peak RSS by
  25-33% on cases above 5,000 unknowns except kite:8 (13%). Batch size and the other relaxations supply the rest (table "Ladder").
  Ratios quoted against the original production baselines (4 threads, batch 256) include the smaller batch and must not be credited to precision.
- Time: no gain below about 15,000 unknowns, possibly a loss: in the first pairs `v6` used 19-60% MORE CPU on all ten cases up to airfoil:5; in the repeats and
  held-out pairs the difference ran from 12% less to 13% more. blob:34 was 22-23% faster in two pairs, airfoil:10 5-7% (inside the noise). Unlocked runs.
  Up to about 5,800 unknowns the plain dense solve was as fast (airfoil:2, 29 s each) or faster (wall 4 to 20 s against 9 to 41 s) on the seven held-out sizes,
  but took 1.4 to 5.7 times the RSS of `v6`.
- Plain complex64 near blocks DO violate 1e-4 dB in deep nulls, from about -30 dB down on airfoil:5 VV (table below). `c64ra` repairs it
  down to -60 dB, not in the deepest nulls (-69 and -74 dB). Far factors in complex64 are harmless.
- Three stopping rules that looked converged were wrong. The present one is heuristic; see "Approximate inverse".

## Definitions and provenance

"peak err" is max|E - E_ref| / max|E_ref| over angles, per polarization. "dB all" is max|delta dB| over all angles,
"dB 40" the same over angles within 40 dB of the peak. References are the dense complex128 solves, except
airfoil:10, blob:34 and all 1801-angle `fine.*` runs, where the reference is the production compressed solve (so errors common to both
do not show). On the dense cases production itself is within 1.9e-8 dB of the reference.

How the settings were chosen: storage, inverse and stopping rules were developed on airfoil:1, airfoil:3, kite:8, blob:12, sheet40, and the
stopping rule was corrected twice after misses on airfoil:10 HH. `tol` was 1e-8 until slabs4 VV missed with 1.02e-4 dB; it was then
set to 1e-9 for every case. slabs4 therefore counts as a tuning case. The `heldout.*` sizes were solved after `frozen_v6.sha256` was
written; they are other frequencies of the same shapes, not new geometry families.

Commands: `run.sh TAG CASE --batch 64 [--param k=v]` (calls the harness with `--threads 2 --plugin plug.py:install`);
`runJ.sh` (v6 on all cases), `runH.sh`/`runI.sh` (production at batch 64, `dbl5`, tolerance checks), `runK.sh` (held out), `runR.sh` (repeats, airfoil:5 nulls),
`runU.sh` (1801 angles), `runT*.sh` (locked timings). Tables: `ladder.py`, `finelevels.py`, `tables.py`.
Tags `v5` (load 5 to 10 at first), `v6`, `dbl5`, `p64*`, `heldout.*` ran on a nearly quiet host (load about 2 to 5, my own 2 threads included) but WITHOUT the lock; the `fine.*` runs
of trap, slabs4 and airfoil:10 ran at load 5 to 12, so ignore their times. Everything older ran at
load 13 to 47, where wall times mean nothing and CPU seconds of identical runs differ by up to 1.5x; even on the quiet host they differ by up to 25%.

## What the plugin relaxes

| gate or constant | production | plugin |
|---|---|---|
| `hmatrix.TOLERANCE` | 1e-12 | `tol` |
| `hmatrix.OPERATOR_ERROR_LIMIT` (sampled rows) | 1e-11 | max(30 tol, 1e-11), at least 1e-6 with any complex64 storage |
| `hmatrix.SAMPLE_MIN_ROWS` | production value | `srows` (64) |
| inverse tolerance (`PRECONDITIONER_TOLERANCE`, compact variant, the 1e-10 start for dielectrics) | 1e-8 / 1e-10 | `itol` |
| `REFINEMENT_BACKWARD_ERROR` | 3e-15 | stop on the estimated SOLUTION error `xtol`=1e-10 AND (first contraction)*(worst later contraction)^steps <= `floor`=1e-9; GMRES to `rtol`=1e-12 |
| `SOLVE_BACKWARD_ERROR_LIMIT`, `CONDITION_PROBE_BACKWARD_ERROR_LIMIT`, `DENSE_LINEAR_BACKWARD_ERROR_MAX` | 1e-12 | `gate` = max(100 rtol, 10 oplimit) = 1e-5 at the recommended set |
| sweep basis threshold | 2e-15 | `rhstol` (1e-10) |
| `_upgrade_preconditioner` | rebuild at 1e-10 | replaced: rebuild at 1e-2 of the present tolerance when the contraction exceeds 0.25 |
| ledger reservations | complex128 sizes | scaled to the stored type |

The accuracy statements come from comparison with the references, not from these loosened gates. A production version would need its own
error check, since the solver's gates no longer certify 1e-4 dB. In `dbl5` the inverse is the production build at 1e-4 WITHOUT equilibration, so its inverse
bytes are not a pure precision comparison; its operator bytes are.

### Recommended set (`v6`, tol 1e-9) against production, both 2 threads and batch 64

| case | unknowns | run | operator MB | inverse MB | peak RSS MiB | cpu s | wall s | VV peak err / dB all / dB 40 | HH peak err / dB all / dB 40 |
|---|---|---|---|---|---|---|---|---|---|
| sheet40 | 1571 | production | 44.3 | 24.2 | 189 | 12 | 9 | 2.0e-11 / 1.8e-10 / 1.8e-10 | 6.1e-12 / 1.0e-10 / 1.0e-10 |
| sheet40 | 1571 | v6 | 22.0 | 8.9 | 182 | 15 | 11 | 5.1e-08 / 7.8e-07 / 7.8e-07 | 2.5e-07 / 6.7e-06 / 6.7e-06 |
| trap | 2210 | production | 69.7 | 40.2 | 230 | 12 | 9 | 1.0e-12 / 3.7e-10 / 2.3e-10 | 7.7e-13 / 3.7e-10 / 1.7e-10 |
| trap | 2210 | v6 | 33.1 | 15.9 | 190 | 14 | 11 | 1.9e-08 / 2.9e-05 / 9.7e-06 | 1.6e-08 / 1.3e-05 / 6.3e-06 |
| blob3 | 2359 | production | 57.0 | 32.9 | 233 | 14 | 10 | 3.7e-13 / 1.2e-10 / 1.2e-10 | 1.6e-13 / 3.8e-11 / 3.8e-11 |
| blob3 | 2359 | v6 | 26.1 | 12.8 | 220 | 22 | 16 | 1.0e-08 / 7.1e-06 / 7.1e-06 | 6.0e-09 / 1.6e-06 / 1.6e-06 |
| kite:3 | 2322 | v6 | 24.7 | 12.6 | 221 | 21 | 16 | 1.9e-08 / 1.5e-06 / 1.5e-06 | 1.3e-08 / 7.1e-07 / 7.1e-07 |
| airfoil:1 | 2996 | production | 100.4 | 58.2 | 298 | 18 | 13 | 8.6e-13 / 1.2e-10 / 1.2e-10 | 8.9e-12 / 1.3e-10 / 1.3e-10 |
| airfoil:1 | 2996 | v6 | 42.1 | 22.1 | 220 | 22 | 16 | 2.8e-08 / 2.6e-06 / 2.6e-06 | 1.0e-08 / 4.2e-07 / 4.2e-07 |
| slabs4 | 5276 | production | 322.2 | 202.8 | 618 | 43 | 32 | 1.7e-10 / 1.9e-08 / 1.9e-08 | 1.9e-11 / 9.6e-10 / 9.6e-10 |
| slabs4 | 5276 | v6 | 145.2 | 78.3 | 374 | 61 | 46 | 5.6e-07 / 2.8e-05 / 2.8e-05 | 2.6e-07 / 1.9e-05 / 1.9e-05 |
| kite:8 | 5390 | production | 182.4 | 124.0 | 496 | 44 | 30 | 5.2e-13 / 3.9e-11 / 3.9e-11 | 8.3e-13 / 3.4e-11 / 3.4e-11 |
| kite:8 | 5390 | v6 | 82.2 | 51.7 | 373 | 61 | 44 | 1.2e-08 / 1.1e-06 / 1.1e-06 | 1.1e-08 / 7.1e-07 / 7.1e-07 |
| foil:2 | 5801 | production | 229.7 | 125.9 | 529 | 34 | 24 | 2.2e-12 / 4.9e-10 / 4.9e-10 | 4.4e-12 / 3.4e-10 / 3.4e-10 |
| foil:2 | 5801 | v6 | 101.9 | 45.7 | 315 | 42 | 31 | 1.3e-08 / 1.3e-05 / 3.1e-06 | 7.7e-09 / 5.1e-07 / 5.1e-07 |
| blob:12 | 8028 | production | 363.0 | 240.5 | 775 | 74 | 48 | 4.4e-13 / 2.1e-10 / 1.9e-10 | 3.9e-13 / 1.4e-10 / 1.4e-10 |
| blob:12 | 8028 | v6 | 165.4 | 104.3 | 493 | 119 | 85 | 7.9e-09 / 4.5e-06 / 4.5e-06 | 6.6e-09 / 2.8e-06 / 2.8e-06 |
| airfoil:3 | 8666 | production | 335.5 | 192.1 | 712 | 60 | 43 | 3.9e-12 / 1.1e-09 / 1.1e-09 | 4.7e-12 / 2.1e-10 / 2.1e-10 |
| airfoil:3 | 8666 | v6 | 141.9 | 67.5 | 427 | 80 | 63 | 1.1e-08 / 6.8e-06 / 3.4e-06 | 2.8e-08 / 5.0e-06 / 5.0e-06 |
| airfoil:5 | 14346 | production | 656.6 | 347.1 | 1220 | 129 | 92 | 2.6e-12 / 7.8e-09 / 8.6e-10 | 4.6e-12 / 3.0e-10 / 3.0e-10 |
| airfoil:5 | 14346 | v6 | 265.2 | 119.4 | 673 | 169 | 131 | 2.3e-08 / 2.6e-05 / 6.9e-06 | 2.8e-08 / 2.3e-06 / 2.3e-06 |
| airfoil:10 | 28466 | production | 1418.4 | 727.5 | 2265 | 389 | 289 | 4.1e-14 / 4.0e-11 / 7.1e-12 | 3.2e-12 / 4.2e-10 / 4.2e-10 |
| airfoil:10 | 28466 | v6 | 594.9 | 251.9 | 1445 | 355 | 274 | 2.0e-08 / 5.3e-05 / 1.1e-05 | 9.9e-09 / 2.4e-06 / 2.4e-06 |
| blob:34 | 22007 | production | 1748.0 | 1347.6 | 2927 | 613 | 428 | 1.6e-14 / 1.0e-12 / 1.0e-12 | 2.1e-15 / 6.4e-13 / 6.4e-13 |
| blob:34 | 22007 | v6 | 785.6 | 621.6 | 1600 | 471 | 331 | 1.2e-08 / 4.0e-06 / 4.0e-06 | 8.9e-09 / 3.5e-06 / 3.5e-06 |

### Repeats of the same pairs (quiet host)

| case | unknowns | run | operator MB | inverse MB | peak RSS MiB | cpu s | wall s | VV peak err / dB all / dB 40 | HH peak err / dB all / dB 40 |
|---|---|---|---|---|---|---|---|---|---|
| airfoil:1 | 2996 | production, repeat | 100.4 | 58.2 | 320 | 20 | 15 | 8.6e-13 / 1.2e-10 / 1.2e-10 | 8.9e-12 / 1.3e-10 / 1.3e-10 |
| airfoil:1 | 2996 | v6, repeat | 42.1 | 22.1 | 213 | 19 | 14 | 2.8e-08 / 2.6e-06 / 2.6e-06 | 1.0e-08 / 4.2e-07 / 4.2e-07 |
| blob:12 | 8028 | production, repeat | 363.0 | 240.5 | 803 | 86 | 57 | 4.4e-13 / 2.1e-10 / 1.9e-10 | 3.9e-13 / 1.4e-10 / 1.4e-10 |
| blob:12 | 8028 | v6, repeat | 165.4 | 104.3 | 503 | 97 | 68 | 7.9e-09 / 4.5e-06 / 4.5e-06 | 6.6e-09 / 2.8e-06 / 2.8e-06 |
| airfoil:3 | 8666 | production, repeat | 335.5 | 192.1 | 733 | 66 | 49 | 3.9e-12 / 1.1e-09 / 1.1e-09 | 4.7e-12 / 2.1e-10 / 2.1e-10 |
| airfoil:3 | 8666 | v6, repeat | 141.9 | 67.5 | 419 | 63 | 48 | 1.1e-08 / 6.8e-06 / 3.4e-06 | 2.8e-08 / 5.0e-06 / 5.0e-06 |
| airfoil:10 | 28466 | production, repeat | 1418.4 | 727.5 | 2276 | 350 | 261 | 4.1e-14 / 4.0e-11 / 7.1e-12 | 3.2e-12 / 4.2e-10 / 4.2e-10 |
| airfoil:10 | 28466 | v6, repeat | 594.9 | 251.9 | 1406 | 316 | 243 | 2.0e-08 / 5.3e-05 / 1.1e-05 | 9.9e-09 / 2.4e-06 / 2.4e-06 |
| blob:34 | 22007 | production, repeat | 1748.0 | 1347.6 | 3000 | 592 | 438 | 1.6e-14 / 1.0e-12 / 1.0e-12 | 2.1e-15 / 6.4e-13 / 6.4e-13 |
| blob:34 | 22007 | v6, repeat | 785.6 | 621.6 | 1718 | 475 | 336 | 1.2e-08 / 4.0e-06 / 4.0e-06 | 8.9e-09 / 3.5e-06 / 3.5e-06 |

### Held-out sizes (settings frozen first; own dense references in `ref/`)

| case | unknowns | run | operator MB | inverse MB | peak RSS MiB | cpu s | wall s | VV peak err / dB all / dB 40 | HH peak err / dB all / dB 40 |
|---|---|---|---|---|---|---|---|---|---|
| sheet40:2.3 | 1561 | dense | 0.0 | 0.0 | 236 | 7 | 4 | - | - |
| sheet40:2.3 | 1561 | prod | 44.1 | 24.2 | 189 | 13 | 10 | 1.4e-11 / 5.9e-10 / 5.9e-10 | 1.1e-11 / 1.4e-10 / 1.4e-10 |
| sheet40:2.3 | 1561 | v6 | 21.8 | 9.0 | 173 | 13 | 9 | 3.1e-08 / 1.6e-06 / 1.6e-06 | 9.3e-08 / 2.6e-06 / 2.6e-06 |
| foil:1.3 | 4093 | dense | 0.0 | 0.0 | 990 | 27 | 15 | - | - |
| foil:1.3 | 4093 | prod | 140.7 | 82.3 | 359 | 30 | 22 | 1.6e-12 / 3.0e-10 / 3.0e-10 | 2.4e-12 / 9.1e-11 / 9.1e-11 |
| foil:1.3 | 4093 | v6 | 63.4 | 29.8 | 263 | 28 | 21 | 3.0e-08 / 1.1e-05 / 1.1e-05 | 1.3e-08 / 7.8e-07 / 7.8e-07 |
| trap:31 | 2978 | dense | 0.0 | 0.0 | 474 | 15 | 8 | - | - |
| trap:31 | 2978 | prod | 115.0 | 63.1 | 320 | 21 | 15 | 1.3e-12 / 4.6e-09 / 4.4e-10 | 8.9e-13 / 2.1e-09 / 3.7e-10 |
| trap:31 | 2978 | v6 | 54.9 | 25.9 | 238 | 18 | 13 | 1.6e-08 / 3.9e-05 / 6.7e-06 | 1.6e-08 / 3.2e-05 / 6.0e-06 |
| kite:5 | 3572 | dense | 0.0 | 0.0 | 831 | 29 | 15 | - | - |
| kite:5 | 3572 | prod | 109.2 | 65.1 | 326 | 26 | 18 | 5.3e-13 / 2.8e-11 / 2.8e-11 | 5.2e-13 / 1.4e-11 / 1.4e-11 |
| kite:5 | 3572 | v6 | 50.5 | 27.0 | 287 | 29 | 20 | 1.5e-08 / 2.5e-06 / 2.5e-06 | 1.1e-08 / 5.9e-07 / 5.9e-07 |
| airfoil:2 | 5788 | dense | 0.0 | 0.0 | 1794 | 53 | 29 | - | - |
| airfoil:2 | 5788 | prod | 233.7 | 125.6 | 522 | 44 | 31 | 2.7e-12 / 8.9e-10 / 7.8e-10 | 1.3e-12 / 8.2e-11 / 8.2e-11 |
| airfoil:2 | 5788 | v6 | 104.2 | 45.4 | 314 | 39 | 29 | 3.1e-08 / 9.8e-06 / 9.8e-06 | 9.0e-09 / 5.1e-07 / 5.1e-07 |
| slabs4:0.7 | 5292 | dense | 0.0 | 0.0 | 1088 | 36 | 19 | - | - |
| slabs4:0.7 | 5292 | prod | 321.9 | 203.7 | 631 | 54 | 39 | 5.2e-11 / 4.8e-10 / 4.8e-10 | 9.1e-12 / 2.1e-10 / 2.1e-10 |
| slabs4:0.7 | 5292 | v6 | 144.8 | 79.2 | 357 | 52 | 38 | 3.6e-07 / 5.5e-06 / 5.5e-06 | 2.2e-07 / 4.5e-06 / 4.5e-06 |
| slabs4:1.25 | 5276 | dense | 0.0 | 0.0 | 1083 | 34 | 18 | - | - |
| slabs4:1.25 | 5276 | prod | 322.7 | 203.0 | 635 | 53 | 39 | 7.7e-11 / 1.3e-09 / 1.3e-09 | 4.0e-11 / 6.2e-10 / 6.2e-10 |
| slabs4:1.25 | 5276 | v6 | 145.6 | 78.3 | 380 | 55 | 41 | 3.3e-07 / 5.0e-06 / 5.0e-06 | 5.3e-07 / 1.2e-05 / 1.2e-05 |

### Ladder: where the peak RSS goes (MiB); steps 3 and 4 at tol 1e-8, step 5 at 1e-9

| case | 1 production, 4 thr, batch 256 | 2 production, 2 thr, batch 64 | 3 relaxed, complex128 storage (`dbl5`) | 4 same, complex64 storage (`v5`) | 5 tol 1e-9 (`v6`) | operator MB 1/3/4/5 | inverse MB 1/3/4/5 |
|---|---|---|---|---|---|---|---|
| sheet40 | 228 | 189 | 193 | 180 | 182 | 44 / 42 / 22 / 22 | 24 / 23 / 9 / 9 |
| trap | 316 | 230 | 228 | 191 | 190 | 70 / 63 / 32 / 33 | 40 / 35 / 16 / 16 |
| blob3 | 323 | 233 | 245 | 219 | 220 | 57 / 49 / 25 / 26 | 33 / 24 / 13 / 13 |
| kite:3 | - | - | - | 217 | 221 | - / - / 24 / 25 | - / - / 13 / 13 |
| airfoil:1 | 374 | 298 | 250 | 218 | 220 | 100 / 79 / 40 / 42 | 58 / 40 / 22 / 22 |
| slabs4 | 785 | 618 | 529 | 358 | 374 | 322 / 275 / 140 / 145 | 203 / 165 / 78 / 78 |
| kite:8 | 690 | 496 | 402 | 349 | 373 | 182 / 154 / 79 / 82 | 124 / 99 / 52 / 52 |
| foil:2 | 639 | 529 | 433 | 307 | 315 | 230 / 194 / 99 / 102 | 126 / 96 / 46 / 46 |
| blob:12 | 1157 | 775 | 661 | 486 | 493 | 363 / 313 / 159 / 165 | 240 / 201 / 104 / 104 |
| airfoil:3 | 930 | 712 | 565 | 423 | 427 | 336 / 260 / 133 / 142 | 192 / 144 / 68 / 68 |
| airfoil:5 | 1597 | 1220 | 952 | 633 | 673 | 657 / 491 / 252 / 265 | 347 / 254 / 119 / 119 |
| airfoil:10 | 3148 | 2265 | 1984 | 1362 | 1445 | 1418 / 1108 / 567 / 595 | 728 / 630 / 252 / 252 |
| blob:34 | 3900 | 2927 | - | 1661 | 1600 | 1748 / - / 755 / 786 | 1348 / - / 622 / 622 |

### Failed or superseded plugin settings on the large cases

| case | unknowns | run | operator MB | inverse MB | peak RSS MiB | cpu s | wall s | VV peak err / dB all / dB 40 | HH peak err / dB all / dB 40 |
|---|---|---|---|---|---|---|---|---|---|
| airfoil:10 | 28466 | best | 567.0 | 244.8 | 1335 | 345 | 3503 | 1.3e-07 / 2.1e-04 / 4.3e-05 | 3.2e-08 / 9.0e-06 / 9.0e-06 |
| airfoil:10 | 28466 | final | 567.0 | 155.6 | 1332 | 715 | 2322 | 4.0e-08 / 4.8e-05 / 2.2e-05 | 2.2e-05 / 3.5e-03 / 3.5e-03 |
| airfoil:10 | 28466 | v3 | 567.0 | 205.5 | 1356 | 372 | 1682 | 4.0e-08 / 4.8e-05 / 2.2e-05 | 6.5e-06 / 1.2e-03 / 1.2e-03 |
| airfoil:10 | 28466 | v5 | 567.0 | 251.9 | 1362 | 344 | 314 | 4.0e-08 / 4.8e-05 / 2.2e-05 | 3.1e-08 / 8.9e-06 / 8.9e-06 |
| airfoil:10 | 28466 | v6 | 594.9 | 251.9 | 1445 | 355 | 274 | 2.0e-08 / 5.3e-05 / 1.1e-05 | 9.9e-09 / 2.4e-06 / 2.4e-06 |
| blob:34 | 22007 | mixed | 754.7 | 603.5 | 1650 | 616 | 4963 | 2.0e-08 / 7.4e-06 / 7.4e-06 | 1.5e-08 / 3.5e-06 / 3.5e-06 |
| blob:34 | 22007 | v3 | 754.7 | 603.5 | 1563 | 673 | 1289 | 1.8e-08 / 5.4e-06 / 5.4e-06 | 1.5e-08 / 3.6e-06 / 3.6e-06 |
| blob:34 | 22007 | v5 | 754.7 | 621.6 | 1661 | 564 | 398 | 1.8e-08 / 5.4e-06 / 5.4e-06 | 1.5e-08 / 3.6e-06 / 3.6e-06 |
| blob:34 | 22007 | v6 | 785.6 | 621.6 | 1600 | 471 | 331 | 1.2e-08 / 4.0e-06 / 4.0e-06 | 8.9e-09 / 3.5e-06 / 3.5e-06 |

### Total error of `v6` by level below peak, 1801 angles, max |delta dB| (number of angles)

| case | pol | deepest dB | 0..-10 | -10..-20 | -20..-30 | -30..-40 | -40..-50 | -50..-60 | -60..-70 | -70..-80 | angles over 1e-4 (their level) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| airfoil:1 | VV | -37.0 | 2.7e-07 (542) | 1.3e-06 (738) | 2.5e-06 (363) | 2.6e-06 (158) | - | - | - | - | 0  |
| airfoil:1 | HH | -15.4 | 1.6e-07 (484) | 8.7e-07 (1317) | - | - | - | - | - | - | 0  |
| airfoil:3 | VV | -46.9 | 2.7e-07 (194) | 6.6e-07 (304) | 1.7e-06 (608) | 4.0e-06 (603) | 7.0e-06 (92) | - | - | - | 0  |
| airfoil:3 | HH | -27.6 | 1.3e-07 (242) | 9.4e-07 (468) | 1.6e-06 (1091) | - | - | - | - | - | 0  |
| airfoil:5 | VV | -74.3 | 2.9e-07 (202) | 1.7e-06 (246) | 4.5e-06 (456) | 7.7e-06 (555) | 1.8e-05 (290) | 6.7e-05 (40) | 4.6e-05 (8) | 1.6e-04 (4) | 1 (-74.1) |
| airfoil:5 | HH | -29.9 | 1.9e-07 (202) | 1.2e-06 (336) | 3.7e-06 (1263) | - | - | - | - | - | 0  |
| airfoil:10 | VV | -68.6 | 1.2e-07 (156) | 9.2e-07 (106) | 4.2e-06 (482) | 1.1e-05 (769) | 3.2e-05 (256) | 5.3e-05 (30) | 1.5e-04 (2) | - | 1 (-68.6) |
| airfoil:10 | HH | -42.6 | 1.7e-07 (162) | 9.1e-07 (114) | 5.7e-06 (1151) | 7.9e-06 (298) | 1.4e-06 (76) | - | - | - | 0  |
| trap | VV | -61.0 | 3.9e-07 (142) | 7.5e-07 (532) | 3.6e-06 (740) | 9.7e-06 (328) | 2.9e-05 (55) | 2.2e-05 (3) | 7.0e-06 (1) | - | 0  |
| trap | HH | -65.0 | 2.3e-07 (126) | 1.2e-06 (564) | 3.2e-06 (597) | 6.7e-06 (448) | 2.6e-05 (61) | 1.7e-05 (4) | 4.6e-05 (1) | - | 0  |
| slabs4 | VV | -22.7 | 1.5e-05 (1564) | 2.8e-05 (221) | 2.9e-05 (16) | - | - | - | - | - | 0  |
| slabs4 | HH | -22.6 | 5.5e-06 (1454) | 1.8e-05 (313) | 1.9e-05 (34) | - | - | - | - | - | 0  |

### Locked timings (4 threads, batch 64 for all; `bench.lock` held, host still loaded; 8 locked runs in all)

| case | run | peak MiB | cpu s | wall s |
|---|---|---|---|---|
| airfoil:3 | prod | 781 | 84.3 | 167 |
| airfoil:3 | final | 424 | 99.1 | 238 |
| airfoil:3 | prod2 | 782 | 88.0 | 97 |
| airfoil:3 | v4 | 437 | 82.5 | 106 |
| blob:12 | prod | 914 | 106.5 | 200 |
| blob:12 | final | 638 | 106.6 | 245 |
| kite:8 | prod | 539 | 56.6 | 135 |
| kite:8 | final | 456 | 53.7 | 166 |

The locked runs predate `v5`/`v6` (`final`: itol 1e-3 unequilibrated; `v4`: itol 1e-4, tol 1e-8), so the recommended set has NO locked timing.

## Error added by each choice (one assembled operator, storage replaced in place)

`variants.py CASE TOL vS.json OUT 1` assembles once in complex128 and only swaps the stored arrays, so the column
"rounding only" (difference from the complex128 variant of the same factors) is free of tolerance effects. Summary of
the raw table at the end (peak err and dB all, VV / HH):

| case | deepest null VV / HH | near c64, rounding only | far c64, rounding only | near c64a, rounding only | tol 1e-6, c128 (dB all) | tol 1e-7, c128 | tol 1e-8, c128 |
|---|---|---|---|---|---|---|---|
| airfoil:1 | -37 / -15 | 2.0e-7, 2.8e-5 dB / 1.2e-8, 4.1e-7 | 2.1e-9, 2.3e-7 / 1.7e-9, 3.0e-8 | 4.6e-8, 4.4e-6 / 4.3e-9, 1.7e-7 | 3.8e-4 / 2.7e-5 | 3.0e-5 / 1.8e-6 | 1.1e-6 / 9.7e-8 |
| airfoil:3 | -46.5 / -27.6 | 2.5e-7, 8.3e-5 / 4.5e-8, 6.3e-6 | 2.7e-9, 1.2e-6 / 1.7e-9, 1.3e-7 | 5.3e-8, 2.7e-5 / 1.3e-8, 1.0e-6 | 5.4e-3 / 1.9e-4 | 1.5e-4 / 1.3e-5 | 8.8e-6 / 2.3e-6 |
| kite:8 | -22 / -22 | 4.4e-8, 2.6e-6 / 1.7e-8, 7.9e-7 | 1.2e-8, 8.6e-7 / 1.2e-8, 6.9e-7 | 1.3e-8, 4.4e-7 / 1.4e-8, 5.2e-7 | 5.0e-5 / 3.4e-5 | 4.7e-6 / 3.7e-6 | 5.1e-7 / 1.1e-6 |
| blob:12 | -40 / -38 | 2.1e-8, 1.6e-5 / 5.2e-9, 1.8e-6 | 6.3e-9, 4.1e-6 / 5.6e-9, 2.1e-6 | 6.9e-9, 3.7e-6 / 2.7e-9, 7.9e-7 | 3.1e-4 / 2.2e-4 | 3.1e-5 / 2.8e-5 | 3.9e-6 / 2.1e-6 |
| sheet40 | -10 / -32.5 | 1.7e-6, 2.6e-5 / 3.7e-7, 2.9e-5 | 9.7e-9, 1.4e-7 / 1.5e-8, 2.6e-7 | 1.6e-7, 2.0e-6 / 3.6e-7, 6.4e-6 | 3.3e-4 / 4.8e-4 | 2.2e-5 / 1.9e-4 | 6.8e-7 / 7.6e-6 |

- Tolerance: 1e-6 misses 1e-4 dB on four of five cases (only kite:8 passes); 1e-7 misses on airfoil:3 VV (1.5e-4, in the
  -46.5 dB null; 4.9e-5 within 40 dB) and on sheet40 HH (1.9e-4, within 40 dB); 1e-8 meets it on these five, but NOT on slabs4 VV:
  1.02e-4 dB with complex64 and 1.2e-4 dB with complex128 storage, so that is tolerance, not rounding (tighter `xtol` and `rhstol` change nothing).
  slabs4 VV falls to 4.5e-5 at 3e-9 and 2.8e-5 at 1e-9, for 2% and 4% more operator bytes. Hence tol=1e-9.
- Far factors in complex64 cost nothing visible (at most 2.3e-8 of the peak) at every tolerance.
- complex64 PRODUCTS (`prod=c64` or `mix`) add 3e-8 to 6e-7 of the peak and, worse, put a floor under the residual: refinement
  wastes steps or GMRES iterations, and with a backward-error stop the field was wrong by up to 9.8e-2 dB
  (sheet40 VV, rtol 1e-8, `vA.sheet40.1e-12.txt`); on a 3601-angle airfoil:1 HH run 3.3e-2 dB with stop=x
  (`nulls.airfoil:1.txt`). `prod=up` costs little more CPU in the same runs. Use complex128 products.

## Do complex64 near blocks violate 1e-4 dB in deep nulls, and why

Yes. Measured with `nulls.py` on 1801 angles; rounding only (difference from complex128 storage of the same factors, far factors in complex64 in
all four columns). Max |delta dB| in each level bin, VV:

| level | airfoil:5 (tol 1e-9) c64 | c64r (stochastic) | c64a (kept entries) | c64ra | far c64 only | airfoil:3 (tol 1e-8) c64 | c64ra |
|---|---|---|---|---|---|---|---|
| 0..-10 | 5.4e-6 | 2.8e-6 | 1.1e-6 | 3.0e-7 | 3.4e-8 | 1.5e-6 | 1.7e-7 |
| -10..-20 | 2.4e-5 | 9.8e-6 | 5.5e-6 | 1.4e-6 | 1.1e-7 | 7.3e-6 | 8.7e-7 |
| -20..-30 | 7.6e-5 | 2.5e-5 | 1.8e-5 | 4.6e-6 | 3.1e-7 | 3.3e-5 | 3.5e-6 |
| -30..-40 | **3.5e-4** | 4.6e-5 | 7.5e-5 | 1.3e-5 | 7.8e-7 | 4.1e-5 | 4.8e-6 |
| -40..-50 | **9.7e-4** | **1.3e-4** | **1.8e-4** | 3.4e-5 | 2.1e-6 | **1.1e-4** | 1.2e-5 |
| -50..-60 | **1.8e-3** | **2.5e-4** | **4.6e-4** | 5.7e-5 | 7.6e-6 | - | - |
| -60..-70 (8 angles) | **1.4e-3** | **5.7e-4** | **2.0e-4** | 6.8e-5 | 3.9e-6 | - | - |
| -70..-80 (4 angles) | **4.0e-3** | **1.9e-3** | **6.1e-4** | **2.3e-4** | 1.1e-5 | - | - |

Bold is over 1e-4 dB. The 361-angle grid hides much of this: on airfoil:3 VV plain c64 showed 8.3e-5 dB there. The field error itself does not grow in
the nulls; it is a roughly level-independent 2e-7 to 6e-7 of the peak for c64, and 1e-4 dB at -40 dB allows only 1.15e-7.
HH has no null below -30 dB on the airfoils and stays under 1.3e-5 dB even with plain c64.

Cause (`why.py`, dense, airfoil:1 and sheet40): the field change is -y^T dA x. The first-order prediction equals the exact error.
In quadrature the diagonal carries 0.94 of the rounding error on airfoil:1, adjacent nodes 0.29, other near entries 0.19, far 0.00-0.02
(sheet40: coupling of the two densities at one node 0.60-0.94). The amplification sqrt(sum|y_i A_ij x_j|^2)/peak is only
0.2-2 on airfoil:1 and 0.5-16 on sheet40; with eps = 2.5e-8 rms this predicts 4e-9 to 5e-8 (4e-7 on sheet40). Condition numbers
(cond1 6e8 to 1.5e9 raw, 2e4 to 5e5 equilibrated) do NOT set the error, because rounding is entrywise relative.
The measured maximum is about 4 times the random estimate since a uniform mesh repeats the same entries, which round identically
and add coherently. Two cheap remedies follow, both measured (max field error, first number is plain c64):
stochastic rounding (`c64r`, no storage): airfoil:1 VV 2.0e-7 -> 8.5e-8, airfoil:3 VV 2.5e-7 -> 6.3e-8, sheet40 VV 1.7e-6 -> 3.1e-7,
but slightly WORSE where rounding was not coherent (sheet40 HH 3.7e-7 -> 5.6e-7, airfoil:1 HH 1.2e-8 -> 1.7e-8);
keeping same-node and adjacent-node entries exact (`c64a`, +3% near storage): 4.5e-8, 5.3e-8, 1.6e-7; both (`c64ra`): 2.4e-8, 1.4e-8, 2.7e-8.
The plain-c64 error grows with size on the airfoil (2.0e-7, 2.5e-7, 6.0e-7 of the peak at 1, 3, 5 GHz VV); airfoil:10 was not isolated.

## Approximate inverse

- Built, stored and applied in complex64 (`inv=c64`): fine on the airfoils only after two-sided equilibration (contraction 1e-3 to 1e-2,
  against 0.1 to 0.9 unscaled). It limits kite:8 to a contraction of 0.05-0.1 per step and DIVERGES on blob:12 (3.7 to 55 per step, any
  tolerance from 1e-4 to 1e-8, scaled or not; the solve is rejected). Cause: Woodbury systems with condition numbers up to 3e9
  (nearly singular diagonal sub-blocks), while the leaves are harmless (cond 1.8e3). Casting a finished complex128 tree also fails (0.25-0.96).
- `inv=mixed` fixes this at the same storage: build and apply in complex128, store leaves, E and V in complex64, form each Woodbury system
  from the ALREADY ROUNDED factors and keep only that small system in complex128. blob:12 then contracts 1e-3 to 3e-2 with
  50 MB per polarization at itol 1e-3 (production 120 MB); in complex128 at itol 1e-4 it takes 102 MB.
- 16-bit integer storage of the inverse (`inv=i16`, on top of c64) worked on sheet40, airfoil:1 and airfoil:3 with the same field error and half
  the c64 bytes (airfoil:3 32.9 MB for both polarizations), at 0.06-0.15 contraction (airfoil:1). It inherits the failure of `inv=c64` on blob:12 and was not
  combined with `mixed`. Peak RSS did not fall, because the inverse of one polarization is not what sets the peak.
- Stopping refinement is the delicate part. Three rules that looked converged gave wrong fields: backward error 1e-7/1e-8 (sheet40 9.8e-2 dB);
  GMRES to backward error 1e-12 behind an unequilibrated itol 1e-3 inverse (airfoil:10 HH 3.5e-3 dB, run `final`); estimated solution error 1e-10
  relative to |x| with itol 1e-3 (airfoil:10 HH 1.2e-3 dB, run `v3`, backward error 4e-13). `vX.airfoil:10.txt` shows the same inverse converges to 6e-11 of the peak
  with two more steps, so it was the stop, not the operator. My explanation, not proven, is that |x| of a rough sweep-basis
  vector is dominated by non-radiating content. The rule now also demands (first contraction)*(worst later contraction)^steps <= 1e-9 (`floor`), and itol is 1e-4.
  It is heuristic: it has passed every case here, but nothing in the solver would notice a fourth kind of miss, because the backward-error gate is loosened to 1e-5.

## Lower-precision formats (negative)

`vR.*.txt`, tol 1e-8, equilibrated fixed point, simulated by rounding: near i24 7.3e-2 dB, near i24 with kept entries 4.1e-2 dB, near i16 3.5 dB
(airfoil:1 VV); far i16 8.8e-3 dB; far with i16/i8 split by singular value 9.8e-3 to 3.4e-1 dB. Only far i24 passed (2.4e-5 dB airfoil:1, 3.8e-5 dB sheet40),
saving a further quarter of the far bytes; it was not integrated.

## Conclusion

Single precision in the existing backend is a memory measure, not a speed measure. At equal thread count and batch it halves the operator and, with the
relaxed tolerances, takes 36-45% off the peak RSS of most cases above 5,000 unknowns (25% on kite:8). Four conditions are needed for 1e-4 dB: list tolerance 1e-9 (1e-8 is marginal,
1e-7 and 1e-6 miss), complex64 near blocks only with exact self and adjacent entries plus stochastic rounding, complex128 products, and an inverse
whose Woodbury systems are formed in complex128 from the rounded factors. Even then nulls deeper than about -60 dB can exceed 1e-4 dB.
The largest open risk is the heuristic stop with loosened gates. Not tested: nonzero condition probes, other geometry families, i24 far storage in the
real solver, i16 with the `mixed` inverse, and basis order above 1.

## All runs (raw, including superseded tags)

| case | run | threads | operator MB | inverse MB | peak RSS MiB | cpu s | VV peak err / dB all / dB 40 | HH |
|---|---|---|---|---|---|---|---|---|
| sheet40 | production | 4 | 44.3 | 24.2 | 228 | 15 | 1.3e-11 / 1.5e-10 / 1.5e-10 | 6.1e-12 / 1.0e-10 / 1.0e-10 |
| sheet40 | best | 2 | 21.7 | 8.6 | 175 | 18 | 1.9e-07 / 1.9e-06 / 1.9e-06 | 2.3e-07 / 1.0e-05 / 1.0e-05 |
| sheet40 | dbl | 2 | 42.2 | 17.6 | 190 | 21 | 8.8e-08 / 6.8e-07 / 6.8e-07 | 2.7e-07 / 7.6e-06 / 7.6e-06 |
| sheet40 | dbl5 | 2 | 42.2 | 22.6 | 193 | 13 | 8.8e-08 / 6.8e-07 / 6.8e-07 | 2.7e-07 / 7.6e-06 / 7.6e-06 |
| sheet40 | early | 2 | 21.7 | 7.8 | 181 | 14 | 9.6e-08 / 9.1e-07 / 9.1e-07 | 2.1e-07 / 6.7e-06 / 6.7e-06 |
| sheet40 | final | 2 | 21.7 | 8.2 | 182 | 18 | 9.6e-08 / 9.1e-07 / 9.1e-07 | 2.1e-07 / 6.7e-06 / 6.7e-06 |
| sheet40 | i16 | 2 | 21.7 | 4.3 | 181 | 17 | 1.9e-07 / 1.9e-06 / 1.9e-06 | 2.3e-07 / 1.0e-05 / 1.0e-05 |
| sheet40 | mixed | 2 | 21.7 | 8.2 | 177 | 17 | 9.6e-08 / 9.1e-07 / 9.1e-07 | 2.1e-07 / 6.7e-06 / 6.7e-06 |
| sheet40 | v3 | 2 | 21.7 | 7.8 | 181 | 14 | 9.6e-08 / 9.1e-07 / 9.1e-07 | 2.1e-07 / 6.7e-06 / 6.7e-06 |
| sheet40 | v4 | 2 | 21.7 | 14.7 | 182 | 18 | 9.6e-08 / 9.1e-07 / 9.1e-07 | 2.1e-07 / 6.7e-06 / 6.7e-06 |
| sheet40 | v5 | 2 | 21.7 | 8.9 | 180 | 15 | 9.6e-08 / 9.1e-07 / 9.1e-07 | 2.1e-07 / 6.7e-06 / 6.7e-06 |
| sheet40 | v6 | 2 | 22.0 | 8.9 | 182 | 15 | 5.1e-08 / 7.8e-07 / 7.8e-07 | 2.5e-07 / 6.7e-06 / 6.7e-06 |
| airfoil:1 | production | 4 | 100.4 | 58.2 | 374 | 21 | 8.6e-13 / 1.2e-10 / 1.2e-10 | 9.9e-13 / 2.6e-11 / 2.6e-11 |
| airfoil:1 | best | 2 | 40.4 | 21.3 | 212 | 24 | 4.8e-08 / 5.3e-06 / 5.3e-06 | 1.7e-07 / 6.1e-06 / 6.1e-06 |
| airfoil:1 | bestenv | 2 | 40.4 | 21.3 | 193 | 31 | 4.8e-08 / 5.3e-06 / 5.3e-06 | 1.7e-07 / 6.1e-06 / 6.1e-06 |
| airfoil:1 | dbl | 2 | 78.9 | 34.4 | 249 | 28 | 7.5e-09 / 1.1e-06 / 1.1e-06 | 1.7e-07 / 6.1e-06 / 6.1e-06 |
| airfoil:1 | dbl5 | 2 | 78.9 | 40.0 | 250 | 17 | 7.5e-09 / 1.1e-06 / 1.1e-06 | 9.4e-09 / 3.9e-07 / 3.9e-07 |
| airfoil:1 | eq | 2 | 40.4 | 18.9 | 211 | 20 | 3.2e-08 / 2.3e-06 / 2.3e-06 | 9.3e-09 / 3.7e-07 / 3.7e-07 |
| airfoil:1 | final | 2 | 40.4 | 15.3 | 210 | 28 | 3.2e-08 / 2.3e-06 / 2.3e-06 | 1.1e-08 / 4.3e-07 / 4.3e-07 |
| airfoil:1 | i16 | 2 | 40.4 | 10.8 | 212 | 20 | 5.1e-08 / 5.4e-06 / 5.4e-06 | 9.7e-09 / 4.4e-07 / 4.4e-07 |
| airfoil:1 | mixed | 2 | 40.4 | 15.3 | 212 | 28 | 4.9e-08 / 5.3e-06 / 5.3e-06 | 1.1e-08 / 4.4e-07 / 4.4e-07 |
| airfoil:1 | v2 | 2 | 40.4 | 18.9 | 218 | 20 | 3.2e-08 / 2.3e-06 / 2.3e-06 | 9.3e-09 / 3.7e-07 / 3.7e-07 |
| airfoil:1 | v3 | 2 | 40.4 | 18.9 | 212 | 20 | 3.2e-08 / 2.3e-06 / 2.3e-06 | 9.3e-09 / 3.7e-07 / 3.7e-07 |
| airfoil:1 | v4 | 2 | 40.4 | 22.1 | 217 | 21 | 3.2e-08 / 2.3e-06 / 2.3e-06 | 9.3e-09 / 3.7e-07 / 3.7e-07 |
| airfoil:1 | v5 | 2 | 40.4 | 22.1 | 218 | 20 | 3.2e-08 / 2.3e-06 / 2.3e-06 | 9.3e-09 / 3.7e-07 / 3.7e-07 |
| airfoil:1 | v6 | 2 | 42.1 | 22.1 | 220 | 22 | 2.8e-08 / 2.6e-06 / 2.6e-06 | 1.0e-08 / 4.2e-07 / 4.2e-07 |
| airfoil:1 | v6r2 | 2 | 42.1 | 22.1 | 213 | 19 | 2.8e-08 / 2.6e-06 / 2.6e-06 | 1.0e-08 / 4.2e-07 / 4.2e-07 |
| blob3 | production | 4 | 57.0 | 32.9 | 323 | 22 | 3.7e-13 / 1.2e-10 / 1.2e-10 | 1.6e-13 / 3.8e-11 / 3.8e-11 |
| blob3 | best | 2 | 25.0 | 12.3 | 232 | 29 | 9.9e-09 / 5.4e-06 / 5.4e-06 | 7.7e-09 / 2.2e-06 / 2.2e-06 |
| blob3 | dbl5 | 2 | 48.5 | 24.5 | 245 | 15 | 4.3e-09 / 2.5e-06 / 2.5e-06 | 4.2e-09 / 1.3e-06 / 1.3e-06 |
| blob3 | v3 | 2 | 25.0 | 11.7 | 227 | 19 | 1.1e-08 / 7.7e-06 / 7.7e-06 | 7.1e-09 / 1.6e-06 / 1.6e-06 |
| blob3 | v4 | 2 | 25.0 | 12.8 | 219 | 23 | 1.1e-08 / 7.7e-06 / 7.7e-06 | 7.1e-09 / 1.6e-06 / 1.6e-06 |
| blob3 | v5 | 2 | 25.0 | 12.8 | 219 | 22 | 1.1e-08 / 7.7e-06 / 7.7e-06 | 7.1e-09 / 1.6e-06 / 1.6e-06 |
| blob3 | v6 | 2 | 26.1 | 12.8 | 220 | 22 | 1.0e-08 / 7.1e-06 / 7.1e-06 | 6.0e-09 / 1.6e-06 / 1.6e-06 |
| kite:8 | production | 4 | 182.4 | 124.0 | 690 | 55 | 5.2e-13 / 3.9e-11 / 3.9e-11 | 8.3e-13 / 3.4e-11 / 3.4e-11 |
| kite:8 | best | 2 | 78.7 | 49.8 | 365 | 85 | 1.6e-08 / 1.2e-06 / 1.2e-06 | 1.2e-08 / 8.2e-07 / 8.2e-07 |
| kite:8 | dbl | 2 | 153.9 | 99.5 | 423 | 56 | 9.5e-09 / 4.9e-07 / 4.9e-07 | 7.4e-09 / 5.5e-07 / 5.5e-07 |
| kite:8 | dbl5 | 2 | 153.9 | 99.5 | 402 | 39 | 9.5e-09 / 4.9e-07 / 4.9e-07 | 7.4e-09 / 5.5e-07 / 5.5e-07 |
| kite:8 | early | 2 | 78.7 | 48.6 | 340 | 63 | 1.5e-08 / 1.2e-06 / 1.2e-06 | 1.3e-08 / 7.5e-07 / 7.5e-07 |
| kite:8 | final | 2 | 78.7 | 48.6 | 333 | 56 | 1.5e-08 / 1.2e-06 / 1.2e-06 | 1.3e-08 / 7.5e-07 / 7.5e-07 |
| kite:8 | mixed | 2 | 78.7 | 48.6 | 354 | 55 | 1.4e-08 / 1.2e-06 / 1.2e-06 | 1.3e-08 / 7.4e-07 / 7.4e-07 |
| kite:8 | v3 | 2 | 78.7 | 48.6 | 340 | 61 | 1.5e-08 / 1.2e-06 / 1.2e-06 | 1.3e-08 / 7.5e-07 / 7.5e-07 |
| kite:8 | v4 | 2 | 78.7 | 51.7 | 353 | 55 | 1.5e-08 / 1.2e-06 / 1.2e-06 | 1.3e-08 / 7.5e-07 / 7.5e-07 |
| kite:8 | v5 | 2 | 78.7 | 51.7 | 349 | 61 | 1.5e-08 / 1.2e-06 / 1.2e-06 | 1.3e-08 / 7.5e-07 / 7.5e-07 |
| kite:8 | v6 | 2 | 82.2 | 51.7 | 373 | 61 | 1.2e-08 / 1.1e-06 / 1.1e-06 | 1.1e-08 / 7.1e-07 / 7.1e-07 |
| airfoil:3 | production | 4 | 335.5 | 192.1 | 930 | 82 | 8.5e-13 / 8.4e-10 / 2.4e-10 | 2.0e-12 / 1.4e-10 / 1.4e-10 |
| airfoil:3 | best | 2 | 133.4 | 65.2 | 399 | 85 | 7.0e-08 / 3.0e-05 / 2.2e-05 | 2.5e-07 / 4.3e-05 / 4.3e-05 |
| airfoil:3 | bestenv | 2 | 133.4 | 65.2 | 369 | 105 | 7.0e-08 / 3.0e-05 / 2.2e-05 | 2.5e-07 / 4.3e-05 / 4.3e-05 |
| airfoil:3 | dbl | 2 | 260.3 | 101.5 | 537 | 115 | 3.3e-08 / 8.8e-06 / 6.5e-06 | 2.6e-07 / 4.3e-05 / 4.3e-05 |
| airfoil:3 | dbl5 | 2 | 260.3 | 144.0 | 565 | 64 | 3.3e-08 / 8.8e-06 / 6.5e-06 | 3.0e-08 / 5.3e-06 / 5.3e-06 |
| airfoil:3 | eq | 2 | 133.4 | 55.9 | 395 | 67 | 3.3e-08 / 1.1e-05 / 6.7e-06 | 4.1e-07 / 1.9e-05 / 1.9e-05 |
| airfoil:3 | final | 2 | 133.4 | 43.4 | 410 | 93 | 3.3e-08 / 1.1e-05 / 6.6e-06 | 1.1e-07 / 7.4e-06 / 7.4e-06 |
| airfoil:3 | i16 | 2 | 133.4 | 32.9 | 406 | 68 | 7.1e-08 / 3.0e-05 / 2.1e-05 | 3.8e-08 / 4.8e-06 / 4.8e-06 |
| airfoil:3 | mixed | 2 | 133.4 | 43.4 | 412 | 130 | 7.0e-08 / 3.0e-05 / 2.2e-05 | 2.0e-07 / 2.0e-05 / 2.0e-05 |
| airfoil:3 | v2 | 2 | 133.4 | 55.9 | 408 | 64 | 3.3e-08 / 1.1e-05 / 6.6e-06 | 4.1e-07 / 1.9e-05 / 1.9e-05 |
| airfoil:3 | v3 | 2 | 133.4 | 55.9 | 402 | 73 | 3.3e-08 / 1.1e-05 / 6.6e-06 | 2.9e-08 / 4.9e-06 / 4.9e-06 |
| airfoil:3 | v4 | 2 | 133.4 | 67.5 | 407 | 68 | 3.3e-08 / 1.1e-05 / 6.6e-06 | 2.9e-08 / 4.9e-06 / 4.9e-06 |
| airfoil:3 | v5 | 2 | 133.4 | 67.5 | 423 | 70 | 3.3e-08 / 1.1e-05 / 6.6e-06 | 2.9e-08 / 4.9e-06 / 4.9e-06 |
| airfoil:3 | v6 | 2 | 141.9 | 67.5 | 427 | 80 | 1.1e-08 / 6.8e-06 / 3.4e-06 | 2.8e-08 / 5.0e-06 / 5.0e-06 |
| airfoil:3 | v6r2 | 2 | 141.9 | 67.5 | 419 | 63 | 1.1e-08 / 6.8e-06 / 3.4e-06 | 2.8e-08 / 5.0e-06 / 5.0e-06 |
| blob:12 | production | 4 | 363.0 | 240.5 | 1157 | 95 | 4.4e-13 / 2.1e-10 / 1.9e-10 | 3.9e-13 / 1.4e-10 / 1.4e-10 |
| blob:12 | dbl | 2 | 313.0 | 201.4 | 653 | 109 | 8.7e-09 / 3.9e-06 / 3.2e-06 | 5.6e-09 / 2.1e-06 / 2.1e-06 |
| blob:12 | dbl5 | 2 | 313.0 | 201.4 | 661 | 73 | 8.7e-09 / 3.9e-06 / 3.2e-06 | 5.6e-09 / 2.1e-06 / 2.1e-06 |
| blob:12 | final | 2 | 159.2 | 99.5 | 479 | 101 | 9.7e-09 / 6.3e-06 / 6.0e-06 | 7.2e-09 / 4.2e-06 / 4.2e-06 |
| blob:12 | mixed | 2 | 159.2 | 99.5 | 486 | 104 | 1.1e-08 / 6.9e-06 / 6.9e-06 | 8.4e-09 / 3.6e-06 / 3.6e-06 |
| blob:12 | v2 | 2 | 159.2 | 99.5 | 491 | 99 | 9.7e-09 / 6.3e-06 / 6.0e-06 | 7.2e-09 / 4.2e-06 / 4.2e-06 |
| blob:12 | v3 | 2 | 159.2 | 99.5 | 497 | 108 | 9.7e-09 / 6.3e-06 / 6.0e-06 | 7.2e-09 / 4.2e-06 / 4.2e-06 |
| blob:12 | v4 | 2 | 159.2 | 109.7 | 510 | 125 | 9.7e-09 / 6.3e-06 / 6.0e-06 | 7.2e-09 / 4.2e-06 / 4.2e-06 |
| blob:12 | v5 | 2 | 159.2 | 104.3 | 486 | 115 | 9.7e-09 / 6.3e-06 / 6.0e-06 | 7.2e-09 / 4.2e-06 / 4.2e-06 |
| blob:12 | v6 | 2 | 165.4 | 104.3 | 493 | 119 | 7.9e-09 / 4.5e-06 / 4.5e-06 | 6.6e-09 / 2.8e-06 / 2.8e-06 |
| blob:12 | v6r2 | 2 | 165.4 | 104.3 | 503 | 97 | 7.9e-09 / 4.5e-06 / 4.5e-06 | 6.6e-09 / 2.8e-06 / 2.8e-06 |
| airfoil:10 | production | 4 | 1418.4 | 727.5 | 3148 | 391 | - | - |
| airfoil:10 | best | 2 | 567.0 | 244.8 | 1335 | 345 | 1.3e-07 / 2.1e-04 / 4.3e-05 | 3.2e-08 / 9.0e-06 / 9.0e-06 |
| airfoil:10 | dbl5 | 2 | 1108.4 | 630.5 | 1984 | 375 | 2.9e-08 / 4.3e-05 / 1.6e-05 | 3.4e-08 / 9.9e-06 / 9.9e-06 |
| airfoil:10 | final | 2 | 567.0 | 155.6 | 1332 | 715 | 4.0e-08 / 4.8e-05 / 2.2e-05 | 2.2e-05 / 3.5e-03 / 3.5e-03 |
| airfoil:10 | v3 | 2 | 567.0 | 205.5 | 1356 | 372 | 4.0e-08 / 4.8e-05 / 2.2e-05 | 6.5e-06 / 1.2e-03 / 1.2e-03 |
| airfoil:10 | v4 | 2 | 567.0 | 251.9 | 1369 | 345 | 4.0e-08 / 4.8e-05 / 2.2e-05 | 3.1e-08 / 8.9e-06 / 8.9e-06 |
| airfoil:10 | v5 | 2 | 567.0 | 251.9 | 1362 | 344 | 4.0e-08 / 4.8e-05 / 2.2e-05 | 3.1e-08 / 8.9e-06 / 8.9e-06 |
| airfoil:10 | v6 | 2 | 594.9 | 251.9 | 1445 | 355 | 2.0e-08 / 5.3e-05 / 1.1e-05 | 9.9e-09 / 2.4e-06 / 2.4e-06 |
| airfoil:10 | v6r2 | 2 | 594.9 | 251.9 | 1406 | 316 | 2.0e-08 / 5.3e-05 / 1.1e-05 | 9.9e-09 / 2.4e-06 / 2.4e-06 |
| blob:34 | production | 4 | 1748.0 | 1347.6 | 3900 | 764 | - | - |
| blob:34 | mixed | 2 | 754.7 | 603.5 | 1650 | 616 | 2.0e-08 / 7.4e-06 / 7.4e-06 | 1.5e-08 / 3.5e-06 / 3.5e-06 |
| blob:34 | v3 | 2 | 754.7 | 603.5 | 1563 | 673 | 1.8e-08 / 5.4e-06 / 5.4e-06 | 1.5e-08 / 3.6e-06 / 3.6e-06 |
| blob:34 | v4 | 2 | 754.7 | 621.6 | 1568 | 687 | 1.8e-08 / 5.4e-06 / 5.4e-06 | 1.5e-08 / 3.6e-06 / 3.6e-06 |
| blob:34 | v5 | 2 | 754.7 | 621.6 | 1661 | 564 | 1.8e-08 / 5.4e-06 / 5.4e-06 | 1.5e-08 / 3.6e-06 / 3.6e-06 |
| blob:34 | v6 | 2 | 785.6 | 621.6 | 1600 | 471 | 1.2e-08 / 4.0e-06 / 4.0e-06 | 8.9e-09 / 3.5e-06 / 3.5e-06 |
| blob:34 | v6r2 | 2 | 785.6 | 621.6 | 1718 | 475 | 1.2e-08 / 4.0e-06 / 4.0e-06 | 8.9e-09 / 3.5e-06 / 3.5e-06 |

| case | pol | deepest dB | tol | near | far | itol/xtol/prod | near MB | far MB | inverse MB | peak err | dB all | dB 40 | rounding only: peak | dB | cpu s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sheet40 | VV | -10 | 1e-6 | c128 | c128 | 0.0001/1e-08/up | 17.3 | 1.5 | 4.7 | 4.0e-05 | 3.3e-04 | 3.3e-04 | 0.0e+00 | 0.0e+00 | 1.5 |
| sheet40 | VV | -10 | 1e-6 | c64 | c128 | 0.0001/1e-08/up | 8.6 | 1.5 | 4.7 | 4.1e-05 | 3.3e-04 | 3.3e-04 | 1.7e-06 | 2.6e-05 | 1.6 |
| sheet40 | VV | -10 | 1e-6 | c64a | c128 | 0.0001/1e-08/up | 8.9 | 1.5 | 4.7 | 4.0e-05 | 3.3e-04 | 3.3e-04 | 1.6e-07 | 2.0e-06 | 1.4 |
| sheet40 | VV | -10 | 1e-6 | c128 | c64 | 0.0001/1e-08/up | 17.3 | 0.7 | 4.7 | 4.0e-05 | 3.3e-04 | 3.3e-04 | 8.2e-09 | 1.6e-07 | 1.5 |
| sheet40 | VV | -10 | 1e-6 | c64a | c64 | 0.0001/1e-08/up | 8.9 | 0.7 | 4.7 | 4.0e-05 | 3.3e-04 | 3.3e-04 | 1.6e-07 | 2.0e-06 | 1.4 |
| sheet40 | VV | -10 | 1e-6 | c64a | c64 | 0.001/1e-07/up | 8.9 | 0.7 | 4.2 | 4.0e-05 | 3.3e-04 | 3.3e-04 | 1.6e-07 | 2.0e-06 | 1.3 |
| sheet40 | VV | -10 | 1e-6 | c64a | c64 | 0.0001/1e-07/mix | 8.9 | 0.7 | 4.7 | 4.0e-05 | 3.3e-04 | 3.3e-04 | 4.0e-07 | 5.6e-06 | 1.2 |
| sheet40 | VV | -10 | 1e-6 | c64a | c64 | 0.0001/1e-07/c64 | 8.9 | 0.7 | 4.7 | 4.0e-05 | 3.3e-04 | 3.3e-04 | 4.0e-07 | 5.6e-06 | 1.2 |
| sheet40 | HH | -33 | 1e-6 | c128 | c128 | 0.0001/1e-08/up | 17.3 | 1.4 | 4.4 | 3.6e-05 | 4.8e-04 | 4.8e-04 | 0.0e+00 | 0.0e+00 | 1.0 |
| sheet40 | HH | -33 | 1e-6 | c64 | c128 | 0.0001/1e-08/up | 8.6 | 1.4 | 4.4 | 3.6e-05 | 4.8e-04 | 4.8e-04 | 3.7e-07 | 2.9e-05 | 1.0 |
| sheet40 | HH | -33 | 1e-6 | c64a | c128 | 0.0001/1e-08/up | 8.9 | 1.4 | 4.4 | 3.6e-05 | 4.8e-04 | 4.8e-04 | 3.6e-07 | 6.4e-06 | 1.0 |
| sheet40 | HH | -33 | 1e-6 | c128 | c64 | 0.0001/1e-08/up | 17.3 | 0.7 | 4.4 | 3.6e-05 | 4.8e-04 | 4.8e-04 | 2.3e-08 | 4.8e-07 | 1.0 |
| sheet40 | HH | -33 | 1e-6 | c64a | c64 | 0.0001/1e-08/up | 8.9 | 0.7 | 4.4 | 3.6e-05 | 4.8e-04 | 4.8e-04 | 3.5e-07 | 6.1e-06 | 1.0 |
| sheet40 | HH | -33 | 1e-6 | c64a | c64 | 0.001/1e-07/up | 8.9 | 0.7 | 4.0 | 3.6e-05 | 4.8e-04 | 4.8e-04 | 3.5e-07 | 6.1e-06 | 1.0 |
| sheet40 | HH | -33 | 1e-6 | c64a | c64 | 0.0001/1e-07/mix | 8.9 | 0.7 | 4.4 | 3.5e-05 | 4.7e-04 | 4.7e-04 | 6.1e-07 | 2.2e-05 | 1.1 |
| sheet40 | HH | -33 | 1e-6 | c64a | c64 | 0.0001/1e-07/c64 | 8.9 | 0.7 | 4.4 | 3.5e-05 | 4.7e-04 | 4.7e-04 | 6.1e-07 | 2.2e-05 | 1.2 |
| sheet40 | VV | -10 | 1e-7 | c128 | c128 | 0.0001/1e-08/up | 17.3 | 1.7 | 4.4 | 2.6e-06 | 2.2e-05 | 2.2e-05 | 0.0e+00 | 0.0e+00 | 0.6 |
| sheet40 | VV | -10 | 1e-7 | c64 | c128 | 0.0001/1e-08/up | 8.6 | 1.7 | 4.4 | 3.1e-06 | 2.7e-05 | 2.7e-05 | 1.7e-06 | 2.6e-05 | 0.5 |
| sheet40 | VV | -10 | 1e-7 | c64a | c128 | 0.0001/1e-08/up | 8.9 | 1.7 | 4.4 | 2.5e-06 | 2.3e-05 | 2.3e-05 | 1.6e-07 | 2.0e-06 | 0.5 |
| sheet40 | VV | -10 | 1e-7 | c128 | c64 | 0.0001/1e-08/up | 17.3 | 0.9 | 4.4 | 2.5e-06 | 2.2e-05 | 2.2e-05 | 2.2e-08 | 1.9e-07 | 0.5 |
| sheet40 | VV | -10 | 1e-7 | c64a | c64 | 0.0001/1e-08/up | 8.9 | 0.9 | 4.4 | 2.5e-06 | 2.3e-05 | 2.3e-05 | 1.7e-07 | 1.9e-06 | 0.5 |
| sheet40 | VV | -10 | 1e-7 | c64a | c64 | 0.001/1e-07/up | 8.9 | 0.9 | 3.9 | 2.5e-06 | 2.3e-05 | 2.3e-05 | 1.6e-07 | 1.8e-06 | 0.6 |
| sheet40 | VV | -10 | 1e-7 | c64a | c64 | 0.0001/1e-07/mix | 8.9 | 0.9 | 4.4 | 2.3e-06 | 1.8e-05 | 1.8e-05 | 5.9e-07 | 6.4e-06 | 0.6 |
| sheet40 | VV | -10 | 1e-7 | c64a | c64 | 0.0001/1e-07/c64 | 8.9 | 0.9 | 4.4 | 2.3e-06 | 1.8e-05 | 1.8e-05 | 5.9e-07 | 6.4e-06 | 0.6 |
| sheet40 | HH | -33 | 1e-7 | c128 | c128 | 0.0001/1e-08/up | 17.3 | 1.6 | 4.2 | 1.1e-05 | 1.9e-04 | 1.9e-04 | 0.0e+00 | 0.0e+00 | 0.7 |
| sheet40 | HH | -33 | 1e-7 | c64 | c128 | 0.0001/1e-08/up | 8.6 | 1.6 | 4.2 | 1.1e-05 | 2.0e-04 | 2.0e-04 | 3.7e-07 | 2.9e-05 | 0.8 |
| sheet40 | HH | -33 | 1e-7 | c64a | c128 | 0.0001/1e-08/up | 8.9 | 1.6 | 4.2 | 1.1e-05 | 1.9e-04 | 1.9e-04 | 3.6e-07 | 6.4e-06 | 0.7 |
| sheet40 | HH | -33 | 1e-7 | c128 | c64 | 0.0001/1e-08/up | 17.3 | 0.8 | 4.2 | 1.1e-05 | 1.9e-04 | 1.9e-04 | 1.1e-08 | 4.2e-07 | 0.7 |
| sheet40 | HH | -33 | 1e-7 | c64a | c64 | 0.0001/1e-08/up | 8.9 | 0.8 | 4.2 | 1.1e-05 | 1.9e-04 | 1.9e-04 | 3.7e-07 | 6.7e-06 | 0.8 |
| sheet40 | HH | -33 | 1e-7 | c64a | c64 | 0.001/1e-07/up | 8.9 | 0.8 | 3.8 | 1.1e-05 | 1.9e-04 | 1.9e-04 | 3.7e-07 | 6.7e-06 | 0.7 |
| sheet40 | HH | -33 | 1e-7 | c64a | c64 | 0.0001/1e-07/mix | 8.9 | 0.8 | 4.2 | 1.1e-05 | 1.8e-04 | 1.8e-04 | 9.3e-07 | 1.2e-05 | 0.7 |
| sheet40 | HH | -33 | 1e-7 | c64a | c64 | 0.0001/1e-07/c64 | 8.9 | 0.8 | 4.2 | 1.1e-05 | 1.8e-04 | 1.8e-04 | 9.3e-07 | 1.2e-05 | 0.8 |
| sheet40 | VV | -10 | 1e-8 | c128 | c128 | 0.0001/1e-08/up | 17.3 | 2.0 | 4.4 | 8.8e-08 | 6.8e-07 | 6.8e-07 | 0.0e+00 | 0.0e+00 | 0.7 |
| sheet40 | VV | -10 | 1e-8 | c64 | c128 | 0.0001/1e-08/up | 8.6 | 2.0 | 4.4 | 1.8e-06 | 2.7e-05 | 2.7e-05 | 1.7e-06 | 2.6e-05 | 0.7 |
| sheet40 | VV | -10 | 1e-8 | c64a | c128 | 0.0001/1e-08/up | 8.9 | 2.0 | 4.4 | 1.9e-07 | 1.8e-06 | 1.8e-06 | 1.6e-07 | 2.0e-06 | 0.7 |
| sheet40 | VV | -10 | 1e-8 | c128 | c64 | 0.0001/1e-08/up | 17.3 | 1.0 | 4.4 | 9.4e-08 | 8.0e-07 | 8.0e-07 | 9.7e-09 | 1.4e-07 | 0.6 |
| sheet40 | VV | -10 | 1e-8 | c64a | c64 | 0.0001/1e-08/up | 8.9 | 1.0 | 4.4 | 1.9e-07 | 1.9e-06 | 1.9e-06 | 1.6e-07 | 2.1e-06 | 0.6 |
| sheet40 | VV | -10 | 1e-8 | c64a | c64 | 0.001/1e-07/up | 8.9 | 1.0 | 3.9 | 1.9e-07 | 1.9e-06 | 1.9e-06 | 1.6e-07 | 2.0e-06 | 0.7 |
| sheet40 | VV | -10 | 1e-8 | c64a | c64 | 0.0001/1e-07/mix | 8.9 | 1.0 | 4.4 | 3.8e-07 | 4.6e-06 | 4.6e-06 | 3.7e-07 | 4.8e-06 | 0.9 |
| sheet40 | VV | -10 | 1e-8 | c64a | c64 | 0.0001/1e-07/c64 | 8.9 | 1.0 | 4.4 | 3.8e-07 | 4.6e-06 | 4.6e-06 | 3.7e-07 | 4.8e-06 | 0.9 |
| sheet40 | HH | -33 | 1e-8 | c128 | c128 | 0.0001/1e-08/up | 17.3 | 1.9 | 4.2 | 2.7e-07 | 7.6e-06 | 7.6e-06 | 0.0e+00 | 0.0e+00 | 0.7 |
| sheet40 | HH | -33 | 1e-8 | c64 | c128 | 0.0001/1e-08/up | 8.6 | 1.9 | 4.2 | 3.4e-07 | 3.7e-05 | 3.7e-05 | 3.7e-07 | 2.9e-05 | 0.7 |
| sheet40 | HH | -33 | 1e-8 | c64a | c128 | 0.0001/1e-08/up | 8.9 | 1.9 | 4.2 | 2.2e-07 | 1.0e-05 | 1.0e-05 | 3.6e-07 | 6.4e-06 | 0.7 |
| sheet40 | HH | -33 | 1e-8 | c128 | c64 | 0.0001/1e-08/up | 17.3 | 0.9 | 4.2 | 2.6e-07 | 7.4e-06 | 7.4e-06 | 1.5e-08 | 2.6e-07 | 0.7 |
| sheet40 | HH | -33 | 1e-8 | c64a | c64 | 0.0001/1e-08/up | 8.9 | 0.9 | 4.2 | 2.3e-07 | 1.0e-05 | 1.0e-05 | 3.7e-07 | 6.3e-06 | 0.8 |
| sheet40 | HH | -33 | 1e-8 | c64a | c64 | 0.001/1e-07/up | 8.9 | 0.9 | 3.8 | 2.3e-07 | 1.0e-05 | 1.0e-05 | 3.7e-07 | 6.3e-06 | 0.8 |
| sheet40 | HH | -33 | 1e-8 | c64a | c64 | 0.0001/1e-07/mix | 8.9 | 0.9 | 4.2 | 2.7e-07 | 3.2e-05 | 3.2e-05 | 5.1e-07 | 2.6e-05 | 0.9 |
| sheet40 | HH | -33 | 1e-8 | c64a | c64 | 0.0001/1e-07/c64 | 8.9 | 0.9 | 4.2 | 2.7e-07 | 3.2e-05 | 3.2e-05 | 5.1e-07 | 2.6e-05 | 0.9 |
| airfoil:1 | VV | -37 | 1e-6 | c128 | c128 | 0.0001/1e-08/up | 25.8 | 7.2 | 9.6 | 3.8e-06 | 3.8e-04 | 3.8e-04 | 0.0e+00 | 0.0e+00 | 2.0 |
| airfoil:1 | VV | -37 | 1e-6 | c64 | c128 | 0.0001/1e-08/up | 12.9 | 7.2 | 9.6 | 3.9e-06 | 3.9e-04 | 3.9e-04 | 2.0e-07 | 2.8e-05 | 2.1 |
| airfoil:1 | VV | -37 | 1e-6 | c64a | c128 | 0.0001/1e-08/up | 13.3 | 7.2 | 9.6 | 3.8e-06 | 3.7e-04 | 3.7e-04 | 4.6e-08 | 4.4e-06 | 2.0 |
| airfoil:1 | VV | -37 | 1e-6 | c128 | c64 | 0.0001/1e-08/up | 25.8 | 3.6 | 9.6 | 3.8e-06 | 3.8e-04 | 3.8e-04 | 1.1e-09 | 1.8e-07 | 1.8 |
| airfoil:1 | VV | -37 | 1e-6 | c64a | c64 | 0.0001/1e-08/up | 13.3 | 3.6 | 9.6 | 3.8e-06 | 3.7e-04 | 3.7e-04 | 4.6e-08 | 4.6e-06 | 1.8 |
| airfoil:1 | VV | -37 | 1e-6 | c64a | c64 | 0.001/1e-07/up | 13.3 | 3.6 | 8.3 | 3.8e-06 | 3.7e-04 | 3.7e-04 | 4.6e-08 | 4.6e-06 | 3.4 |
| airfoil:1 | VV | -37 | 1e-6 | c64a | c64 | 0.0001/1e-07/mix | 13.3 | 3.6 | 9.6 | 3.8e-06 | 3.7e-04 | 3.7e-04 | 4.7e-08 | 4.4e-06 | 1.8 |
| airfoil:1 | VV | -37 | 1e-6 | c64a | c64 | 0.0001/1e-07/c64 | 13.3 | 3.6 | 9.6 | 3.8e-06 | 3.7e-04 | 3.7e-04 | 4.7e-08 | 4.4e-06 | 2.0 |
| airfoil:1 | HH | -15 | 1e-6 | c128 | c128 | 0.0001/1e-08/up | 25.8 | 6.4 | 8.1 | 8.9e-07 | 2.7e-05 | 2.7e-05 | 0.0e+00 | 0.0e+00 | 2.7 |
| airfoil:1 | HH | -15 | 1e-6 | c64 | c128 | 0.0001/1e-08/up | 12.9 | 6.4 | 8.1 | 8.9e-07 | 2.7e-05 | 2.7e-05 | 1.2e-08 | 4.1e-07 | 2.8 |
| airfoil:1 | HH | -15 | 1e-6 | c64a | c128 | 0.0001/1e-08/up | 13.3 | 6.4 | 8.1 | 8.8e-07 | 2.7e-05 | 2.7e-05 | 4.3e-09 | 1.7e-07 | 2.6 |
| airfoil:1 | HH | -15 | 1e-6 | c128 | c64 | 0.0001/1e-08/up | 25.8 | 3.2 | 8.1 | 8.9e-07 | 2.7e-05 | 2.7e-05 | 1.8e-09 | 3.4e-08 | 2.3 |
| airfoil:1 | HH | -15 | 1e-6 | c64a | c64 | 0.0001/1e-08/up | 13.3 | 3.2 | 8.1 | 8.8e-07 | 2.7e-05 | 2.7e-05 | 4.9e-09 | 1.9e-07 | 2.5 |
| airfoil:1 | HH | -15 | 1e-6 | c64a | c64 | 0.001/1e-07/up | 13.3 | 3.2 | 7.0 | 8.8e-07 | 2.7e-05 | 2.7e-05 | 4.9e-09 | 1.9e-07 | 4.5 |
| airfoil:1 | HH | -15 | 1e-6 | c64a | c64 | 0.0001/1e-07/mix | 13.3 | 3.2 | 8.1 | 9.3e-07 | 2.7e-05 | 2.7e-05 | 6.0e-08 | 1.6e-06 | 3.1 |
| airfoil:1 | HH | -15 | 1e-6 | c64a | c64 | 0.0001/1e-07/c64 | 13.3 | 3.2 | 8.1 | 9.3e-07 | 2.7e-05 | 2.7e-05 | 6.0e-08 | 1.6e-06 | 3.1 |
| airfoil:1 | VV | -37 | 1e-7 | c128 | c128 | 0.0001/1e-08/up | 25.8 | 8.5 | 10.9 | 1.2e-07 | 3.0e-05 | 3.0e-05 | 0.0e+00 | 0.0e+00 | 1.5 |
| airfoil:1 | VV | -37 | 1e-7 | c64 | c128 | 0.0001/1e-08/up | 12.9 | 8.5 | 10.9 | 2.8e-07 | 3.4e-05 | 3.4e-05 | 2.0e-07 | 2.8e-05 | 1.4 |
| airfoil:1 | VV | -37 | 1e-7 | c64a | c128 | 0.0001/1e-08/up | 13.3 | 8.5 | 10.9 | 1.3e-07 | 3.0e-05 | 3.0e-05 | 4.6e-08 | 4.4e-06 | 1.6 |
| airfoil:1 | VV | -37 | 1e-7 | c128 | c64 | 0.0001/1e-08/up | 25.8 | 4.3 | 10.9 | 1.2e-07 | 3.0e-05 | 3.0e-05 | 9.5e-10 | 1.4e-07 | 1.5 |
| airfoil:1 | VV | -37 | 1e-7 | c64a | c64 | 0.0001/1e-08/up | 13.3 | 4.3 | 10.9 | 1.3e-07 | 3.0e-05 | 3.0e-05 | 4.6e-08 | 4.4e-06 | 1.5 |
| airfoil:1 | VV | -37 | 1e-7 | c64a | c64 | 0.001/1e-07/up | 13.3 | 4.3 | 9.5 | 1.8e-07 | 3.1e-05 | 3.1e-05 | 1.3e-07 | 2.0e-05 | 1.4 |
| airfoil:1 | VV | -37 | 1e-7 | c64a | c64 | 0.0001/1e-07/mix | 13.3 | 4.3 | 10.9 | 1.4e-07 | 3.2e-05 | 3.2e-05 | 7.1e-08 | 9.2e-06 | 1.4 |
| airfoil:1 | VV | -37 | 1e-7 | c64a | c64 | 0.0001/1e-07/c64 | 13.3 | 4.3 | 10.9 | 1.4e-07 | 3.2e-05 | 3.2e-05 | 7.1e-08 | 9.2e-06 | 1.1 |
| airfoil:1 | HH | -15 | 1e-7 | c128 | c128 | 0.0001/1e-08/up | 25.8 | 8.1 | 10.5 | 6.3e-08 | 1.8e-06 | 1.8e-06 | 0.0e+00 | 0.0e+00 | 1.2 |
| airfoil:1 | HH | -15 | 1e-7 | c64 | c128 | 0.0001/1e-08/up | 12.9 | 8.1 | 10.5 | 6.5e-08 | 1.9e-06 | 1.9e-06 | 1.2e-08 | 4.1e-07 | 1.1 |
| airfoil:1 | HH | -15 | 1e-7 | c64a | c128 | 0.0001/1e-08/up | 13.3 | 8.1 | 10.5 | 6.1e-08 | 1.9e-06 | 1.9e-06 | 4.3e-09 | 1.7e-07 | 1.2 |
| airfoil:1 | HH | -15 | 1e-7 | c128 | c64 | 0.0001/1e-08/up | 25.8 | 4.0 | 10.5 | 6.1e-08 | 1.8e-06 | 1.8e-06 | 1.7e-09 | 4.8e-08 | 1.2 |
| airfoil:1 | HH | -15 | 1e-7 | c64a | c64 | 0.0001/1e-08/up | 13.3 | 4.0 | 10.5 | 6.0e-08 | 1.9e-06 | 1.9e-06 | 5.3e-09 | 1.6e-07 | 1.1 |
| airfoil:1 | HH | -15 | 1e-7 | c64a | c64 | 0.001/1e-07/up | 13.3 | 4.0 | 9.0 | 6.0e-08 | 1.9e-06 | 1.9e-06 | 5.2e-09 | 1.6e-07 | 1.1 |
| airfoil:1 | HH | -15 | 1e-7 | c64a | c64 | 0.0001/1e-07/mix | 13.3 | 4.0 | 10.5 | 6.5e-08 | 2.4e-06 | 2.4e-06 | 2.6e-08 | 8.3e-07 | 1.3 |
| airfoil:1 | HH | -15 | 1e-7 | c64a | c64 | 0.0001/1e-07/c64 | 13.3 | 4.0 | 10.5 | 6.5e-08 | 2.4e-06 | 2.4e-06 | 2.6e-08 | 8.3e-07 | 1.3 |
| airfoil:1 | VV | -37 | 1e-8 | c128 | c128 | 0.0001/1e-08/up | 25.8 | 10.5 | 10.9 | 7.5e-09 | 1.1e-06 | 1.1e-06 | 0.0e+00 | 0.0e+00 | 1.7 |
| airfoil:1 | VV | -37 | 1e-8 | c64 | c128 | 0.0001/1e-08/up | 12.9 | 10.5 | 10.9 | 2.1e-07 | 2.8e-05 | 2.8e-05 | 2.0e-07 | 2.8e-05 | 1.6 |
| airfoil:1 | VV | -37 | 1e-8 | c64a | c128 | 0.0001/1e-08/up | 13.3 | 10.5 | 10.9 | 5.0e-08 | 5.5e-06 | 5.5e-06 | 4.6e-08 | 4.4e-06 | 1.5 |
| airfoil:1 | VV | -37 | 1e-8 | c128 | c64 | 0.0001/1e-08/up | 25.8 | 5.2 | 10.9 | 7.2e-09 | 9.3e-07 | 9.3e-07 | 2.1e-09 | 2.3e-07 | 1.6 |
| airfoil:1 | VV | -37 | 1e-8 | c64a | c64 | 0.0001/1e-08/up | 13.3 | 5.2 | 10.9 | 4.9e-08 | 5.3e-06 | 5.3e-06 | 4.5e-08 | 4.3e-06 | 1.5 |
| airfoil:1 | VV | -37 | 1e-8 | c64a | c64 | 0.001/1e-07/up | 13.3 | 5.2 | 9.5 | 1.2e-07 | 1.9e-05 | 1.9e-05 | 1.3e-07 | 2.0e-05 | 1.4 |
| airfoil:1 | VV | -37 | 1e-8 | c64a | c64 | 0.0001/1e-07/mix | 13.3 | 5.2 | 10.9 | 5.1e-08 | 5.8e-06 | 5.8e-06 | 5.0e-08 | 5.4e-06 | 1.6 |
| airfoil:1 | VV | -37 | 1e-8 | c64a | c64 | 0.0001/1e-07/c64 | 13.3 | 5.2 | 10.9 | 5.1e-08 | 5.8e-06 | 5.8e-06 | 5.0e-08 | 5.4e-06 | 1.5 |
| airfoil:1 | HH | -15 | 1e-8 | c128 | c128 | 0.0001/1e-08/up | 25.8 | 9.6 | 10.5 | 5.5e-09 | 9.7e-08 | 9.7e-08 | 0.0e+00 | 0.0e+00 | 1.5 |
| airfoil:1 | HH | -15 | 1e-8 | c64 | c128 | 0.0001/1e-08/up | 12.9 | 9.6 | 10.5 | 1.2e-08 | 3.9e-07 | 3.9e-07 | 1.2e-08 | 4.1e-07 | 1.5 |
| airfoil:1 | HH | -15 | 1e-8 | c64a | c128 | 0.0001/1e-08/up | 13.3 | 9.6 | 10.5 | 8.5e-09 | 2.3e-07 | 2.3e-07 | 4.3e-09 | 1.7e-07 | 1.5 |
| airfoil:1 | HH | -15 | 1e-8 | c128 | c64 | 0.0001/1e-08/up | 25.8 | 4.8 | 10.5 | 5.8e-09 | 9.5e-08 | 9.5e-08 | 1.7e-09 | 3.0e-08 | 1.5 |
| airfoil:1 | HH | -15 | 1e-8 | c64a | c64 | 0.0001/1e-08/up | 13.3 | 4.8 | 10.5 | 9.1e-09 | 2.4e-07 | 2.4e-07 | 5.3e-09 | 1.9e-07 | 1.7 |
| airfoil:1 | HH | -15 | 1e-8 | c64a | c64 | 0.001/1e-07/up | 13.3 | 4.8 | 9.0 | 8.9e-09 | 2.5e-07 | 2.5e-07 | 5.0e-09 | 1.9e-07 | 1.4 |
| airfoil:1 | HH | -15 | 1e-8 | c64a | c64 | 0.0001/1e-07/mix | 13.3 | 4.8 | 10.5 | 4.1e-08 | 7.1e-07 | 7.1e-07 | 3.8e-08 | 6.6e-07 | 1.7 |
| airfoil:1 | HH | -15 | 1e-8 | c64a | c64 | 0.0001/1e-07/c64 | 13.3 | 4.8 | 10.5 | 4.1e-08 | 7.1e-07 | 7.1e-07 | 3.8e-08 | 6.6e-07 | 1.8 |
| kite:8 | VV | -22 | 1e-6 | c128 | c128 | 0.0001/1e-08/up | 21.8 | 42.2 | 26.3 | 9.0e-07 | 5.0e-05 | 5.0e-05 | 0.0e+00 | 0.0e+00 | 6.5 |
| kite:8 | VV | -22 | 1e-6 | c64 | c128 | 0.0001/1e-08/up | 10.9 | 42.2 | 26.3 | 8.9e-07 | 5.1e-05 | 5.1e-05 | 4.3e-08 | 2.7e-06 | 6.7 |
| kite:8 | VV | -22 | 1e-6 | c64a | c128 | 0.0001/1e-08/up | 11.3 | 42.2 | 26.3 | 8.9e-07 | 5.0e-05 | 5.0e-05 | 6.9e-09 | 4.0e-07 | 6.6 |
| kite:8 | VV | -22 | 1e-6 | c128 | c64 | 0.0001/1e-08/up | 21.8 | 21.1 | 26.3 | 9.0e-07 | 5.0e-05 | 5.0e-05 | 1.2e-08 | 9.1e-07 | 6.4 |
| kite:8 | VV | -22 | 1e-6 | c64a | c64 | 0.0001/1e-08/up | 11.3 | 21.1 | 26.3 | 9.0e-07 | 5.0e-05 | 5.0e-05 | 1.3e-08 | 1.0e-06 | 6.8 |
| kite:8 | VV | -22 | 1e-6 | c64a | c64 | 0.001/1e-07/up | 11.3 | 21.1 | 24.7 | 9.0e-07 | 5.0e-05 | 5.0e-05 | 1.3e-08 | 1.0e-06 | 6.4 |
| kite:8 | VV | -22 | 1e-6 | c64a | c64 | 0.0001/1e-07/mix | 11.3 | 21.1 | 26.3 | 9.9e-07 | 5.2e-05 | 5.2e-05 | 3.2e-07 | 1.5e-05 | 5.7 |
| kite:8 | VV | -22 | 1e-6 | c64a | c64 | 0.0001/1e-07/c64 | 11.3 | 21.1 | 26.3 | 9.9e-07 | 5.2e-05 | 5.2e-05 | 3.2e-07 | 1.5e-05 | 5.7 |
| kite:8 | HH | -22 | 1e-6 | c128 | c128 | 0.0001/1e-08/up | 21.8 | 41.6 | 25.4 | 6.4e-07 | 3.4e-05 | 3.4e-05 | 0.0e+00 | 0.0e+00 | 6.1 |
| kite:8 | HH | -22 | 1e-6 | c64 | c128 | 0.0001/1e-08/up | 10.9 | 41.6 | 25.4 | 6.4e-07 | 3.4e-05 | 3.4e-05 | 6.8e-09 | 4.1e-07 | 7.5 |
| kite:8 | HH | -22 | 1e-6 | c64a | c128 | 0.0001/1e-08/up | 11.3 | 41.6 | 25.4 | 6.4e-07 | 3.4e-05 | 3.4e-05 | 2.8e-09 | 1.8e-07 | 8.0 |
| kite:8 | HH | -22 | 1e-6 | c128 | c64 | 0.0001/1e-08/up | 21.8 | 20.8 | 25.4 | 6.4e-07 | 3.4e-05 | 3.4e-05 | 1.1e-08 | 6.7e-07 | 8.1 |
| kite:8 | HH | -22 | 1e-6 | c64a | c64 | 0.0001/1e-08/up | 11.3 | 20.8 | 25.4 | 6.4e-07 | 3.4e-05 | 3.4e-05 | 1.1e-08 | 7.1e-07 | 7.6 |
| kite:8 | HH | -22 | 1e-6 | c64a | c64 | 0.001/1e-07/up | 11.3 | 20.8 | 23.9 | 6.4e-07 | 3.4e-05 | 3.4e-05 | 1.0e-08 | 7.1e-07 | 7.8 |
| kite:8 | HH | -22 | 1e-6 | c64a | c64 | 0.0001/1e-07/mix | 11.3 | 20.8 | 25.4 | 6.4e-07 | 3.3e-05 | 3.3e-05 | 3.1e-07 | 9.4e-06 | 6.3 |
| kite:8 | HH | -22 | 1e-6 | c64a | c64 | 0.0001/1e-07/c64 | 11.3 | 20.8 | 25.4 | 6.4e-07 | 3.3e-05 | 3.3e-05 | 3.1e-07 | 9.4e-06 | 7.0 |
| kite:8 | VV | -22 | 1e-7 | c128 | c128 | 0.0001/1e-08/up | 21.8 | 45.5 | 25.3 | 7.3e-08 | 4.7e-06 | 4.7e-06 | 0.0e+00 | 0.0e+00 | 11.6 |
| kite:8 | VV | -22 | 1e-7 | c64 | c128 | 0.0001/1e-08/up | 10.9 | 45.5 | 25.3 | 7.5e-08 | 5.6e-06 | 5.6e-06 | 4.4e-08 | 2.8e-06 | 10.8 |
| kite:8 | VV | -22 | 1e-7 | c64a | c128 | 0.0001/1e-08/up | 11.3 | 45.5 | 25.3 | 7.2e-08 | 5.0e-06 | 5.0e-06 | 8.7e-09 | 5.0e-07 | 11.2 |
| kite:8 | VV | -22 | 1e-7 | c128 | c64 | 0.0001/1e-08/up | 21.8 | 22.8 | 25.3 | 7.6e-08 | 4.4e-06 | 4.4e-06 | 1.3e-08 | 1.0e-06 | 13.5 |
| kite:8 | VV | -22 | 1e-7 | c64a | c64 | 0.0001/1e-08/up | 11.3 | 22.8 | 25.3 | 7.5e-08 | 4.6e-06 | 4.6e-06 | 1.5e-08 | 8.9e-07 | 13.4 |
| kite:8 | VV | -22 | 1e-7 | c64a | c64 | 0.001/1e-07/up | 11.3 | 22.8 | 23.8 | 7.8e-08 | 4.3e-06 | 4.3e-06 | 4.4e-08 | 4.0e-06 | 13.4 |
| kite:8 | VV | -22 | 1e-7 | c64a | c64 | 0.0001/1e-07/mix | 11.3 | 22.8 | 25.3 | 2.7e-07 | 1.4e-05 | 1.4e-05 | 2.8e-07 | 1.4e-05 | 12.4 |
| kite:8 | VV | -22 | 1e-7 | c64a | c64 | 0.0001/1e-07/c64 | 11.3 | 22.8 | 25.3 | 2.7e-07 | 1.4e-05 | 1.4e-05 | 2.8e-07 | 1.4e-05 | 13.0 |
| kite:8 | HH | -22 | 1e-7 | c128 | c128 | 0.0001/1e-08/up | 21.8 | 44.6 | 24.5 | 7.0e-08 | 3.7e-06 | 3.7e-06 | 0.0e+00 | 0.0e+00 | 18.7 |
| kite:8 | HH | -22 | 1e-7 | c64 | c128 | 0.0001/1e-08/up | 10.9 | 44.6 | 24.5 | 7.4e-08 | 3.8e-06 | 3.8e-06 | 1.8e-08 | 7.0e-07 | 17.3 |
| kite:8 | HH | -22 | 1e-7 | c64a | c128 | 0.0001/1e-08/up | 11.3 | 44.6 | 24.5 | 7.7e-08 | 3.8e-06 | 3.8e-06 | 1.3e-08 | 4.8e-07 | 18.3 |
| kite:8 | HH | -22 | 1e-7 | c128 | c64 | 0.0001/1e-08/up | 21.8 | 22.3 | 24.5 | 7.6e-08 | 3.8e-06 | 3.8e-06 | 1.7e-08 | 6.7e-07 | 20.0 |
| kite:8 | HH | -22 | 1e-7 | c64a | c64 | 0.0001/1e-08/up | 11.3 | 22.3 | 24.5 | 7.4e-08 | 3.9e-06 | 3.9e-06 | 1.4e-08 | 6.0e-07 | 19.4 |
| kite:8 | HH | -22 | 1e-7 | c64a | c64 | 0.001/1e-07/up | 11.3 | 22.3 | 23.1 | 1.4e-07 | 1.2e-05 | 1.2e-05 | 1.3e-07 | 9.0e-06 | 14.6 |
| kite:8 | HH | -22 | 1e-7 | c64a | c64 | 0.0001/1e-07/mix | 11.3 | 22.3 | 24.5 | 4.6e-07 | 1.6e-05 | 1.6e-05 | 4.4e-07 | 1.5e-05 | 41.0 |
| kite:8 | HH | -22 | 1e-7 | c64a | c64 | 0.0001/1e-07/c64 | 11.3 | 22.3 | 24.5 | 4.6e-07 | 1.6e-05 | 1.6e-05 | 4.4e-07 | 1.5e-05 | 39.1 |
| kite:8 | VV | -22 | 1e-8 | c128 | c128 | 0.0001/1e-08/up | 21.8 | 48.9 | 25.3 | 9.9e-09 | 5.1e-07 | 5.1e-07 | 0.0e+00 | 0.0e+00 | 11.6 |
| kite:8 | VV | -22 | 1e-8 | c64 | c128 | 0.0001/1e-08/up | 10.9 | 48.9 | 25.3 | 4.4e-08 | 2.8e-06 | 2.8e-06 | 4.4e-08 | 2.6e-06 | 12.4 |
| kite:8 | VV | -22 | 1e-8 | c64a | c128 | 0.0001/1e-08/up | 11.3 | 48.9 | 25.3 | 1.1e-08 | 6.3e-07 | 6.3e-07 | 1.3e-08 | 4.4e-07 | 11.8 |
| kite:8 | VV | -22 | 1e-8 | c128 | c64 | 0.0001/1e-08/up | 21.8 | 24.5 | 25.3 | 1.5e-08 | 1.2e-06 | 1.2e-06 | 1.2e-08 | 8.6e-07 | 13.1 |
| kite:8 | VV | -22 | 1e-8 | c64a | c64 | 0.0001/1e-08/up | 11.3 | 24.5 | 25.3 | 1.6e-08 | 1.2e-06 | 1.2e-06 | 1.5e-08 | 8.5e-07 | 12.4 |
| kite:8 | VV | -22 | 1e-8 | c64a | c64 | 0.001/1e-07/up | 11.3 | 24.5 | 23.8 | 7.6e-08 | 1.8e-06 | 1.8e-06 | 7.4e-08 | 1.8e-06 | 10.5 |
| kite:8 | VV | -22 | 1e-8 | c64a | c64 | 0.0001/1e-07/mix | 11.3 | 24.5 | 25.3 | 2.8e-07 | 1.8e-05 | 1.8e-05 | 2.8e-07 | 1.8e-05 | 10.1 |
| kite:8 | VV | -22 | 1e-8 | c64a | c64 | 0.0001/1e-07/c64 | 11.3 | 24.5 | 25.3 | 2.8e-07 | 1.8e-05 | 1.8e-05 | 2.8e-07 | 1.8e-05 | 9.6 |
| kite:8 | HH | -22 | 1e-8 | c128 | c128 | 0.0001/1e-08/up | 21.8 | 47.7 | 24.5 | 1.5e-08 | 1.1e-06 | 1.1e-06 | 0.0e+00 | 0.0e+00 | 16.1 |
| kite:8 | HH | -22 | 1e-8 | c64 | c128 | 0.0001/1e-08/up | 10.9 | 47.7 | 24.5 | 1.0e-08 | 6.0e-07 | 6.0e-07 | 1.7e-08 | 7.9e-07 | 16.0 |
| kite:8 | HH | -22 | 1e-8 | c64a | c128 | 0.0001/1e-08/up | 11.3 | 47.7 | 24.5 | 1.0e-08 | 9.7e-07 | 9.7e-07 | 1.4e-08 | 5.2e-07 | 14.7 |
| kite:8 | HH | -22 | 1e-8 | c128 | c64 | 0.0001/1e-08/up | 21.8 | 23.8 | 24.5 | 1.7e-08 | 7.9e-07 | 7.9e-07 | 1.2e-08 | 6.9e-07 | 16.2 |
| kite:8 | HH | -22 | 1e-8 | c64a | c64 | 0.0001/1e-08/up | 11.3 | 23.8 | 24.5 | 1.3e-08 | 7.8e-07 | 7.8e-07 | 1.2e-08 | 7.4e-07 | 19.7 |
| kite:8 | HH | -22 | 1e-8 | c64a | c64 | 0.001/1e-07/up | 11.3 | 23.8 | 23.1 | 1.4e-07 | 9.8e-06 | 9.8e-06 | 1.4e-07 | 9.8e-06 | 11.1 |
| kite:8 | HH | -22 | 1e-8 | c64a | c64 | 0.0001/1e-07/mix | 11.3 | 23.8 | 24.5 | 5.2e-07 | 2.3e-05 | 2.3e-05 | 5.2e-07 | 2.3e-05 | 33.9 |
| kite:8 | HH | -22 | 1e-8 | c64a | c64 | 0.0001/1e-07/c64 | 11.3 | 23.8 | 24.5 | 5.2e-07 | 2.3e-05 | 2.3e-05 | 5.2e-07 | 2.3e-05 | 38.7 |
| airfoil:3 | VV | -47 | 1e-6 | c128 | c128 | 0.0001/1e-08/up | 69.8 | 33.4 | 28.6 | 4.4e-06 | 5.4e-03 | 1.7e-03 | 0.0e+00 | 0.0e+00 | 9.9 |
| airfoil:3 | VV | -47 | 1e-6 | c64 | c128 | 0.0001/1e-08/up | 34.9 | 33.4 | 28.6 | 4.3e-06 | 5.3e-03 | 1.6e-03 | 2.5e-07 | 8.3e-05 | 9.5 |
| airfoil:3 | VV | -47 | 1e-6 | c64a | c128 | 0.0001/1e-08/up | 36.0 | 33.4 | 28.6 | 4.4e-06 | 5.3e-03 | 1.7e-03 | 5.3e-08 | 2.7e-05 | 9.3 |
| airfoil:3 | VV | -47 | 1e-6 | c128 | c64 | 0.0001/1e-08/up | 69.8 | 16.7 | 28.6 | 4.4e-06 | 5.4e-03 | 1.7e-03 | 1.0e-09 | 8.7e-07 | 9.7 |
| airfoil:3 | VV | -47 | 1e-6 | c64a | c64 | 0.0001/1e-08/up | 36.0 | 16.7 | 28.6 | 4.4e-06 | 5.3e-03 | 1.7e-03 | 5.4e-08 | 2.8e-05 | 10.4 |
| airfoil:3 | VV | -47 | 1e-6 | c64a | c64 | 0.001/1e-07/up | 36.0 | 16.7 | 23.7 | 4.4e-06 | 5.3e-03 | 1.7e-03 | 5.4e-08 | 2.8e-05 | 7.9 |
| airfoil:3 | VV | -47 | 1e-6 | c64a | c64 | 0.0001/1e-07/mix | 36.0 | 16.7 | 28.6 | 4.3e-06 | 5.3e-03 | 1.7e-03 | 1.0e-07 | 2.7e-05 | 10.5 |
| airfoil:3 | VV | -47 | 1e-6 | c64a | c64 | 0.0001/1e-07/c64 | 36.0 | 16.7 | 28.6 | 4.3e-06 | 5.3e-03 | 1.7e-03 | 1.0e-07 | 2.7e-05 | 10.6 |
| airfoil:3 | HH | -28 | 1e-6 | c128 | c128 | 0.0001/1e-08/up | 69.8 | 31.8 | 23.3 | 2.3e-06 | 1.9e-04 | 1.9e-04 | 0.0e+00 | 0.0e+00 | 12.6 |
| airfoil:3 | HH | -28 | 1e-6 | c64 | c128 | 0.0001/1e-08/up | 34.9 | 31.8 | 23.3 | 2.3e-06 | 1.9e-04 | 1.9e-04 | 4.5e-08 | 6.3e-06 | 12.8 |
| airfoil:3 | HH | -28 | 1e-6 | c64a | c128 | 0.0001/1e-08/up | 36.0 | 31.8 | 23.3 | 2.3e-06 | 1.9e-04 | 1.9e-04 | 1.3e-08 | 1.0e-06 | 12.6 |
| airfoil:3 | HH | -28 | 1e-6 | c128 | c64 | 0.0001/1e-08/up | 69.8 | 15.9 | 23.3 | 2.3e-06 | 1.9e-04 | 1.9e-04 | 1.7e-09 | 1.3e-07 | 13.5 |
| airfoil:3 | HH | -28 | 1e-6 | c64a | c64 | 0.0001/1e-08/up | 36.0 | 15.9 | 23.3 | 2.3e-06 | 1.9e-04 | 1.9e-04 | 1.3e-08 | 1.1e-06 | 13.2 |
| airfoil:3 | HH | -28 | 1e-6 | c64a | c64 | 0.001/1e-07/up | 36.0 | 15.9 | 19.7 | 2.3e-06 | 1.9e-04 | 1.9e-04 | 1.3e-08 | 1.1e-06 | 18.4 |
| airfoil:3 | HH | -28 | 1e-6 | c64a | c64 | 0.0001/1e-07/mix | 36.0 | 15.9 | 23.3 | 2.3e-06 | 1.9e-04 | 1.9e-04 | 8.3e-08 | 6.8e-06 | 14.9 |
| airfoil:3 | HH | -28 | 1e-6 | c64a | c64 | 0.0001/1e-07/c64 | 36.0 | 15.9 | 23.3 | 2.3e-06 | 1.9e-04 | 1.9e-04 | 8.3e-08 | 6.8e-06 | 17.3 |
| airfoil:3 | VV | -47 | 1e-7 | c128 | c128 | 0.0001/1e-08/up | 69.8 | 40.0 | 33.1 | 1.4e-07 | 1.5e-04 | 4.9e-05 | 0.0e+00 | 0.0e+00 | 7.3 |
| airfoil:3 | VV | -47 | 1e-7 | c64 | c128 | 0.0001/1e-08/up | 34.9 | 40.0 | 33.1 | 3.7e-07 | 2.3e-04 | 5.8e-05 | 2.5e-07 | 8.3e-05 | 6.7 |
| airfoil:3 | VV | -47 | 1e-7 | c64a | c128 | 0.0001/1e-08/up | 36.0 | 40.0 | 33.1 | 1.7e-07 | 1.2e-04 | 3.7e-05 | 5.3e-08 | 2.7e-05 | 7.0 |
| airfoil:3 | VV | -47 | 1e-7 | c128 | c64 | 0.0001/1e-08/up | 69.8 | 20.0 | 33.1 | 1.4e-07 | 1.5e-04 | 4.9e-05 | 1.6e-09 | 5.0e-07 | 7.5 |
| airfoil:3 | VV | -47 | 1e-7 | c64a | c64 | 0.0001/1e-08/up | 36.0 | 20.0 | 33.1 | 1.7e-07 | 1.2e-04 | 3.7e-05 | 5.4e-08 | 2.7e-05 | 7.0 |
| airfoil:3 | VV | -47 | 1e-7 | c64a | c64 | 0.001/1e-07/up | 36.0 | 20.0 | 27.5 | 1.8e-07 | 1.2e-04 | 3.5e-05 | 5.6e-08 | 3.2e-05 | 6.7 |
| airfoil:3 | VV | -47 | 1e-7 | c64a | c64 | 0.0001/1e-07/mix | 36.0 | 20.0 | 33.1 | 1.9e-07 | 1.4e-04 | 3.5e-05 | 8.9e-08 | 7.7e-05 | 6.7 |
| airfoil:3 | VV | -47 | 1e-7 | c64a | c64 | 0.0001/1e-07/c64 | 36.0 | 20.0 | 33.1 | 1.9e-07 | 1.4e-04 | 3.5e-05 | 8.9e-08 | 7.7e-05 | 6.6 |
| airfoil:3 | HH | -28 | 1e-7 | c128 | c128 | 0.0001/1e-08/up | 69.8 | 38.3 | 32.1 | 1.2e-07 | 1.3e-05 | 1.3e-05 | 0.0e+00 | 0.0e+00 | 6.6 |
| airfoil:3 | HH | -28 | 1e-7 | c64 | c128 | 0.0001/1e-08/up | 34.9 | 38.3 | 32.1 | 1.5e-07 | 1.7e-05 | 1.7e-05 | 4.5e-08 | 6.3e-06 | 6.9 |
| airfoil:3 | HH | -28 | 1e-7 | c64a | c128 | 0.0001/1e-08/up | 36.0 | 38.3 | 32.1 | 1.3e-07 | 1.3e-05 | 1.3e-05 | 1.3e-08 | 1.0e-06 | 6.7 |
| airfoil:3 | HH | -28 | 1e-7 | c128 | c64 | 0.0001/1e-08/up | 69.8 | 19.2 | 32.1 | 1.2e-07 | 1.3e-05 | 1.3e-05 | 1.9e-09 | 2.2e-07 | 6.5 |
| airfoil:3 | HH | -28 | 1e-7 | c64a | c64 | 0.0001/1e-08/up | 36.0 | 19.2 | 32.1 | 1.3e-07 | 1.3e-05 | 1.3e-05 | 1.3e-08 | 1.2e-06 | 6.9 |
| airfoil:3 | HH | -28 | 1e-7 | c64a | c64 | 0.001/1e-07/up | 36.0 | 19.2 | 26.8 | 1.3e-07 | 1.2e-05 | 1.2e-05 | 2.0e-08 | 1.7e-06 | 6.0 |
| airfoil:3 | HH | -28 | 1e-7 | c64a | c64 | 0.0001/1e-07/mix | 36.0 | 19.2 | 32.1 | 1.7e-07 | 1.3e-05 | 1.3e-05 | 6.5e-08 | 5.8e-06 | 6.1 |
| airfoil:3 | HH | -28 | 1e-7 | c64a | c64 | 0.0001/1e-07/c64 | 36.0 | 19.2 | 32.1 | 1.7e-07 | 1.3e-05 | 1.3e-05 | 6.5e-08 | 5.8e-06 | 5.4 |
| airfoil:3 | VV | -47 | 1e-8 | c128 | c128 | 0.0001/1e-08/up | 69.8 | 50.9 | 28.6 | 3.3e-08 | 8.8e-06 | 6.5e-06 | 0.0e+00 | 0.0e+00 | 16.3 |
| airfoil:3 | VV | -47 | 1e-8 | c64 | c128 | 0.0001/1e-08/up | 34.9 | 50.9 | 28.6 | 2.7e-07 | 9.2e-05 | 4.1e-05 | 2.5e-07 | 8.3e-05 | 14.5 |
| airfoil:3 | VV | -47 | 1e-8 | c64a | c128 | 0.0001/1e-08/up | 36.0 | 50.9 | 28.6 | 7.0e-08 | 3.0e-05 | 2.2e-05 | 5.3e-08 | 2.7e-05 | 12.6 |
| airfoil:3 | VV | -47 | 1e-8 | c128 | c64 | 0.0001/1e-08/up | 69.8 | 25.4 | 28.6 | 3.2e-08 | 9.2e-06 | 6.3e-06 | 2.7e-09 | 1.2e-06 | 14.0 |
| airfoil:3 | VV | -47 | 1e-8 | c64a | c64 | 0.0001/1e-08/up | 36.0 | 25.4 | 28.6 | 7.0e-08 | 3.0e-05 | 2.2e-05 | 5.3e-08 | 2.7e-05 | 13.2 |
| airfoil:3 | VV | -47 | 1e-8 | c64a | c64 | 0.001/1e-07/up | 36.0 | 25.4 | 23.7 | 7.0e-08 | 3.0e-05 | 2.2e-05 | 5.3e-08 | 2.7e-05 | 10.9 |
| airfoil:3 | VV | -47 | 1e-8 | c64a | c64 | 0.0001/1e-07/mix | 36.0 | 25.4 | 28.6 | 1.1e-07 | 3.8e-05 | 2.7e-05 | 1.0e-07 | 3.5e-05 | 13.7 |
| airfoil:3 | VV | -47 | 1e-8 | c64a | c64 | 0.0001/1e-07/c64 | 36.0 | 25.4 | 28.6 | 1.1e-07 | 3.8e-05 | 2.7e-05 | 1.0e-07 | 3.5e-05 | 13.6 |
| airfoil:3 | HH | -28 | 1e-8 | c128 | c128 | 0.0001/1e-08/up | 69.8 | 48.0 | 23.3 | 2.4e-08 | 2.3e-06 | 2.3e-06 | 0.0e+00 | 0.0e+00 | 15.4 |
| airfoil:3 | HH | -28 | 1e-8 | c64 | c128 | 0.0001/1e-08/up | 34.9 | 48.0 | 23.3 | 4.2e-08 | 5.9e-06 | 5.9e-06 | 4.5e-08 | 6.3e-06 | 18.1 |
| airfoil:3 | HH | -28 | 1e-8 | c64a | c128 | 0.0001/1e-08/up | 36.0 | 48.0 | 23.3 | 2.7e-08 | 1.8e-06 | 1.8e-06 | 1.3e-08 | 1.0e-06 | 17.8 |
| airfoil:3 | HH | -28 | 1e-8 | c128 | c64 | 0.0001/1e-08/up | 69.8 | 24.0 | 23.3 | 2.5e-08 | 2.4e-06 | 2.4e-06 | 1.7e-09 | 1.3e-07 | 16.7 |
| airfoil:3 | HH | -28 | 1e-8 | c64a | c64 | 0.0001/1e-08/up | 36.0 | 24.0 | 23.3 | 2.7e-08 | 1.8e-06 | 1.8e-06 | 1.4e-08 | 1.1e-06 | 15.3 |
| airfoil:3 | HH | -28 | 1e-8 | c64a | c64 | 0.001/1e-07/up | 36.0 | 24.0 | 19.7 | 2.7e-08 | 1.8e-06 | 1.8e-06 | 1.4e-08 | 1.1e-06 | 24.2 |
| airfoil:3 | HH | -28 | 1e-8 | c64a | c64 | 0.0001/1e-07/mix | 36.0 | 24.0 | 23.3 | 5.4e-08 | 5.8e-06 | 5.8e-06 | 5.2e-08 | 4.3e-06 | 17.9 |
| airfoil:3 | HH | -28 | 1e-8 | c64a | c64 | 0.0001/1e-07/c64 | 36.0 | 24.0 | 23.3 | 5.4e-08 | 5.8e-06 | 5.8e-06 | 5.2e-08 | 4.3e-06 | 15.8 |
| blob:12 | VV | -40 | 1e-6 | c128 | c128 | 0.0001/1e-08/up | 52.9 | 81.8 | 52.7 | 7.4e-07 | 3.1e-04 | 3.0e-04 | 0.0e+00 | 0.0e+00 | 13.7 |
| blob:12 | VV | -40 | 1e-6 | c64 | c128 | 0.0001/1e-08/up | 26.4 | 81.8 | 52.7 | 7.5e-07 | 3.1e-04 | 3.0e-04 | 2.1e-08 | 1.6e-05 | 16.0 |
| blob:12 | VV | -40 | 1e-6 | c64a | c128 | 0.0001/1e-08/up | 27.0 | 81.8 | 52.7 | 7.5e-07 | 3.1e-04 | 3.0e-04 | 6.9e-09 | 3.7e-06 | 15.3 |
| blob:12 | VV | -40 | 1e-6 | c128 | c64 | 0.0001/1e-08/up | 52.9 | 40.9 | 52.7 | 7.4e-07 | 3.1e-04 | 3.0e-04 | 5.4e-09 | 3.5e-06 | 15.0 |
| blob:12 | VV | -40 | 1e-6 | c64a | c64 | 0.0001/1e-08/up | 27.0 | 40.9 | 52.7 | 7.4e-07 | 3.1e-04 | 3.0e-04 | 1.1e-08 | 6.4e-06 | 16.0 |
| blob:12 | VV | -40 | 1e-6 | c64a | c64 | 0.001/1e-07/up | 27.0 | 40.9 | 50.2 | 7.4e-07 | 3.1e-04 | 3.0e-04 | 1.1e-08 | 6.4e-06 | 13.0 |
| blob:12 | VV | -40 | 1e-6 | c64a | c64 | 0.0001/1e-07/mix | 27.0 | 40.9 | 52.7 | 6.9e-07 | 2.9e-04 | 2.8e-04 | 2.2e-07 | 5.8e-05 | 14.7 |
| blob:12 | VV | -40 | 1e-6 | c64a | c64 | 0.0001/1e-07/c64 | 27.0 | 40.9 | 52.7 | 6.9e-07 | 2.9e-04 | 2.8e-04 | 2.2e-07 | 5.8e-05 | 14.5 |
| blob:12 | HH | -38 | 1e-6 | c128 | c128 | 0.0001/1e-08/up | 52.9 | 81.0 | 51.6 | 6.4e-07 | 2.2e-04 | 2.2e-04 | 0.0e+00 | 0.0e+00 | 17.2 |
| blob:12 | HH | -38 | 1e-6 | c64 | c128 | 0.0001/1e-08/up | 26.4 | 81.0 | 51.6 | 6.4e-07 | 2.2e-04 | 2.2e-04 | 5.2e-09 | 1.8e-06 | 15.9 |
| blob:12 | HH | -38 | 1e-6 | c64a | c128 | 0.0001/1e-08/up | 27.0 | 81.0 | 51.6 | 6.4e-07 | 2.2e-04 | 2.2e-04 | 2.7e-09 | 7.9e-07 | 15.7 |
| blob:12 | HH | -38 | 1e-6 | c128 | c64 | 0.0001/1e-08/up | 52.9 | 40.5 | 51.6 | 6.4e-07 | 2.2e-04 | 2.2e-04 | 5.5e-09 | 2.4e-06 | 17.6 |
| blob:12 | HH | -38 | 1e-6 | c64a | c64 | 0.0001/1e-08/up | 27.0 | 40.5 | 51.6 | 6.4e-07 | 2.2e-04 | 2.2e-04 | 5.8e-09 | 2.5e-06 | 17.7 |
| blob:12 | HH | -38 | 1e-6 | c64a | c64 | 0.001/1e-07/up | 27.0 | 40.5 | 49.3 | 6.4e-07 | 2.2e-04 | 2.2e-04 | 5.8e-09 | 2.5e-06 | 13.6 |
| blob:12 | HH | -38 | 1e-6 | c64a | c64 | 0.0001/1e-07/mix | 27.0 | 40.5 | 51.6 | 6.2e-07 | 2.5e-04 | 2.5e-04 | 1.4e-07 | 3.4e-05 | 13.9 |
| blob:12 | HH | -38 | 1e-6 | c64a | c64 | 0.0001/1e-07/c64 | 27.0 | 40.5 | 51.6 | 6.2e-07 | 2.5e-04 | 2.5e-04 | 1.4e-07 | 3.4e-05 | 13.5 |
| blob:12 | VV | -40 | 1e-7 | c128 | c128 | 0.0001/1e-08/up | 52.9 | 88.1 | 52.7 | 9.8e-08 | 3.1e-05 | 3.1e-05 | 0.0e+00 | 0.0e+00 | 16.5 |
| blob:12 | VV | -40 | 1e-7 | c64 | c128 | 0.0001/1e-08/up | 26.4 | 88.1 | 52.7 | 1.1e-07 | 3.3e-05 | 3.3e-05 | 2.1e-08 | 1.6e-05 | 18.1 |
| blob:12 | VV | -40 | 1e-7 | c64a | c128 | 0.0001/1e-08/up | 27.0 | 88.1 | 52.7 | 1.0e-07 | 3.1e-05 | 3.1e-05 | 6.9e-09 | 3.7e-06 | 19.1 |
| blob:12 | VV | -40 | 1e-7 | c128 | c64 | 0.0001/1e-08/up | 52.9 | 44.1 | 52.7 | 9.9e-08 | 3.0e-05 | 3.0e-05 | 6.2e-09 | 4.3e-06 | 16.5 |
| blob:12 | VV | -40 | 1e-7 | c64a | c64 | 0.0001/1e-08/up | 27.0 | 44.1 | 52.7 | 1.0e-07 | 3.2e-05 | 3.2e-05 | 1.0e-08 | 6.6e-06 | 16.1 |
| blob:12 | VV | -40 | 1e-7 | c64a | c64 | 0.001/1e-07/up | 27.0 | 44.1 | 50.2 | 1.0e-07 | 3.1e-05 | 3.1e-05 | 1.0e-08 | 6.5e-06 | 13.5 |
| blob:12 | VV | -40 | 1e-7 | c64a | c64 | 0.0001/1e-07/mix | 27.0 | 44.1 | 52.7 | 1.8e-07 | 8.5e-05 | 5.7e-05 | 1.9e-07 | 7.4e-05 | 15.3 |
| blob:12 | VV | -40 | 1e-7 | c64a | c64 | 0.0001/1e-07/c64 | 27.0 | 44.1 | 52.7 | 1.8e-07 | 8.5e-05 | 5.7e-05 | 1.9e-07 | 7.4e-05 | 14.2 |
| blob:12 | HH | -38 | 1e-7 | c128 | c128 | 0.0001/1e-08/up | 52.9 | 86.8 | 51.6 | 6.3e-08 | 2.8e-05 | 2.8e-05 | 0.0e+00 | 0.0e+00 | 15.2 |
| blob:12 | HH | -38 | 1e-7 | c64 | c128 | 0.0001/1e-08/up | 26.4 | 86.8 | 51.6 | 6.4e-08 | 2.9e-05 | 2.9e-05 | 5.2e-09 | 1.8e-06 | 17.0 |
| blob:12 | HH | -38 | 1e-7 | c64a | c128 | 0.0001/1e-08/up | 27.0 | 86.8 | 51.6 | 6.3e-08 | 2.8e-05 | 2.8e-05 | 2.7e-09 | 7.9e-07 | 17.3 |
| blob:12 | HH | -38 | 1e-7 | c128 | c64 | 0.0001/1e-08/up | 52.9 | 43.4 | 51.6 | 6.5e-08 | 2.8e-05 | 2.8e-05 | 6.2e-09 | 2.2e-06 | 18.2 |
| blob:12 | HH | -38 | 1e-7 | c64a | c64 | 0.0001/1e-08/up | 27.0 | 43.4 | 51.6 | 6.5e-08 | 2.8e-05 | 2.8e-05 | 6.3e-09 | 2.8e-06 | 18.3 |
| blob:12 | HH | -38 | 1e-7 | c64a | c64 | 0.001/1e-07/up | 27.0 | 43.4 | 49.2 | 6.5e-08 | 2.8e-05 | 2.8e-05 | 6.4e-09 | 2.8e-06 | 15.7 |
| blob:12 | HH | -38 | 1e-7 | c64a | c64 | 0.0001/1e-07/mix | 27.0 | 43.4 | 51.6 | 1.4e-07 | 7.9e-05 | 7.9e-05 | 1.2e-07 | 5.7e-05 | 13.8 |
| blob:12 | HH | -38 | 1e-7 | c64a | c64 | 0.0001/1e-07/c64 | 27.0 | 43.4 | 51.6 | 1.4e-07 | 7.9e-05 | 7.9e-05 | 1.2e-07 | 5.7e-05 | 14.7 |
| blob:12 | VV | -40 | 1e-8 | c128 | c128 | 0.0001/1e-08/up | 52.9 | 94.4 | 52.7 | 8.7e-09 | 3.9e-06 | 3.1e-06 | 0.0e+00 | 0.0e+00 | 16.6 |
| blob:12 | VV | -40 | 1e-8 | c64 | c128 | 0.0001/1e-08/up | 26.4 | 94.4 | 52.7 | 2.1e-08 | 1.6e-05 | 1.6e-05 | 2.1e-08 | 1.6e-05 | 15.5 |
| blob:12 | VV | -40 | 1e-8 | c64a | c128 | 0.0001/1e-08/up | 27.0 | 94.4 | 52.7 | 9.6e-09 | 5.5e-06 | 5.5e-06 | 6.9e-09 | 3.7e-06 | 14.5 |
| blob:12 | VV | -40 | 1e-8 | c128 | c64 | 0.0001/1e-08/up | 52.9 | 47.2 | 52.7 | 8.6e-09 | 5.0e-06 | 5.0e-06 | 6.3e-09 | 4.1e-06 | 16.3 |
| blob:12 | VV | -40 | 1e-8 | c64a | c64 | 0.0001/1e-08/up | 27.0 | 47.2 | 52.7 | 1.1e-08 | 6.9e-06 | 6.9e-06 | 1.1e-08 | 6.0e-06 | 16.2 |
| blob:12 | VV | -40 | 1e-8 | c64a | c64 | 0.001/1e-07/up | 27.0 | 47.2 | 50.2 | 1.1e-08 | 6.8e-06 | 6.8e-06 | 1.1e-08 | 6.3e-06 | 15.1 |
| blob:12 | VV | -40 | 1e-8 | c64a | c64 | 0.0001/1e-07/mix | 27.0 | 47.2 | 52.7 | 2.0e-07 | 7.9e-05 | 7.9e-05 | 2.0e-07 | 8.2e-05 | 13.4 |
| blob:12 | VV | -40 | 1e-8 | c64a | c64 | 0.0001/1e-07/c64 | 27.0 | 47.2 | 52.7 | 2.0e-07 | 7.9e-05 | 7.9e-05 | 2.0e-07 | 8.2e-05 | 15.0 |
| blob:12 | HH | -38 | 1e-8 | c128 | c128 | 0.0001/1e-08/up | 52.9 | 92.4 | 51.6 | 5.6e-09 | 2.1e-06 | 2.1e-06 | 0.0e+00 | 0.0e+00 | 14.7 |
| blob:12 | HH | -38 | 1e-8 | c64 | c128 | 0.0001/1e-08/up | 26.4 | 92.4 | 51.6 | 7.5e-09 | 2.3e-06 | 2.3e-06 | 5.2e-09 | 1.8e-06 | 16.5 |
| blob:12 | HH | -38 | 1e-8 | c64a | c128 | 0.0001/1e-08/up | 27.0 | 92.4 | 51.6 | 5.5e-09 | 2.0e-06 | 2.0e-06 | 2.7e-09 | 7.9e-07 | 16.7 |
| blob:12 | HH | -38 | 1e-8 | c128 | c64 | 0.0001/1e-08/up | 52.9 | 46.2 | 51.6 | 7.9e-09 | 4.1e-06 | 4.1e-06 | 5.6e-09 | 2.1e-06 | 16.6 |
| blob:12 | HH | -38 | 1e-8 | c64a | c64 | 0.0001/1e-08/up | 27.0 | 46.2 | 51.6 | 8.4e-09 | 3.7e-06 | 3.7e-06 | 6.4e-09 | 2.1e-06 | 15.3 |
| blob:12 | HH | -38 | 1e-8 | c64a | c64 | 0.001/1e-07/up | 27.0 | 46.2 | 49.3 | 8.4e-09 | 3.6e-06 | 3.6e-06 | 6.5e-09 | 2.1e-06 | 13.6 |
| blob:12 | HH | -38 | 1e-8 | c64a | c64 | 0.0001/1e-07/mix | 27.0 | 46.2 | 51.6 | 2.1e-07 | 5.6e-05 | 5.6e-05 | 2.1e-07 | 5.7e-05 | 13.1 |
| blob:12 | HH | -38 | 1e-8 | c64a | c64 | 0.0001/1e-07/c64 | 27.0 | 46.2 | 51.6 | 2.1e-07 | 5.6e-05 | 5.6e-05 | 2.1e-07 | 5.7e-05 | 13.2 |
