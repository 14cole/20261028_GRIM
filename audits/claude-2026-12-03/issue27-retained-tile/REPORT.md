# Issue #27: why Compressed frequency workers hit the retained-tile cap, and a fix

Baseline: main 36cbcfe. Production is unchanged; the fix is a patch file, measured on scratch copies of main.
Plan and criteria (`PLAN.md`) were committed (d1c35d3) before I opened `observed.json`, `two-frequency-9gib.json` or
`RELEASE_REVIEW.md`. I had read issue #27, the witness `README.md` and `witness.py`.

Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows, no macOS, no 32 GB host. Single runs unless
stated. GiB = MiB / 1024.

## Decision

**Integrate `trim-before-admission.patch`** (29 added lines, two files). On Linux it removes the failure on the ring and on my
held-out film, with bit-identical fields and no change to the control. **One measurement is missing and is Codex's to make:**
the same witness on Windows, where the patch is a no-op (see "Not tested").

`decline-before-assembly.patch` is optional. Alone it does not meet my criterion (it saves 8% of the sweep). It is a cheap guard
for platforms where the trim does nothing, and it replaces a misleading per-tile message with the real shortfall.

## Cause

The worker is viable at its booking. It is refused because memory it has already freed is still counted against it.

Trace of the 3.0 GHz ring worker (2 CPUs, booking 3.443264 GiB = 3,697,176,960 bytes; `results/ring_w30*.json`):

| Time | Event | Tile allowance | Detail |
|---|---|---|---|
| 0–30 s | VV admission | 2,998,478,208 | booking minus largest non-storage phase workspace (698,698,752) |
| 131 s | VV operator complete | | 1,721,257,984 bytes = 16 x 10,368^2: the tiles do not compress at all (every sampled ratio is 1.0) |
| 149 s | all 180 VV angles solved; VV operator released | | |
| 173 s | HH admission (`admit_tile_fallback`) | | process RSS 1,999,556,608; live operators 0; heap in use 56 MB; **heap free 1,827,651,520** |
| 175 s | HH plan repriced with `live_residency_bytes` = RSS | **1,221,592,448** | 1,776,885,760 bytes of "unexplained live residency" added to every non-storage phase |
| 175 s | same plan | | forecast HH operator 1,718,130,736 > allowance, yet `peak_bytes` equals the booking exactly, so admission passes |
| 246 s | `store_tile` refuses tile (114, 90) after 11,634 of 16,384 tiles | | |

1. A tile operator is 16,384 arrays of 105 kB. glibc serves those from the heap (below its mmap threshold) and keeps them
   after `free`. After VV the process holds 1.83 GB of free heap, which RSS still counts.
2. `admit_tile_fallback` passes RSS as `live_residency_bytes`; `planned_forecast` adds the excess over the planned process
   overhead to every non-storage phase; `planned_storage_bytes` subtracts that from the booking. The allowance drops from
   3.00 to 1.22 GB.
3. `forecast()` prices the assembly phase as `min(storage_limit, operator)`, so an allowance smaller than the operator can
   never fail the admission check. The shortfall first shows at `store_tile`, 71 s later.

