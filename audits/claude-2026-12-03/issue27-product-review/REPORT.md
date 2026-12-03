# Review of product commit 2540a9e (issue #27)

Base: main 36cbcfe. Plan and criteria (`PLAN.md`) were committed before I opened the evidence branch at c8d3b43.
Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows or macOS. Single runs.

## Decision

- **Merge 2540a9e alone.** Agreed.
- **`decline-before-assembly.patch` is withdrawn.** Codex's sheet counterexample reproduces here.

## 1. Diff review

`execution/memory.py`, `_malloc_trim` / `release_free_heap`:
- Looked up once (`lru_cache`), including the "not available" answer. Only on `sys.platform == 'linux'`; a libc without the
  symbol (musl) gives `AttributeError`, which is caught and cached as None. No path raises into the admission.
- `malloc_trim(0)` is thread-safe in glibc and trims every arena, which matters because tiles are allocated by assembly
  threads. It can briefly block other allocating threads; here it took 46 ms for 1.8 GB.
- Garbage collection now runs only where the trim exists, so Windows and macOS behaviour is exactly unchanged. Better than my
  patch, which collected everywhere.
- A preloaded allocator (jemalloc) still exposes glibc's symbol and returns nothing; the call is then harmless.

`compressed/runtime.py`: the release is requested once, before `admit_tile_fallback` measures resident memory. Nothing is
subtracted or assumed: the admission still prices whatever RSS remains, so if the release frees nothing the result is the old,
conservative one. Memory still owned cannot be hidden by it. The `store_tile` cap, the ledger checks and the booking are
untouched.

No objections. One remark, not blocking: the two new tests mock the allocator and the RSS reading; none exercises a real
trim. The public witness is the real regression check.

## 2. Behaviour on 2540a9e (my fixtures, 4 CPUs, explicit Compressed, two frequencies)

| Run | Wall | First field | Peak tree RSS | Saved by | vs my trim-patch run | Worst TE / TM vs Dense |
|---|---|---|---|---|---|---|
| Ring, 9 GiB | 309 s (mine 312) | 308 s | 4.34 GiB | worker, worker | bit-identical | 2.0e-15 / 7.3e-15 |
| Spiral, 9 GiB | 281 s (mine 286) | 279 s | 4.25 GiB | worker, worker | bit-identical | 1.9e-14 / 1.5e-13 |
| Control, 3 GiB, 2 workers | 41.7 s (main 39.7, 40.3) | 40 s | 0.75 GiB | worker, worker | bit-identical | 1.5e-14 / 3.1e-15 |

"Saved by worker" is read from the recovery callback (result `None`), as Codex's report recommends.

Ring worker replay at 3.0 GHz with the original 3.443264 GiB booking (`results/ring_w30_product.json`): published in 293 s,
peak 2.13 GiB. At HH admission RSS was 1,997,479,936 with 1,825,707,056 bytes free in the heap and no live operator; the HH
allowance afterwards was 2,987,074,944 and the HH operator took 1,719,682,048.

## 3. Tests

72 tests in 15 non-GUI modules pass on 2540a9e, including the new `test_tile_heap_release` (2 tests). I did not run the three
GUI modules; Codex reports 86 passing on Ubuntu and Windows.

## 4. The sheet counterexample (64 parallel sheets plus 4 strips, 2,048 unknowns, TM, 16 MiB cap, `verified_cur`)

Run with Codex's `real_geometry_counterexample.py cluster64 20 --actual-fallback`:

| Tree | Outcome | Sampled forecast | Low side used by my rule | Cap | Operator actually built |
|---|---|---|---|---|---|
| main 36cbcfe | assembled | 18,743,552 | 17,229,670 | 16,777,216 | 14,352,640 |
| main + my decline patch | **refused before assembly** | 18,743,552 | 17,229,670 | 16,777,216 | (not built) |
| 2540a9e | assembled | 18,743,552 | 17,229,670 | 16,777,216 | 14,352,640 |

The sample over-states this operator by 31%, and even its low side is 20% high. On the 32-sheet variant it is 20% and 12% high
(`results/sheets_sample_cluster.json`). My rule assumed the sample brackets the truth; with 12 sampled tiles of 64 it does not.
It was accurate on the ring only because that operator does not compress at all. The rule is wrong as a hard refusal.

## Agreement with Codex's report

- Root cause, fix and fields: agreement. My archive rescored by Codex matches my own tables.
- Windows publishes on stock (zero residency adjustment at second admission): this answers the measurement I listed as missing.
- Timing differs by host (their product sweep 447 s, mine 309 s); not a disagreement.

## Not tested by me

Windows, macOS, musl, a preloaded allocator, the batch driver, certified runs, GUI tests. Single timing runs.

## Still open (not part of this merge)

- The sweep summary does not count frequencies deferred for memory (both reports note it).
- `forecast()` clamps the operator to its allowance in the assembly phase, so an allowance below the operator cannot fail
  admission. With the sample shown unreliable above, I have no safe rule to offer for it.

## Reproduce

```
cd audits/claude-2026-12-03/issue27-product-review
P=<export of 2540a9e> bash run.sh          # sweeps + worker replay; fixtures and harness in ../issue27-retained-tile
PYTHONPATH=<tree>/tools/GHOST OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python \
  <evidence>/real_geometry_counterexample.py cluster64 20 out.json --actual-fallback   # tree = main, main + decline patch, 2540a9e
```
