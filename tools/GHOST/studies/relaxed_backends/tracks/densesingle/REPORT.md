# Track `densesingle`: block low-rank and single-precision dense factorizations

Written from the structured result of the track. Settings are named as in `plug.py` (final version, v7).

Two direct solvers were prototyped as harness plugins; the repository was not edited.

1. Tile BLR block-LDU: assembled tile by tile, left-looking, mixed c64/c128. Truncation is weighted by local estimates of the solution and of the receive functional. Far tiles come from skeletons checked on held-out rows.
2. One c64 matrix (8N² bytes per polarization), assembled in place and overwritten by its LU.

Target: 1e-4 dB over all 361 angles, VV and HH.

Refined BLR (factor eps 1e-6, kept operator 1e-8 with c128 diagonal, GMRES to 1e-8) met it on sheet40, trap, blob3, airfoil:1, slabs4, kite:8, foil:2, blob:12, airfoil:3 (9.4e-5 dB, little margin) and airfoil:5. airfoil:10 (28,466 unknowns) first failed at 4.4 dB. With corrected weights it reached 1.0008e-4 dB over all angles, a hair over, and 1.9e-5 within 40 dB of peak. Peak RSS was 25-48% below production compressed, e.g. airfoil:3 492 vs 930 MiB, blob:12 723 vs 1157, airfoil:5 835 vs 1597.

Direct BLR (eps 3e-9, nothing kept) saved 29-63% and met the target on six of the seven coated, sheet and trapezoid cases. airfoil:5 missed (1.9e-4) until the weights were corrected (6.7e-5, 610 MiB). It failed on pure dielectrics: blob3 4.6e-4, kite:8 9.8e-2, blob:12 3.2 dB.

Unrefined c64 LU passed only on sheet40. Its error follows pivot growth and case, not N alone. With residuals from c128 tiles on disk it reached 5e-7 dB or better, at 1444 MiB on airfoil:3 against 3788 for dense and 930 for compressed.

Time was not cut. In a same-period locked comparison (4 threads, host still loaded), refined BLR took 336 s / 106 CPU s against 204 / 80 for production on airfoil:3, and 125 / 63 against 166 / 62 on kite:8. Other wall times are not comparable because load and thread counts differed.

## Recommended settings

Robust mode for all formulations: tile BLR with leaf=256, goal-weighted truncation eps=1e-6, kept compressed operator at 1e-8 with c128 diagonal tiles, GMRES to 1e-8 (at most 8 iterations; the logged runs took 2-3), skel=.5, RHS batch 64, goal_span=4 (weights from isolated 4-tile clusters).
Command: /tmp/scratch/tracks/densesingle/q7.sh TAG 1e-6 "CASE" --param goal_span=4 --param keep=1e-8 --param steps=7 --param rtol=1e-8 --param skel=.5 --batch 64

Lowest-memory mode, only when the measured diagonal-tile growth stays small (1.0-1.1 on the sheet and coated cases, about 1e2 on trap): the same without keep/steps/rtol, at eps=3e-9. Observed growth was 1e5 or more on every case where this mode failed. The growth is known only after factoring, so a safe implementation must keep the operator or refactor.

Caveats: eps=3e-9 was chosen after seeing errors on these same cases, so it has no independent validation. goal_span=4 was run only on airfoil:3 and airfoil:5 (direct) and airfoil:10 (refined); the other results use goal_span=1.

c64 dense LU: use only with refinement from c128 tiles (mode=c64 scale=equil spool=2 steps=4 rtol=1e-8). It used more memory than BLR on every case where both were run.

## Claims