This also answers the two open observations in the issue:
- The allowance differs between replays (1,221,592,448 / 1,221,842,304 / 1,220,228,480 here; 1,251,235,200 / 1,254,602,112
  in Codex's) because it is computed from live RSS.
- The 3.06 GHz worker fails the same way: tile (117, 90), 1,221,933,808 required, 1,221,842,304 allowed, after 247 s
  (`results/ring_w306.json`).

`heap_demo.py` shows the mechanism without GHOST in two seconds: 1,675 MiB RSS with the tiles, 1,673 MiB after releasing them,
32 MiB after `malloc_trim(0)`.

## What is knowable, and when

| When | Knowable |
|---|---|
| Before launch | Each polarization's operator: the sample gives 1,721,257,984 (VV, exact) and 1,718,130,736 (HH; final 1,719,682,048, 0.09% off). The booking funds one operator plus workspace, which is what the worker needs: polarizations run one after the other. The planner's booking is right. |
| At HH admission, 173 s | Everything decisive: no live operator, 1.83 GB free heap, forecast operator 1.72 GB against allowance 1.22 GB. Refusal is certain from here. |
| Only during assembly | The exact payload when tiles do compress. Not the case for these films. |

So the final storage requirement is not unknown: it is one uncompressed operator, 1.72 GB, inside a 3.00 GB allowance.

## Candidates

A. Fund a larger worker: not needed and wrong. The booking is sufficient; a booking that also covered the stale heap
   (about 5.4 GiB) would unfund the pool and force the 525 s sequential path.
B. `decline-before-assembly.patch`: in `admit_tile_fallback`, raise before assembly when the low side of the sample
   (2 x expected - allowance) exceeds the tile allowance.
C. `trim-before-admission.patch`: `release_free_heap()` (garbage collection, then glibc `malloc_trim(0)`; no-op where that call
   does not exist) at the start of `admit_tile_fallback`. Measured: 46 ms, RSS 2.00 GB -> 0.18 GB, allowance 2,986,718,592.

Neither patch touches the `store_tile` cap, the ledger checks, the booking or the quality gate.

## Results

4 CPUs, both polarizations, 180 monostatic angles, fixed P1 meshes, explicit Compressed, through `run_fresh`. Wall time includes
failed attempts and parent retries. Reference fields: sequential Dense on the same mesh. Full table: `results/score.txt`.

Ring (Codex fixture, 10,368 unknowns, 3.0 and 3.06 GHz, 9 GiB):

| Run | Wall | First field | Peak tree RSS | Published by | Lost in refused workers | Worst TE / TM vs Dense |
|---|---|---|---|---|---|---|
| main, pool of 2 | 789 s | 517 s | 4.32 GiB | parent, parent | 242 s x 2 workers | 3.6e-15 / 1.3e-14 |
| decline only (B) | 727 s | 458 s | 4.31 GiB | parent, parent | 177 s x 2 workers | same |
| trim only (C) | 312 s | 312 s | 4.33 GiB | worker, worker | none | same |
| both | 290 s | 288 s | 4.28 GiB | worker, worker | none | same |
| main, sequential Compressed | 525 s | 261 s | 2.13 GiB | (serial) | none | same |
| main, sequential Automatic (Dense) | 105 s | 53 s | 3.72 GiB | (serial) | | reference |

Held-out spiral film (mine, chosen in the plan; 10,202 unknowns, 9.0 and 9.18 GHz, 9 GiB):

| Run | Wall | First field | Peak tree RSS | Published by | Worst TE / TM vs Dense |
|---|---|---|---|---|---|
| main, pool of 2 | 749 s | 492 s | 4.25 GiB | parent, parent (workers refused at 231 s) | 1.9e-14 / 1.5e-13 |
| both patches | 286 s | 284 s | 4.25 GiB | worker, worker | same |
| main, sequential Compressed | 538 s | 277 s | 2.12 GiB | (serial) | same |
| main, sequential Automatic (Dense) | 106 s | 52 s | 3.62 GiB | (serial) | reference |

The held-out film fails on main exactly as the ring does, so the defect is general for magnetic films of this size, not a
property of the ring.

Control (S-shaped film, 3,002 unknowns, 9 and 9.5 GHz, 3 GiB, two workers requested; workers already finish on main):

| Run | Wall | Peak tree RSS | Published by | Fields vs main pool |
|---|---|---|---|---|
| main (two runs) | 39.7 s, 40.3 s | 0.75–0.77 GiB | worker, worker | reference |
| trim only | 38.7 s | 0.77 GiB | worker, worker | bit-identical |
| both | 39.6 s | 0.79 GiB | worker, worker | bit-identical |

Fields of every patched run are bit-identical to main's sequential Compressed run on the same fixture. All runs passed the
quality gate. 62 tests in 14 non-GUI test modules pass on the tree with both patches.

Against the plan's criteria, patch C: time lost in non-publishing attempts 100% lower (criterion 80%); sweep 0.59x and 0.53x the
sequential Compressed time (criterion 1.10x); peak 4.3 of 9 GiB; checks untouched; fields within 1.5e-13 of Dense (criterion
1e-9); control still pools, within 3%, bit-identical. Patch B alone fails the first criterion (27% lower).

## Cross-check against Codex's results

- Same booking (3.443264365 GiB), same failure point (HH `store_tile` after VV completes), same mechanism of differing
  allowances. Agreement.
- Times differ: my workers are refused after 246 s and the sweep takes 789 s; Codex records 330–373 s and 1,002 s. Different
  host. My isolated replays ran two at a time, as in the real pool.
- Codex's README says the measurements "do not establish the cause of the difference in their internal allowances". The cause
  is the live-RSS term above.
- Dense is still far faster on these films (105 s against 290 s for the fixed Compressed pool), consistent with PR 26.

## Side findings (not patched)

1. The sweep's execution record does not show that workers were refused: `ring_main` reports `units_lost_to_worker_failure: 0`
   and has no memory-deferral count or message. That is why the 3.06 GHz reason was never captured. Suggest a
   `units_deferred_for_memory` count and the exception text, as scratch deferrals already have.
2. `sample_operator` runs twice per polarization in a worker (once for the estimate, once in `admit_tile_fallback`), 13–14 s
   each: about 55 s of a 312 s worker.
3. The assembly phase forecast clamps the operator to the allowance (`min(storage_limit, operator)`), which hides any
   shortfall from every admission check, not only this one. Patch B covers the tile-fallback case only.

## Not tested

- **Windows and macOS.** `malloc_trim` is glibc-only; elsewhere the patch does nothing. I do not know whether the Windows heap
  returns 105 kB blocks, so I do not know whether Windows has this failure at all. `heap_demo.py` answers that in seconds; the
  witness answers it fully. If Windows shows the failure, patch B is the available guard and a platform-specific release is
  the follow-up.
- musl or other Linux allocators (the patch falls back to a no-op).
- Other callers that measure RSS after releasing a large operator (`compressed/factor.py`, `preconditioner_hints.py`,
  `dense_memory.py`). I did not check whether they are exposed to the same stale-heap reading.
- Certified (refined-mesh) runs, polynomial bases above P1, more than two workers, batch/Slurm driver.
- The full test suite including GUI tests (it stalls in this container); no new automated test was written for the patch.
- Single timing runs; the control was repeated once on main.

## Reproduce

```
cd audits/claude-2026-12-03/issue27-retained-tile
python heap_demo.py
# <T>/m36 = git archive 36cbcfe tools/GHOST ; m36_trim, m36_decline, m36_both = m36 + the patch(es) here (git apply)
python worker.py --root <T>/m36 --geo results/ring.geo --freqs 3.0,3.06 --replay 3.0  --out results/ring_w30
python worker.py --root <T>/m36 --geo results/ring.geo --freqs 3.0,3.06 --replay 3.06 --out results/ring_w306
python worker.py --probe --root <T>/m36 --geo results/ring.geo --freqs 3.0,3.06 --replay 3.0 --out results/ring_w30_probe
python worker.py --trim  --root <T>/m36 --geo results/ring.geo --freqs 3.0,3.06 --replay 3.06 --out results/ring_w306_trim
T=<T> bash run_sweeps.sh ring ; T=<T> bash run_sweeps.sh spiral ; T=<T> bash run_sweeps.sh control2
python score.py
python <witness dir>/witness.py --product <commit with trim-before-admission.patch applied>   # expect "published"
```
`results/ring.geo` has the witness SHA-256 (8560...b7cf). `results/spiral.geo` is `spiral.py 5100 3.0 -0.2 1.3 -0.1` from the
PR 25/26 review. `results/thin1500.geo` is `geos.py thin 1500` from the admission review.
