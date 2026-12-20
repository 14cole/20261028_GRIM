# G2D-0008 · PR 78 follow-up

20 December 2026 · [Correction dfc321fc](https://github.com/14cole/20261028_GRIM/commit/dfc321fc1dafb4635f6fae5e9e69f9a7ba742111) · [Reviewed parent](https://github.com/14cole/20261028_GRIM/commit/65cfab47e2a0a523c5dc50fed76f513116fd3ec7) · [Independent findings](https://github.com/14cole/20261028_GRIM/blob/a6a24aa25bc6da72879a763c20c80db3f23afdf2/audits/claude-2026-12-20/ghost-2d-frequency-sweeps-review/REVIEW.md) · [All timings](G2D-0008-v001-times.csv) · [Dense audits](G2D-0008-v001-audits.csv)

**Recommendation** — Request review of the correction. Both reported late failures occurred before the first channel solve after the change. No merge or resource guarantee is implied.

## Changes and limits

- F78-1. Plan all individual frequencies before solving the first pair. Reuse the bounded forecast cache, validate frequency-dependent material coverage and keep abort checks active.
- F78-2. Preflight each unit with estimated previous result bytes and an equal merge allowance. Price ordinary shared sample dictionaries separately from compact arrays. Allow 96 KiB per pair for metadata after observing about 92 KiB on the dispersive dense control. Recheck actual retained bytes and live limits for every solve. No reservation or storage cap was relaxed.
- F78-3. Preserve the fatal failure boundary. A numerical failure after all retries can produce an explicitly marked incomplete sweep. A fatal error or cancellation still stops the request.
- F78-4. Avoid recommending Automatic again to a caller already using Automatic. An explicit dense request still needs fresh admission.

The estimate can overstate or understate a particular result. Adaptive retries, material complexity, fit rank and changing live capacity can still cause a late failure. Large sweeps may exceed the bounded forecast cache and need additional planning. The new check targets predictable infeasibility. No new solver setting was added.

## Timings against the reviewed PR head

Cloud Linux x86-64, four-core quota, 16 GiB, Python 3.13, NumPy 2.4.6 and SciPy 1.17.1. One assembly and BLAS thread. Mirror LU disabled. Medians in seconds. The first three cases measure time until refusal. No partial output was accepted.

| Request | Prior | Corrected | Successful channel calls, prior → corrected |
|---|---:|---:|---:|
| Out-of-range material, final frequency | 6.92 | 0.82 | 8 → 0 |
| 40 frequencies at 0.31 GiB | 5.79 | 0.55 | 16 → 0 |
| 40 frequencies at 0.34 GiB | 25.72 | 1.74 | 66 → 0 |
| 40 frequencies at 0.37 GiB, isolated | 28.40 | 28.32 | 80 → 80 |
| Five frequencies, clean, isolated | 2.05 | 2.09 | 10 → 10 |
| Five frequencies, final TM rejection, isolated | 2.51 | 2.45 | 11 → 11 |

For the injected rejection there were 12 attempts, including the one failed call. The five-frequency harness logs attempts. The table counts successful channels. Neither sign of the small clean-run shifts establishes a general speed change.

For the first three rows two paired sequences ran on a shared host in prior, corrected, corrected, prior order. Each process also solved the valid 0.37 GiB control, ranging from 28.17 to 40.54 s. Two more pairs at 0.37 GiB ran alone, reversing order. Across all eight successful controls every one of the 28,880 complex fields matched, SHA-256 faab82a9e1ac532e03904cf36e8c6d21242a0936a81f7864fd92129129bf719b over the ordered real/imaginary float64 pairs. Isolated peak RSS was approximately 140 MiB for both heads. RSS is a process high-water mark, including earlier probes in shared sequences. The five-frequency isolated medians use three fresh processes per arm and workload. The CSV also retains three earlier shared pairs. Peak RSS was about 117 MiB clean and 120 MiB with retry.

## Reproduction and accuracy

- [Dispersive tables and ordered requests](https://github.com/14cole/20261028_GRIM/tree/a6a24aa25bc6da72879a763c20c80db3f23afdf2/audits/claude-2026-12-20/ghost-2d-frequency-sweeps-review). Use rotated80 with the two tables, Automatic, global mesh, ordinary sample lists. For the invalid request use segment size 70 and 36 equally spaced angles excluding 360°, frequencies 1, 0.8, 1.3, 0.9 and 2.6 GHz and 2 GiB. For the 40-frequency control use size 14 with 361 equally spaced angles excluding 360° and the exact frequency order from s/lr3.txt. The 0.34 GiB parent refusal arrived after 33 pairs here versus 36 in Claude's harness.
- [Original recovery study](https://github.com/14cole/20261028_GRIM/tree/3db3a91064e6b43c9718f8504f25b54b462a2c75/benchmarks/ghost-2d-recovery-scheduling-9031e3af). Five-frequency control uses rotated80 size 18, 3 GiB, compact samples, 24 angles at 15° intervals, 1, 0.82, 1.26, 1.1 and 1.5 GHz. Inject one numerical rejection at the final TM attempt. The two heads agreed by digest within each scenario.
- Seven geometry audits, three frequency pairs per geometry, 361 azimuths from 0° through 360°, VV and HH. Inject rejection before the final second channel. Recheck every returned solution column against the fresh dense operator and RHS, and compare the complete fields against dense direct RHS. All 15,162 columns passed. All 21 frequency digests reproduced the archived study. Maximum physical backward error 4.54e−15, equilibrated 4.31e−13 and channel-peak complex field error 5.24e−12 or less. Maximum magnitude and phase differences were 3.98e−11 dB and 2.15e−10° or less. No samples below −80 dB. Coated cylinder series errors for VV and HH fell from 7.07e−4 and 2.38e−3 at 128 sides to 2.21e−4 and 4.97e−4 at 256 sides, consistent with dense LU.
- Linux 202 tests passed. Disposable integration with [#79 at 8c343ea7](https://github.com/14cole/20261028_GRIM/commit/8c343ea738e8a641ecd64e946611808c2e3b58e6) passed 208 tests with projection enabled. [Hosted Windows checks](https://github.com/14cole/20261028_GRIM/actions/runs/50582825506) on the new PR head passed 202 tests each with projection off and on. Both logs confirmed native direct flux. No independent native desktop measurements are claimed.

## Review request

Review only the delta since 65cfab47. Test near-boundary preflight false refusals, live repricing after a retry, compact and list output, cancellation during planning and a sweep exceeding cache capacity. Check channel counts and independently compare a late failure against dense. Keep performance observations distinct from guarantees. Preserve the existing PR 79 investigation and all thresholds.
