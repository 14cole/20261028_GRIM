# Improvement study: where GHOST's time and RAM go, and what would help

Target: main 5fe7469. Production is unchanged. Every proposed change is a patch file in this folder, applied only to a scratch copy
of main and measured there.

Host: one Linux container, 4 logical CPUs (1 thread per core, Xeon 2.10 GHz), about 15 GiB RAM, desktop CPU budget 3.
No Windows and no 32 GB workstation. Timings are single runs unless stated; treat differences under about 10% as noise.

Method: `prof.py` runs one frequency in-process with a thread-aware stack sampler (20 ms) and GHOST's own stage timers.
All fixtures use fixed meshes, 180 monostatic angles and both polarizations. Field metric: max over angles of |F - F_ref| / max|F_ref|.

## Summary

| # | Finding | Measured effect | Status |
|---|---|---|---|
| 1 | Thin magnetic layer, Compressed: the same column strip is assembled again for every row group | 376 s → 48 s at 3,000 unknowns; over 97 min (unfinished) → 12 min at 12,000 | Patch, 4 lines, validated |
| 2 | Automatic sends thin magnetic layers of 10,000+ unknowns to that Compressed path although Dense is far faster | 122 s Dense against 727 s Compressed (after fix 1) at 12,000 unknowns | Proposal, not patched |
| 3 | Mixed-precision LU gains nothing today because condition probes are fully refined | Mixed 85 s → 73 s at 10,000 unknowns; double is 84 s; peak RAM 4.3 against 5.0 GiB | Patch, validated |
| 4 | Frequency-pool width ignores throughput; the planner's own costs already predict the loss for Dense | 2 workers 238 s against serial 147 s (Dense, 10,000 unknowns, 2 frequencies) | Proposal, not patched |
| 5 | Dense/Compressed switch at 10,000 unknowns is slightly late on this host | Compressed 17% faster at 6,000, 1.7× at 10,000, with 4–6× less RAM | Tuning suggestion, thin evidence |
| 6 | Hierarchical Compressed assembly is mostly Python overhead and uses about 1.4 of 3 CPUs | Native kernel is 20 s of a 46 s assembly at 10,000 unknowns | Direction only |
| 7 | Explicit `auto` factorization assembles operators once per polarization | 21–35% slower than `dense`, identical fields | Patch, 2 lines, low priority |
| 8 | Batching the native far-kernel evaluation | No gain (slower); AVX2 flags give 4% | Negative result, do not pursue |

Shipped default is `factorization: automatic`. Findings 1, 2, 4 and 5 affect default runs. Finding 3 is an opt-in feature.
Finding 7 affects only the explicit `auto` option; the default already pairs the assembly.

## 1. Thin magnetic layer: repeated strip assembly (patch `thin-strip-reuse.patch`)

`compressed/operator.py assemble_tiles` calls `oracle.prepare_columns(groups[j])` once per tile. Tiles are visited column group by
column group, and `NativeOracle.prepare_columns` discards its cached strip and rebuilds it each time. `probe_columns.py` counts:

| Panels (unknowns) | prepare_columns calls | Distinct column sets | Strip columns built / needed | Wall, main | Wall, patched |
|---|---|---|---|---|---|
| 1,000 (2,002) | 48 | 4 | 24,024 / 2,002 (12×) | 63 s | 30 s |
| 1,500 (3,002) | 544 | 16 | 102,062 / 3,002 (34×) | 376 s | 48 s |
| 6,000 (12,002), default settings | — | — | — | over 97 min, unfinished | 727 s |

The patch returns early when the requested columns equal the cached ones. Fields at 1,500 panels agree with main to 1.2e-15
(TE 6e-16, TM 1.2e-15) and with the earlier sweep reference to 3.3e-15. After the patch 58 strips are still built for 16 column
sets, so some repetition remains (pilot and sampling passes); I did not chase it.

