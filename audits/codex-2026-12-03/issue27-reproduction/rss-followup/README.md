# Where retained allocator pages can affect another memory decision

Tested production tree `2540a9eaf023eae65d836095adf3f17640255e56`. Its parent `36cbcfe7c8429722e7329578eae655de9ba6d451` has the same Dense spool, partner reload and preconditioner checks. The implementation under review added a heap release only in `compressed.runtime.admit_tile_fallback` before that function prices a hierarchical-to-tile fallback. All experiments here ran in separate Python processes with one CPU on Linux x86-64 and glibc. The experimental control calls the existing release function at an additional boundary. It preserves the same scheduler budget, RSS measurements, forecast, numerical rules and ordinary allocation checks.

## Compressed paired polarization

The normal path reaches a second, distinct allocation check. When TE and TM share tile assembly, `compressed.runtime.native` or `_regional` saves TM's finalized tiles on disk. The next polarization calls `SpooledOperator.load` directly on the pending partner. That call does not pass through `admit_tile_fallback`. Once at the start and again before every tile, the loader asks `execution.memory_budget.admit_reload` to admit the remaining payload. For a single-owner process, `MemoryBudget.require_reload` includes observed RSS growth above its entry baseline. With workers, a refusal bound by conservative worker RSS can also trigger a new unique-residency check. The sampler's projected tile sizes play no part in this reload.

**Shipped geometry.** The unchanged lossy dielectric square `type3_bulk_dielectric.geo` at 1 GHz gave 56 P1 panels and 112 unknowns. Both native-kernel polarizations completed at 180 monostatic angles, with maximum reported residual 2.69e-15. A weak-reference observer confirmed that TE's StreamedOperator was gone and only the spooled partner remained when the normal TM reload started. The 200,704-byte spool loaded once. This inexpensive complete-job control establishes reachability. It completed under the ordinary grant and did not encounter a memory failure.

**Controlled storage experiment.** To make the retained-heap effect measurable in seconds, the coefficient provider returns deterministic dense synthetic tiles. GHOST's actual `build_pair`, two storage classes, file checksums, process-RSS measurement and memory ledger were used. The operators had 4,096 unknowns, 4,096 tiles of 64×64, and the TM file contained exactly 256 MiB. The ledger had an explicitly supplied 128-MiB process-overhead estimate. The TE operator occupied 256.50 MiB before release. In every run a weak reference proved that TE had died, and `gc.collect()` ran before measurement.

| Grant | Additional heap release before first TM load | RSS at the first gate | Outcome |
|---|---|---:|---|
| 460 MiB | No | 234.32 MiB | Loaded and verified all 256 MiB |
| 412 MiB | No | 234.30 MiB | Refused the 272-MiB incremental request with 231.60 MiB available |
| 412 MiB | Yes, once | 62.18 MiB | Loaded and verified all 256 MiB under the same cap |

The 272 MiB includes 16 MiB for workspace. The smaller grant exceeds the 128-MiB modeled overhead, stored metadata, 256-MiB file and workspace. The controlled test uses tile width 64 and a partly specified ledger, ends after the reload, and does not factor or solve this synthetic system. It demonstrates a false *reload* refusal in the production checker. It does not measure a failure rate or establish a lost complete solve under the normal scheduler.

A follow-up with a larger paired user geometry and an ordinary scheduler grant is justified. If that job reproduces, evaluate one optional release on pressure before the first TM read and repeat every normal admission check. `retained_storage.RetainedOperatorSpool.restore` shares the check for disk-backed polynomial operators; the caller switches to independent assembly on a file or checksum OSError, while a MemoryError propagates out of that local handler. We did not run that branch here.

## Dense spool and the two Compressed inverse decisions

In `linalg.dense.DenseFactor._factor_double`, `execution.dense_memory.admit_spool` reads process RSS while the current coefficient matrix is necessarily live. It runs before LU overwrites the matrix. If there is insufficient headroom, a disk plan first reduces its angle batch when possible; it rejects when even one angle cannot fit. An Automatic retry after a failed backend leaves the exception handler and runs garbage collection; glibc can still retain pages after that collection.

The controlled Dense test used a real 768×768, 9-MiB owned Fortran matrix, a disk forecast, 180 right-hand sides and a 270-MiB scheduler grant. It supplied the forecast inputs directly and manually built and freed a pool of 2,048 small NumPy blocks. Thirty-two live anchor blocks (3.20 MiB) survived. After garbage collection, untrimmed RSS was 262.52 MiB and the real spool gate refused. A fresh-process control freed the same blocks and returned free heap pages. RSS was 66.27 MiB, the complete 180-angle batch was admitted, and the planned workspace was 97.30 MiB. No disk LU or physical geometry ran in this check. This makes Dense a diagnostic lead if a normal job reports this specific refusal. It does not justify trimming at every Dense factorization.

Two Compressed sites read the same RSS without an immediately preceding release of the working matrix.

- `compressed.factor.CompressedFactor._upgrade_preconditioner` runs during stalled refinement, retaining the current operator and working inverse while checking headroom to build a replacement. Denial keeps the old inverse and refinement/correction routes. Backward-error and field checks stay in force.
- `compressed.preconditioner_hints.try_build` runs before building a new inverse if a prior validated solve in the same single-frequency request left a scalar size hint. Denial selects the ordinary fresh-build policy. The hint does not hold a prior matrix. A failed hint solve is discarded and can be rebuilt.

Neither is evidence of a mandatory allocator change or loss of an otherwise successful job. The Compressed phase model caps an assumed operator or operator-plus-inverse payload by its retained-storage limit when pricing total peak. It separately accounts for workspace and actual residency. That is a resource forecast; the builder, factor and spool enforce the actual acquired bytes.

## Reproduce

From a clone containing the reviewed commit, with the standard Linux GHOST native libraries and Python dependencies available, set `study` to this evidence directory. Run from the clone root. Use separate invocations so each condition starts in a fresh interpreter. Output goes into a new directory under `/tmp`.

```sh
study="$PWD/audits/codex-2026-12-03/issue27-reproduction/rss-followup"
base=$(mktemp -d)
git archive 2540a9eaf023eae65d836095adf3f17640255e56 tools/GHOST | tar -x -C "$base"
out=$(mktemp -d)
export PYTHONPATH="$base/tools/GHOST" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python "$study/check_shipped_body.py" "$out/natural.json"
python "$study/gate_probe.py" reload 460 "$out/reload-stock.json"
python "$study/gate_probe.py" reload 412 "$out/reload-main412.json"
python "$study/gate_probe.py" reload 412 "$out/reload-control412.json" --trim
python "$study/gate_probe.py" dense 270 "$out/dense-before.json"
python "$study/gate_probe.py" dense 270 "$out/dense-after.json" --trim
```

The recorded invocations also used `taskset -c 4` on this host. Heap retention, timing, RSS and available host memory depend on the allocator and machine. The checked-in JSON preserves each gate's actual outcome. Windows and a physical 32-GB desktop were not tested in this follow-up.
