# Dense frequency admission on a finite disk

Stock aborted a two-frequency solve with no fields when two Dense workers shared 300 MiB of scratch. The repaired scheduler ran the same frequencies one at a time, published both, and matched stock serial fields exactly. With 600 MiB free, it admitted both workers at once. Both processes were observed holding spool files on that volume simultaneously.

## Two-frequency comparison

The public pentagon generator produced 3,499 panels for a request of 3,500. One complex matrix needs 186.82 MiB plus a shared 64 MiB free-space margin. These jobs ran on Linux through the desktop frequency-sweep entry point with Dense fixed panels, explicit disk storage, both polarizations and 180 monostatic angles at 2.0 and 2.2 GHz. “Auto” in the table denotes frequency-worker selection. Each row used a fresh process. The error is the worst per-frequency, per-channel complex difference divided by that reference channel's peak.

| Version and requested workers | Initial free MiB | Concurrent spools observed | First field s | Wall s | Peak tree MiB | Worst field change |
|---|---:|---:|---:|---:|---:|---:|
| Stock, 1, baseline runner | 300 | 1 | 12.29 | 23.58 | 407 | reference |
| Stock, 2, baseline runner | 300 | 1 before failure | no field | 11.62 | 802 | no field |
| Stock, 2, baseline runner | 600 | 2 | 20.66 | 21.20 | 935 | 8.15e-14 |
| Stock, 1, candidate runner | 300 | 1 | 12.45 | 25.27 | 406 | reference |
| Repaired, 2 | 300 | 1 | 12.49 | 23.73 | 412 | zero |
| Repaired, auto | 300 | 1 | 12.30 | 23.42 | 409 | zero |
| Repaired, 2 | 600 | 2 | 20.42 | 21.15 | 929 | 8.15e-14 |
| Repaired, auto | 600 | 2 | 20.31 | 21.12 | 931 | 8.15e-14 |

The small stock failure reported insufficient temporary disk space before either result was published. On the repair both scratch-constrained runs selected the sequential path before dispatch. The funded runs recorded two active workers, 391,776,032 bytes of peak concurrent disk reservations, and zero worker failures or deferred operations. With two workers the first field was later, while the entire sweep completed sooner in these single runs. The fixed-mesh numerical gates passed in every successful run. No run left files or consumed free space after completion.

## Original 10,000-panel case

On the public geometry and frequencies used by Claude, a 2,300 MiB loop image had 2,177 MiB available after reserving space outside the spool directory. Automatic worker selection used a single process at a time. It published the first frequency at 91.81 s, completed both in 180.20 s and reached 1,984.3 MiB peak tree RSS. Just one spool-owning process was visible. Scratch reached 651.12 MiB free and returned to precisely 2,177 MiB free at completion. Compared with Claude's archived stock serial solve, the worst differences were 6.27e-14 for TE and 8.40e-16 for TM.

## Scope and reproduction

The study verifies finite-disk admission and retention of fields. Timing comes from individual GitHub-hosted Linux runs. On e91d0a5 all 70 tracked regressions passed on Windows Server 2025 (3.173 s) and Ubuntu 24.04 (4.794 s), with native kernels available on both. The finite ext4 measurements are Linux only. The fully automatic residual-storage policy and desktop hardware performance were outside this comparison.

The numeric product was a5b84aa against stock 5fe7469. Final candidate e91d0a5 added regression coverage and documentation. Source, workflow details and the field acceptance limit are recorded in PLAN.md. baseline.json and final.json contain scalar results. Temporary geometry and field arrays were deleted on the runners.

- Stock finite-volume evidence https://github.com/14cole/20261028_GRIM/actions/runs/46926436423
- Repaired finite-volume evidence https://github.com/14cole/20261028_GRIM/actions/runs/46932252210
- Product test suite on Windows and Linux https://github.com/14cole/20261028_GRIM/actions/runs/46933111624
