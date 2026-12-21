# G2D-0019 v1 · Native Windows commit evidence at an 8 GHz refusal

**The full-width shortfall was 2,260,538,983 bytes.** A direct check found 8,313,057,280 committed private bytes wholly inside the live dense operand. This is one unshared process, one operator draw and one historical revision. The original admission refused. No replacement policy, forced solve, allocator setting or budget change was tested.

21 December 2026, 02:47:56–02:49:27 UTC. Windows 11 x64 build 26300.10251, Ryzen 7 9800X3D, 31,849 MiB RAM, CPython 3.13.18, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2. C at [9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4). Same [8 GHz experiment](G2D-0019-v001-rejection.md), stock airfoil in inches, 22,794 unknowns, P1, 361 angles, VV and HH, automatic, four threads, 12 GiB. Separate diagnostic excluded from all clean timings.

## Decision and measurement

Set only the first 63-bit operator holdout draw to the captured 1108550776434041670 in a fresh C diagnostic. Preserve calibration, fitted entries, integrity checks, original 1e−11 operator limit and all other guards. HH original row 10051 again gave 1.5385470917555652e−11. Tile (33,14) needed 2,122,005,280 bytes versus 2,121,627,552 allowed. The next step selected residual disk storage and found scratch available. The solver then refused the original live spool check at width 256 before overwrite. No solution was delivered.

| Observation | Value |
| --- | ---: |
| Budget baseline private / working set, bytes | 256,413,696 / 74,547,200 |
| Immediately before admission, same counters | 8,970,264,576 / 8,518,688,768 |
| Growth in private bytes since budget creation | 8,713,850,880 |
| Matrix, 22,794² complex128, bytes | 8,313,062,976 |
| Whole pages queried / bytes excluded at edges | 2,029,555 / 5,696 |
| Bytes in committed private whole pages | 8,313,057,280 |
| Shared budget / retained worker bytes | false / 0 |
| Original peak forecast / cap, bytes | 9,791,972,928 / 12,884,901,888 |
| Stable / physical / live commit limits, GiB | 12 / 16.100194 / 6.977759 |
| Numeric ownership / resident / commit credit, GiB | 0 / 7.933647 / 0.125 |
| Available after resident charge / needed, bytes | −1,026,377,318.4 / 1,234,161,664 |
| Duration / sampled tree CPU, s | 90.833 / 248.375 |
| Minimum system free RAM / commit, MiB | 10,148 / 8,534 |

A passive wrapper around [admit_spool](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/execution/dense_memory.py) read process counters before the call, then recorded original locals and the active budget after the decision. The solver operand was a writable, aligned F-contiguous NumPy array owning its storage with no base view. Windows VirtualQuery covered every complete 4,096-byte page inside that operand in one region. Count only MEM_COMMIT plus MEM_PRIVATE pages. The outer diagnostic independently captured the same limit, available, needed, width and refusal. The parent sampled 844 times with zero incomplete polls.

Private committed capacity, current residency, private growth and unique attributable allocation are distinct. The page count does not prove every byte was newly committed in this request. Do not add it to private growth, infer safe credit for a shared process, or assume subsequent factorization would fit. Investigate bounded ownership with live probes and retain conservative refusal on overlap, aliases, uncertain ownership, missing probes or binding caps. This trace supplies the missing Windows observation for independent review of G2D-0030. It does not validate a new admission policy.

## Local provenance

SHA-256 of the private admission JSONL is `9bc96024687db30cb8d80bff7e194fa9c07ae9002e399175a38f82aca2a8acd1`. The event trace is `c13f1ce0bdcc8dcc0d8681f1c2278cf70622a0ccb6b80f60345b79ee01490a62`. The failure-counter record is `b1429a673eb849960b6fc7e92fe3706fa319d58e45d1e151c12594312d14187c`. Raw data stays local. Live capacity varies with system load.