Still slow after the patch: the strips are built at about 1.1 µs per node pair on one thread, and TE and TM each build the same
polarization-independent S, K and W strips. Sharing them between polarizations and threading the strip build are the next steps.

## 2. Automatic backend choice for thin magnetic layers

At 12,002 unknowns the `memory_and_size_v1` policy selects Compressed ("dense preference is below 10000 unknowns") although both
candidates are admitted and the planner's cost model rates Dense slightly cheaper (24.9 against 25.1). Measured:

| Backend | Wall | Peak RAM | Fields vs Dense |
|---|---|---|---|
| Dense (forced) | 122 s | 4.8 GiB | reference |
| Compressed, main | over 97 min | — | — |
| Compressed, with patch 1 | 727 s | 2.8 GiB | 1.2e-13 |

The size rule was evidently tuned for bodies whose Compressed candidate is the hierarchical one (the candidate record carries
`hmatrix: true`). The thin-layer candidate is the tile path and carries no such flag. Proposal: apply the size preference only when the
Compressed candidate is hierarchical; otherwise rank admitted candidates by cost. Also note the tile-path cost is underestimated by
a large factor (predicted parity; measured 6× after patch 1). Not patched: it changes backend selection and needs your regression set.

## 3. Mixed precision: relaxed condition probes (patch `mixed-condition-probe.patch`)

Dense, conductor, 10,000 unknowns, one frequency, stage seconds:

| | Wall | Peak RAM | Factorization | Condition estimation | Fields vs double |
|---|---|---|---|---|---|
| double | 84.3 s | 4.98 GiB | 33.4 | 4.1 | reference |
| mixed, main | 85.0 s | 4.33 GiB | 18.3 | 20.6 | 5.8e-14 |
| mixed, patched | 72.7 s | 4.33 GiB | 17.4 | 9.5 | 5.8e-14 |

Single-precision LU halves the factor time, but every condition-number probe is refined to 2e-12. The hierarchical path already
relaxes its probes for this reason; the patch does the same for mixed (probe tolerance 1e-6, repeated fully refined when
estimate × 1e-6 exceeds the existing 1e-2 allowance). The condition estimate moved by 3e-6 relative.
Net: mixed becomes 14% faster than double with 13% less peak RAM, instead of no faster. One geometry, one size.

## 4. Frequency-pool width ignores throughput

`compute_parallel` takes the widest pool that memory funds. From the admission review (Dense, 10,000 unknowns, 2 frequencies,
desktop budget 3): two workers with one CPU each took 238 s; serial with three threads took 147 s. One CPU sits idle (3 // 2 = 1).
The planner's own records already say so: cost 314 per frequency at 1 CPU against 105 at 3 CPUs, i.e. predicted 314 against 210.

Proposal: after funding a width, compare the predicted makespan with the sequential one and with narrower widths, and hand leftover
CPUs to workers instead of dropping them. Caveat that blocks a naive patch: the cost model assumes near-linear thread scaling. That
holds for Dense LU but not for the Compressed paths, which are Python-bound (finding 6); there concurrency won clearly
(thin layer, 4 CPUs: 844–861 s with two workers against 1,245–1,334 s serial). The rule needs a per-backend thread-scaling factor.
Not patched.

## 5. Dense/Compressed switch for conductors

Conductor pentagon, 2 GHz, one frequency, 3 CPUs:

| Unknowns | Dense wall / peak | Compressed (hierarchical) wall / peak | Compressed vs Dense fields | Automatic picks |
|---|---|---|---|---|
| 3,000 | 8.1 s / 0.61 GiB | 11.2 s / 0.31 GiB | 1.8e-13 | Dense |
| 6,000 | 28.9 s / 1.93 GiB | 24.8 s / 0.51 GiB | 9.7e-13 | Dense |
| 10,000 | 85.3 s / 4.98 GiB | 50.6 s / 0.80 GiB | 2.1e-12 | Compressed (59.7 s through the sweep entry point) |
| 20,000 (4 GHz) | not run | 135 s / 1.58 GiB | — | Compressed (141 s) |

The 10,000 limit is close. On this host the break-even is near 5,000, so a problem just under 10,000 unknowns runs about 1.7×
slower and uses 6× more RAM than it could. The planner's cost model points the same way but overstates it (predicted Dense/Compressed
ratios 1.6, 2.8, 4.1; measured 0.72, 1.17, 1.69). Dense LU scales better with cores, so the break-even will be higher on larger
machines. One geometry and one host: a suggestion to make the limit core-aware, not a number to adopt.

