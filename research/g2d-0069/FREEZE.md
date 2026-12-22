# G2D-0069 · Opus · Frozen plan

Written after the diagnosis and before prototype timing. Two smoke runs came first and are not evidence: small `foil` and small `strips`,
where scaling took 0.57 and 0.90 of the original time with identical results. No constant was tuned; the prototype has none.

## Diagnosis so far

At 4 GHz on the airfoil about 70% of `condition_estimation` is not the estimator. It is `equilibrate` and `balanced_scaling`, which each
rebuild every retained block to take row and column reductions. The candidate rebuilds the same number of far entries as main but from ranks
that double the arithmetic (27 to 56 Gflop per pass). Solve and refinement counts are equal.

## Prototype

Both reductions come from one pass. `balanced_scaling` needs only row scales inside the pass; the column scale divides out afterwards.
Row sums that `equilibrate` discards are not formed. Products, chunks and reduction order are unchanged. `prototype/build69.py` makes one
overlay on pinned main (`stockx`) and one on the built 0068 candidate (`sharedx`); hashes are in `prototype/HASHES`.
Untouched: estimator, probes, refinement, limits, the post-assembly norm pass, assembly, near and far code, dense and tile paths.

## Runs

| Set | Cases | Method |
|---|---|---|
| Diagnosis | airfoil 4, 6, 8, 10 GHz, both engines | Traced, both engines side by side |
| End to end | airfoil 4, 6, 8 GHz, both engines with and without the overlay | Automatic, 1 thread, three alternating fresh pairs, one pinned core per engine, two at a time |
| Isolated replay | airfoil 4, 6, 8, 10; the 16 panel shapes; `stack`, `ecc` (multilayer), `skew400`, `extreme`, `pecnear` (contrast), `mantle`, `duet`, larger `strips` and `insert` | Original and merged scaling alternated five times on the live operator, forced compressed except the airfoil |
| Threads | airfoil 4 GHz, 4 threads | Replay |
| Against dense | tractable panel shapes | Condition estimate, compressed and dense LU |
| Edges | `scripts/edge.py`: gate limit one float above, at and below the estimate, cancellation inside the pass, tampering, repeats, 4 threads | foil, strips, ecc |
| Regression | existing 2D modules, both overlays | |

## Decision rule

1. Scaling vectors, condition estimates and field digests identical to the engine without the overlay in every run. One difference is a fail.
2. Airfoil condition stage at least 20% faster by median on both engines.
3. No shape's isolated scaling median more than 5% slower.
4. Peak memory at most 1% higher by median, no case above 3%.
5. Whole-solve median on the airfoil not slower. If it is under 2% faster, the saving is called small and the recommendation is the diagnosis only.
6. All edge checks and regression modules pass.

Fields identical to 0068 inherit its accuracy results, hits and misses alike. No new accuracy claim is made for them.
