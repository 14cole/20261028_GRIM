# Independent review of the Dense worker booking in PR 34

## Decision

Keep one RAM reservation per frequency worker. The pool already charges the full amount to the sweep and uses the ordinary bookings to select the worker count. Later certified mesh steps can use the whole funded allocation under the existing Automatic admission policy. Introducing an additional internal cap would leave a feasible backend unavailable on a refined mesh. The tests cover the alternative backends on the same mesh, and the documentation makes this behavior explicit. There is no new user setting.

A larger worker booking can increase process-tree peak RAM. In Automatic with automatic residual storage, the existing 20% headroom enters the Dense plan once. A 2.13 GiB explicit Dense partner requirement is approximately 2.66 GiB with this margin. Explicit in-memory Dense, explicit disk, and Compressed retain their existing rules. In-memory result sweeps account for already returned fields. When all remaining tasks can launch together they may get the extra RAM. If only one slot opens at a time, that can be just the last eligible frequency, or none when the last frequency is ineligible.

## Independent raw-data cross-check

Recomputed all 14 baseline/PR pairs in Claude's study from the original arrays, events and process-tree RSS traces at ceca75e. All 28 runs published; every pair preserved worker count, submission order, active count at submission, and mesh panel counts and orders. All measured reservations and reported tree peaks fit their grants. Certified results at 5.2 GiB were bit-identical. Both repeats at 5.5 GiB changed only the refined backend at 11 and 14 GHz; the maximum complex-field difference was 1.75e-12 of baseline peak. On the six-frequency Automatic sweep under an 11.6 GiB grant, peak RSS increased from 5.02 to 7.18 GiB and the last field arrived 26% earlier. This is a throughput/memory tradeoff on that particular fixture. There is no general speed or memory guarantee from changing the refined backend.

The 6,000 simulated schedules in Claude's handoff were not rerun here. The rescoring script and machine-readable measurements accompany this report. To repeat the archive check, use a GitHub account with read access and run `python fetch.py` followed by `python rescore.py` in the same directory. The fetcher verifies the Git object identity of each downloaded file.

## Fresh physical reproductions

Ran the complete 9, 10, 11, 12 and 14 GHz sweep twice per build on Claude's pentagon, with 5.5 GiB, three workers, recovery to disk, 180 angles, both polarizations, and the certified Automatic workflow. Git exports of b541b71 and 9415747 ran in baseline/PR then PR/baseline order. Commit b9217b6 adds documentation and tests; its production solver code is byte-identical to 9415747.

| Measurement | Baseline | Funded PR |
|---|---:|---:|
| Complete run, first pair | 71.9 s | 67.4 s |
| Complete run, reversed pair | 68.2 s | 63.0 s |
| Measured peak RAM, reversed pair | 1.193 GiB | 1.584 GiB |
| Peak reserved out of 5.5 GiB | 4.948 GiB | 5.424 GiB |
| Maximum active workers | 3 | 3 |
| Published / requested | 5 / 5 | 5 / 5 |

At 11 GHz (1,195 cubic panels) and 14 GHz (1,520 cubic panels), both baseline runs used hierarchical Compressed and both funded runs used Dense. The complex field difference was at most 1.748e-12 of the baseline peak across frequencies and polarizations. Each build's 1,800 complex samples also matched its corresponding Claude archive exactly. No workers were lost or deferred. The original RSS sampler missed children on this Linux kernel, so the table uses the reverse-order run with a process-tree-aware psutil sampler for RAM. Claude reported about 56–57 seconds end-to-end in its own certified case. No general routing speed gain is inferred.

The earlier review's physical fixtures were modest in size and used a 15 GiB Linux host. These fresh runs used a Linux container with a four-CPU quota and 16 GiB of RAM. No physical 32 GB workstation or large certified boundary study was added.

## Product tests

- The certified regression uses a separate conductor fixture, the real worker reservation, certified controller and backend selector. A synthetic field disagreement drives refinement without having to factor a large matrix in the unit suite. The ordinary and funded runs make the same two initial Dense attempts and pass the same two-channel mesh comparison; the refined step changes from Compressed to Dense under the funded grant.
- The mixed scratch regression runs the actual scheduler with simulated workers and scratch availability. Two scratch-backed tasks share one 64 MiB disk lease while an eligible in-memory task can overlap. At a 4 GiB pool grant the latter receives 1.75 GiB. One byte below that it receives 1 GiB. Both variants maintain two active workers, keep both disk jobs' RAM bookings at 1.25 GiB, and respect the scratch limit.

[Product pull request](https://github.com/14cole/20261028_GRIM/pull/34) · [Claude review](https://github.com/14cole/20261028_GRIM/blob/ceca75e/audits/claude-2026-12-06/pr34-dense-pool-partner/REPORT.md)

All 128 GHOST tests passed on the updated product commit b9217b6 locally on Linux and in the hosted Ubuntu 24.04 and Windows Server 2025 suites. The existing PR checks passed on Intel and Apple Silicon macOS. The Windows and Linux suites exercised the new regressions. The real pentagon reproduction described above ran locally on Linux.

[Hosted review validation](https://github.com/14cole/20261028_GRIM/actions/runs/47733895979) · [Hosted test records](../../codex-2026-12-06/partner-validation/PR34_REVIEW_CI.md) · [Fresh-run archive](PHYSICAL_EVIDENCE.zip) · [Archived data rescoring](raw_scores.json)