* Refined tile BLR (eps 1e-6 factor, 1e-8 kept operator, GMRES to 1e-8) meets 1e-4 dB over all angles and both polarizations on 10 cases from 1571 to 14346 unknowns. Worst max |delta dB| over VV and HH: sheet40 5.4e-6, trap 2.0e-5, blob3 1.5e-6, airfoil:1 1.0e-5, slabs4 4.3e-5, kite:8 3.2e-7, foil:2 3.0e-5, blob:12 3.3e-6, airfoil:3 9.4e-5 (2.6e-5 within 40 dB), airfoil:5 6.4e-5 (1.9e-5 within 40 dB). Largest peak-normalized complex error 1.3e-6 (slabs4).
* Refined BLR peak RSS vs production compressed (MiB): sheet40 170/228, trap 191/316, blob3 219/323, airfoil:1 239/374, slabs4 437/785, kite:8 442/690, foil:2 375/639, blob:12 723/1157, airfoil:3 492/930, airfoil:5 835/1597, airfoil:10 1886/3148. Mine used RHS batch 64 and mostly 2 threads; production used batch 256 and 4 threads.
* Direct BLR at eps 3e-9 without a kept operator or refinement meets 1e-4 dB on sheet40 (8.7e-7), trap (5.7e-6), airfoil:1 (8.2e-6), slabs4 (2.6e-5), foil:2 (2.3e-5) and airfoil:3 (4.2e-5), with peaks of 162, 161, 211, 344, 281 and 394 MiB. airfoil:5 misses over all angles (1.9e-4; deepest null -61 dB) and meets within 40 dB (1.5e-5).
* Estimating the truncation weights from isolated 4-tile clusters instead of single tiles lowers the direct airfoil:3 error from 4.2e-5 to 5.6e-6 dB (406 MiB) and airfoil:5 from 1.9e-4 to 6.7e-5 dB (610 MiB). It takes refined airfoil:10 from 4.4 dB to 1.0008e-4 dB over all angles (marginally missed) and 1.9e-5 within 40 dB, at 1886 MiB.
* Unrefined c64 LU of a tile-assembled c64 matrix, worst max |delta dB| over VV and HH: sheet40 7.2e-5 (met), airfoil:1 2.4e-3, trap 2.2e-2, blob3 5.5e-1, slabs4 5.2e-3, kite:8 2.1e-1, airfoil:3 4.6e-3. Error does not follow N or condition number alone: with estimated condition about 1e3 but element growth 86, c64 LU of the production trap matrix gives 0.36 dB, while airfoil:1 with condition about 5.8e5 and growth 2.3 gives 1.0e-3 dB.
* c64 LU in RAM with residuals from c128 tiles on disk reaches 9.1e-8 dB on airfoil:3 (1444 MiB peak vs 3788 dense), 1.8e-7 on slabs4 (649 vs 1092), 4.4e-8 on airfoil:1 (328 vs 598) and 3.4e-10 on sheet40 (201 vs 231) with one correction. With up to 5 GMRES iterations it reaches 2.3e-8 on blob3, 4.9e-8 on kite:8 (668 vs 1653) and 5.3e-7 on blob:12 (1250 vs 3377).
* Block elimination without pivoting between tiles is unstable for the pure dielectric cases even without compression. Exact c128 tile LU of kite:4 (2868 unknowns) grows entries to about 2e5 and gives backward error 3e-7. Six elimination orders gave backward errors from 3.8e-9 to 2.2e-3. In compressed runs diagonal-tile growth was 1.0-1.1 on the sheet and coated cases, 1e2 on trap, and 1e5 to 2e8 on blob3, blob:12 and kite:8.
* Same-period locked runs with 4 threads (host still loaded by unlocked jobs). airfoil:3: production compressed 204 s / 80 CPU s / 976 MiB, refined BLR 336 / 106 / 500, direct BLR eps 1e-8 219 / 87 / 411. kite:8: production 166 / 62 / 701, refined BLR 125 / 63 / 443.
* Retained bytes and ranks on airfoil:3 (both polarizations): direct BLR 158 MB, refined BLR 232 MB, production operator plus inverse 528 MB. The direct factor uses 6.4-6.7% of 16N² per polarization, mean tile rank 5, maximum 30. About 37% of the coefficients were evaluated.

## Negative results

* Time is not improved overall. Refined BLR used more CPU than production compressed in the locked airfoil:3 comparison (106 vs 80 s) and about the same on kite:8 (63 vs 62 s). airfoil:10 used 929 CPU s against 391 for production. Assembly and small-tile Python overhead dominate.
* Direct BLR fails on pure dielectrics at every eps tried, because of element growth: blob3 4.6e-4 dB, kite:8 9.8e-2 dB, blob:12 3.2 dB at eps 3e-9. On kite:4, going from eps 1e-7 to 1e-9 or to all-c128 storage did not remove the floor. My guess that partial-contour sub-problems are nearly singular at higher frequency is untested.
* Pure c64 tile LU failed offline on trap (relative solution error 0.15-0.18 at every eps). Adaptive mixed precision was needed.
* Unrefined c64 dense LU misses 1e-4 dB on six of the seven cases tried.
* One refinement step is not always enough for c64 LU: blob3 1.3e-3, kite:8 6.3e-4 and blob:12 6.0e-3 dB after one correction, even with c128 residuals.
* A c64 copy of the matrix is not always a sufficient refinement operator. slabs4 stayed at 1.2e-3 dB although its residual was 8.5e-10. Storing only the diagonal tiles of the kept operator in c64 gave the same failure (1.1e-3 dB); c128 diagonal tiles fixed it (4.3e-5 dB).
* A small residual does not certify the field. Refined airfoil:10 with single-tile weights reported residual 8.9e-9 but was wrong by 4.4 dB. Two of its 128 tiles were seen as almost unexcited, so their weights were too small by up to about 1e3 (rows) and 1e6 (columns), and the kept operator was truncated with those same weights.
* airfoil:10 still misses the all-angle target by a hair after the fix (1.0008e-4 dB). Its reference is the production compressed solve, not a dense one.
* Uniform (unweighted) truncation needed eps 1e-10 on airfoil:1 to meet the target; goal weighting met it at 1e-7 in the first tests.
* Skeleton assembly with too few samples silently damaged several intermediate runs (tags dr, gm, gn, k7). Those numbers are kept in results.txt but should not be used; later versions retry on held-out rows.
* Factoring the two polarizations one after the other in c64 dense mode saved little on airfoil:1 (352 vs 381 MiB) and was not tried on larger cases.
* The host was overloaded (load about 8-50) throughout, so unlocked wall times are meaningless and CPU seconds are probably inflated. Thread counts and RHS batch also differ from the production baselines.
* The plugins bypass the production 1e-12 backward-error gate; the direct mode has no residual check at all.
* blob:34 was not attempted.
* One kernel out-of-memory kill (pid 15611, 3.6 GB) happened on the host while my jobs ran. Its size matches none of my runs, but I did not identify its owner.
* REPORT.md was requested but not written, because my agent setup forbids report .md files. results.txt, results.json, tags.json and cmds.txt replace it.
