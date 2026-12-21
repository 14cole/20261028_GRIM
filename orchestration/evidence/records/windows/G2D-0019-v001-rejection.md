# G2D-0019 · Reproducible Windows failure at 8 GHz

Windows owner · 21 December 2026 UTC · Failure checkpoint for independent review

**A sampled HH operator error can exhaust both recovery paths before the solver returns any angular fields.** The same independent validation draw rejected B and C at the same original index. This is an operator test. Angular QR and its correction path have not started.

## Reproduction

Use the [LF Windows kit](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/WINDOWS.md) and pristine exports. Keep each revision's tracked native binaries. Use the stock airfoil in inches, 8 GHz, global P1, 22,794 unknowns, monostatic VV and HH, angles 0 through 360 inclusive by 1°, maximum batch 256, Automatic factorization and RHS compression, double precision, condition estimation, mirror LU off, automatic dense residual storage, four assembly and BLAS threads, one solver process, 12 GiB. Geometry input SHA-256 is `339683f54d182d3b9450963e605479197142cbfc957bbaa3cf9fde3cb109084d` in the kit's sorted snapshot encoding. Use all product guards, including operator validation at 1e-11, physical and equilibrated residuals at 1e-12, condition at 1e6 and the independent peak-channel field check at 1e-10.

- A is `6a1e8a5af4982c1942a7472cff0f82a1ed533bf7`.
- B is `8b7f11c267c0ea1b7b5ba757f4e645ae466cac84`.
- C is `9031e3af37857db4cd78c330b57722d0f03885a4`.
- Host was Windows 11 build 26300.10251, Balanced, Ryzen 7 9800X3D, 8 cores and 16 logical processors, 31,849 MiB visible RAM, Python 3.13.18, NumPy 2.4.6 and SciPy 1.17.1.
- For a diagnostic replay only, reproduce the **first independent validation draw** at B or C with integer **1108550776434041670**. Preserve the separate fit seed, calibration, paired assembly and all subsequent decisions. This is the value passed to the random generator for the independent row selection in [the C sampler](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix.py). No seed is selected in the clean measurements. Windows commit headroom, tile storage and the terminal refusal may depend on the machine.

## What happened

The **first clean B attempt** in round 1 warned that its dimensionless sampled operator check had rejected, entered tiled recovery and ultimately raised a dense disk-residual memory error. Its log spans approximately 94.660 s from creation through final write. The parent discarded its counters on error. Log SHA-256 is `78ff4fdd3983082ed78fbe440e8bbe40a2c1af4658e8add2d4fa71d0b28b8e96`. The initial draw is unknown. An independent natural B repetition exposed the reproducible seed above. Both C replays reproduced the rejection. Keep these diagnostics outside all timing sums.

| Separate diagnostic | H rejection, s | Tile cap hit, s | Dense refusal, s | Peak worker working set / commit, MiB |
|---|---:|---:|---:|---:|
| B natural | 45.484 | 75.256 | 91.803 | 8164.94 / 8720.12 |
| C same draw | 42.949 | 72.622 | 88.441 | 8175.04 / 8710.65 |
| C same draw with memory details | 42.549 | 72.660 | 88.453 | 8183.40 / 8713.84 |

Times are cumulative from diagnostic entry. Peak process counters exclude separate child processes. No failed attempt delivered a solution.

1. On B and C the fixed calibration passed. The fresh 128-row check measured 5.125259149811361e-12 in VV. In HH it found **one** dimensionless miss at original zero-based row **10051**, with scaled error **1.5385470917555652e-11** and physical operator row error **1.523814450644526e-11**. The H fit was refused correctly.
2. Both tile forecasts admitted the transition. Tile (33,14) then breached retained storage. B needed 2,121,988,896 bytes against 2,121,643,936 allowed. C needed 2,122,005,280 against 2,121,627,552. These numbers describe the first failing allocation. They do not measure the total eventual storage needed.
3. The dense disk plan priced 9,791,972,928 bytes. At C's second refusal, 8.3923 GiB of system commit remained. The ledger credited 7.9590 GiB resident, **0 GiB owned numeric** and 0.125 GiB committed. Its live commit constraint bound at 6.8574 GiB, below the 12 GiB reservation. Worker retention was zero. The signed spool allowance was −1,182,799,053 bytes and workspace required 1,234,161,664. See [dense admission](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/execution/dense_memory.py) and [ledger](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/execution/memory_budget.py).

A predates the random holdout. Its deterministic calibration omitted index 10051. An additional read-only query of all 128 C holdout indices in original system order gave no A misses. A's largest scaled HH error across them was 1.78507e-12. Index 10051 alone measured 9.83142e-13 at A and 1.53780e-11 in a separate coefficient query at C. The latter differs slightly from the paired check while preserving its classification. A reproduced its clean field digest. The row order differs between A and C. The historical comparison alone cannot identify one responsible source change.

**Recommendation.** Preserve the rejection, numerical limits, storage caps, 1,024 cluster cutoff where present and live resource guards. Investigate the separation of dense resident ownership and committed allocation during recovery before crediting any extra memory. A test should prove a live owned buffer, exclude shared or unowned allocations and check the resulting forecast under both ample and constrained headroom. Also examine the operator fit at the offending row. This evidence does not authorize a cap increase, a solver change or a default change. No inference about population failure frequency follows from this targeted draw.
