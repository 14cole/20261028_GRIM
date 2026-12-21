# GHOST 2D recovery experiments · 21 December 2026

[Board](https://github.com/14cole/20261028_GRIM/tree/ghost-2d/orchestration) · [Reproduction](REPRODUCE.md) · [Compact observations](raw) · [Offline verifier](verify.py)

Research evidence only. Reference [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4). The Linux experiments used separate scratch copies with the inputs linked below. No product settings, caps or default changes are proposed here.

| Investigation | Result | Next decision |
|---|---|---|
| [G2D-0031 · Incomplete bistatic data](STREAM.md) | Both channels marked for discard on 11/11 failures after delivery. Saved fields unchanged. | Review exception presentation and public callback boundaries. |
| [G2D-0032 · Several failed interaction lists](REPAIR.md) | 7,942 audited columns passed in 11 controlled repairs. Median recovery time fell 24.3% on a 2,000-unknown asymmetric test. Peak RAM rose 17.0%. | Keep experimental. Require natural failures and independent RAM checks. |
| [G2D-0033 · Native spool diagnostics](WINDOWS.md) | 31 simulation controls and ten real Linux solves. Identical fields and solution hashes. | Collect Windows counters in a later, separately coordinated run. |

One Linux cloud machine, four-core quota, 16 GiB cgroup cap, Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. One CPU thread in solver experiments. Timing repetitions were sequential, fresh processes. Some numerical probes ran concurrently and their times are excluded. No Windows, macOS, GPU, CPU variability, throughput or production deployment claims. The 204 solver tests and 9 targeted tests apply to the stream candidate, not to the experimental in-memory recovery hooks.

The numerical comparisons use the same geometry and mesh for dense and tested fields. Targets were 1e-12 physical and equilibrated backward errors, 1e-10 channel-peak complex field difference and condition estimate below 1e6. Explicit checks of these measures were made for G2D-0032. The other two investigations checked behavioral and bitwise equivalence. Magnitude and phase are exploratory. None of the changes adds a user option.