## 6. Hierarchical Compressed assembly

At 20,000 unknowns, H-matrix assembly is 108 s of 152 s. At 10,000 unknowns on one CPU (`probe_queries.py`): 1,140 assembler calls,
36 s inside the assembler, of which 20 s is the native kernel; the rest of the 46 s assembly is Python (tile set-up, routing, cross
approximation). With 3 CPUs the solve used 70 CPU-seconds in 51 s of wall time: the threads mostly wait on the interpreter lock.
Direction: a native entry point for row/column queries, or process-level parallelism for the build. Not prototyped.

## 7. Explicit `auto` option (patch `auto-paired-assembly.patch`)

`plan_paired_assembly` and `reusable_dense_bytes` require `factor_mode() == 'dense'`, so `auto` assembles the operators twice.
Wall, `auto` main → patched (forced `dense`): 10.9 → 7.7 (8.1) s at 3,000; 34.9 → 27.2 (28.9) s at 6,000; 103 → 82 (85) s at
10,000. Patched fields are bit-identical to forced Dense; peak RAM rises to the Dense figure (the pair is admitted by the same plan).
A run forced onto the disk plan (1.2 GiB budget) is unchanged. I did not test `auto` when it picks a hierarchical factor.

## 8. Native far kernel (negative)

`native/far_batched.c` evaluates the kernel table for all source points of a pair together. Outputs are bit-identical to the
shipped library on a captured real call (216 × 216 tile, q = 5, table degree 12), but it is slower: 34 ms stock against 39–62 ms.
Building the stock source with `-mavx2` gives 33 ms. The kernel is not latency-bound; do not pursue this.

## Dense time budget, for reference

Conductor, 10,000 unknowns, 3 CPUs, 84 s: operator assembly 29 s (far integration 43 thread-seconds, far scatter 17), two LU
factorizations 33 s, right-hand-side compression 8 s, solves 7 s, condition estimation 4 s. LU runs at roughly the BLAS rate for
this CPU, so the remaining Dense levers are mixed precision (finding 3) and choosing Compressed sooner (finding 5).

## What I did not do

- No Windows, no 32 GB host, no machine with more than 4 CPUs. Findings 4 and 5 depend on core count.
- One conductor shape and one thin-layer shape; no dielectric or mixed bodies; no certified (refined-mesh) runs.
- Patches were checked on the fixtures above only. GHOST's test suite was not run against them.
- Findings 2, 4 and 6 are proposals without code.

## Reproduce

```
cd audits/claude-2026-12-02/improvement-study
python geos.py thin 1500 results/thin1500.geo ; python geos.py dense 10000 results/dense10000.geo
python probe_columns.py <tree> results/thin1500.geo 9                      # finding 1 (main, then main + thin-strip-reuse.patch)
python prof.py --root <tree> --geo results/thin1500.geo --freq 9 --factorization compressed --out results/p
python prof.py --noprofile --precision mixed --root <tree> --geo results/dense10000.geo --freq 2.0 --out results/m   # finding 3
python prof.py --noprofile --root <tree> --geo results/dense6000.geo --freq 2.0 --factorization dense|compressed|auto --out results/x
FZ=automatic python probe_choice.py <tree> 9.0 results/thin6000.geo        # findings 2 and 5
python probe_queries.py <tree> results/dense10000.geo 2.0                  # finding 6
python native/bench.py native/call_b1.npz native/far_stock.so native/far_batched.so   # finding 8 (build with the flags in build.py)
```
