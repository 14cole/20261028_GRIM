# G2D-0070 · Reproducing the 8 GHz Windows recovery

**A validation draw can divert this airfoil into a much more expensive recovery path.** In a graded P1 Automatic request on [main](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST), the 8 GHz worker rejected a hierarchical operator and attempted tiled assembly. The retained-storage check refused tile (41, 32) at 3,913,624,560 bytes against 3,913,297,336 allowed. The parent recovered with eight assembly threads after finishing the other nine frequencies. The 546.218 s request delivered all 7,220 fields bit-identically to the first main request. The initiation and resource records are retained separately. This observation is excluded from the two clean crossover rounds, which took 437.879 and 432.935 s on main. These totals include different overlap and cannot isolate the cost of the fallback by subtraction.

## One-frequency reproducer

1. Use [G2D-0068](https://github.com/14cole/20261028_GRIM/tree/9ea0919b046b35ccc027d9802ffd481b1a54e44c/research/g2d-0068) and the untouched main above. For the stock reproducer, no experimental DLLs are needed. Use the original shipped far library, Windows x64, CPython 3.13.18, NumPy 2.4.6, SciPy 1.17.1, one assembly and BLAS thread, no mirror LU. Compare stock, stock with both 0061 near routines and the pinned shared arm with those same routines.
2. Use the airfoil branch of [drive.py](https://github.com/14cole/20261028_GRIM/blob/9ea0919b046b35ccc027d9802ffd481b1a54e44c/research/g2d-0068/drive.py). Stock airfoil in inches, P1 global, grading and mesh-density checking on, monostatic 8 GHz, VV and HH, 0 through 360 degrees, width 256, Automatic factorization and RHS compression. Keep condition estimation and strict gating. Use 5.175666697323322 GiB as the explicit budget for the single-frequency replay. This is the measured 8 GHz worker grant in the successful baseline. The original failed worker did not record its random draw.
3. In the disposable research driver only, start the validation draw sequence at **0** instead of 4100500. Preserve the original validation row selection, acceptance threshold, resource checks and retries. A control run with seed 4100500 is a useful sampled control at the original 0068 budget of 7 GiB. These are fixed laboratory inputs. Never select a production draw for a desired result.
4. Verify 22,794 unknowns and mesh SHA-256 `f0ade8fa4aefda2d67d070a681e3802bdc62fa25b79f191d232bcfaa5880a54c`. Check actual backend switches. The single-frequency driver has no outer desktop scheduler to recover a refused unit.

Seed 0 clears the main calibration checks and passes the VV validation at 9.67737e-12. HH reaches **1.20304e-11** against the 1e-11 dimensionless operator limit. Hierarchical rejection and the exact same tiled storage refusal follow. Native assembly alone also refuses the same tile and the same required bytes. Its observed cap was 3,912,625,208 bytes. The full 0068 combination passes both sampled checks at 9.13934e-13 and 9.07088e-13. Its field SHA-256 `2b15753f72be4e83dd3edd05f79a9d5da5b90d18df1bb44957a6e37dd3794038` matches the 7 GiB control. This reproduces the failure mechanism without claiming the unknown original seed was zero.

## Why two identical settings can behave differently

A separate untimed scan measured the dimensionless row discrepancy using the original [validation calculation](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix.py), fixed calibration normalization and unmodified accepted factors. At the validation boundary, evaluate every original coefficient row in permuted order through a separate copy of the coefficient query object. Include its tail term. Compare to the retained row in bounded blocks of at most 8 MiB of complex values. Keep the original validation draw and all product checks. The maximum coefficient change on re-evaluating common rows in different blocks was 3.48e-18 rounded up. Values close to a threshold can be sensitive to floating-point grouping.

| Arm | VV rows above limit | HH rows above limit | Worst VV | Worst HH |
|---|---:|---:|---:|---:|
| Main | 28 | 49 | 2.290e-11 | 3.842e-11 |
| Native near routines | 28 | 49 | 2.290e-11 | 3.842e-11 |
| Full 0068 | 0 | 0 | 9.228e-13 | 9.160e-13 |

The union on main and native-only is 49 positions, all in the same 178-row leaf, ordinal 69 using zero-based leaf order. Both polarizations share one sample of 128 positions, one per leaf here. The implied chance of including at least one flagged position on this fixed fit is **49/178 = 27.53%**. The production sampler with NumPy seeds 0 through 4095 hits one in 1,128 of the 4,096 sets. Seed 4100500 hits none. This is a conditional operator diagnostic, independent of the 1e-12 solution backward-error and 1e-10 field criteria. It is neither an empirical desktop failure rate nor a bound for another operator.

Keep all rejection and recovery paths. Include deterministic counterexamples alongside randomized validation and budget the complete fallback. This finding applies only to the stated revisions. No RC1 or production approval.
